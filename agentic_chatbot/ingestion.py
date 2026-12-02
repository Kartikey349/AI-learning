
import hashlib
import uuid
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

from vectorstore import get_client, get_embeddings

COLLECTION_NAME = "agentic_chatbot_docs"


def create_collection():

    client = get_client()

    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=384,
                distance=Distance.COSINE
            )
        )

        print("Collection created!")

    # Create payload index
    client.create_payload_index(
        collection_name=COLLECTION_NAME,
        field_name="metadata.thread_id",
        field_schema=PayloadSchemaType.KEYWORD
    )


def ingest_pdf(file_path: str, thread_id: str, source_name: str = None):

    file_path = Path(file_path)
    source_name = source_name or file_path.name

    if not file_path.exists():
        raise FileNotFoundError(file_path)

    # 1. Load PDF
    loader = PyPDFLoader(str(file_path))
    documents = loader.load()

    if not documents:
        raise ValueError("No content found in PDF")

    print(f"Loaded {len(documents)} pages")

    # 2. Chunk documents
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        add_start_index=True
    )

    chunks = splitter.split_documents(documents)

    print(f"Created {len(chunks)} chunks")

    if not chunks:
        raise ValueError("No chunks generated from PDF")

    # 3. Generate stable document ID
    doc_id = hashlib.sha256(
        f"{thread_id}:{source_name.lower()}".encode()
    ).hexdigest()

    # 4. Add metadata
    for index, chunk in enumerate(chunks):
        chunk.metadata.update({
            "source": source_name,
            "doc_id": doc_id,
            "thread_id": thread_id,
            "chunk_index": index
        })

    # 5. Initialize resources only when ingestion is requested
    import time

    client = get_client()

    start = time.perf_counter()
    embeddings = get_embeddings()
    print(f"Embedding model initialization: {time.perf_counter() - start:.2f}s")

    # 6. Create collection
    create_collection()

    # 7. Initialize vector store
    vectorstore = QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings
    )

    # 8. Remove old chunks belonging to this document
    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="metadata.doc_id",
                    match=MatchValue(value=doc_id)
                )
            ]
        ),
        wait=True
    )

    # 9. Generate stable chunk IDs
    ids = [
        str(uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"{doc_id}:{index}"
        ))
        for index in range(len(chunks))
    ]

    # 10. Embed and store chunks
    start = time.perf_counter()

    vectorstore.add_documents(
        documents=chunks,
        ids=ids
    )

    print(f"Embedding + Qdrant upload: {time.perf_counter() - start:.2f}s")

    print("Ingestion completed successfully!")

    return {
        "document": file_path.name,
        "pages": len(documents),
        "chunks": len(chunks)
    }
