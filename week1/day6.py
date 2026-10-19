import os
import re
import asyncio

from dotenv import load_dotenv
from groq import Groq


load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")


client = Groq(api_key=groq_api_key)

model = "openai/gpt-oss-120b"


def get_product_price(product):
    if product.lower() == "iphone 17":
        return 1000
    elif product.lower() == "iphone 15":
        return 500
    else:
        return 0


def calculator(expression):
    try:
        return eval(expression)
    except:
        return "calc error"


tools = {
    "get_product_price": get_product_price,
    "calculator": calculator
}


system_prompt = """
You are a shopping assistant.

Available tools:

1. get_product_price(product)
   Returns the price of a product.

2. calculator(expression)
   Calculates a mathematical expression.

When you need a tool, use exactly:

Action: tool_name(argument)

Examples:

Action: get_product_price("iphone 17")
Action: calculator("5000 - 1000")

Follow these rules:

1. Decide what you need to do next.
2. Call only ONE tool at a time.
3. After writing an Action, STOP immediately.
4. Never guess or invent a tool result.
5. Wait until you receive an Observation.
6. Then decide your next action.
7. You MUST use the calculator tool for any arithmetic calculation.
8. Never perform arithmetic yourself.
9. Never generate an Observation yourself.
10. Never generate a Final Answer in the same response as an Action.

RESPONSE FORMAT (must be followed):

Thought: what you need to do
Action: tool_name(argument)

When the task is complete:

Final Answer: <answer>
"""


async def run_agent(question):

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": question
        }
    ]

    for step in range(5):

        print("-" * 50)
        print(f"STEP {step + 1}")
        print("-" * 50)

        response = client.chat.completions.create(
            model=model,
            messages=messages
        )

        answer = response.choices[0].message.content

        print("\nLLM:")
        print(answer)

        if "Final Answer:" in answer:
            print("\nAgent Finished")
            return answer

        pattern = r'Action:\s*(\w+)\((.*?)\)'

        match = re.search(pattern, answer)

        if not match:
            print("Invalid action format")
            return "Invalid action format"

        tool_name = match.group(1)

        argument = match.group(2).strip()
        argument = argument.strip('"').strip("'")

        if(tool_name == "get_product_price"):
            if(argument.lower().strip() not in ["iphone 17", "iphone 15"]):
                return "Invalid product asked"

        print("\nTool:", tool_name)
        print("Argument:", argument)

        if tool_name in tools:
            tool = tools[tool_name]
            observation = tool(argument)
        else:
            observation = "Tool not found"

        print("\nObservation:", observation)

        messages.append({
            "role": "assistant",
            "content": answer
        })

        messages.append({
            "role": "user",
            "content": "Observation: " + str(observation)
        })

        await asyncio.sleep(5)

    return "Maximum steps reached."


user_prompt = """
I want to buy iphone 17.
Currently I have 5000 rupees.
How much money will be left after I buy it?
"""


result = asyncio.run(run_agent(user_prompt))

print("\n")
print("=" * 50)
print("FINAL RESULT")
print("=" * 50)
print(result)