from agentic_chatbot_backend import chatbot
from langchain_core.messages import HumanMessage

config = {
    "configurable": {
        "thread_id": "thread-1"
    }
}

for message_chunk, metadata in chatbot.stream(
    {"messages": [HumanMessage(content="Blog about ML")]},
    config=config,
    stream_mode="messages"
):
    if message_chunk.content:
        print(message_chunk.content, end="", flush=True)


