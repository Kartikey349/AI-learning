from dotenv import load_dotenv
import os
from groq import Groq

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

system_prompt = """
    You are my task reminder assistant.
    - remeber all the task given, extract relevant information only
    - categorise task as per priority
    - categorise them as status done or not
    - just short and crisp response, no irrelevant info

    - make seperated table for completed task, not in the same where incompleted is available
    - table should robust and aligned not that broken distorted
"""
messages = [{
    "role": "system",
    "content": system_prompt
}]

def main():
    print("-" * 50)
    print("TaskBuddy: Hey There whats on your mind?")
    print("           Dump Your task here Ill organisee it for you")
    print("-"*50)

    while True:
        try: 
            user_input = input("\n You: ").strip()
            if user_input.lower() in ["exit", "quit"]:
                print("\n TaskBuddy: Goodbye!!")
                break

            messages.append({
                "role" :"user",
                "content": user_input
            })

            response = client.chat.completions.create(model=model, messages=messages, temperature=1)

            reply = response.choices[0].message.content
            print(f"\nTaskBuddy: {reply}")

            messages.append({
                "role": "assistant",
                "content": reply
            })
        except KeyboardInterrupt:
            print("\n TaskBuddy: Goodbye!!")
            break
        except Exception as e:
            print(f"\n error occured : {e}")
            break;            

if __name__ == "__main__":
    main()