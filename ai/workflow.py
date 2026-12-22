from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from ai.agents import evidence_agent, investigation_agent, verification_agent


class State(TypedDict, total=False):
    question: str
    index_dir: str
    allow_llm: bool
    evidence: dict
    documents: list
    candidates: list
    result: dict
    events: list


graph = StateGraph(State)
graph.add_node("evidence_agent", evidence_agent)
graph.add_node("investigation", investigation_agent)
graph.add_node("verification", verification_agent)
graph.add_edge(START, "evidence_agent")
graph.add_edge("evidence_agent", "investigation")
graph.add_edge("investigation", "verification")
graph.add_edge("verification", END)
workflow = graph.compile()


def investigate(question, index_dir=None, allow_llm=True):
    if not question.strip() or len(question) > 1000:
        raise ValueError("Enter a question of 1–1000 characters")
    return workflow.invoke(
        dict(question=question, index_dir=index_dir, allow_llm=allow_llm, events=[])
    )
