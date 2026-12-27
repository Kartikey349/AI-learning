import os
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from db import get_database_url, init_db
from thread_store import (
    add_user_thread,
    list_user_threads,
    remove_user_thread,
    user_owns_thread,
)
from tool import tools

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

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=os.getenv("GROQ_API_KEY"),
    timeout=30,
    max_retries=2,
)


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

checkpoint_pool = ConnectionPool(
    conninfo=get_database_url(),
    min_size=0,
    max_size=10,
    kwargs={
        "autocommit": True,
        "row_factory": dict_row,
        "prepare_threshold": None,
        "connect_timeout": 10,
    },
    check=ConnectionPool.check_connection,
)
checkpoint = PostgresSaver(checkpoint_pool)
checkpoint.setup()
init_db()

graph = StateGraph(ChatState)

graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)

graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")

chatbot = graph.compile(checkpointer=checkpoint)


def make_thread_key(user_id: str, thread_id: str) -> str:
    return f"{user_id}:{thread_id}"

def get_thread_config(user_id: str, thread_id: str) -> dict:

    if not user_owns_thread(user_id, thread_id):
        raise PermissionError("Unauthorized conversation")

    return {
        "recursion_limit": 12,

        "configurable": {
            "thread_id": make_thread_key(user_id, thread_id),
            "user_id": user_id,
            "chat_thread_id": thread_id,
        }
    }

def register_thread(user_id: str, thread_id: str) -> None:
    add_user_thread(user_id, thread_id)


def delete_thread(user_id: str, thread_id: str) -> None:
    if not user_owns_thread(user_id, thread_id):
        raise PermissionError("You do not have access to this conversation.")

    checkpoint.delete_thread(make_thread_key(user_id, thread_id))
    remove_user_thread(user_id, thread_id)


def get_all_threads(user_id: str) -> list[str]:
    return list_user_threads(user_id)