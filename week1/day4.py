import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

role = "user"
prompt1 = "Hi"
prompt2 = "Explain time travel in detail"
prompt3 = "Write a 1000 word essay on Machine Learning"
    
prompts = [prompt1, prompt2, prompt3]

for prompt in prompts:
    message = {
        "role": role,
        "content": prompt
    }
    messages = [message]
    response = client.chat.completions.create(model=model, messages=messages, max_tokens=50)
    usage = response.usage
    print(f"prompt: {prompt} ----> your_token {usage.prompt_tokens} completion token: {usage.completion_tokens}  Finish_reason : {response.choices[0].finish_reason}")
    # print(response.choices[0].message.content)

