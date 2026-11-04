from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Literal, Annotated
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, BaseMessage
from dotenv import load_dotenv
import os
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

load_dotenv()

SYSTEM_PROMPT = """
Give short and crisp answers under 500 words.
Always complete your answers properly.
"""

llm = ChatGroq(model="openai/gpt-oss-120b", api_key=os.getenv("GROQ_API_KEY"))

from langgraph.graph.message import add_messages

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

def chat_node(state:ChatState):
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state["messages"]
    ]

    response = llm.invoke(messages)
    
    return {"messages": [response]}


conn = sqlite3.connect(database="chatbot.db", check_same_thread=False)
checkpoint = SqliteSaver(conn)

graph = StateGraph(ChatState)

graph.add_node("chat_node", chat_node)

graph.add_edge(START, "chat_node")
graph.add_edge("chat_node", END)

chatbot = graph.compile(checkpointer=checkpoint)

# thread_id = "1"

# while True:
#     user_message = input("Type Here: ")

#     print("User: ", user_message)

#     if user_message.strip().lower() in ["exit", "quit", "bye"]:
#         break

#     config = {
#         "configurable": {
#             "thread_id": thread_id
#         }
#     }
#     result = chatbot.invoke({
#         "messages": [HumanMessage(content=user_message)]
#     },
#     config=config 
#     )
#     print("AI: ", result["messages"][-1].content)

def get_all_threads():
    all_threads = set()
    for ckpt in checkpoint.list(None):
        all_threads.add(ckpt.config["configurable"]["thread_id"])

    return list(all_threads)