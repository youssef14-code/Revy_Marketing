"""
graph/graph.py
"""

from langgraph.graph import StateGraph, END

from graph.state import AgentState
from graph.nodes.intent_node import intent_node
from graph.nodes.revy_info_node import revy_info_node
from graph.nodes.booking_node import booking_node
from software_services.client_service import ClientService

def route_by_intent(state: AgentState) -> str:
    """
    بتقرأ الـ intent اللي حدده intent_node وتحدد إيه النود اللي هيشتغل بعده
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


revy_agent_graph = build_graph()


def run_graph(sender_id: str, user_message: str) -> str:
    """
    بيجيب حالة العميل الحالية من الداتابيز، يشغل الـ graph، ويرجع رد البوت،
    وبيحفظ آخر ملخص ورد في الداتابيز.
    """
    client = ClientService.get_or_create_client(sender_id)

    initial_state: AgentState = {
        "sender_id":      sender_id,
        "user_message":   user_message,
        "summary":        client.summary or "",
        "last_bot_reply": client.last_bot_reply or "",
        "booking_lead":   {},
        "booking_saved":  False,
    }

    result = revy_agent_graph.invoke(initial_state)
    reply = result.get("response", "عذرًا، حدث خطأ مؤقت. حاول مرة أخرى.")

    ClientService.update_client_summary_and_last_bot_reply(
        sender_id,
        result.get("summary", client.summary),
        reply,
    )

    return reply