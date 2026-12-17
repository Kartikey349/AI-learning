"""Migrate legacy 384-d Qdrant points to the 768-d Gemini collection.

The legacy collection is read-only. Recoverable document text and metadata are
re-embedded with RETRIEVAL_DOCUMENT and written to a new versioned collection.
Run this after setting GOOGLE_API_KEY and before deploying the updated app.
Points without recoverable text are reported and left untouched; re-upload
their source PDFs manually. The legacy collection is never deleted.
"""

from dotenv import load_dotenv
from qdrant_client import models

from vectorstore import (
    COLLECTION_NAME,
    GEMINI_EMBEDDING_DIMENSION,
    LEGACY_COLLECTION_NAME,
    EmbeddingServiceError,
    GeminiEmbeddings,
    create_client,
)

MIGRATION_BATCH_SIZE = 32
SCROLL_PAGE_SIZE = 100
MAX_REPORTED_MISSING = 25

load_dotenv()


def _vector_size(collection_info):
    vectors = collection_info.config.params.vectors
    if isinstance(vectors, dict):
        vectors = next(iter(vectors.values()), None)
    if isinstance(vectors, dict):
        return vectors.get("size")
    return getattr(vectors, "size", None)


def ensure_target_collection(client) -> None:
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=GEMINI_EMBEDDING_DIMENSION,
                distance=models.Distance.COSINE,
            ),
        )
        existing_payload_schema = {}
    else:
        collection_info = client.get_collection(COLLECTION_NAME)
        size = _vector_size(collection_info)
        if size is not None and size != GEMINI_EMBEDDING_DIMENSION:
            raise RuntimeError(
                f"Target collection '{COLLECTION_NAME}' has dimension {size}, "
                f"expected {GEMINI_EMBEDDING_DIMENSION}. Refusing to mix vectors."
            )
        existing_payload_schema = collection_info.payload_schema or {}

    for field_name in (
        "metadata.thread_id",
        "metadata.user_id",
        "metadata.doc_id",
    ):
        if field_name not in existing_payload_schema:
            client.create_payload_index(
                collection_name=COLLECTION_NAME,
                field_name=field_name,
                field_schema=models.PayloadSchemaType.KEYWORD,
            )


def existing_target_ids(client) -> set[str]:
    ids: set[str] = set()
    next_offset = None
    while True:
        points, next_offset = client.scroll(
            collection_name=COLLECTION_NAME,
            limit=256,
            offset=next_offset,
            with_payload=False,
            with_vectors=False,
        )
        ids.update(str(point.id) for point in points)
        if next_offset is None:
            break
    return ids


def migrate() -> None:
    client = create_client()

    if not client.collection_exists(LEGACY_COLLECTION_NAME):
        print(
            f"Legacy collection '{LEGACY_COLLECTION_NAME}' was not found. "
            "Nothing to migrate."
        )
        return

    ensure_target_collection(client)
    try:
        embeddings = GeminiEmbeddings()
    except EmbeddingServiceError as error:
        raise SystemExit(f"Migration cannot start: {error}") from None

    already_present = existing_target_ids(client)

    pending: list[tuple[object, str, dict]] = []
    migrated = 0
    skipped_existing = 0
    missing_text: list[dict[str, str]] = []
    missing_ownership = 0

    def upload_batch() -> None:
        nonlocal migrated
        if not pending:
            return

        vectors = embeddings.embed_documents([item[1] for item in pending])
        points = [
            models.PointStruct(id=point_id, vector=vector, payload=payload)
            for (point_id, _, payload), vector in zip(pending, vectors)
        ]
        client.upsert(
            collection_name=COLLECTION_NAME,
            points=points,
            wait=True,
        )
        migrated += len(points)
        print(f"Migrated {migrated} points to '{COLLECTION_NAME}'...")
        pending.clear()

    next_offset = None
    try:
        while True:
            points, next_offset = client.scroll(
                collection_name=LEGACY_COLLECTION_NAME,
                limit=SCROLL_PAGE_SIZE,
                offset=next_offset,
                with_payload=True,
                with_vectors=False,
            )

            for point in points:
                payload = point.payload or {}
                metadata = payload.get("metadata")
                if not isinstance(metadata, dict):
                    metadata = {}

                text = payload.get("page_content")
                if not isinstance(text, str) or not text.strip():
                    missing_text.append({
                        "id": str(point.id),
                        "source": str(metadata.get("source", "unknown")),
                    })
                    continue

                if str(point.id) in already_present:
                    skipped_existing += 1
                    continue

                if not metadata.get("user_id") or not metadata.get("thread_id"):
                    missing_ownership += 1

                pending.append((point.id, text, payload))

                if len(pending) >= MIGRATION_BATCH_SIZE:
                    upload_batch()

            if next_offset is None:
                break

        upload_batch()
    except EmbeddingServiceError as error:
        raise SystemExit(
            f"Migration stopped before completion: {error}\n"
            "Already-migrated points remain in the new collection; the legacy "
            "collection was not modified. Resolve the embedding error and rerun "
            "the script to continue."
        ) from None

    print("\nMigration summary")
    print(f"  Migrated: {migrated}")
    print(f"  Already in new collection: {skipped_existing}")
    print(f"  Missing recoverable text: {len(missing_text)}")
    print(f"  Missing ownership metadata: {missing_ownership}")
    print(f"  Legacy collection unchanged: {LEGACY_COLLECTION_NAME}")

    if missing_text:
        print(
            "\nRe-upload these source PDFs; their points had no usable "
            "payload.page_content and were left untouched:"
        )
        for item in missing_text[:MAX_REPORTED_MISSING]:
            print(f"  - {item['source']} (point id: {item['id']})")
        remaining = len(missing_text) - MAX_REPORTED_MISSING
        if remaining > 0:
            print(f"  ... and {remaining} more")

    if migrated or skipped_existing:
        print(
            f"\n'{COLLECTION_NAME}' is ready. Deploy or restart the updated app "
            "to switch to it."
        )


if __name__ == "__main__":
    migrate()
