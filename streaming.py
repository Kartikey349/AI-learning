from dotenv import load_dotenv
import os
from groq import Groq

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"
role = "user"
prompt = "Write an essay about Machine learning in 1000 words"

message = {
    "role": role,
    "content": prompt
}

messages = [message]

# response = client.chat.completions.create(model=model, messages=messages)
# print(response.choices[0].message.content)

streams = client.chat.completions.create(model=model, messages=messages, stream=True)

for chunk in streams:
    content = chunk.choices[0].delta.content
    if(content):
        print(content, end="", flush=True)