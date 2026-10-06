import os
from dotenv import load_dotenv
from groq import Groq
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")
qdrant_url = os.getenv("QDRANT_URL")
qdrant_api_key = os.getenv("QDRANT_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

embed_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

document = []
with open("document.txt", "r", encoding='utf-8') as file:
    document = file.readlines()

document_embed = embed_model.encode(document)

#create client
qdrant = QdrantClient(
    url=qdrant_url,
    api_key=qdrant_api_key
)

if qdrant.collection_exists("documents"):
    qdrant.delete_collection("documents")


#create collection
qdrant.create_collection(
    collection_name="documents",
    vectors_config=VectorParams(
        size=384,
        distance=Distance.COSINE
    )
)

#create points
points = []
for index, embedding in enumerate(document_embed):
    points.append(
        PointStruct(
            id=index,
            vector=embedding.tolist(),
            payload={
                "text": document[index]
            }
        )
    )

qdrant.upsert( #update or insert new points
    collection_name="documents",
    points=points
)


def retrieve(query):
    query_embedding = embed_model.encode(query)

    #get data from collection
    results = qdrant.query_points(
        collection_name="documents",
        query=query_embedding.tolist(),
        limit=2,
        with_payload=True
    )

    data = []
    for result in results.points:
        data.append(result.payload["text"])
    return data

def ask_llm(query):
    context = retrieve(query)
    system_prompt = f"""
    Answer the question only based on context: {context}.
    Dont invent your answer on your own.
    If the answer is not present in the context, say: "I dont know based on provided information"
"""
    sys_message = {
        "role": "system",
        "content": system_prompt
    }
    user_message = {
        "role": "user",
        "content": query
    }
    messages = [sys_message, user_message]
    streams = client.chat.completions.create(messages=messages, model=model, stream=True)
    for chunk in streams:
        content = chunk.choices[0].delta.content
        if(content):
            print(content, end="", flush=True)

(ask_llm("remote work?"))
