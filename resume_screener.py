from pathlib import Path
from groq import Groq
import os
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")
client = Groq(api_key= groq_api_key)
model = "openai/gpt-oss-120b"

file_path = Path("resume.txt")
resume_data = ""

with open(file_path, "r", encoding="utf-8") as file:
    resume_data = file.read()

class Response_schema(BaseModel):
    name: str
    email: str
    percentage_match: int

    model_config = {
        "extra": "forbid"
    }

schema = Response_schema.model_json_schema()

response_format = {
    "type": "json_schema",
    "json_schema": {
        "name": "resume_screening",
        "strict": True,
        "schema": schema
    }
}

requirement = """
Role: Junior JavaScript Developer

Scoring:
- JavaScript ecosystem projects: 50%
- Rust knowledge: 30%
- DevOps knowledge: 20%

Additional rules:
- Professional experience is not required.
- DevOps is optional but contributes to the score if present.
- Only give credit for skills/projects explicitly present in the resume.
- Do not assume a skill that is not mentioned.
"""


system_prompt = """
You are a resume screening assistant.

Analyze the candidate's resume against the job requirements.

Rules:
- Only consider skills and experience explicitly stated in the resume.
- Do not assume a candidate knows a technology unless it is mentioned.
- Calculate the percentage match according to the scoring criteria provided by the user.
- Return the candidate's name, email, and percentage match.
- Return only valid JSON.
"""
system_message = {
    "role": "system",
    "content": system_prompt
}

user_prompt = f"""
    this is the requirement for the candidate to have valid candidature for the required role: {requirement},

    Candidate resume: {resume_data}

    figureout percentage match between candidate resume and required skill
"""

user_message = {
    "role": "user",
    "content": user_prompt
}

messages = [system_message, user_message]

response = client.chat.completions.create(model=model, messages=messages, response_format=response_format, temperature=0)
answer = (response.choices[0].message.content)
print(answer)


