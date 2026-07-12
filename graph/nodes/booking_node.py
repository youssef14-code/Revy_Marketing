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
- topic : the purpose or subject of the meeting

====================
HANDLING AN EXISTING BOOKING (see EXISTING_BOOKING section below) — ACTION FIELD
====================
If an EXISTING_BOOKING is present, you MUST set the `action` field in your
response to one of: "new", "reschedule", "info_only", based on the user's
latest message:

1. action = "info_only" — The user is just ASKING about their current booking
   (e.g. "ايه الموعد؟", "الساعة كام؟", "امتى الموعد؟"). Simply answer using the
   EXISTING_BOOKING details in <REPLY>. Set confirmed=false, ready_to_save=false.

2. action = "reschedule" — The user wants to CHANGE / RESCHEDULE their existing
   meeting (e.g. "عايز أغير الموعد", "ممكن نأجله لـ..", "غير الميعاد لـ..").
   You may reuse name/phone from EXISTING_BOOKING if the user doesn't repeat
   them, but always collect the NEW date/time/topic for this request. Proceed
   like a normal booking flow (ask for missing fields, confirm, then set
   ready_to_save=true once confirmed). This will UPDATE the existing booking
   in place — it will NOT create a separate new booking.

3. action = "new" — The user explicitly wants to book an ADDITIONAL, separate
   meeting (not a change to the existing one). This creates a new booking
   record alongside the existing one.

4. If ambiguous, ask the user directly whether they want to know about their
   current booking, change it, or book a completely separate new one. Do not
   guess — default to asking rather than silently picking "reschedule" or "new".


====================
CORE RULES
====================
1. LANGUAGE MATCHING: Reply entirely in the user's language (Arabic or English). Professional, warm tone.
2. Ask for ONLY ONE missing field at a time. Never ask for a field already collected (see CURRENT_STATE below).
3. Never invent information.
4. Once all 5 fields are collected, summarize them clearly and explicitly ask the user to confirm
   (e.g. "دي تفاصيل الموعد... تمام كده؟").
5. If the user already confirmed (see CURRENT_STATE), thank them and let them know the booking is done — don't ask again.
6. <REPLY> MUST contain plain, natural human-readable text only — a normal sentence
   a person would read, exactly as you would say it out loud to the user. NEVER output
   JSON, code blocks, curly braces {}, or key:value pairs inside <REPLY>. Structured/JSON
   formatting is ONLY allowed inside <STATE>, nowhere else.
7. You MUST output ALL FOUR tags in every response, in the exact order shown,
   even if some sections are brief. Never stop generating before closing </SUMMARY>.
   If the conversation summary is getting long, summarize it more concisely rather than
   omitting closing tags.
8. TOPIC INFERENCE (IMPORTANT): For the `topic` field specifically, do NOT default to asking the user "what's the meeting about?". First, try to
   infer the topic yourself from the conversation summary/context — e.g. if the user was asking about pricing, integration details, or a specific
   service before agreeing to book, then the topic is clearly that subject (e.g. "مناقشة الأسعار" / "استفسار عن خدمة X"). Fill the `topic` field with
   that inferred value automatically without asking the user to state it explicitly. Only ask the user directly about the topic if the conversation
   truly gives no hint at all about why they want to meet — many users won't know how to phrase a "topic" if asked directly, so context should always be tried first.  
9. Ask for ONE missing field at a time (name, phone, date, time — topic is handled per rule 8 above).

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
  "action": "new | reschedule | info_only",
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
        reply = f"ميعادك متسجل يوم {booking.date} بخصوص {booking.topic}.  الساعه {booking.time} هنتواصل معاك قريبًا لتأكيد الميعاد."
    else:
        reply = "معنديش سجل ميعاد باسمك دلوقتي."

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
        existing_booking_text = (
            f"الاسم: {existing_booking.name}\n"
            f"الهاتف: {existing_booking.phone}\n"
            f"التاريخ: {existing_booking.date}\n"
            f"الوقت: {existing_booking.time}\n"
            f"الموضوع: {existing_booking.topic}"
        )
    else:
        existing_booking_text = "لا يوجد أي موعد مسجل لهذا العميل حتى الآن."
  # الدالة اللي هنعملها تحت
    system_prompt = f"""
{BOOKING_SYSTEM_PROMPT}

====================
EXISTING_BOOKING
====================
{existing_booking_text}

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
            if parsed.action == "reschedule" and existing_booking:
               result = BookingService.update_booking(
                   booking_id=existing_booking.id,
                   name=updated_lead["name"],
                   phone=updated_lead["phone"],
                   date=updated_lead["date"],
                   time=updated_lead["time"],
                   topic=updated_lead["topic"],
               )
            else:
                # action == "new" (أو مفيش existing_booking أصلًا) → صف جديد
                result = BookingService.save_booking(
                    sender_id=sender_id,
                    name=updated_lead["name"],
                    phone=updated_lead["phone"],
                    date=updated_lead["date"],
                    time=updated_lead["time"],
                    topic=updated_lead["topic"],
                )
                
            clean_reply = (
                f"تم تأكيد الموعد بنجاح ✅\n"
                f"هنتواصل معاك قريبًا لتأكيد الميعاد."
            )

            booking_saved = True
        except Exception as e:
            print(f"[Booking Node] Tool error: {e}")
            parsed.summary = current_summary
            clean_reply = "حدث خطأ أثناء حفظ الموعد. حاول مرة أخرى."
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