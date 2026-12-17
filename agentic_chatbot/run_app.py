import os

import streamlit as st

from auth_routes import create_auth_routes


def _port() -> int:
    try:
        return int(os.getenv("PORT", "8501"))
    except ValueError:
        return 8501


app = st.App("thread.py", routes=create_auth_routes())


if __name__ == "__main__":
    app.run(
        config={
            "server.address": "0.0.0.0",
            "server.port": _port(),
            "server.headless": True,
        }
    )
