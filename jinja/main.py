from jinja2 import Environment, FileSystemLoader
from dataclasses import dataclass
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

model = "openai/gpt-oss-120b"


@dataclass
class Provider:
    name: str
    model: str
    api_key: str

def create_client(provider: Provider):
    if provider.name.lower() == "groq":
        return Groq(api_key=provider.api_key)
    
    raise ValueError(f"Unsupported provider: {provider.name}")

env = Environment(
    loader=FileSystemLoader("templates"),
     autoescape=False,
)

def render_prompt(template_name: str, **kwargs):
    template = env.get_template("prompt.jinja2")
    return template.render(**kwargs)


provider = Provider(
    name="groq",
    model=model,
    api_key=groq_api_key
)

if not provider.api_key:
    raise ValueError("GROQ_API_KEY is missing")

client = create_client(provider)

prompt = render_prompt(
    "prompt.jinja2",
    topic="RAG",
    level="advanced",
    examples=2
)

# print("Rendered Prompt:\n", prompt)

response = client.chat.completions.create(
    model=provider.model,
    messages=[
        {"role": "user", "content": prompt}
    ],
)

print("\nLLM Response:\n")
print(response.choices[0].message.content)