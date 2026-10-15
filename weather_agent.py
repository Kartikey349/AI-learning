import os
from dotenv import load_dotenv
from groq import Groq
import json

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

WEATHER_DB = {
    "london": {"celcius": 22, "sky": "cloudy"},
    "delhi": {"celcius": 34, "sky": "sunny"},
    "mumbai": {"celcius": 30, "sky": "rainy"},
    "new york": {"celcius": 18, "sky": "cloudy"},
    "Tokyo": {"celcius": 25, "sky": "sunny"},
    "paris": {"celcius": 20, "sky": "rainy"},
    "dubai": {"celcius": 39, "sky": "sunny"},
    "sydney": {"celcius": 17, "sky": "windy"},
    "berlin": {"celcius": 16, "sky": "cloudy"},
    "bangalore": {"celcius": 27, "sky": "partly cloudy"},
    "indore": {"celcius": 31, "sky": "sunny"},
    "singapore": {"celcius": 29, "sky": "rainy"}
}

def lookup_weather(location: str) -> str:
    """look up the weather for a location."""
    record = {
                city.lower(): data
                for city, data in WEATHER_DB.items()
            }.get(location.strip().lower())
    if record is None:
        return f"Sorry, I dont know the weather in {location}"
    return f"the weather in {location} is {record['celcius']}C and {record['sky']}."

weather_schema = {
    "type": "function",
    "function": {
        "name": "lookup_weather",
        "description": "Look up the weather for a location",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {"type": "string", "description": "the location to look up the weather for."}
            },
            "required": ["location"]
        }
    }
}

TOOLS = {
    "lookup_weather": lookup_weather
}

def ask_llm(prompt): 
    messages = [{
            "role": "user", "content": prompt
        }]
    while True: 
        response = client.chat.completions.create(messages= messages,
            model=model,
            tools=[weather_schema],
            tool_choice="auto"
        ) 
        assistant_message = response.choices[0].message

        # Save the assistant response in conversation history
        messages.append(assistant_message)

        if not assistant_message.tool_calls:
            print("\nFinal answer")
            print(assistant_message.content)
            return assistant_message.content
        
        for tool in assistant_message.tool_calls:
            tool_name = tool.function.name
            tool_arguments = json.loads(tool.function.arguments)
            print("Tool:", tool_name)
            print("Arguments:", tool_arguments)
            if tool_name not in TOOLS:
                return "Unknwon tool called"
            else:
                result = TOOLS[tool_name](**tool_arguments)

            print("Tool result received.")
            print(result)
        
            messages.append({
                "role": "tool",
                "tool_call_id": tool.id,
                "content": result
            })


msg = ask_llm("what weather in tokyo compare to london")
print(msg)