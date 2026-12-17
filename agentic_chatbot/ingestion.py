
import hashlib
import uuid
import time
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_qdrant import QdrantVectorStore

from qdrant_client.models import (
    VectorParams,
    Distance,
    Filter,
    FieldCondition,
    MatchValue,
    PayloadSchemaType
)

from vectorstore import (
    COLLECTION_NAME,
    GEMINI_EMBEDDING_DIMENSION,
    get_client,
    get_embeddings,
)

BATCH_SIZE = 32
PAYLOAD_INDEX_FIELDS = (
    "metadata.thread_id",
    "metadata.user_id",
    "metadata.doc_id",
)


def create_collection():
    client = get_client()
    existing_payload_schema = {}

    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=GEMINI_EMBEDDING_DIMENSION,
                distance=Distance.COSINE
            )
        )
    else:
        collection_info = client.get_collection(COLLECTION_NAME)
        existing_payload_schema = collection_info.payload_schema or {}
        vectors = collection_info.config.params.vectors
        if isinstance(vectors, dict):
            vectors = next(iter(vectors.values()), None)
        size = (
            vectors.get("size")
            if isinstance(vectors, dict)
            else getattr(vectors, "size", None)
        )
        if size is not None and size != GEMINI_EMBEDDING_DIMENSION:
            raise RuntimeError(
                f"Qdrant collection '{COLLECTION_NAME}' has dimension {size}, "
                f"expected {GEMINI_EMBEDDING_DIMENSION}. Use a new versioned "
                "collection instead of mixing embedding models."
            )

    for field_name in PAYLOAD_INDEX_FIELDS:
        if field_name not in existing_payload_schema:
            client.create_payload_index(
                collection_name=COLLECTION_NAME,
                field_name=field_name,
                field_schema=PayloadSchemaType.KEYWORD
            )


def ingest_pdf(
    file_path: str,
    thread_id: str,
    user_id: str,
    source_name: str | None = None
):

    file_path = Path(file_path)
    source_name = source_name or file_path.name

    if not file_path.exists():
        raise FileNotFoundError(file_path)

    if not user_id or not thread_id:
        raise ValueError("Authenticated user and thread are required.")

    doc_id = hashlib.sha256(
        f"{user_id}:{thread_id}:{source_name.lower()}".encode()
    ).hexdigest()

    client = get_client()
    embeddings = get_embeddings()

    create_collection()

    vectorstore = QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings
    )

    # Remove previous version of this document
    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="metadata.user_id",
                    match=MatchValue(value=user_id)
                ),
                FieldCondition(
                    key="metadata.doc_id",
                    match=MatchValue(value=doc_id)
                )
            ]
        ),
        wait=True
    )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        add_start_index=True
    )

    loader = PyPDFLoader(str(file_path))

    batch = []
    batch_ids = []

    total_pages = 0
    total_chunks = 0

    start = time.perf_counter()

    def upload_batch():
        nonlocal total_chunks

        if not batch:
            return

        vectorstore.add_documents(
            documents=batch,
            ids=batch_ids
        )

        total_chunks += len(batch)

        batch.clear()
        batch_ids.clear()

    # Process one page at a time
    for page in loader.lazy_load():

        total_pages += 1

        chunks = splitter.split_documents([page])

        for chunk in chunks:

            chunk_index = total_chunks + len(batch)

            chunk.metadata.update({
                "source": source_name,
                "doc_id": doc_id,
                "user_id": user_id,
                "thread_id": thread_id,
                "chunk_index": chunk_index
            })

            chunk_id = str(uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{doc_id}:{chunk_index}"
            ))

            batch.append(chunk)
            batch_ids.append(chunk_id)

            if len(batch) >= BATCH_SIZE:
                upload_batch()

    # Upload remaining chunks
    upload_batch()

    print(
        f"Ingestion completed: {total_pages} pages, "
        f"{total_chunks} chunks, "
        f"{time.perf_counter() - start:.2f}s"
    )

    return {
        "document": source_name,
        "pages": total_pages,
        "chunks": total_chunks
    }
