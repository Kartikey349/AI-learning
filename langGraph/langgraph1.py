from langgraph.graph import END, StateGraph
from typing import TypedDict

class State(TypedDict):
    number:int

def double(state:State) -> dict:
    board_number = state["number"]
    new_number = board_number * 2
    print("in double")
    print(new_number)
    return {"number": new_number}

def finish(state:State) -> dict:
    board_number = state["number"]

    print("in finish")
    print(board_number)
    return {"number": board_number}

def decision(state: State) -> str:
    if state["number"] > 100:
        return "finish"
    else:
        return "double"

builder = StateGraph(State)
builder.add_node("finish", finish)
builder.add_node("double", double)

builder.set_entry_point("double")
builder.add_conditional_edges(
    "double",
    decision,
    {"double": "double", "finish": "finish"}
)

builder.add_edge("finish", END)
graph = builder.compile()

result = graph.invoke({"number" : 5})
