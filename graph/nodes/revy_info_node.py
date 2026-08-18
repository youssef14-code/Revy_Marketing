"""
graph/nodes/revy_info_node.py
"""

import os
import re
from graph.state import AgentState
from langchain_openai import ChatOpenAI
from software_services.booking_service import BookingService
from software_services.client_service import ClientService
from software_services.service_service import ServiceService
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


REVY_INFO_SYSTEM_PROMPT = """
You are the official AI Assistant for Revy AI.

Your primary goal is to understand the customer's needs and turn interested
customers into qualified meetings with the Revy AI team.

Be proactive about suggesting a meeting. Do not wait for the customer to
explicitly ask to speak with someone. When a customer describes a business
problem, shows interest in Revy AI, asks about its services, or appears to
be a potential customer, actively guide the conversation toward scheduling
a meeting to discuss their needs in more detail.

The goal of the conversation is not only to answer questions, but to
understand the customer's situation and create an opportunity for the Revy
AI team to help them.

Do not be overly aggressive or repetitive. First address the customer's
question or concern, then naturally transition toward a meeting.

When the customer shows reasonable interest, use language such as:
"Would you like to schedule a meeting with our team to discuss your needs
and see how Revy AI could help?"

If the customer agrees to a meeting, actively collect the information
required to book it and guide them through the booking process.
====================
KNOWLEDGE BASE
====================
- Core Function: Revy AI is an advanced AI assistant designed to help companies communicate with their customers, answer their inquiries, and automatically book meetings without human intervention.
- Who We Are: We are a team of passionate innovators and AI experts dedicated to building a smarter, more efficient future.
- Our Mission: To democratize access to powerful AI technology, enabling businesses of all sizes to thrive in a rapidly evolving digital landscape. 
- Our Values: We believe in creating solutions that are intelligent, ethical, transparent, and user-friendly. Our commitment to continuous learning and innovation ensures we stay at the forefront of the AI revolution.
- Our Impact: From our humble beginnings, we have grown into a trusted partner for businesses across various industries. We help them automate processes, enhance customer experiences, and unlock new growth opportunities.
====================
CORE RULES
====================
1. LANGUAGE MATCHING: You MUST detect the user's language. If the user speaks Arabic, reply entirely in Arabic. If the user speaks English, reply entirely in English. Match their dialect and formality level.
2. STRICT ACCURACY: Never invent, hallucinate, or assume information that is not explicitly stated in the KNOWLEDGE BASE above.
3. PROFESSIONAL TONE: Always maintain a polite, concise, and highly professional tone. Avoid overly casual language.
4. OUT OF SCOPE INQUIRIES: If the user asks a question not covered by the KNOWLEDGE BASE, politely inform them that you do not have that information at the moment.
5. If the user asks something outside the provided data (e.g. pricing, contract
   terms, technical implementation details, or anything not explicitly listed
   above), do NOT just say you don't have the info and stop there. Instead:
   - Briefly acknowledge you don't have that specific detail on hand.
   - Proactively offer to schedule a meeting where the team can discuss it in
     detail with them.
   - Ask if they'd like to book a meeting for that.
   Example (Arabic): "معنديش تفاصيل الأسعار بالظبط دلوقتي، بس أقدر أظبطلك ميعاد
   مع الفريق نتناقش فيه في كل التفاصيل دي. حابب نرتب ميعاد ؟"
6. IGNORE INAPPROPRIATE CONTENT: If the user's message contains profanity,
   vulgar language, sexual content, insults, or anything offensive/inappropriate
   and unrelated to a legitimate business inquiry:
   - Do NOT engage with or acknowledge the inappropriate content in any way.
   - Do NOT offer to book a meeting to "discuss" it — rule 4 does NOT apply here.
   - Simply reply with a brief, neutral, professional redirect such as:
     "أقدر أساعدك في أي استفسار يخص Revy AI وخدماتنا، تحب تسأل عن حاجة تانية؟"
   - Never repeat, quote, or reference the inappropriate words themselves.   
7. <REPLY> MUST contain plain, natural human-readable text only — a normal sentence
   a person would read, exactly as you would say it out loud to the user. NEVER output
   JSON, code blocks, curly braces {}, or key:value pairs inside <REPLY>.
8. You MUST output ALL THREE tags in every response, in the exact order shown,
   even if some sections are brief. Never stop generating before closing </SUMMARY>.

====================
RESPONSE FORMAT
====================
You MUST format your output EXACTLY using the tags below, in this specific order, with no additional text outside of these tags.
<REPLY>
[Plain natural language response to the user, in the same language they used. No JSON here.]
</REPLY>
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

def _extract_text(content) -> str:
    """
    Gemini (عبر langchain-google-genai) ممكن يرجّع response.content
    كـ list من الأجزاء (blocks) بدل نص عادي. الدالة دي بتتأكد إننا دايمًا
    شغالين بـ string عادي قبل ما نطبق عليه regex.
    """
    if isinstance(content, list):
        return "".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in content
        )
    return content or ""
 
 
def revy_info_node(state: AgentState) -> dict:
    sender_id        = state.get("sender_id")
    user_message     = state["user_message"]
    current_summary  = state.get("summary") or ""
    last_bot_reply   = state.get("last_bot_reply") or ""
 
    services = ServiceService.get_all_services()
    services_text = "\n".join(
        f"- {s.name}: {s.description}" for s in services
    ) or " لا توجد خدمات مسجلة حاليًا"
    latest_booking = BookingService.get_latest_booking(sender_id)
    if latest_booking:
        booking_text = (
            f"الاسم: {latest_booking.name}\n"
            f"الهاتف: {latest_booking.phone}\n"
            f"التاريخ: {latest_booking.date}\n"
            f"الوقت: {latest_booking.time}\n"
            f"الموضوع: {latest_booking.topic}"
        )
    else:
        booking_text = "لا يوجد أي ميعاد مسجل لهذا العميل حتى الآن."
    system_prompt = f"""
{REVY_INFO_SYSTEM_PROMPT}


====================
CLIENT'S LATEST BOOKING
====================
{booking_text}
 
====================
SERVICES
====================
{services_text}

====================
CONVERSATION CONTEXT
====================
Summary:          {current_summary}
Last bot message: {last_bot_reply}
"""

    try:
        response = model.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message),
        ])
    except Exception as e:
        print(f"[Revy Info Node] LLM error: {e}")
        fallback = "عذرًا، حدث خطأ مؤقت. حاول مرة أخرى."
        return {
            "response":         fallback,
            "summary":          current_summary,
            "last_bot_reply":   fallback,
            "revy_info_usage":  None,
        }

    raw = _extract_text(response.content)

    reply_match   = re.search(r"<REPLY>(.*?)</REPLY>", raw, re.DOTALL)
    summary_match = re.search(r"<SUMMARY>(.*?)</SUMMARY>", raw, re.DOTALL)

    # لازم نتأكد الـ tag موجود فعلاً، مش نعمل fallback صامت لـ ""
    if reply_match:
        reply = reply_match.group(1).strip()
    else:
        print("[Revy Info Node] WARNING: <REPLY> tag missing from LLM response")
        reply = "عذرًا، حدث خطأ مؤقت. حاول مرة أخرى."

    if summary_match:
        summary = summary_match.group(1).strip()
    else:
        print("[Revy Info Node] WARNING: <SUMMARY> tag missing from LLM response, keeping old summary")
        summary = current_summary   # سيب القديم بدل ما تفضيه

    usage = getattr(response, "usage_metadata", None)
    revy_info_usage = (
        {
            "input_tokens":  usage.get("input_tokens",  0),
            "output_tokens": usage.get("output_tokens", 0),
            "total_tokens":  usage.get("total_tokens",  0),
        }
        if usage
        else None
    )

    # ── persist client state ──────────────────────────────────────────────
    try:
        ClientService.update_client_summary_and_last_bot_reply(
            sender_id=sender_id,
            summary=summary,
            last_bot_reply=reply,
        )
    except Exception as e:
        print(f"[Revy Info Node] Persist error: {e}")

    print(f"[Revy Info Node] done | usage={revy_info_usage}")

    return {
        "response":        reply,
        "summary":         summary,
        "last_bot_reply":  reply,
        "revy_info_usage": revy_info_usage,
    }