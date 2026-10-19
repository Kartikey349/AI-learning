import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")

class ResumeAnalysis(BaseModel):
    candidate_name: str
    skills: list[str]
    score: int = Field(ge=0, le=100)

# prompt = ChatPromptTemplate.from_messages([
#     ("system", "You are a {role}, Explain thhings simply."),
#     ("human", "{question}")
# ])

# messages = prompt.invoke({
#     "role": "Python tutor",
#     "question": "what is an api?"
# })

# prompt = ChatPromptTemplate.from_messages([
#     ("system", "You a expert resume analyser"),
#     ("human", "analyse this resume: {resume}")
# ])


model = ChatGroq(
    model= "openai/gpt-oss-120b",
    api_key = groq_api_key,
)

# structured_model = model.with_structured_output(ResumeAnalysis)

# chain = prompt | structured_model

# response = chain.invoke({
#     "role": "Python tutor",
#     "question": "What is an API?",
# })

# result = chain.invoke({
#     "resume": """
#         Candidate: Rahul
#         Skills: Python, FastAPI, SQL
#         Give a sample evaluation score.
#     """
# })
# print(result.candidate_name)
# print(result.skills)
# print(result.score)


"""Tool calling"""

# from langchain_core.tools import tool

# @tool
# def multiply(a: int, b: int)-> int:
#     """Multiply two numbers."""
#     return a * b

# model_with_tools = model.bind_tools([multiply])

# response = model_with_tools.invoke(
#     "What is 12 multiplied by 8? Use the multiply tool."
# )

# print(response.tool_calls)




