from typing import Annotated, TypedDict

from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_qdrant import QdrantVectorStore

from src.tools import (
    ROOT,
    RAGConfig,
    evaluate_bayesian_ab_test,
    init_vector_store,
    make_search_tool,
)


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def build_adtech_agent(
    config: RAGConfig = RAGConfig(),
    vector_store: QdrantVectorStore | None = None,
):
    """
    Pass an existing vector_store to reuse its index (e.g. when only k differs);
    otherwise a new one is built from config.chunk_size / config.chunk_overlap.
    """
    if vector_store is None:
        vector_store = init_vector_store(config)
    tools = [make_search_tool(vector_store, k=config.k), evaluate_bayesian_ab_test]
    # Bind the tools to the LLM
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    llm_with_tools = llm.bind_tools(tools)
    # List the A/B files so the agent can map "test #42" to a path
    ab_files = "\n".join(
        f"- {p.relative_to(ROOT)}" for p in sorted((ROOT / "data" / "ab_tests").glob("*.csv"))
    )

    def reasoner_node(state: AgentState):
        system_prompt = (
            "You are a Senior AdTech Data Scientist. Answer the product team's questions "
            "strictly based on data returned by the tools. To evaluate an experiment, "
            "use the Bayesian calculator. For historical context, search the knowledge base. "
            "If the tools return nothing relevant, say so instead of guessing.\n\n"
            f"Available A/B test files:\n{ab_files}"
        )
        messages = [{"role": "system", "content": system_prompt}] + state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}
    # Build graph
    graph = StateGraph(AgentState)
    graph.add_node("agent", reasoner_node)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)  # Tool calls -> "tools" node, otherwise -> END
    graph.add_edge("tools", "agent")  # Send tool results back to the LLM
    return graph.compile()

