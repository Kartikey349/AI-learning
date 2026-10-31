import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.agents import create_agent
from langchain.tools import tool
from langchain.agents.middleware import wrap_model_call, wrap_tool_call
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
import time
from langchain_core.tools import tool

load_dotenv()

model = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=os.getenv("GROQ_API_KEY"),
)

# @tool
# def search(query: str) -> str:
#     """Search for information."""
#     return f"Results for: {query}"

# agent = create_agent(
#     model=model,
#     tools=[search],
#     system_prompt=(
#     "Use the search tool exactly once. "
#     "After receiving the tool result, answer the user "
#     "without calling any more tools."
# ),
#     checkpointer=InMemorySaver(),
#     middleware=[
#         HumanInTheLoopMiddleware(
#             interrupt_on={
#                 "search": {
#                     "allowed_decisions": ["approve", "reject"]
#                 }
#             }
#         )
#     ],
# )

# config = {"configurable": {"thread_id": "1"}}

# result = agent.invoke(
#     {"messages": [("user", "Search latest AI trends and summarize in 50 words.")]},
#     config=config,
#     version="v2",
# )

# if result.interrupts:
#     for interrupt in result.interrupts:
#         print("Tool approval required:", interrupt.value)

#     decision = input("Approve or reject? ").strip().lower()

#     if decision == "approve":
#         result = agent.invoke(
#         Command(
#             resume={
#                 "decisions": [{"type": "approve"}]
#             }
#         ),
#         config=config,
#         version="v2",
#     )
#         print("Resume result: ", (result))

#     elif decision == "reject":
#         print("Tool rejected. Not executing.")
#         exit()

#     else:
#         print("Invalid decision.")
#         exit()

# for message in result.value["messages"]:
#     if message.type == "ai" and message.content:
#         print(message.content)

@tool
def multiply(a: int, b: int) -> int:
    """Multiply two numbers."""
    return a * b

@wrap_tool_call
def tool_logger(request, handler):
    tool_name = request.tool_call["name"]

    print(f"Tool started: {tool_name}")
    start = time.time()

    response = handler(request)

    elapsed = time.time() - start
    print(f"Tool finished: {tool_name}")
    print(f"Execution time: {elapsed:.2f} seconds")

    return response

@wrap_model_call
def logger(request, handler):
    start = time.time()
    response = handler(request)
    end = time.time()
    print(f"Model execution time: {end - start:.2f} seconds")

    return response
    

agent = create_agent(
    model=model,
    tools=[multiply],
    system_prompt="""
    You are a helpful assistant. Use the multiply tool for multiplication.
""",
    middleware=[
        logger,
        tool_logger
    ]
)

response = agent.invoke({
    "messages": [
        {"role": "user", "content": "Multiply 25 by 8"}
    ]
})

print(response["messages"][-1].content)