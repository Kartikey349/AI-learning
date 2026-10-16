
import os
import json
import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from yahoo_finance import get_stock_price

# ---------------- Configuration ----------------

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

st.set_page_config(
    page_title="Stock AI Assistant",
    page_icon="📈",
    layout="centered",
)

if not groq_api_key:
    st.error("GROQ_API_KEY missing. Please check your .env file.")
    st.stop()

client = Groq(api_key=groq_api_key)
model = "openai/gpt-oss-120b"

# ---------------- Tool Definition ----------------

TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "get_stock_price",
        "description": (
            "Fetch the latest available stock price and currency "
            "for a stock ticker, such as AAPL, TSLA, or MSFT."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ticker_symbol": {
                    "type": "string",
                    "description": "Stock ticker, e.g. AAPL or TSLA."
                }
            },
            "required": ["ticker_symbol"],
            "additionalProperties": False,
        },
        "strict": True,
    },
}

AVAILABLE_TOOLS = {
    "get_stock_price": get_stock_price,
}

SYSTEM_PROMPT = """
You are a helpful stock market assistant.

Your domain is stocks, companies, stock prices, currencies, and
follow-up questions about the current conversation.

IMPORTANT:
- Use conversation history to understand follow-up questions.
- If the user asks "in dollars", convert the previously retrieved
  stock price to USD using a reliable exchange-rate tool if available.
  If no exchange-rate tool is available, explain that you cannot
  reliably convert it.
- If the user asks which company they mentioned earlier, refer to
  the previous conversation and answer using that context.
- Do not reject a follow-up just because it does not mention stocks
  explicitly.
- For unrelated questions, reply exactly: "Not in my domain."

Use get_stock_price whenever stock price data is requested.
Resolve company names to ticker symbols when reasonably certain.
For comparisons, compare successfully retrieved prices.
Never invent stock prices or exchange rates.
Do not reveal private chain-of-thought.
"""

FEW_SHOT_EXAMPLES = """
Example 1:
User: What is Apple's stock price?
Use get_stock_price with ticker_symbol="AAPL".

Example 2:
User: Get prices of Apple, Microsoft and Tesla.
Call get_stock_price for AAPL, MSFT and TSLA.

Example 3:
User: Compare Google, Amazon and NVIDIA. Which has the
highest share price?
Call get_stock_price for GOOGL, AMZN and NVDA, then compare
the successfully retrieved results.
"""

# ---------------- Agent Loop ----------------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT + "\n\n" + FEW_SHOT_EXAMPLES,
        }
    ]
def run_agent(user_query: str) -> str:
    messages = st.session_state.messages
    messages.append({"role": "user", "content": user_query})

    # Prevent an accidental endless tool-calling loop
    for _ in range(8):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=[TOOL_DEFINITION],
            tool_choice="auto",
        )

        choice = response.choices[0]
        assistant_msg = choice.message

        messages.append(
            assistant_msg.model_dump(exclude_none=True)
        )

        # No tool call means the assistant has finished
        if not assistant_msg.tool_calls:
            return assistant_msg.content or (
                "Sorry, I couldn't generate a response."
            )

        # Execute requested tools
        for tool_call in assistant_msg.tool_calls:
            function_name = tool_call.function.name

            try:
                arguments = json.loads(
                    tool_call.function.arguments
                )

                if function_name not in AVAILABLE_TOOLS:
                    result = {"error": "Unknown tool requested"}
                else:
                    result = AVAILABLE_TOOLS[function_name](
                        **arguments
                    )

                    if result is None:
                        result = {
                            "error": "Stock lookup returned no result"
                        }

            except Exception as exc:
                result = {
                    "error": f"Stock lookup failed: {str(exc)}"
                }

            # Tool message content must be a string
            if not isinstance(result, str):
                result = json.dumps(result, default=str)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

    return "The agent reached its tool-call limit. Please try again."


# ---------------- Streamlit Frontend ----------------

st.title("📈 Stock AI Assistant")
st.caption("Look up stock prices and compare multiple companies.")

with st.sidebar:
    st.header("About")
    st.write(
        "Ask about one stock, retrieve multiple prices, "
        "or compare quoted share prices."
    )
    st.caption(
        "Prices depend on the data returned by Yahoo Finance "
        "and may not be real-time."
    )

    if st.button("Clear chat", use_container_width=True):
        st.session_state.chat_history = []
        st.session_state.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT + "\n\n" + FEW_SHOT_EXAMPLES,
            }
        ]
        st.rerun()

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Display previous messages
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
prompt = st.chat_input(
    "Ask about stocks, e.g. Compare Apple and Microsoft..."
)

if prompt:
    # Show user message immediately
    st.session_state.chat_history.append({
        "role": "user",
        "content": prompt,
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    # Run agent and show response
    with st.chat_message("assistant"):
        with st.spinner("Fetching stock data..."):
            try:
                answer = run_agent(prompt)
            except Exception as exc:
                answer = (
                    "Something went wrong while contacting the "
                    f"agent: {exc}"
                )

        st.markdown(answer)

    st.session_state.chat_history.append({
        "role": "assistant",
        "content": answer,
    })
