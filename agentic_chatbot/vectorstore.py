import os
import time

import streamlit as st
from langchain_core.embeddings import Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from qdrant_client import QdrantClient

GEMINI_EMBEDDING_MODEL = "gemini-embedding-001"
GEMINI_EMBEDDING_DIMENSION = 768

LEGACY_COLLECTION_NAME = "agentic_chatbot_docs"
COLLECTION_NAME = "agentic_chatbot_docs_gemini_v1"

MAX_EMBEDDING_RETRIES = 4
RETRY_BASE_DELAY_SECONDS = 1.0
RETRYABLE_STATUS_CODES = {"429", "500", "502", "503", "504"}


class EmbeddingServiceError(RuntimeError):
    """Raised when the Gemini embedding service cannot complete a request."""


class GeminiEmbeddings(Embeddings):
    def __init__(self):
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise EmbeddingServiceError(
                "GOOGLE_API_KEY is not set. Configure it in the environment."
            )

        self._embeddings = GoogleGenerativeAIEmbeddings(
            model=GEMINI_EMBEDDING_MODEL,
            google_api_key=api_key,
            output_dimensionality=GEMINI_EMBEDDING_DIMENSION,
        )

    @staticmethod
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

    def _run_with_retry(self, operation, *args, **kwargs):
        last_error = None

        for attempt in range(MAX_EMBEDDING_RETRIES):
            try:
                return operation(*args, **kwargs)
            except Exception as error:
                last_error = error
                if (
                    not self._is_retryable(error)
                    or attempt == MAX_EMBEDDING_RETRIES - 1
                ):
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

    @staticmethod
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

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        vectors = self._run_with_retry(
            self._embeddings.embed_documents,
            texts,
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=GEMINI_EMBEDDING_DIMENSION,
        )
        self._validate_vectors(vectors, len(texts))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        vector = self._run_with_retry(
            self._embeddings.embed_query,
            text,
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=GEMINI_EMBEDDING_DIMENSION,
        )
        self._validate_vectors([vector], 1)
        return vector


def create_client() -> QdrantClient:
    return QdrantClient(
        url=os.environ["QDRANT_URL"],
        api_key=os.environ["QDRANT_API_KEY"],
    )


@st.cache_resource(show_spinner=False)
def get_embeddings() -> GeminiEmbeddings:
    return GeminiEmbeddings()


@st.cache_resource
def get_client() -> QdrantClient:
    return create_client()
