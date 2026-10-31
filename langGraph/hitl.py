from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver


# 1. Define state
class State(TypedDict):
    message: str
    decision: str


# 2. Create a node that requires human approval
def human_approval(state: State):
    answer = interrupt({
        "message": f"Do you approve this message {state['message']}",
        "options": ["approve", "revise"],
    }
    )
    print(answer)
    choice = answer["decision"]
    return {"decision": choice}


# 3. Build graph
graph = StateGraph(State)

graph.add_node("human_approval", human_approval)

graph.add_edge(START, "human_approval")
graph.add_edge("human_approval", END)

app = graph.compile(checkpointer=InMemorySaver())


# 4. Run the workflow
config = {
    "configurable": {"thread_id": "demo-1"}
}

result = app.invoke(
    {"message": "Hello, this is an AI-generated message.", "decision":""},
    config=config,
)

print(result)
while "__interrupt__" in result:
    request = result["__interrupt__"][0].value

    print("\n--- HUMAN REVIEW REQUIRED ---")

    decision = input(
                "\nType 'approve' or 'revise': "
            ).strip().lower()

    result = app.invoke(
                Command(
                    resume={
                        "decision": decision
                    }
                ),
                config=config,
            )
    print("\nFinal result:", result["message"])

print(result)   
