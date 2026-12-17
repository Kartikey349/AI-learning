from langchain_qdrant import QdrantVectorStore
from qdrant_client import models

from vectorstore import COLLECTION_NAME, get_client, get_embeddings


def get_retriever(thread_id: str, user_id: str, k: int = 4):
    if not user_id or not thread_id:
        raise ValueError(
            "Authenticated user and thread are required."
        )

    client = get_client()

    if not client.collection_exists(COLLECTION_NAME):
        raise ValueError(
            "Knowledge base is empty. Please upload a PDF first."
        )

    embeddings = get_embeddings()

    vectorstore = QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings,
    )

    thread_filter = models.Filter(
        must=[
            models.FieldCondition(
                key="metadata.user_id",
                match=models.MatchValue(value=user_id),
            ),
            models.FieldCondition(
                key="metadata.thread_id",
                match=models.MatchValue(value=thread_id),
            )
        ]
    )

    return vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={
            "k": k,
            "filter": thread_filter,
        },
    )