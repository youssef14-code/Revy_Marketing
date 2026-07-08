"""
graph/nodes/intent_node.py
"""

import os
import re
from graph.state import AgentState
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from dotenv import load_dotenv

load_dotenv()

model = ChatOpenAI(
    model="google/gemini-2.5-flash-lite-preview-09-2025",
    temperature=0,
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    max_tokens=1700
)

INTENT_SYSTEM_PROMPT = """
You are an expert intent recognition agent for Revy AI. Your job is to classify the user's latest message into exactly ONE category.

====================
CATEGORIES
====================
- booking    : User wants to book a meeting, reschedule, cancel, OR is providing answers to booking questions (name, phone, date, topic, confirmation).
- revy_info  : User is asking general questions about Revy AI, its services, pricing, or any general inquiry that is not related to booking a meeting.

====================
CRITICAL ROUTING RULES (ORDER OF PRIORITY)
====================
1. CONTEXT AWARENESS FOR SHORT REPLIES:
   If the user's message is a short confirmation or generic reply (e.g., "اه", "تمام", "ok", "yes", "لا") or similar:
   - If the last_bot_message was asking for a booking detail or confirmation -> classify as 'booking'.

2. FLOW BIAS:
   If the message is ambiguous but the conversation summary shows an active uncompleted booking flow, lean toward 'booking'.

You MUST end every reply with this exact tag — no exceptions:
<INTENT>[one of: booking | revy_info]</INTENT>
"""

_VALID_INTENTS = {"booking", "revy_info"}


def intent_node(state: AgentState) -> dict:

    current_summary  = state.get("summary") or ""
    last_bot_reply   = state.get("last_bot_reply") or ""
    user_message     = state["user_message"]

    user_prompt = (
        f"Conversation summary:\n{current_summary}\n\n"
        f"Last bot message: {last_bot_reply}\n"
        f"User message: {user_message}"
    )


    try:
        response = model.invoke([
            SystemMessage(content=INTENT_SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ])

    except Exception as e:
        print(f"[Intent Node] LLM error: {e}")
        return {
            "intent":       "revy_info",
            "intent_usage": None,
        }

    raw = response.content or ""

    match  = re.search(r"<INTENT>(.*?)</INTENT>", raw, re.DOTALL)
    intent = match.group(1).strip().lower() if match else "revy_info"

    if intent not in _VALID_INTENTS:
        print(f"[Intent Node] WARNING: unrecognised intent '{intent}', defaulting to revy_info")
        intent = "revy_info"

    usage = getattr(response, "usage_metadata", None)
    intent_usage = (
        {
            "input_tokens":  usage.get("input_tokens",  0),
            "output_tokens": usage.get("output_tokens", 0),
            "total_tokens":  usage.get("total_tokens",  0),
        }
        if usage
        else None
    )

    print(f"[Intent Node] intent={intent}")

    return {
        "intent":       intent,
        "intent_usage": intent_usage,
    }