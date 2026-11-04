from agentic_chatbot_backend import chatbot
from agentic_chatbot_backend import get_all_threads
from langchain_core.messages import HumanMessage, AIMessage
import streamlit as st
import uuid

st.title("Agentic Chatbot")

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

#Sidebar threading feature
st.sidebar.title("My Conversations")

#button to start new convo
if st.sidebar.button("create New Chat"):
    #reset the current chat and create a new thread
    reset_chat()

    #Rerun the streamlit app to update the interface
    st.rerun()

for thread_id in st.session_state["chat_threads"][::-1]:
    if st.sidebar.button(
        chat_title(thread_id),
        key=thread_id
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

            #converts the langchain message to dictionary
            temp_messages.append({
                "role": role,
                "content": message.content
            })

        #replace the current UI history with selected convo
        st.session_state["message_history"] =  temp_messages

        # Rerun the application to display the loaded messages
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
    