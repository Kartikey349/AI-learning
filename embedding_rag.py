import os
from dotenv import load_dotenv
from groq import Groq
import numpy as np
from sentence_transformers import SentenceTransformer,CrossEncoder

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

embed_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# s1 = "24 days paid leave"
# s2 = "24 days study"

# v1 = embed_model.encode(s1)
# v2 = embed_model.encode(s2)
# similarities = embed_model.similarity(v1,v2)
# print(similarities)

# embed_model = model = CrossEncoder("cross-encoder/stsb-distilroberta-base")

query = "A man is eating pasta."

corpus = [
    "A man is eating food.",
    "A man is eating a piece of bread.",
    "The girl is carrying a baby.",
    "A man is riding a horse.",
    "A woman is playing violin.",
    "Two men pushed carts through the woods.",
    "A man is riding a white horse on an enclosed ground.",
    "I am a gay",
    "A cheetah is running behind its prey.",
]

v2 = embed_model.encode(corpus)

def retrieve(query):
    v1 = embed_model.encode(query)

    similarity = np.dot(v2, v1)
    top_indices = np.argsort(similarity)[::-1][:2]
    result = []
    for index in top_indices:
        result.append({
            "document": corpus[index],
            "score": float(similarity[index])
        })
    print(result)
    
# ranks = embed_model.rank(query,corpus)
# for rank in ranks:
#     print(f"{rank['score']} - {corpus[rank['corpus_id']]}")

retrieve(query)