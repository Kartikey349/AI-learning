import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

#step 1
knowledge_base = {
    "age": "The age of Pratyush is 25 years",
    "net worth": "The networth of pratyush is 5000"
}
#step 2 (retrieval)
def retrieve_info(question):
    question =  question.lower()
    if "age" in question:
        return knowledge_base["age"]
    elif "net worth" in question:
        return knowledge_base["net worth"]
    else:
        return None

def ask_llm(question):
    context = retrieve_info(question)
    sys_prompt = f"""
    Give answer in one line. Answer only based on this context. DO not hallucinate. Context: {context}
    """
    system_message = {
        "role": "system",
        "content": sys_prompt
    }

    user_message = {
        "role": "user",
        "content": question
    }
    messages = [system_message, user_message]

    response = client.chat.completions.create(messages=messages, model=model)

    print(response.choices[0].message.content)

ask_llm("What is my net worth")
# retrieval function is too rigid, as it only gives info based on word match. dont work for semantic meaning
# basic typo me retrieval nhi hoga
# word match hone pe random jawab de deta hai