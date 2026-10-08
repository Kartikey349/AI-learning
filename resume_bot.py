import os
from dotenv import load_dotenv
from groq import Groq
from pathlib import Path
from fastapi import FastAPI
load_dotenv()

app = FastAPI()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

from pypdf import PdfReader

def read_pdf():
    reader = PdfReader(Path("resumes/Jake_s_Resume__Copy_.pdf"))
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text: 
            text += page_text + "\n"
    return text

resume = read_pdf()

system_prompt = f"""
    You are a Resume assistant bot.

    Your work is to give response from the resume provided to you when the question is asked.

    Resume: {resume}

    IMPORTANT RULES:
    1. Dont invent any information from your own
    2. Only give information from resume provided.
    3. dont exegrate any information, keep it clear and crisp
    4. classify categories by heading inside resume.
    6. only give answers to those questions which are related to resume
    7. in case of not mentioned resume related things reply not mentioned in resume
    8. Give HR related answer when asked

    NOTE: In case of out of domain question just, reply not in my domain.

    Example:
    Question: What are the project created?
    answer: 1. DevTinder - then detail about it
            2. Second Brain - detail about it
            ...and so on
    
    Question: What are the skills ?
    Answer: JS, cpp, python, and which are in the resume. In json form

    Response Formate:
        "name": "kartikey"
    json form response only, not other sentences
    - in case of not related domain return
     json "error" : "not related to domain"
    - in case of related but not mentioned
     return json "error": "not mentioned in resume"
"""
system_message = {
      "role": "system",
      "content": system_prompt
}

def bot():
    print("-" * 50)
    print("KartikBot: Welcome to Kartikey's Portfolio")
    print("-"*50)

    messages = [system_message]
    while True:
        try:
            user_input = input("\nYou: ").strip()
            if user_input.lower() in ["exit", "quit"]:
                            print("\n KartikBot: Goodbye!!")
                            break

            messages.append({
                            "role" :"user",
                            "content": user_input
                        })

            streams = client.chat.completions.create(model=model, messages=messages, stream=True)
            answer = ""
            print("\nKartikBot: ", end="")
            for chunk in streams:
                content = chunk.choices[0].delta.content

                if content:
                    print(content, end="", flush=True)
                    answer += content

            messages.append({
                    "role": "assistant",
                    "content": answer
            })

        except KeyboardInterrupt:
            print("\nKartikBot: Goodbye!!")
            break
        except Exception as e:
            print(f"\nKartikBot : {e}")
            break;  

bot()

# @app.post("/query")
# def query(question: str):
#     prompt = question.strip()
#     messages = [system_message]

#     messages.append({
#         "role": "user",
#         "content": prompt
#     })

#     response = client.chat.completions.create(
#         model=model,
#         messages=messages
#     )

#     answer = response.choices[0].message.content

#     messages.append({
#         "role": "assistant",
#         "content": answer
#     })

#     res = json.loads(answer)

#     return res


     
