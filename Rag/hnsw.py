import os
from dotenv import load_dotenv
from groq import Groq
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import  VectorParams, PointStruct, Distance, Filter, FieldCondition, MatchValue, PayloadSchemaType
import json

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

COLLECTION_NAME = "knowledge_filter"
EMBEDDING_SIZE = 384

if not qdrant.collection_exists("knowledge_filter"):
    qdrant.create_collection(
        collection_name= COLLECTION_NAME,
        vectors_config=VectorParams(
            size=EMBEDDING_SIZE,
            distance=Distance.COSINE
        )
    )



#create payload index
qdrant.create_payload_index(
    collection_name=COLLECTION_NAME,
    field_name="category",
    field_schema=PayloadSchemaType.KEYWORD
)

with open("knowledge.json", "r", encoding="utf-8") as file:
    documents = json.load(file)

texts = [document["text"] for document in documents]

embeddings = embed_model.encode(texts)

points = []
for i in range(len(documents)):
    point = PointStruct(
        id= i,
        vector= embeddings[i],
        payload=documents[i]
    )
    points.append(point)


qdrant.upsert(
    collection_name=COLLECTION_NAME,
    points=points
)

def search_with_filter(query, query_filter=None, top_k = 3):
    query_vector = embed_model.encode(query).tolist()
    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
        with_payload=True,
        query_filter=query_filter
    ).points

    return results

question = "monthly allowances"

def get_category(question):
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": """
Classify the user's question into exactly one category:

- leave
- reimbursement
- workspace
- career

Return only the category.
"""
            },
            {
                "role": "user",
                "content": question
            }
        ],
        temperature=0
    )

    return response.choices[0].message.content.strip()

category = get_category(question)
print(category)

query_filter = Filter(
    must=[
        FieldCondition(
            key="category",
            match=MatchValue(value = category)
        )
    ]
) 


results = search_with_filter(
    question,
    query_filter
)

context =  "\n".join(
            result.payload["text"]
            for result in results)

def ask_llm(question, context):

    prompt = f"""
Answer the question using only the information provided below.

Context:
{context}

Question:
{question}

If the answer is not present in the context, say:
"I don't know based on the provided information."
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response.choices[0].message.content

answer = ask_llm(question, context)


print("\nFinal Answer:")
print(answer)
