from dotenv import load_dotenv
import os
from pathlib import Path
from groq import Groq

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"
role = "user"
prompt = "Do you know about Virat Kohli?"

message = {
    "role": role,
    "content": prompt
}

messages = [message]

response = client.chat.completions.create(model=model, messages=messages)
print(response.choices[0].message.content)