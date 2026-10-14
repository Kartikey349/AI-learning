from langgraph.graph import StateGraph, END
from typing import TypedDict
from dotenv import load_dotenv
import os
from groq import Groq

load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")
client = Groq(api_key= groq_api_key)


class Dish(TypedDict):
    name: str
    qty: int

class State(TypedDict):
    customer_message: str
    customer_order: str
    available: list[Dish]

    order_status: str
    cooking_status: str
    serving_status: str
    message: str

    cooking_attempts: int
    serving_attempts: int
    cooking_failures_remaining: int
    serving_failures_remaining: int
    max_retries: int

def understand_order(state: State):
    menu = [
        dish["name"]
        for dish in state["available"]
    ]

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": f"""
                Extract the dish requested by the customer.

                Available menu: {menu}

                Return only the exact menu item name.
                If no suitable item matches, return UNKNOWN.
                """
            },
            {
                "role": "user",
                "content": state["customer_message"]
            }
        ],
        temperature=0
    )

    dish_name = response.choices[0].message.content.strip()

    return {
        "customer_order": dish_name,
        "message": "Order understood"
    }


def check_availability(state: State):
    customer_order = state["customer_order"]

    available_dish = next(
        (
            dish for dish in state["available"]
            if dish["name"].lower() == customer_order.lower()
        ),
        None
    )

    if available_dish is None:
        return {
                    "order_status": "failed",
                    "message": "Dish not avaible"
                } 

    if available_dish["qty"] <= 0:
        return {
            "order_status": "failed",
            "message": "Dish is out of stock"
        }
    

    return {
        "order_status": "success",
        "message": "Order can be placed"
    }

def take_order(state:State):
    print(f"order created")
    return {
        "order_status": "order_created",
        "message":"order successfully created"
    }

def cooking(state:State):
    attempt = state["cooking_attempts"] + 1
    failures = state["cooking_failures_remaining"]

    print(f"cooking attempt: {attempt}")

    if failures > 0:
        print("Cooking failed!")
        return {
            "cooking_attempts": attempt,
            "cooking_failures_remaining": failures - 1,
            "cooking_status": "failed",
            "message": "Cooking failed. Retrying..."
        }

    print("Cooking successful!")

    return {
        "cooking_attempts": attempt,
        "cooking_status": "success",
        "message": "Order cooked successfully"
    }


def serve_order(state:State):
    attempt = state["serving_attempts"] + 1
    failures = state["serving_failures_remaining"]

    print(f"Serving attempt: {attempt}")

    if failures > 0:
        print("Serving failed!")

        return {
            "serving_attempts": attempt,
            "serving_failures_remaining": failures - 1,
            "serving_status": "failed",
            "message": "Serving failed. Retrying..."
        }

    print("Order served successfully!")

    return {
        "serving_attempts": attempt,
        "serving_status": "success",
        "message": "Order completed successfully"
    }

def after_availability(state:State):
    if state["order_status"] == "success":
        return "take_order"

    return "end"

def after_cooking(state:State):
    if state["cooking_status"] == "success":
        return "serve"

    if state["cooking_attempts"] <= state["max_retries"]:
        return "retry"

    return "end"

def after_serving(state:State):
    if state["serving_status"]== "success":
        return "end"

    if state["serving_attempts"] <= state["max_retries"]:
        return "retry"
    return "end"

builder = StateGraph(State)
builder.add_node("understand_order", understand_order)
builder.add_node("check_availability", check_availability)
builder.add_node("take_order", take_order)
builder.add_node("cooking", cooking)
builder.add_node("serve_order", serve_order)

builder.set_entry_point("understand_order")

builder.add_edge(
    "understand_order",
    "check_availability"
)

builder.add_conditional_edges(
    "check_availability",
    after_availability,
    {
        "take_order": "take_order",
        "end": END
    }
)
builder.add_edge("take_order", "cooking")

builder.add_conditional_edges(
    "cooking",
    after_cooking,
    {
        "serve": "serve_order",
        "retry": "cooking",
        "end": END
    }
)

builder.add_conditional_edges(
    "serve_order",
    after_serving,
    {
        "retry": "serve_order",
        "end": END
    }
)
graph = builder.compile()


initial_state: State = {
    "customer_message": "Bhai, ek pizza order karna hai",
    "customer_order": "",
    "available": [
        {"name": "Pizza", "qty": 10},
        {"name": "Burger", "qty": 5},
        {"name": "Pasta", "qty": 0}
    ],

    "order_status": "pending",
    "cooking_status": "pending",
    "serving_status": "pending",
    "message": "",

    "cooking_attempts": 0,
    "serving_attempts": 0,

    # Simulate one failure at each stage
    "cooking_failures_remaining": 1,
    "serving_failures_remaining": 1,

    # Maximum additional retries after the first attempt
    "max_retries": 2
}

result = graph.invoke(initial_state)

print("\nFinal state:")
print(result)
