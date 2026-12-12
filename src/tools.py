from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta

from langchain_core.documents import Document
from langchain_core.tools import tool
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import FastEmbedSparse, QdrantVectorStore, RetrievalMode
from langchain_text_splitters import RecursiveCharacterTextSplitter

from qdrant_client.models import Distance, Modifier

# Project root: relative paths like "data/..." resolve from here, whatever the current directory.
ROOT = Path(__file__).resolve().parent.parent

def resolve_path(path: str) -> Path:
    """Return an absolute path; relative paths are taken from the project root."""
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


@dataclass(frozen=True)
class RAGConfig:
    """Retrieval settings. Changing chunk_size/chunk_overlap rebuilds the index; k does not."""

    chunk_size: int = 500
    chunk_overlap: int = 50
    k: int = 5  # number of nearest chunks returned per search
    # "dense" = OpenAI embeddings, "sparse" = BM25 keywords only,
    # "hybrid" = both, merged with Reciprocal Rank Fusion
    search_mode: str = "dense"
    kb_dir: str = "data/knowledge_base"

    @property
    def label(self) -> str:
        return (
            f"{self.search_mode}, chunk={self.chunk_size}, "
            f"overlap={self.chunk_overlap}, k={self.k}"
        )


def load_kb_documents(
    kb_dir: str = "data/knowledge_base",
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> list[Document]:
    """Split every .md file of the knowledge base into chunks that carry their source."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    docs = []
    for path in sorted(resolve_path(kb_dir).rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        # First line is the title, e.g. "Weekly Platform Report — Nov 30, 2026 → Dec 06, 2026"
        title = text.splitlines()[0].lstrip("# ").strip()
        source = str(path.relative_to(ROOT))
        for chunk in splitter.split_text(text):
            docs.append(Document(
                page_content=f"[{source} | {title}]\n{chunk}",
                metadata={"source": source},
            ))
    return docs


def init_vector_store(config: RAGConfig = RAGConfig()) -> QdrantVectorStore:
    """Creates an in-memory Qdrant store (no Docker, runs in RAM) with the knowledge base.

    Dense search embeds chunks with OpenAI and matches by meaning. Sparse search is BM25
    (local model, no API calls) and matches exact tokens such as dates, test numbers and
    IDs like cmp_1042. Hybrid runs both and merges the two rankings with RRF.
    """
    mode = RetrievalMode(config.search_mode)
    docs = load_kb_documents(config.kb_dir, config.chunk_size, config.chunk_overlap)
    dense = None
    if mode != RetrievalMode.SPARSE:
        dense = OpenAIEmbeddings(model="text-embedding-3-small")
    sparse = None
    if mode != RetrievalMode.DENSE:
        sparse = FastEmbedSparse(model_name="Qdrant/bm25")
    return QdrantVectorStore.from_documents(
        docs,  # embeddings are batched internally
        embedding=dense,
        sparse_embedding=sparse,
        retrieval_mode=mode,
        location=":memory:",
        collection_name="adtech_reports",
        distance=Distance.COSINE,
        # BM25 needs IDF weighting on the Qdrant side; it is off by default
        sparse_vector_params={"modifier": Modifier.IDF},
    )


def make_search_tool(vector_store: QdrantVectorStore, k: int = 5):
    """Builds the knowledge-base search tool bound to a given vector store and k."""

    @tool
    def search_adtech_knowledge_base(query: str) -> str:
        """Searches historical platform records: the release and incident log, weekly KPI
        reports, A/B test write-ups and the metrics glossary. Use it for past events, auctions,
        SSPs, campaigns and experiment history."""
        results = vector_store.similarity_search(query, k=k)
        if not results:
            return "No relevant reports were found."
        return "\n\n".join([f"- {doc.page_content}" for doc in results])

    return search_adtech_knowledge_base


@tool
def evaluate_bayesian_ab_test(csv_path: str = "data/ab_tests/ab_test_042_bid_router_v3.csv") -> str:
    """
    Runs a Bayesian analysis of an A/B test from a CSV file in data/ab_tests/. Computes the
    probability that Treatment beats Control on conversion rate (CR = conversions / clicks),
    the expected relative uplift and the expected loss of choosing Treatment.
    """
    path = resolve_path(csv_path)
    if not path.is_file():
        available = ", ".join(
            str(p.relative_to(ROOT)) for p in sorted((ROOT / "data" / "ab_tests").glob("*.csv"))
        )
        return f"File not found: {csv_path}. Available A/B test files: {available}"
    # CSV is row-level (date x targeting x publisher): sum up to one row per variant.
    df = (
        pd.read_csv(path)
        .groupby("variant")[["clicks", "conversions"]]
        .sum()
    )
    # Prior distribution Beta(1, 1) (uniform)
    alpha_c = 1 + df.loc["control", "conversions"]
    beta_c = 1 + df.loc["control", "clicks"] - df.loc["control", "conversions"]
    alpha_t = 1 + df.loc["treatment", "conversions"]
    beta_t = 1 + df.loc["treatment", "clicks"] - df.loc["treatment", "conversions"]
    # Sampling from posterior distributions (Monte Carlo)
    rng = np.random.default_rng(seed=42)
    samples_c = beta.rvs(alpha_c, beta_c, size=100_000, random_state=rng)
    samples_t = beta.rvs(alpha_t, beta_t, size=100_000, random_state=rng)
    prob_t_beats_c = np.mean(samples_t > samples_c)
    relative_uplift = np.mean((samples_t - samples_c) / samples_c) * 100
    expected_loss = np.mean(np.maximum(samples_c - samples_t, 0))
    return (
        f"Bayesian A/B test results ({csv_path}):\n"
        f"- Probability that Treatment is better than Control on CR: {prob_t_beats_c:.2%}\n"
        f"- Expected uplift: {relative_uplift:+.2f}%\n"
        f"- Expected loss if Treatment is chosen: {expected_loss:.5f}"
    )

