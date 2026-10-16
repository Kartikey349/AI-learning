import os
from dotenv import load_dotenv
from groq import Groq
import json
from yahoo_finance import get_stock_price

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"


TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "get_stock_price",
        "description": "Fetch the latest available stock price and currency for a given stock ticker symbol, such as AAPL, TSLA, or MSFT.",
        "parameters": {
            "type": "object",
            "properties": {
                "ticker_symbol": {
                    "type": "string",
                    "description": "The stock ticker symbol, such as AAPL for Apple or TSLA for Tesla."
                }
            },
            "required": ["ticker_symbol"],
            "additionalProperties": False
        },
        "strict": True
    }
}

AVAILABLE_TOOLS = {
    "get_stock_price": get_stock_price
}


SYSTEM_PROMPT = """
YOU are a helpful stock market assistant. When the user asks about a stock price, think step by step aboout what you need to do, then call the get_stock_price tool with correct ticker symbol. After receiving the result, present the information in a clear and friendly manner.

Always reason out loud before acting so the user can follow your chain of thought
"""

FEW_SHOT_EXAMPLES = """
### Example 1: Single Stock Lookup

**User:** What is the current price of Apple?

**Expected Tool Call:**
```json
{
  "ticker_symbol": "AAPL"
}
```

### Example 2: Multiple Stock Lookup

**User:** Get the current stock prices of Apple, Microsoft, and Tesla.

**Expected Tool Calls:**
```json
[
  {"ticker_symbol": "AAPL"},
  {"ticker_symbol": "MSFT"},
  {"ticker_symbol": "TSLA"}
]
```

### Example 3: Comparing Multiple Stocks

**User:** Compare the stock prices of Google, Amazon, and NVIDIA. Which has the highest share price?

**Expected Tool Calls:**
```json
[
  {"ticker_symbol": "GOOGL"},
  {"ticker_symbol": "AMZN"},
  {"ticker_symbol": "NVDA"}
]
```

**Expected Behavior:** Compare the prices returned by the tool, display them in a table, and identify the stock with the highest share price based on the results.
"""

messages = [
    {"role": "system", "content": SYSTEM_PROMPT + "\n\n" + FEW_SHOT_EXAMPLES },
]
def run_agent(user_query:str) -> None:
    """single turn agentic loop with COT reasoning"""

    messages.append({"role": "user", "content": user_query})

    print(f"\n{'=' * 60}")
    print(f"User: {user_query}")
    print(f"{'=' * 60}")

    while True: 
        response = client.chat.completions.create(messages=messages, model=model, tools=[TOOL_DEFINITION], tool_choice="auto")

        choice = response.choices[0]
        assistant_msg = choice.message

        messages.append(assistant_msg.model_dump(exclude_none=True))

        if assistant_msg.content:
            print(f"Assistant (thinking): {assistant_msg.content} \n")

        if choice.finish_reason == "stop":
            break
        if not assistant_msg.tool_calls:
            break

        for tool_call in assistant_msg.tool_calls:
            function_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)

            if function_name in AVAILABLE_TOOLS:
                result = AVAILABLE_TOOLS[function_name](**arguments)
            else:
                result = {"error": f"Unknown tool: {function_name}"}

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result
            })


def main(): 
    print("Stock price agent (type 'quit' to exit)")
    print("-" * 50)

    while True: 
        query = input("\nYou: ").strip()
        if not query:
            continue
        if query.lower() in ("exit", "quit", "q"):
            print("Goodbye!!")
            break
        run_agent(query)

main()

