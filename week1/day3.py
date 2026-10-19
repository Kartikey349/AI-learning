import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

message = {
    "role" : "user",
    "content" : "suggest me one name for my new restaurant"
}

message_system = {
    "role": "system",
    "content": "You are a brand manager who suggests name for my food company. name shoule be in one word"
}

messages = [message_system, message]

response = client.chat.completions.create(model=model, messages=messages, temperature=2)

print(response.choices[0].message.content)