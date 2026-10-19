from langchain_text_splitters import CharacterTextSplitter, RecursiveCharacterTextSplitter
import os
from dotenv import load_dotenv
from groq import Groq
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import  VectorParams, PointStruct, Distance, Filter, FieldCondition, MatchValue, PayloadSchemaType
import json

text = """
RecursiveCharacterTextSplitter: The default choice for most use cases; it recursively splits text using a list of separators (paragraphs, lines, sentences, words) to maintain structural coherence. 
CharacterTextSplitter: Splits text based on a specific character count and separator, suitable for short or unstructured text.
TokenTextSplitter: Divides text based on token count, which is critical for ensuring chunks do not exceed the context window limits of specific LLMs. 

Document Structure Splitters: Specialized tools like MarkdownTextSplitter, HTMLHeaderTextSplitter, and RecursiveJsonSplitter that parse and split text based on the inherent structure of Markdown, HTML, or JSON files.
"""

#fixed chunking
# fixed = CharacterTextSplitter(
#     separator="",
#     chunk_size=100,
#     chunk_overlap=0
# )
# for i, chunk in enumerate(fixed.split_text(text),1):
#     print(f"\nChunk {i}")
#     print(chunk)


load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")
qdrant_url = os.getenv("QDRANT_URL")
qdrant_api_key = os.getenv("QDRANT_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

embed_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

#create client
qdrant = QdrantClient(
    url=qdrant_url,
    api_key=qdrant_api_key
)


COLLECTION_NAME = "chunking_docs"
EMBEDDING_SIZE = 384

if not qdrant.collection_exists(COLLECTION_NAME):
    qdrant.create_collection(
        collection_name= COLLECTION_NAME,
        vectors_config=VectorParams(
            size=EMBEDDING_SIZE,
            distance=Distance.COSINE
        )
    )


# recursive chunking
recursive = RecursiveCharacterTextSplitter(
    chunk_size = 200,
    chunk_overlap = 50,
    separators=["\n\n", "\n", ". ", " ", ""],
)

docs = recursive.split_text(text)

docs_embedding = embed_model.encode(docs)


points =[]
for i, chunk in enumerate(docs):
    point = PointStruct(
        id=i + 1,
        vector=docs_embedding[i].tolist(),
        payload={"text": chunk}
    )
    points.append(point)

qdrant.upsert(
    collection_name=COLLECTION_NAME,
    points=points
)

def search(question):
    question_embed = embed_model.encode(question).tolist()
    result = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=question_embed,
        limit=2,
        with_payload=True
    ).points
    return result

data = search("recursive chunking")

for result in data:
    print(f"Score: {result.score:.3f}")
    print(f"Chunk: {result.payload['text']}")
    print("-" * 50)





#paragraph chunking
# fixed = CharacterTextSplitter(
#     separator="\n\n",
#     chunk_size=100,
#     chunk_overlap=0,
# )
# for i, chunk in enumerate(fixed.split_text(text),1):
#     print(f"\nChunk {i}")
#     print(chunk)



