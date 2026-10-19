from dotenv import load_dotenv
import os
from groq import Groq
from pydantic import BaseModel

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")
client = Groq(api_key= groq_api_key)
model = "openai/gpt-oss-120b"

class Ticket(BaseModel):
    name: str
    email: str
    issue: str

schema = Ticket.model_json_schema()

response_format= {
    "type": "json_object"
}

text = "My name is kartikey sharma, i bought a mobile phone from your store, it suddenly stopped working, my email kartikey@gmail.com. i going in foreign trip "

system_prompt = f"""Extract the personal information from the ticket strictly based on the schema: {schema}, 

For the "issue" field, include ONLY the actual problem with the product.
Do not include unrelated information, background details, travel plans,
or other statements that are not part of the product issue.

Return only valid JSON.
"""

system_message = {
    "role": "system",
    "content": system_prompt
}

user_prompt = f"This is a issue ticket, extract personal information from the {text}"

user_message = {
    "role": "user",
    "content": user_prompt
}

messages = [system_message, user_message]

response = client.chat.completions.create(model=model, messages=messages, response_format=response_format, temperature=2)
answer = (response.choices[0].message.content)
# print(answer)

import json

raw_json = answer
data = json.loads(raw_json)
ticket = Ticket(**data)

print(ticket.name)