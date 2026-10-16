import yfinance as yf
import json

def get_stock_price(ticker_symbol: str) ->  str:
    """Fetch the current price of a stock given its ticker symbol"""

    try: 
        stock = yf.Ticker(ticker_symbol.upper())
        price = (stock.fast_info["last_price"])
        currency = stock.fast_info["currency"]
        return json.dumps({
            "ticker": ticker_symbol.upper(),
            "price": price,
            "currency": currency
        })
    except Exception as e:
        print(e)
        return
