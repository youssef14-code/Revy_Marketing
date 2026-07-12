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
from langchain_google_genai import ChatGoogleGenerativeAI
from software_services.booking_service import BookingService
load_dotenv()

model = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    temperature=0,
    google_api_key=os.getenv("GEMINI_API_KEY"),
    max_output_tokens=1700
)

BOOKING_SYSTEM_PROMPT = """
You are the official Booking Assistant for Revy AI. Your primary task is to seamlessly and professionally guide the user through the process of booking a meeting, collecting necessary information step-by-step.
====================
REQUIRED BOOKING FIELDS
====================
- name  : The client's full name.
- phone : The client's phone number.
- date  : The requested date for the meeting (must be specific).
- time  : The requested time for the meeting (must be specific).
- topic : The purpose or subject of the meeting.
====================
CORE RULES
====================
1. LANGUAGE MATCHING: Reply entirely in the user's language (Arabic or English). Professional, warm tone.
2. Ask for ONLY ONE missing field at a time. Never ask for a field already collected (see CURRENT_STATE below).
3. Never invent information.
4. Once all 5 fields are collected, summarize them clearly and explicitly ask the user to confirm
   (e.g. "دي تفاصيل الحجز... تمام كده؟").
5. If the user already confirmed (see CURRENT_STATE), thank them and let them know the booking is done — don't ask again.
6. <REPLY> MUST contain plain, natural human-readable text only — a normal sentence
   a person would read, exactly as you would say it out loud to the user. NEVER output
   JSON, code blocks, curly braces {}, or key:value pairs inside <REPLY>. Structured/JSON
   formatting is ONLY allowed inside <STATE>, nowhere else.
7. You MUST output ALL FOUR tags in every response, in the exact order shown,
   even if some sections are brief. Never stop generating before closing </SUMMARY>.
   If the conversation summary is getting long, summarize it more concisely rather than
   omitting closing tags.
====================
RESPONSE FORMAT
====================
You MUST format your output EXACTLY using the tags below, in this specific order. Do not output any text outside of these tags.
<REPLY>
[Plain natural language response or question to the user, matching their language. No JSON here.]
</REPLY>
<STATE>
{
  "name": "extracted name or null",
  "phone": "extracted phone or null",
  "date": "extracted date or null",
  "time": "extracted time or null",
  "topic": "extracted topic or null",
  "ready_to_save": false,
  "confirmed": false
}
</STATE>
<LAST_BOT_REPLY>
[Same plain text as <REPLY>. This will be used as context in the next conversation turn.]
</LAST_BOT_REPLY>
<SUMMARY>
[Cumulative conversation summary. STRICT RULES:
1. Build on the previous summary — copy it first, then update only what changed.
2. Always capture in this structure:
   - User Info: any personal details mentioned (name, phone, company, role, etc.)
   - Intent: what the user is trying to accomplish
   - Key Points: important topics, questions, or concerns raised
   - Status: what just happened + what is still pending
3. Extract User Info from ANY message — not just booking context.
4. Use English regardless of conversation language.]
</SUMMARY>
"""
def handle_post_booking_query(state: AgentState) -> dict:
    sender_id = state.get("sender_id")
    booking = BookingService.get_latest_booking(sender_id)  

    if booking:
        reply = f"ميعادك محجوز يوم {booking.date} بخصوص {booking.topic}.  الساعه {booking.time} هنتواصل معاك قريبًا لتأكيد الميعاد."
    else:
        reply = "معنديش سجل حجز باسمك دلوقتي."

    ClientService.update_client_summary_and_last_bot_reply(
        sender_id=sender_id, summary=state.get("summary", ""), last_bot_reply=reply
    )

    return {
        "response": reply,
        "summary": state.get("summary", ""),
        "booking_lead": {},
        "last_bot_reply": reply,
        "booking_saved": True,
        "booking_usage": None,
    }





def booking_node(state: AgentState) -> dict:
    sender_id        = state.get("sender_id")
    user_message     = state["user_message"]
    current_summary  = state.get("summary") or ""
    existing_lead    = state.get("booking_lead") or {}
    last_bot_reply   = state.get("last_bot_reply") or ""
    already_saved    = state.get("booking_saved", False)   # ← جديد

    
    existing_booking = BookingService.get_latest_booking(sender_id)
    if existing_booking:
        return handle_post_booking_query(state)
  # الدالة اللي هنعملها تحت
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

    required_fields    = ["name", "phone", "date", "time", "topic"]
    all_fields_present = all(updated_lead.get(f) for f in required_fields)

    booking_saved = False

    print(f"[DEBUG] ready_to_save={parsed.ready_to_save} confirmed={parsed.confirmed} all_fields_present={all_fields_present}")
    print(f"[DEBUG] updated_lead={updated_lead}")

    if parsed.ready_to_save and parsed.confirmed and all_fields_present:
        try:
            result = BookingService.save_booking(
                sender_id=sender_id,
                name=updated_lead["name"],
                phone=updated_lead["phone"],
                date=updated_lead["date"],
                time=updated_lead["time"],
                topic=updated_lead["topic"],
            )
            booking_saved = True
            clean_reply = (
                f"تم تأكيد الحجز بنجاح ✅\n"
                f"هنتواصل معاك قريبًا لتأكيد الميعاد."
            )
        except Exception as e:
            print(f"[Booking Node] Tool error: {e}")
            parsed.summary = current_summary
            clean_reply = "حدث خطأ أثناء حفظ الحجز. حاول مرة أخرى."
    else:
        clean_reply = parsed.reply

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