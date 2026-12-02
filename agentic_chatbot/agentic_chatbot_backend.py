from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Literal, Annotated
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, BaseMessage
from dotenv import load_dotenv
import os
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
from tool import tools
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv()

SYSTEM_PROMPT = """
You are an intelligent AI assistant with access to external tools.

GENERAL INSTRUCTIONS:
- Give short and crisp answers under 500 words.
- Always complete your answers properly.
- Be accurate and avoid making up information.

KNOWLEDGE BASE INSTRUCTIONS:
- You have access to a knowledge base containing user-uploaded documents.
- When the user asks questions about information that may be
  contained in uploaded documents, use the search_knowledge_base tool.
- Never assume the contents of a document without retrieving them.
- Base document-specific answers on the retrieved context.
- If the retrieved context does not contain sufficient information,
  clearly tell the user that the information was not found.
- Do not fabricate facts, sources, or document references.
- When answering from documents, mention the source document
  whenever source metadata is available.

TOOL USAGE:
- Use tools whenever they are needed to answer accurately.
- Do not use the knowledge base for unrelated general questions.
- You may use multiple tools if necessary.
"""

llm = ChatGroq(model="openai/gpt-oss-120b", api_key=os.getenv("GROQ_API_KEY"))

from langgraph.graph.message import add_messages

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

llm_with_tools = llm.bind_tools(tools)

def chat_node(state:ChatState):
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state["messages"]
    ]

    response = llm_with_tools.invoke(messages)
    
    return {"messages": [response]}

tool_node = ToolNode(tools)

conn = sqlite3.connect(database="chatbot.db", check_same_thread=False)
checkpoint = SqliteSaver(conn)

graph = StateGraph(ChatState)

graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)

graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")

chatbot = graph.compile(checkpointer=checkpoint)


def delete_thread(thread_id: str):
    """Delete all checkpoint data associated with a thread."""
    checkpoint.delete_thread(thread_id)

def get_all_threads():
    all_threads = set()
    for ckpt in checkpoint.list(None):
        all_threads.add(ckpt.config["configurable"]["thread_id"])

    return list(all_threads)