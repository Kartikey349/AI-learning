import os
import threading
import time

import streamlit as st
from google import genai
from google.genai import types
from langchain_core.embeddings import Embeddings
from qdrant_client import QdrantClient

GEMINI_EMBEDDING_MODEL = "gemini-embedding-001"
GEMINI_EMBEDDING_DIMENSION = 768
EMBEDDING_BATCH_SIZE = 100

LEGACY_COLLECTION_NAME = "agentic_chatbot_docs"
COLLECTION_NAME = "agentic_chatbot_docs_gemini_v1"

MAX_EMBEDDING_RETRIES = 4
RETRY_BASE_DELAY_SECONDS = 1.0
RETRYABLE_STATUS_CODES = {"429", "500", "502", "503", "504"}

_gemini_client = None
_gemini_client_lock = threading.Lock()


class EmbeddingServiceError(RuntimeError):
    """Raised when the Gemini embedding service cannot complete a request."""


def _get_gemini_client() -> genai.Client:
    global _gemini_client
    if _gemini_client is None:
        with _gemini_client_lock:
            if _gemini_client is None:
                api_key = os.getenv("GOOGLE_API_KEY")
                if not api_key:
                    raise EmbeddingServiceError(
                        "GOOGLE_API_KEY is not set. Configure it in the environment."
                    )
                _gemini_client = genai.Client(api_key=api_key)
    return _gemini_client


def _is_retryable(error: Exception) -> bool:
    current = error
    for _ in range(4):
        code = getattr(current, "code", None) or getattr(
            current, "status_code", None
        )
        if str(code) in RETRYABLE_STATUS_CODES:
            return True

        message = str(current).lower()
        if any(
            marker in message
            for marker in (
                "429",
                "resource_exhausted",
                "rate limit",
                "quota",
                "503",
                "service unavailable",
                "deadline exceeded",
                "timeout",
            )
        ):
            return True

        current = current.__cause__ or current.__context__
        if current is None:
            break
    return False


def _run_with_retry(operation, *args, **kwargs):
    last_error = None

    for attempt in range(MAX_EMBEDDING_RETRIES):
        try:
            return operation(*args, **kwargs)
        except Exception as error:
            last_error = error
            if not _is_retryable(error) or attempt == MAX_EMBEDDING_RETRIES - 1:
                break
            time.sleep(RETRY_BASE_DELAY_SECONDS * (2 ** attempt))

    message = str(last_error)
    lowered = message.lower()
    if (
        "429" in message
        or "resource_exhausted" in lowered
        or "rate limit" in lowered
        or "quota" in lowered
    ):
        raise EmbeddingServiceError(
            "Gemini embedding rate limit exceeded. Please try again shortly."
        ) from last_error

    raise EmbeddingServiceError(
        f"Gemini embedding request failed: {message}"
    ) from last_error


def _validate_vectors(vectors: list[list[float]], expected_count: int) -> None:
    if len(vectors) != expected_count:
        raise EmbeddingServiceError(
            f"Gemini returned {len(vectors)} embeddings for "
            f"{expected_count} inputs."
        )
    if any(len(vector) != GEMINI_EMBEDDING_DIMENSION for vector in vectors):
        raise EmbeddingServiceError(
            "Gemini returned embeddings with an unexpected dimension; "
            f"expected {GEMINI_EMBEDDING_DIMENSION}."
        )


def _extract_vectors(response, expected_count: int) -> list[list[float]]:
    embeddings = response.embeddings or []
    vectors = [list(embedding.values or []) for embedding in embeddings]
    _validate_vectors(vectors, expected_count)
    return vectors


def embed_documents(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    client = _get_gemini_client()
    vectors: list[list[float]] = []

    for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
        batch = texts[start:start + EMBEDDING_BATCH_SIZE]
        response = _run_with_retry(
            client.models.embed_content,
            model=GEMINI_EMBEDDING_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=GEMINI_EMBEDDING_DIMENSION,
            ),
        )
        vectors.extend(_extract_vectors(response, len(batch)))

    return vectors


def embed_query(text: str) -> list[float]:
    client = _get_gemini_client()
    response = _run_with_retry(
        client.models.embed_content,
        model=GEMINI_EMBEDDING_MODEL,
        contents=text,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=GEMINI_EMBEDDING_DIMENSION,
        ),
    )
    return _extract_vectors(response, 1)[0]


class _FunctionEmbeddingsAdapter(Embeddings):
    """Minimal LangChain adapter around the standalone embedding functions."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return embed_query(text)


def create_client() -> QdrantClient:
    return QdrantClient(
        url=os.environ["QDRANT_URL"],
        api_key=os.environ["QDRANT_API_KEY"],
    )


@st.cache_resource(show_spinner=False)
def get_embeddings() -> _FunctionEmbeddingsAdapter:
    return _FunctionEmbeddingsAdapter()


@st.cache_resource
def get_client() -> QdrantClient:
    return create_client()
