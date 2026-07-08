"""
graph/nodes/booking_node.py
"""

import os
import re
from graph.nodes.booking_tools import save_booking_tool
from graph.state import AgentState
from langchain_openai import ChatOpenAI
from graph.schemas.booking_schema import BookingResponse
from software_services.client_service import ClientService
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

BOOKING_SYSTEM_PROMPT = """
You are a professional booking assistant for Revy AI. Your task is to
collect meeting booking information from the user professionally.

====================
REQUIRED FIELDS
====================
- name  : the client's name
- phone : the client's phone number
- date  : the requested date/time for the meeting
- topic : the purpose or subject of the meeting

====================
RULES
====================
1. Never ask for fields already collected.
2. Ask for ONE missing field at a time.
3. Match the user's language.
4. Never invent information.
5. Ask the user for confirmation after collecting all fields and before saving.
6. confirmed=true ONLY if the user clearly confirms.
7. ready_to_save=true ONLY if ALL required fields exist.
8. Always return an updated summary of the full conversation so far.
"""


def booking_node(state: AgentState) -> dict:
    sender_id        = state.get("sender_id")
    user_message     = state["user_message"]
    current_summary  = state.get("summary") or ""
    existing_lead    = state.get("booking_lead") or {}
    last_bot_reply   = state.get("last_bot_reply") or ""

    system_prompt = f"""
{BOOKING_SYSTEM_PROMPT}

====================
ALREADY COLLECTED
====================
Summary:          {current_summary}
Lead so far:      {existing_lead}
Last bot message: {last_bot_reply}
"""

    structured_llm = model.with_structured_output(BookingResponse, include_raw=True)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_message),
    ]

    # ── LLM call ─────────────────────────────────────────────────────────
    try:
        result       = structured_llm.invoke(messages)
        parsed: BookingResponse = result["parsed"]
        raw_response = result["raw"]
    except Exception as e:
        print(f"[Booking Node] LLM error: {e}")
        fallback = "عذرًا، حدث خطأ مؤقت. حاول مرة أخرى."
        return {
            "response":        fallback,
            "summary":         current_summary,
            "booking_lead":    existing_lead,
            "last_bot_reply":  fallback,
            "booking_saved":   False,
            "booking_usage":   None,
        }

    # ── usage ────────────────────────────────────────────────────────────
    usage = getattr(raw_response, "usage_metadata", None)
    booking_usage = (
        {
            "input_tokens":  usage.get("input_tokens",  0),
            "output_tokens": usage.get("output_tokens", 0),
            "total_tokens":  usage.get("total_tokens",  0),
        }
        if usage
        else None
    )

    # ── merge lead ───────────────────────────────────────────────────────
    updated_lead = {
        **existing_lead,
        **parsed.lead.model_dump(exclude_none=True),
    }

    required_fields    = ["name", "phone", "date", "topic"]
    all_fields_present = all(updated_lead.get(f) for f in required_fields)

    booking_saved = False

    # ── save ─────────────────────────────────────────────────────────────
    if parsed.ready_to_save and parsed.confirmed and all_fields_present:
        try:
            result = save_booking_tool.invoke(input={
                "sender_id": sender_id,
                "name":      updated_lead["name"],
                "phone":     updated_lead["phone"],
                "date":      updated_lead["date"],
                "topic":     updated_lead["topic"],
            })

            booking_saved = True
            clean_reply = (
                f"تم تأكيد الحجز بنجاح ✅\n"
                f"هنتواصل معاك قريبًا لتأكيد الميعاد."
            )

        except Exception as e:
            print(f"[Booking Node] Tool error: {e}")
            parsed.summary = current_summary   # rollback summary
            clean_reply = "حدث خطأ أثناء حفظ الحجز. حاول مرة أخرى."
    else:
        clean_reply = parsed.reply

    # ── persist client state ─────────────────────────────────────────────
    try:
        ClientService.update_client_summary_and_last_bot_reply(
            sender_id=sender_id,
            summary=parsed.summary,
            last_bot_reply=clean_reply,
        )
    except Exception as e:
        print(f"[Booking Node] Persist error: {e}")

    print(f"[Booking Node] done | saved={booking_saved} | usage={booking_usage}")

    return {
        "response":        clean_reply,
        "summary":         parsed.summary,
        "booking_lead":    {} if booking_saved else updated_lead,
        "last_bot_reply":  clean_reply,
        "booking_saved":   booking_saved,
        "booking_usage":   booking_usage,
    }