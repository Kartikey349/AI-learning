from agentic_chatbot_backend import (
    chatbot,
    get_all_threads,
    delete_thread,
    get_thread_config,
    register_thread,
)

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    AIMessageChunk,
    ToolMessage
)

from auth import AuthError, login_user, signup_user
from sessions import (
    create_login_exchange,
    get_session_token_from_cookie,
    revoke_session_token,
    validate_session_token,
)

import streamlit as st
import html
import uuid
import os
import tempfile
from ingestion import ingest_pdf


# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------

st.set_page_config(
    page_title="Agentic Chatbot",
    page_icon="🤖",
    layout="wide"
)


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown("""
    <style>

    section[data-testid="stSidebar"] {
        padding-top: 0;
    }

    section[data-testid="stSidebar"] div[data-testid="stSidebarContent"] {
        display: flex;
        flex-direction: column;
        height: 100%;
        min-height: 0;
        overflow: hidden;
    }

    section[data-testid="stSidebar"] div[data-testid="stSidebarHeader"] {
        flex: 0 0 auto;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.5rem;
        padding: 0.75rem 0.85rem 0.35rem;
    }

    section[data-testid="stSidebar"]
    div[data-testid="stSidebarHeader"]::before {
        content: "Agentic Chatbot";
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        color: #ececf1;
        font-size: 15px;
        font-weight: 600;
        letter-spacing: 0.01em;
    }

    section[data-testid="stSidebar"]
    div[data-testid="stSidebarHeader"] [data-testid="stLogoSpacer"],
    section[data-testid="stSidebar"]
    div[data-testid="stSidebarHeader"] [data-testid="stSidebarLogo"] {
        display: none;
    }

    section[data-testid="stSidebar"]
    div[data-testid="stSidebarHeader"] button {
        flex: 0 0 auto;
        width: 30px;
        height: 30px;
        min-height: 30px;
        padding: 0;
        border: none;
        border-radius: 8px;
        background: transparent;
        color: #9a9aa2;
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }

    section[data-testid="stSidebar"]
    div[data-testid="stSidebarHeader"] button:hover {
        background: rgba(255, 255, 255, 0.08);
        color: #ffffff;
    }

    section[data-testid="stSidebar"] div[data-testid="stSidebarUserContent"] {
        display: flex;
        flex-direction: column;
        flex: 1 1 0;
        min-height: 0;
        overflow: hidden;
        padding: 0 0.75rem 0.5rem;
    }

    section[data-testid="stSidebar"]
    div[data-testid="stSidebarUserContent"] > div {
        flex: 1 1 0;
        min-height: 0;
        display: flex;
        flex-direction: column;
        overflow: hidden;
    }

    section[data-testid="stSidebar"]
    div[data-testid="stSidebarUserContent"] > div > div[data-testid="stVerticalBlock"] {
        flex: 1 1 0;
        min-height: 0;
        display: flex;
        flex-direction: column;
        overflow: hidden;
        gap: 0;
    }

    section[data-testid="stSidebar"]
    div[data-testid="stLayoutWrapper"]:has(> .st-key-sidebar_actions) {
        flex: 0 0 auto;
    }

    section[data-testid="stSidebar"]
    div[data-testid="stLayoutWrapper"]:has(> .st-key-sidebar_conversations) {
        flex: 1 1 0;
        min-height: 0;
        display: flex;
        flex-direction: column;
        overflow: hidden;
    }

    section[data-testid="stSidebar"]
    div[data-testid="stLayoutWrapper"]:has(> .st-key-sidebar_account) {
        flex: 0 0 auto;
        margin-top: auto;
    }

    section[data-testid="stSidebar"] .st-key-sidebar_actions {
        flex: 0 0 auto;
        padding-bottom: 0.75rem;
    }

    section[data-testid="stSidebar"]
    .st-key-sidebar_actions .stButton > button {
        width: 100%;
        min-height: 42px;
        border-radius: 10px;
        padding: 8px 12px;
        font-size: 13.5px;
        font-weight: 500;
        justify-content: flex-start;
        white-space: nowrap;
    }

    section[data-testid="stSidebar"] .st-key-new_chat button {
        background: #10a37f;
        border-color: #10a37f;
        color: #ffffff;
        font-weight: 600;
        box-shadow: none;
    }

    section[data-testid="stSidebar"] .st-key-new_chat button:hover {
        background: #0e8f70;
        border-color: #0e8f70;
        color: #ffffff;
    }

    section[data-testid="stSidebar"] .st-key-sidebar_conversations {
        flex: 1 1 0;
        min-height: 0;
        gap: 0.25rem;
        overflow-y: auto;
        overflow-x: hidden;
        padding-right: 2px;
        scrollbar-width: thin;
        scrollbar-color: rgba(255, 255, 255, 0.16) transparent;
    }

    section[data-testid="stSidebar"] .st-key-sidebar_conversations::-webkit-scrollbar {
        width: 6px;
    }

    section[data-testid="stSidebar"] .st-key-sidebar_conversations::-webkit-scrollbar-thumb {
        background: rgba(255, 255, 255, 0.15);
        border-radius: 999px;
    }

    .sidebar-section-title {
        margin: 0.1rem 0 0.5rem;
        color: #9a9aa2;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.02em;
    }

    section[data-testid="stSidebar"]
    .st-key-sidebar_conversations div[data-testid="stHorizontalBlock"] {
        align-items: center;
        gap: 0.15rem;
    }

    section[data-testid="stSidebar"]
    .st-key-sidebar_conversations .stButton > button {
        width: 100%;
        min-height: 34px;
        border: none;
        border-radius: 8px;
        padding: 6px 10px;
        background: transparent;
        color: #d9d9e0;
        font-size: 13px;
        font-weight: 400;
        text-align: left;
        justify-content: flex-start;
    }

    section[data-testid="stSidebar"]
    .st-key-sidebar_conversations .stButton > button p {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }

    section[data-testid="stSidebar"]
    .st-key-sidebar_conversations .stButton > button:hover {
        background: rgba(255, 255, 255, 0.07);
        color: #ffffff;
    }

    section[data-testid="stSidebar"]
    .st-key-sidebar_conversations
    button[data-testid="stBaseButton-primary"] {
        background: rgba(255, 255, 255, 0.1);
        border: none;
        color: #ffffff;
        font-weight: 500;
    }

    section[data-testid="stSidebar"]
    .st-key-sidebar_conversations
    button[data-testid="stBaseButton-primary"]:hover {
        background: rgba(255, 255, 255, 0.14);
    }

    section[data-testid="stSidebar"]
    .st-key-sidebar_conversations div[data-testid="stHorizontalBlock"]
    div[data-testid="column"]:last-child .stButton > button {
        min-width: 30px;
        padding: 6px 4px;
        justify-content: center;
        text-align: center;
        opacity: 0.55;
    }

    section[data-testid="stSidebar"]
    .st-key-sidebar_conversations div[data-testid="stHorizontalBlock"]
    div[data-testid="column"]:last-child .stButton > button:hover {
        opacity: 1;
    }

    section[data-testid="stSidebar"] .st-key-sidebar_account {
        position: sticky;
        bottom: 0;
        flex: 0 0 auto;
        z-index: 10;
        width: 100%;
        margin-top: auto;
        gap: 0;
        padding: 0.5rem 0 0.25rem;
        background: var(--secondary-background-color, #171717);
        border-top: 1px solid rgba(255, 255, 255, 0.08);
    }

    section[data-testid="stSidebar"] .st-key-account_menu {
        width: 100%;
    }

    section[data-testid="stSidebar"]
    .st-key-account_menu button[data-testid="stPopoverButton"] {
        width: 100%;
        min-height: 42px;
        display: flex;
        align-items: center;
        justify-content: flex-start;
        gap: 10px;
        padding: 6px 10px;
        border: 1px solid transparent;
        border-radius: 12px;
        background: transparent;
        box-shadow: none;
        color: #ececf1;
        text-align: left;
    }

    section[data-testid="stSidebar"]
    .st-key-account_menu button[data-testid="stPopoverButton"]:hover {
        background: rgba(255, 255, 255, 0.07);
        border-color: rgba(255, 255, 255, 0.08);
    }

    section[data-testid="stSidebar"]
    .st-key-account_menu button[data-testid="stPopoverButton"]::before {
        flex: 0 0 28px;
        width: 28px;
        height: 28px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
        background: #10a37f;
        color: #ffffff;
        font-size: 13px;
        font-weight: 600;
    }

    section[data-testid="stSidebar"]
    .st-key-account_menu button[data-testid="stPopoverButton"]::after {
        content: "▴";
        margin-left: auto;
        color: #9a9aa2;
        font-size: 13px;
        line-height: 1;
    }

    section[data-testid="stSidebar"]
    .st-key-account_menu button[data-testid="stPopoverButton"]
    div[data-testid="stMarkdownContainer"] {
        min-width: 0;
        overflow: hidden;
        text-align: left;
    }

    section[data-testid="stSidebar"]
    .st-key-account_menu button[data-testid="stPopoverButton"] p {
        margin: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        font-size: 14px;
        font-weight: 500;
    }

    div[data-testid="stPopoverBody"] {
        background: #202123;
        color: #ececf1;
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
        padding: 0.5rem;
    }

    div[data-testid="stPopoverBody"] [data-testid="stCaptionContainer"] {
        color: #9a9aa2;
    }

    div[data-testid="stPopoverBody"] hr {
        margin: 0.45rem 0;
        border-color: rgba(255, 255, 255, 0.08);
    }

    div[data-testid="stPopoverBody"] div.stButton > button {
        width: 100%;
        justify-content: flex-start;
        border: none;
        border-radius: 8px;
        padding: 8px 10px;
        background: transparent;
        color: #ececf1;
        font-size: 14px;
        font-weight: 500;
        text-align: left;
    }

    div[data-testid="stPopoverBody"] div.stButton > button:hover {
        background: rgba(255, 255, 255, 0.08);
        color: #ffffff;
    }

    [class*="st-key-assistant_toggle_"] button,
    button[class*="st-key-assistant_toggle_"] {
        min-height: 26px;
        height: 26px;
        padding: 0 4px;
        border: none;
        border-radius: 6px;
        background: transparent;
        box-shadow: none;
        color: #9a9aa2;
        font-size: 12px;
        font-weight: 500;
        justify-content: flex-start;
        gap: 0.15rem;
    }

    [class*="st-key-assistant_toggle_"] button:hover,
    button[class*="st-key-assistant_toggle_"]:hover {
        background: rgba(255, 255, 255, 0.06);
        color: #ececf1;
    }

    </style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def generate_thread_id():
    return str(uuid.uuid4())


def add_thread(thread_id):
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)


def reset_chat():
    st.session_state["thread_id"] = generate_thread_id()
    st.session_state["message_history"] = []

    add_thread(st.session_state["thread_id"])


def get_message_content(message):
    content = message.content

    if isinstance(content, str):
        return content

    return str(content)


def process_uploaded_file(uploaded_file, thread_id, user_id):
    if not uploaded_file.name.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are supported.")

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf"
        ) as temp_file:

            temp_file.write(uploaded_file.getvalue())
            temp_path = temp_file.name

        result = ingest_pdf(
            temp_path,
            source_name=uploaded_file.name,
            thread_id=thread_id,
            user_id=user_id
        )

        return result

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


# --------------------------------------------------
# LOAD CONVERSATION FROM LANGGRAPH CHECKPOINTER
# --------------------------------------------------

def load_conversation(user_id, thread_id):

    try:
        state = chatbot.get_state(
            get_thread_config(user_id, thread_id)
        )

    except PermissionError:
        return []

    messages = state.values.get("messages", [])

    temp_messages = []
    pending_activity = []

    for message in messages:

        # User message
        if isinstance(message, HumanMessage):

            temp_messages.append({
                "role": "user",
                "content": get_message_content(message)
            })

        # AI message containing tool calls
        elif isinstance(message, AIMessage):

            for tool_call in message.tool_calls:

                pending_activity.append({
                    "type": "call",
                    "name": tool_call["name"]
                })

            # Final AI response
            if message.content:

                temp_messages.append({
                    "role": "assistant",
                    "content": get_message_content(message),
                    "activity": pending_activity.copy()
                })

                pending_activity = []

        # Tool execution result
        elif isinstance(message, ToolMessage):

            pending_activity.append({
                "type": "result",
                "name": message.name,
                "content": str(message.content)
            })

    return temp_messages


# --------------------------------------------------
# CHAT TITLE
# --------------------------------------------------

def chat_title(user_id, thread_id):

    try:
        state = chatbot.get_state(
            get_thread_config(user_id, thread_id)
        )

    except PermissionError:
        return "New Chat"

    messages = state.values.get("messages", [])

    for message in messages:

        if isinstance(message, HumanMessage):
            return get_message_content(message)[:30]

    return "New Chat"

# --------------------------------------------------
# AUTHENTICATION UI
# --------------------------------------------------

SESSION_KEYS = (
    "auth_user",
    "auth_page",
    "auth_notice",
    "auth_restore_checked",
    "message_history",
    "thread_id",
    "chat_threads",
    "pending_delete_thread",
    "pending_delete_title",
)


def render_auth_bridge(
    action_url: str,
    code: str | None = None,
    message: str = "Signing you in...",
):
    hidden_input = ""
    if code is not None:
        hidden_input = (
            '<input type="hidden" name="code" '
            f'value="{html.escape(code, quote=True)}" />'
        )

    bridge_html = f"""<!doctype html>
<html>
<body>
<form id="auth-bridge" method="post" action="{html.escape(action_url, quote=True)}">
  {hidden_input}
  <button type="submit">Continue</button>
</form>
<script>
document.getElementById("auth-bridge").submit();
</script>
</body>
</html>"""

    st.info(message)
    st.iframe(bridge_html, height=70)


def clear_session_state():
    for key in SESSION_KEYS:
        st.session_state.pop(key, None)
    st.session_state.pop("logout_in_progress", None)


def logout_current_user():
    cookie_token = get_session_token_from_cookie()
    if cookie_token:
        revoke_session_token(cookie_token)

    clear_session_state()
    st.session_state["logout_in_progress"] = True
    st.rerun()


def initialize_workspace(user):
    threads = get_all_threads(user["user_id"])

    for key in (
        "message_history",
        "thread_id",
        "chat_threads",
        "pending_delete_thread",
        "pending_delete_title",
    ):
        st.session_state.pop(key, None)

    st.session_state["auth_user"] = user
    st.session_state["auth_restore_checked"] = True
    st.session_state["chat_threads"] = threads
    st.session_state["message_history"] = []
    st.session_state["thread_id"] = generate_thread_id()


def render_auth_page():
    st.title("Agentic Chatbot")
    st.caption("Sign in to access your conversations and documents.")

    if "auth_page" not in st.session_state:
        st.session_state["auth_page"] = "login"

    _, center, _ = st.columns([1, 1.4, 1])

    with center:
        auth_notice = st.session_state.pop("auth_notice", None)
        if auth_notice:
            st.warning(auth_notice)
        if st.session_state["auth_page"] == "login":
            st.subheader("Login")

            with st.form("login_form"):
                email = st.text_input("Email", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button(
                    "Login",
                    type="primary",
                    use_container_width=True
                )

            if submitted:
                try:
                    user = login_user(email, password)
                    login_code = create_login_exchange(user["user_id"])
                except AuthError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error(
                        "Authentication service is temporarily unavailable. "
                        "Please try again."
                    )
                else:
                    render_auth_bridge(
                        "/auth/session",
                        login_code,
                        "Signing you in..."
                    )
                    st.stop()

            if st.button(
                "Don't have an account? Sign up",
                key="go_to_signup",
                use_container_width=True
            ):
                st.session_state["auth_page"] = "signup"
                st.rerun()

        else:
            st.subheader("Create Account")

            with st.form("signup_form"):
                full_name = st.text_input(
                    "Full Name",
                    placeholder="Jane Doe"
                )
                email = st.text_input("Email", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )
                submitted = st.form_submit_button(
                    "Create Account",
                    type="primary",
                    use_container_width=True
                )

            if submitted:
                try:
                    user = signup_user(
                        full_name,
                        email,
                        password,
                        confirm_password
                    )
                    login_code = create_login_exchange(user["user_id"])
                except AuthError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error(
                        "Authentication service is temporarily unavailable. "
                        "Please try again."
                    )
                else:
                    render_auth_bridge(
                        "/auth/session",
                        login_code,
                        "Account created. Signing you in..."
                    )
                    st.stop()

            if st.button(
                "Already have an account? Login",
                key="go_to_login",
                use_container_width=True
            ):
                st.session_state["auth_page"] = "login"
                st.rerun()


# --------------------------------------------------
# AUTHENTICATION GATE
# --------------------------------------------------

if st.session_state.get("logout_in_progress"):
    render_auth_bridge(
        "/auth/logout",
        None,
        "Signing you out..."
    )
    st.stop()


auth_user = st.session_state.get("auth_user")

if (
    not isinstance(auth_user, dict)
    or not auth_user.get("user_id")
):
    if not st.session_state.get("auth_restore_checked"):
        st.session_state["auth_restore_checked"] = True
        cookie_token = get_session_token_from_cookie()

        if cookie_token:
            restored_user = validate_session_token(cookie_token)

            if restored_user:
                try:
                    initialize_workspace(restored_user)
                except Exception:
                    st.session_state["auth_notice"] = (
                        "Could not restore your session. Please log in again."
                    )
                else:
                    auth_user = restored_user
            else:
                st.session_state["auth_notice"] = (
                    "Your session has expired or is no longer valid. "
                    "Please log in again."
                )

if not isinstance(auth_user, dict) or not auth_user.get("user_id"):
    render_auth_page()
    st.stop()


# --------------------------------------------------
# DELETE CONFIRMATION DIALOG
# --------------------------------------------------

@st.dialog("Delete Conversation")
def confirm_delete_dialog():

    thread_id = st.session_state.get("pending_delete_thread")

    title = st.session_state.get(
        "pending_delete_title",
        "this conversation"
    )

    if not thread_id:
        return

    st.write(
        f"Are you sure you want to delete **{title}**?"
    )

    st.caption(
        "All messages and saved conversation state "
        "will be permanently deleted."
    )

    col1, col2 = st.columns(2)

    # Cancel button
    with col1:

        if st.button(
            "Cancel",
            use_container_width=True
        ):

            st.session_state.pop(
                "pending_delete_thread",
                None
            )

            st.session_state.pop(
                "pending_delete_title",
                None
            )

            st.rerun()

    # Confirm delete button
    with col2:

        if st.button(
            "Delete",
            type="primary",
            use_container_width=True
        ):

            current_user = st.session_state.get("auth_user") or {}
            current_user_id = current_user.get("user_id")

            if not current_user_id:
                return

            try:
                delete_thread(current_user_id, thread_id)
            except PermissionError:
                st.error(
                    "You do not have permission to delete this conversation."
                )
                return
            except Exception:
                st.error(
                    "Could not delete this conversation. Please try again."
                )
                return

            # Remove from current session's chat list
            st.session_state["chat_threads"] = [
                tid
                for tid in st.session_state["chat_threads"]
                if tid != thread_id
            ]

            # If the active conversation is deleted
            if st.session_state["thread_id"] == thread_id:

                st.session_state["thread_id"] = generate_thread_id()

                st.session_state["message_history"] = []

                add_thread(
                    st.session_state["thread_id"]
                )

            # Clear pending deletion data
            st.session_state.pop(
                "pending_delete_thread",
                None
            )

            st.session_state.pop(
                "pending_delete_title",
                None
            )

            st.rerun()


# --------------------------------------------------
# WORKSPACE SESSION STATE INITIALIZATION
# --------------------------------------------------

user_id = auth_user["user_id"]

if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = get_all_threads(user_id)

add_thread(st.session_state["thread_id"])


# --------------------------------------------------
# WORKSPACE HEADER
# --------------------------------------------------

st.title("Agentic Chatbot")

# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    with st.container(key="sidebar_actions"):

        if st.button(
            "New conversation",
            key="new_chat",
            icon=":material/edit_square:",
            type="primary",
            use_container_width=True,
        ):

            reset_chat()
            st.rerun()

    with st.container(key="sidebar_conversations"):

        st.markdown(
            '<div class="sidebar-section-title">Your conversations</div>',
            unsafe_allow_html=True,
        )

        # Display conversations
        for thread_id in reversed(
            st.session_state["chat_threads"]
        ):

            title = chat_title(user_id, thread_id)

            is_active = (
                thread_id == st.session_state["thread_id"]
            )

            col_title, col_delete = st.columns(
                [6, 1],
                gap="small",
                vertical_alignment="center",
            )

            # Conversation button
            with col_title:

                if st.button(
                    title,
                    key=f"thread_{thread_id}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary"
                ):

                    st.session_state["thread_id"] = thread_id

                    st.session_state["message_history"] = (
                        load_conversation(user_id, thread_id)
                    )

                    st.rerun()

            # Delete button
            with col_delete:

                if st.button(
                    "🗑️",
                    key=f"delete_{thread_id}",
                    help="Delete conversation",
                    use_container_width=True,
                ):

                    st.session_state["pending_delete_thread"] = thread_id

                    st.session_state["pending_delete_title"] = title

                    st.rerun()

    full_name = (auth_user.get("full_name") or "Account").strip()
    email = auth_user.get("email", "")
    initial = (full_name[:1] or "U").upper()
    initial_css = (
        initial.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", " ")
    )

    with st.container(key="sidebar_account"):
        st.markdown(
            f"""<style>
            section[data-testid="stSidebar"] .st-key-account_menu
            button[data-testid="stPopoverButton"]::before {{
                content: "{initial_css}";
            }}
            </style>""",
            unsafe_allow_html=True,
        )

        with st.popover(
            full_name,
            key="account_menu",
            use_container_width=True,
        ):
            st.markdown(f"**{html.escape(full_name)}**")
            st.caption(email)
            st.divider()

            if st.button(
                "Logout",
                key="logout_button",
                icon=":material/logout:",
                use_container_width=True,
            ):
                logout_current_user()


# --------------------------------------------------
# SHOW DELETE CONFIRMATION
# --------------------------------------------------

if st.session_state.get("pending_delete_thread"):
    confirm_delete_dialog()


# --------------------------------------------------
# DISPLAY CONVERSATION HISTORY
# --------------------------------------------------

if "collapsed_assistant_messages" not in st.session_state:
    st.session_state["collapsed_assistant_messages"] = {}

collapsed_assistant_messages = st.session_state["collapsed_assistant_messages"]

for message_index, message in enumerate(
    st.session_state["message_history"]
):

    with st.chat_message(message["role"]):

        # Previous tool calls inside Thinking dropdown
        if message["role"] == "assistant":

            activity = message.get("activity", [])

            if activity:

                with st.expander(
                    "Thinking",
                    expanded=False
                ):

                    for event in activity:

                        if event["type"] == "call":

                            st.markdown(
                                f"✓ Used **{event['name']}**"
                            )

            message_state_key = (
                f"{st.session_state['thread_id']}:{message_index}"
            )

            is_collapsed = bool(
                collapsed_assistant_messages.get(
                    message_state_key,
                    False
                )
            )

            if is_collapsed:
                st.html(
                    f"""<style>
                    .st-key-assistant_body_{message_index} {{
                        max-height: 5.4rem;
                        overflow: hidden;
                    }}
                    </style>"""
                )

            with st.container(key=f"assistant_body_{message_index}"):
                st.markdown(message["content"])

            if st.button(
                "Show more" if is_collapsed else "Show less",
                key=f"assistant_toggle_{message_index}",
                icon=(
                    ":material/expand_more:"
                    if is_collapsed
                    else ":material/expand_less:"
                ),
                type="tertiary",
            ):

                if is_collapsed:
                    collapsed_assistant_messages.pop(
                        message_state_key,
                        None
                    )
                else:
                    collapsed_assistant_messages[message_state_key] = True

                st.rerun()

        else:
            st.markdown(message["content"])


# --------------------------------------------------
# USER INPUT
# --------------------------------------------------

user_input = st.chat_input(
    "Ask anything...",
    accept_file="multiple",
    file_type=["pdf"],
    max_upload_size=50
)

if user_input:
    prompt = user_input.text or ""
    uploaded_files = user_input.files

    if prompt or uploaded_files:
        try:
            register_thread(
                user_id,
                st.session_state["thread_id"]
            )

            get_thread_config(
                user_id,
                st.session_state["thread_id"]
            )

        except Exception:
            st.error("Could not access this conversation.")
            st.stop()

    # --------------------------------------------------
    # PROCESS UPLOADED FILES
    # --------------------------------------------------

    for uploaded_file in uploaded_files:

        try:
            with st.status("Processing uploaded PDF...", expanded=True) as status:
                result = process_uploaded_file(
                    uploaded_file,
                    st.session_state["thread_id"],
                    user_id
                )
                status.update(
                    label="PDF processed successfully!",
                    state="complete"
                )

            st.success(
                f"{result['chunks']} chunks added to knowledge base."
            )

        except Exception as e:
            st.error(f"Upload failed: {e}")

    # --------------------------------------------------
    # NORMAL CHAT PROCESSING
    # --------------------------------------------------

    if prompt:

        try:
            register_thread(
                user_id,
                st.session_state["thread_id"]
            )
        except Exception:
            st.error("Could not save this conversation. Please try again.")
            st.stop()

        # Save user message
        st.session_state["message_history"].append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user"):
            st.markdown(prompt)

        # LangGraph configuration
        config = get_thread_config(
            user_id,
            st.session_state["thread_id"]
        )
        config.update({
            "run_name": "agentic-chatbot",
            "tags": ["streamlit", "chatbot"],
            "metadata": {
                "source": "streamlit",
                "user_id": user_id
            }
        })

        # --------------------------------------------------
        # TOOL CALL TRACKING
        # --------------------------------------------------

        activity = []
        tool_placeholders = {}

        # --------------------------------------------------
        # STREAM AI RESPONSE + TOOL EVENTS
        # --------------------------------------------------

        def response_stream():

            for mode, chunk in chatbot.stream(
                {
                    "messages": [
                        HumanMessage(content=prompt)
                    ]
                },

                config=config,

                stream_mode=["messages", "updates"]
            ):

                # ==========================================
                # MESSAGE STREAM
                # ==========================================

                if mode == "messages":

                    message_chunk, metadata = chunk

                    # Stream only AI text
                    if isinstance(message_chunk, AIMessageChunk):

                        if isinstance(message_chunk.content, str):

                            if message_chunk.content:
                                yield message_chunk.content

                # ==========================================
                # NODE UPDATES
                # ==========================================

                elif mode == "updates":

                    for node_name, node_update in chunk.items():

                        # ----------------------------------
                        # AI requested tool execution
                        # ----------------------------------

                        if node_name == "chat_node":

                            messages = node_update.get(
                                "messages",
                                []
                            )

                            for message in messages:

                                if isinstance(message, AIMessage):

                                    for tool_call in message.tool_calls:

                                        tool_name = tool_call["name"]
                                        tool_call_id = tool_call.get("id")

                                        # Create status placeholder
                                        with tool_status_container:

                                            placeholder = st.empty()

                                            placeholder.markdown(
                                                f"🔧 **Calling {tool_name}...**"
                                            )

                                        tool_placeholders[tool_call_id] = placeholder

                                        activity.append({
                                            "type": "call",
                                            "name": tool_name
                                        })

                        # ----------------------------------
                        # Tool execution completed
                        # ----------------------------------

                        elif node_name == "tools":

                            messages = node_update.get(
                                "messages",
                                []
                            )

                            for message in messages:

                                if isinstance(message, ToolMessage):

                                    tool_call_id = message.tool_call_id

                                    placeholder = tool_placeholders.get(
                                        tool_call_id
                                    )

                                    if placeholder:

                                        placeholder.markdown(
                                            f"✓ Used **{message.name}**"
                                        )

        # --------------------------------------------------
        # DISPLAY ASSISTANT RESPONSE
        # --------------------------------------------------

        with st.chat_message("assistant"):

            thinking_container = st.container()
            response_container = st.container()

            with thinking_container:

                with st.status(
                    "Thinking...",
                    expanded=True
                ) as thinking_status:

                    # Tool calls appear inside Thinking
                    tool_status_container = st.container()

                    # Final response appears below Thinking
                    ai_message = response_container.write_stream(
                        response_stream()
                    )

                    # Collapse after completion
                    thinking_status.update(
                        label="Completed",
                        state="complete",
                        expanded=False
                    )

        # --------------------------------------------------
        # SAVE ASSISTANT RESPONSE
        # --------------------------------------------------

        st.session_state["message_history"].append({

            "role": "assistant",
            "content": ai_message,
            "activity": activity.copy()

        })

        st.rerun()
