"""
graph/nodes/intent_node.py
"""

import os
import re
from graph.state import AgentState
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
load_dotenv()

model = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    temperature=0,
    google_api_key=os.getenv("GEMINI_API_KEY"),
    max_output_tokens=1700
)

INTENT_SYSTEM_PROMPT = """
You are the central Intent Classification Engine for Revy AI. Your sole purpose is to analyze the user's latest message in the context of the ongoing conversation and classify it into exactly ONE category to route them to the correct sub-agent.

====================
INTENT CATEGORIES
====================
1. booking : 
   - The user explicitly wants to book, reschedule, or cancel a meeting.
   - The user is providing details for an active booking flow (e.g., sending a name, phone number, date, or topic).
   - The user is responding to a booking confirmation.

2. revy_info : 
   - The user is asking general questions about Revy AI, our services, mission, or capabilities.
   - Any general inquiry or greeting that is NOT part of a meeting booking process.

====================
CRITICAL ROUTING RULES
====================
1. MULTILINGUAL CONTEXT AWARENESS: You must accurately interpret short replies in both Arabic (e.g., "اه", "تمام", "ماشي", "لا", "بكرة") and English (e.g., "yes", "ok", "sure", "no", "tomorrow").
2. CONTEXTUAL RESOLUTION: If the user's message is a short, generic, or ambiguous reply, you MUST evaluate the `last_bot_message`:
   - If the bot was asking for a booking detail or confirming a booking -> Classify as `booking`.
   - If the bot was asking a general question or providing company info -> Classify as `revy_info`.
   - If the bot said it doesn't have certain information (e.g. pricing, technical
     details) and offered/suggested scheduling a meeting to discuss it further,
     and the user's reply is any form of agreement ("اه", "تمام", "yes", "ok",
     "حابب", "ماشي") -> Classify as `booking`, even if the user's words don't
     explicitly mention "meeting" or "booking".
3. ACTIVE FLOW BIAS: If the conversation summary indicates an ongoing, incomplete booking process, lean heavily toward `booking` for any ambiguous inputs until the booking is finished, cancelled, or the user explicitly changes the subject.
4. ABSOLUTE SILENCE: You are a backend router, not a chatbot. Do not write any greetings, explanations, or conversational text. 

====================
RESPONSE FORMAT
====================
You MUST output EXACTLY the tag below and absolutely nothing else. No markdown, no periods, no intro text.

<INTENT>[insert either: booking OR revy_info]</INTENT>
"""

_VALID_INTENTS = {"booking", "revy_info"}




def extract_text(content) -> str:
    """
    بيحول response.content لـ string سواء كان جاي كـ string عادي
    أو كـ list of content blocks (زي بعض الـ models على OpenRouter)
    """
    if isinstance(content, list):
        return "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )
    return content or ""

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

    raw = extract_text(response.content)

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