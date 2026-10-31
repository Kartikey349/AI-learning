from langgraph.graph import StateGraph, START, END
import os
from dotenv import load_dotenv
from groq import Groq
from typing import TypedDict,Literal
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

class AgentState(TypedDict):
    topic: str
    research: str
    analysis: str
    report: str
    human_decision: Literal["approve", "revise"]
    human_feedback: str
    revision_count: int

def ask_llm(system_prompt: str, user_prompt: str) -> str:
    response = client.chat.completions.create(model=model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                        ],
                        temperature=0.3            
                )

    return response.choices[0].message.content or ""

def researcher(state: AgentState):
    print("\n🔍 Researcher Agent is working...")
    topic = state["topic"]

    result = ask_llm(
        system_prompt=(
            "You are a research agent. Gather relevant background "
            "knowledge, key facts, examples, benefits, and challenges. "
            "Clearly flag uncertainty. Do not invent sources or citations."
            "only 200 words"
        ),
        user_prompt=f"Research this topic:\n{state['topic']}",
    )

    return {
        "research": result
    }

def analyst(state: AgentState):
    print("\n🧠 Analyst Agent is working...")

    result = ask_llm(
        system_prompt=(
            "You are an analytical agent. Evaluate the research, "
            "identify important insights, tradeoffs, implications, "
            "and limitations. Do not blindly accept unsupported claims."
            "ONly 200 words"
        ),
        user_prompt=(
            f"Topic: {state['topic']}\n\n"
            f"Research findings:\n{state['research']}"
        ),
    )

    return {"analysis": result}

def writer(state: AgentState):
    print("\n✍️ Writer Agent is working...")

    result = ask_llm(
        system_prompt=(
            "You are a professional report writer. "
            "Write a clear report of approximately 200 words. "
            "When human feedback is provided, revise the previous "
            "report to address it. Do not invent facts."
        ),
        user_prompt=(
            f"Topic: {state['topic']}\n\n"
            f"Research:\n{state['research']}\n\n"
            f"Analysis:\n{state['analysis']}\n\n"
            f"Previous report:\n{state['report']}\n\n"
            f"Human feedback:\n{state['human_feedback']}\n\n"
            "Generate the initial report or revise the previous one."
        ),
    )

    return {"report": result}

def human_approval(state: AgentState):
    decision = interrupt({
        "message": "Review the generated report.",
        "report": state["report"],
        "options": ["approve", "revise"],
    })

    choice = decision["decision"]

    return {
        "human_decision": choice,
        "human_feedback": decision.get("feedback", ""),
        "revision_count": (
            state["revision_count"] + 1
            if choice == "revise"
            else state["revision_count"]
        ),
    }

def route_after_human(state:AgentState):
    if state["human_decision"] == "approve":
        return "end"
    if state["revision_count"] >= 3:
        return "end"

    return "writer"


graph = StateGraph(AgentState)

graph.add_node("researcher", researcher)
graph.add_node("analyst", analyst)
graph.add_node("writer", writer)
graph.add_node("human_approval", human_approval)

graph.add_edge(START, "researcher")
graph.add_edge("researcher", "analyst")
graph.add_edge("analyst", "writer")
graph.add_edge("writer", "human_approval")

graph.add_conditional_edges(
    "human_approval",
    route_after_human,
    {
        "end": END,
        "writer": "writer"
    }
)

checkpointer = InMemorySaver()
app = graph.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    topic = input("Enter a research topic: ")

    config = {
        "configurable": {"thread_id": "research-session-1"}
    }

    initial_state = {
        "topic": topic,
        "research": "",
        "analysis": "",
        "report": "",
        "human_decision": "revise",
        "human_feedback": "",
        "revision_count": 0,
    }

    result = app.invoke(initial_state, config=config)

    while "__interrupt__" in result:
        request = result["__interrupt__"][0].value

        print("\n--- HUMAN REVIEW REQUIRED ---")
        print("\nReport:\n", request["report"])

        decision = input(
            "\nType 'approve' or 'revise': "
        ).strip().lower()

        if decision not in ("approve", "revise"):
            print("Invalid decision. Please try again.")
            continue

        feedback = ""
        if decision == "revise":
            feedback = input("What should be improved? ")

        result = app.invoke(
            Command(
                resume={
                    "decision": decision,
                    "feedback": feedback,
                }
            ),
            config=config,
        )

    print("\n--- FINAL REPORT ---")
    print(result["report"])