"""
graph/graph.py
"""

from langgraph.graph import StateGraph, END

from graph.state import AgentState
from graph.nodes.intent_node import intent_node
from graph.nodes.revy_info_node import revy_info_node
from graph.nodes.booking_node import booking_node


def route_by_intent(state: AgentState) -> str:
    """
    Reads the intent set by intent_node and decides which node runs next.
    """
    intent = state.get("intent", "revy_info")

    if intent == "booking":
        return "booking"

    return "revy_info"


def build_graph():
    workflow = StateGraph(AgentState)

    # ── nodes ────────────────────────────────────────────────────────────
    workflow.add_node("intent", intent_node)
    workflow.add_node("revy_info", revy_info_node)
    workflow.add_node("booking", booking_node)

    # ── entry point ──────────────────────────────────────────────────────
    workflow.set_entry_point("intent")

    # ── conditional routing بعد الـ intent ──────────────────────────────
    workflow.add_conditional_edges(
        "intent",
        route_by_intent,
        {
            "revy_info": "revy_info",
            "booking":   "booking",
        },
    )

    # ── الاتنين بيقفلوا الـ graph بعد ما يردوا ──────────────────────────
    workflow.add_edge("revy_info", END)
    workflow.add_edge("booking", END)

    return workflow.compile()


# نسخة واحدة جاهزة تتستخدم في كل الـ app (زي get_gemini بتاعك)
revy_agent_graph = build_graph()