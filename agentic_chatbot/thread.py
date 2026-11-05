from agentic_chatbot_backend import chatbot
from agentic_chatbot_backend import get_all_threads
from langchain_core.messages import HumanMessage, AIMessage
import streamlit as st
import uuid

st.title("Agentic Chatbot")

st.markdown("""
<style>

/* Sidebar conversation buttons */
section[data-testid="stSidebar"] div.stButton > button {
    border: none;
    border-radius: 8px;
    text-align: left;
    padding: 8px 12px;
    font-size: 14px;
    transition: background-color 0.2s ease;
}

/* New chat icon button */
section[data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] 
div.stButton > button {
    border-radius: 8px;
}

/* Sidebar spacing */
section[data-testid="stSidebar"] {
    padding-top: 1rem;
}

</style>
""", unsafe_allow_html=True)

def generate_thread_id():
    return str(uuid.uuid4())

def add_thread(thread_id):
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)

def reset_chat():
    st.session_state["thread_id"] = generate_thread_id()

    st.session_state["message_history"] = []

    add_thread(st.session_state["thread_id"])

def load_conversation(thread_id):
    state = chatbot.get_state(
        config={
            "configurable": {
                "thread_id": thread_id
            }
        }
    )

    return state.values.get("messages", [])

def chat_title(thread_id):
    state = chatbot.get_state(
        config={
            "configurable": {
                "thread_id": thread_id
            }
        }
    )

    messages = state.values.get("messages", [])

    if not messages:
        return "New Chat"

    for message in messages:
        if isinstance(message, HumanMessage):
            return message.content[:30]

    return "New Chat"

if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = get_all_threads()

# ---------------- SIDEBAR ----------------

with st.sidebar:

    # Header: My Conversations + New Chat icon
    col1, col2 = st.columns([5, 1])

    with col1:
        st.markdown("### My Conversations")

    with col2:
        if st.button("✎", help="Create New Chat", key="new_chat"):
            reset_chat()
            st.rerun()

    st.divider()

    # Conversation list
    for thread_id in reversed(st.session_state["chat_threads"]):

        title = chat_title(thread_id)

        # Highlight active conversation
        is_active = thread_id == st.session_state["thread_id"]

        if st.button(
            title,
            key=f"thread_{thread_id}",
            use_container_width=True,
            type="primary" if is_active else "secondary"
        ):

            st.session_state["thread_id"] = thread_id

            messages = load_conversation(thread_id)

            temp_messages = []

            for message in messages:

                if isinstance(message, HumanMessage):
                    role = "user"

                elif isinstance(message, AIMessage):
                    role = "assistant"

                else:
                    continue

                temp_messages.append({
                    "role": role,
                    "content": message.content
                })

            st.session_state["message_history"] = temp_messages

            st.rerun()


            
#loading the conversation history
for message in st.session_state["message_history"]:

    with st.chat_message(message["role"]):
        st.text(message["content"])


user_input = st.chat_input("Type Here: ")

if user_input:
    #Save the user's message in streamlit session state
    st.session_state["message_history"].append({"role": "user", "content": user_input})

    #displaying the user's message in the chat interface
    with st.chat_message("user"):
        st.text(user_input)

    config = {
        "configurable": {
            "thread_id": st.session_state["thread_id"]
        },
        "run_name": "agentic-chatbot",
        "tags": ["streamlit", "chatbot"],
        "metadata": {
            "source": "streamlit"
        }
    }

    with st.chat_message("assistant"):

        ai_message = st.write_stream(
            message_chunk.content for message_chunk, metadata in chatbot.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=config,
                stream_mode="messages"
            )
            #display only ai messages
            #This prevents tool and user messages from appearing
            if isinstance(message_chunk, AIMessage)
        )
    st.session_state['message_history'].append({"role": "assistant", "content": ai_message})
    