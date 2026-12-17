import os

import streamlit as st
from langchain_huggingface import HuggingFaceEmbeddings
from qdrant_client import QdrantClient

COLLECTION_NAME = "agentic_chatbot_docs"


@st.cache_resource(show_spinner=False)
def get_embeddings():
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"}
    )


@st.cache_resource
def get_client():
    return QdrantClient(
        url=os.environ["QDRANT_URL"],
        api_key=os.environ["QDRANT_API_KEY"]
    )