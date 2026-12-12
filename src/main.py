from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

from src.agent import build_adtech_agent
from src.tools import RAGConfig


def main():
    load_dotenv()
    agent = build_adtech_agent(
        RAGConfig(chunk_size=1000, chunk_overlap=100, k=5, search_mode="hybrid")
    )
    query = (
        "Analyze the A/B test results from the file data/ab_tests/ab_test_042_bid_router_v3.csv. "
        "Should we roll out the new algorithm to all users? "
        "Also, check the knowledge base to see if we had similar patterns during the transition to the first-price auction."
    )
    print(f"Query: {query}\n" + "-" * 50)
    result = agent.invoke({"messages": [HumanMessage(content=query)]})

    # Print the agent's steps to see which tools it called
    for msg in result["messages"]:
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            for tc in msg.tool_calls:
                print(f"[Agent called tool]: {tc['name']} with arguments {tc['args']}")
    print("-" * 50)
    print("Final answer:\n")
    print(result["messages"][-1].content)
    
if __name__ == "__main__":
    main()

