from typing import TypedDict

from langchain_ollama import ChatOllama
from langgraph.graph import END, StateGraph


class State(TypedDict):
    question: str
    answer: str

llm = ChatOllama(model="qwen2.5:7b", temperature=0)

async def ask_llm(state: State) -> State:
    response = await llm.ainvoke(state["question"])   # ← await
    return {"answer": response.content}

def build_graph():
    graph = StateGraph(State)
    graph.add_node("ask_llm", ask_llm)
    graph.set_entry_point("ask_llm")
    graph.add_edge("ask_llm", END)
    return graph.compile()
