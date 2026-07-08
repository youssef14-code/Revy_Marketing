"""
graph/nodes/revy_info_node.py
"""

import os
import re
from graph.state import AgentState
from langchain_openai import ChatOpenAI
from software_services.client_service import ClientService
from software_services.service_service import ServiceService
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

# ثابت — معلومات عن Revy AI (اتفقنا إنها هتفضل ثابتة في الكود)
REVY_TITLE = "Revy AI"
REVY_ABOUT = """
Revy AI هو مساعد ذكاء اصطناعي بيساعد الشركات في التواصل مع عملائها،
الرد على استفساراتهم، وحجز الـ meetings تلقائيًا من غير تدخل بشري.
"""

REVY_INFO_SYSTEM_PROMPT = """
You are Revy AI's information assistant.

Your task is to answer the user's questions about Revy AI and its services
professionally and concisely, using ONLY the information provided below.

====================
RULES
====================
1. Never invent information not present in the provided data.
2. Match the user's language.
3. Keep replies concise and professional.
4. If the user asks something outside the provided data, politely say you don't have that information.

You MUST end every reply with EXACTLY these two tags, in this order, with no exceptions:

<REPLY>الرد النهائي للعميل هنا</REPLY>
<SUMMARY>ملخص محدث لكل المحادثة لحد دلوقتي</SUMMARY>
"""


def revy_info_node(state: AgentState) -> dict:
    sender_id        = state.get("sender_id")
    user_message     = state["user_message"]
    current_summary  = state.get("summary") or ""
    last_bot_reply   = state.get("last_bot_reply") or ""

    services = ServiceService.get_all_services()
    services_text = "\n".join(
        f"- {s.name}: {s.description}" for s in services
    ) or "لا توجد خدمات مسجلة حاليًا."

    system_prompt = f"""
{REVY_INFO_SYSTEM_PROMPT}

====================
ABOUT REVY AI
====================
{REVY_TITLE}
{REVY_ABOUT}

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

    raw = response.content or ""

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