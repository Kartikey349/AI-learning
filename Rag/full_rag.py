import os
from dotenv import load_dotenv
from groq import Groq
from sentence_transformers import CrossEncoder

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"
embed_model = CrossEncoder("cross-encoder/stsb-distilroberta-base")

document = [
    "Employee will get 24 paid leaves",
    "Monday and friday are optional work from home days",
    "Employee have a 90 days notice period"
]
def retrieve(query, document):
    ranks = embed_model.rank(query, document)
    document_id = ranks[0]["corpus_id"]
    response = document[document_id]
    return response

def ask_llm(query):
    system_prompt = f"""
    You are Company employee query assistant.
    Give response based on context: {retrieve(query, document)}.
    Dont invent your answer on your own.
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
    response = client.chat.completions.create(messages=messages, model=model)
    return response.choices[0].message.content


print(ask_llm("job switching policy"))

#Drawbacks:
#linear search of inside document
# not scalable
# storage inside ram