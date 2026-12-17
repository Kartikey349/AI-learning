from langchain_tavily import TavilySearch
from langchain_core.tools import tool
from retriever import get_retriever
from langchain_core.runnables import RunnableConfig
from thread_store import user_owns_thread

import requests
import math
import os

from dotenv import load_dotenv

load_dotenv()


# --------------------------------
# TAVILY SEARCH
# --------------------------------

search_tool = TavilySearch(
    max_results=3,
    topic="general",
    search_depth="basic",
    tavily_api_key=os.getenv("TAVILY_API_KEY")
)


# --------------------------------
# CALCULATOR
# --------------------------------

@tool
def calculator(exp: str) -> str:
    """
    Useful for mathematical calculations.
    use it at every doable mathematics expression.

    Input should be a valid mathematical expression.
    Examples: 2+2, math.sqrt(16), 10*5
    """

    try:
        allowed = {
            "math": math,
            "abs": abs,
            "round": round,
            "min": min,
            "max": max,
            "sum": sum
        }

        result = eval(
            exp,
            {"__builtins__": {}},
            allowed
        )

        return str(result)

    except Exception as e:
        return f"Calculation error: {str(e)}"


# --------------------------------
# STOCK PRICE
# --------------------------------

@tool
def get_stock_price(symbol: str) -> dict:
    """
    Fetch the latest available stock quote.

    Input must be a valid stock ticker.
    Examples: AAPL, TSLA, GOOGL, MSFT.

    If the user provides a company name,
    first use Tavily search to identify its ticker.
    Simply ask for ticker symbol.
    Then call this tool with the ticker.
    """

    api_key = os.getenv("ALPHA_VANTAGE_API_KEY")

    url = "https://www.alphavantage.co/query"

    params = {
        "function": "GLOBAL_QUOTE",
        "symbol": symbol,
        "apikey": api_key
    }

    response = requests.get(
        url,
        params=params,
        timeout=15
    )

    response.raise_for_status()

    data = response.json()

    if "Global Quote" not in data:
        return {
            "error": data.get(
                "Information",
                data.get("Note", data.get("Error Message", "No quote found"))
            )
        }

    quote = data["Global Quote"]

    return {
        "symbol": quote.get("01. symbol"),
        "price": quote.get("05. price"),
        "latest_trading_day": quote.get("07. latest trading day"),
        "change": quote.get("09. change"),
        "change_percent": quote.get("10. change percent")
    }

@tool
def search_knowledge_base(
    query: str,
    config: RunnableConfig
) -> str:
    """Search the user's uploaded PDF documents for relevant information."""

    try:
        configurable = config.get("configurable", {})
        user_id = configurable.get("user_id")
        thread_id = configurable.get("chat_thread_id")

        if not user_id or not thread_id:
            return "Knowledge base search failed: authenticated session is missing."

        if not user_owns_thread(user_id, thread_id):
            return "Knowledge base search failed: you do not have access to this conversation."

        retriever = get_retriever(
            thread_id=thread_id,
            user_id=user_id,
            k=4
        )
        documents = retriever.invoke(query)

        if not documents:
            return "No relevant information found in uploaded documents."

        results = []

        for i, doc in enumerate(documents, 1):
            source = doc.metadata.get("source", "Unknown")
            page = doc.metadata.get("page")

            page_info = (
                f", Page: {page + 1}"
                if page is not None
                else ""
            )

            results.append(
                f"Document {i}\n"
                f"Source: {source}{page_info}\n"
                f"Content: {doc.page_content}"
            )

        return "\n\n".join(results)

    except Exception as e:
        return f"Knowledge base search failed: {str(e)}"
# --------------------------------
# REGISTER TOOLS
# --------------------------------

tools = [
    search_tool,
    calculator,
    get_stock_price,
     search_knowledge_base
]
