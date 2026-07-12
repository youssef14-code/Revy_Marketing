"""
routes/webhook.py
"""

import os
import requests
from flask import Blueprint, request
from langchain_core.messages import HumanMessage
from graph.graph import run_graph
from graph.graph import build_graph
from models.models import db, Client

webhook_bp = Blueprint("webhook", __name__)

VERIFY_TOKEN = os.getenv("FB_VERIFY_TOKEN", "abdo1234")
PAGE_ACCESS_TOKEN = os.getenv("FB_PAGE_ACCESS_TOKEN", "EAAKyPEYX9gkBRZChXJ83c5gZCwCCONyQoCDwZA14mfpKVsxpfXjteakRKU4AxjQlxSvR43Om3CsTvcZAJgif1pAzQWNiFzZCpkZCNiZCwKyZBCyvmu149jxfUEb1lYlgGQNXYb9STtXZApohMFpaB28TYorclYYPR5XsCAcytPVgj4exBc5H2lWlfQYkkF95F55jiO2AuB5rmiwZDZD")
FB_API_URL = "https://graph.facebook.com/v19.0/me/messages"
FB_GRAPH_BASE = "https://graph.facebook.com/v19.0"
# رسالة عامة ثابتة تتحط تحت الكومنت نفسه
PUBLIC_COMMENT_REPLY = "شكرًا لتفاعلك! 🙌 هنبعتلك رسالة في الماسنجر دلوقتي نكمل فيها."

# رسالة الافتتاح في الماسنجر بعد الكومنت (قبل ما تدخل agent العادي)
PRIVATE_REPLY_OPENING = "أهلاً بيك! شفنا تعليقك، احنا هنا لو عندك أي استفسار 😊"


@webhook_bp.route("/webhook", methods=["GET"])
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("✅ Webhook verified!")
        return challenge, 200

    return "Forbidden", 403


@webhook_bp.route("/webhook", methods=["POST"])
def receive_message():
    data = request.get_json(silent=True)

    if not data or data.get("object") != "page":
        return "Not a page event", 400

    for entry in data.get("entry", []):
        # ── تعليقات على البوستات ────────────────────────────────────────
        for change in entry.get("changes", []):
            if change.get("field") == "feed":
                handle_comment_change(change.get("value", {}))

        # ── رسائل الماسنجر العادية ──────────────────────────────────────
        for event in entry.get("messaging", []):
            sender_id = event.get("sender", {}).get("id")
            if not sender_id:
                continue
            sender_id = str(sender_id)

            message = event.get("message")
            if not message or message.get("is_echo"):
                continue

            text = message.get("text")
            if not text:
                send_message(sender_id, "معلش، بقدر أرد بس على الرسايل النصية دلوقتي.")
                continue

            try:
                reply = run_graph(sender_id, text)
            except Exception as e:
                print(f"❌ [Webhook] run_graph error: {e}")
                reply = "عذرًا، حدث خطأ مؤقت. حاول مرة أخرى."

            try:
                send_message(sender_id, reply)
            except Exception as e:
                print(f"❌ [Webhook] send_message error: {e}")

    return "OK", 200


def handle_comment_change(value: dict):
    """
    بيستقبل كومنت جديد على بوست، ويعمل:
    1. رد عام (public) تحت الكومنت نفسه
    2. رسالة خاصة (private reply) تفتح محادثة ماسنجر مع صاحب الكومنت
    """
    if value.get("item") != "comment" or value.get("verb") != "add":
        return
 
    comment_id   = value.get("comment_id")
    commenter    = value.get("from", {})
    commenter_id = str(commenter.get("id", ""))
 
    if not comment_id or not commenter_id:
        return
 
    # منع الرد على كومنتات الصفحة نفسها (زي لما رد البوت العام يتسجل كـ "كومنت" تاني)
    post_id = value.get("post_id", "")
    page_id = post_id.split("_")[0] if "_" in post_id else ""
    if commenter_id == page_id:
        return
    try:
        like_comment(comment_id)
    except Exception as e:
        print(f"❌ [Webhook] like comment error: {e}")
        
    try:
        reply_to_comment(comment_id, PUBLIC_COMMENT_REPLY)
    except Exception as e:
        print(f"❌ [Webhook] public comment reply error: {e}")
 
    try:
        send_private_reply(commenter_id, PRIVATE_REPLY_OPENING)
    except Exception as e:
        print(f"❌ [Webhook] private reply error: {e}")
 
 
def reply_to_comment(comment_id: str, text: str):
    """رد عام (public) تحت الكومنت نفسه"""
    if not PAGE_ACCESS_TOKEN:
        print("❌ PAGE_ACCESS_TOKEN not set")
        return
 
    url = f"{FB_GRAPH_BASE}/{comment_id}/comments"
    params = {"access_token": PAGE_ACCESS_TOKEN}
    payload = {"message": text}
 
    r = requests.post(url, params=params, json=payload)
    if r.status_code != 200:
        print(f"❌ Facebook public comment reply error: {r.status_code} {r.text}")
 
 
def send_private_reply(sender_id: str, text: str):
    if not PAGE_ACCESS_TOKEN:
        print("❌ PAGE_ACCESS_TOKEN not set")
        return

    url = "https://graph.facebook.com/v19.0/me/messages"

    params = {
        "access_token": PAGE_ACCESS_TOKEN
    }

    payload = {
        "recipient": {
            "id": sender_id
        },
        "message": {
            "text": text
        }
    }

    r = requests.post(url, params=params, json=payload)

    print("PRIVATE RESPONSE:")
    print(r.status_code)
    print(r.text)
 
 
def send_message(recipient_id: str, text: str):
    if not PAGE_ACCESS_TOKEN:
        print("❌ PAGE_ACCESS_TOKEN not set")
        return

    params = {"access_token": PAGE_ACCESS_TOKEN}
    payload = {
        "recipient": {"id": recipient_id},
        "message": {"text": text},
    }

    r = requests.post(FB_API_URL, params=params, json=payload)
    if r.status_code != 200:
        print(f"❌ Facebook send error: {r.status_code} {r.text}")


def like_comment(comment_id: str):
    """يحط لايك على الكومنت"""
    if not PAGE_ACCESS_TOKEN:
        print("❌ PAGE_ACCESS_TOKEN not set")
        return

    url = f"{FB_GRAPH_BASE}/{comment_id}/likes"

    params = {
        "access_token": PAGE_ACCESS_TOKEN
    }

    r = requests.post(url, params=params)

    if r.status_code != 200:
        print(f"❌ Facebook like comment error: {r.status_code} {r.text}")
    else:
        print("✅ Comment liked successfully")       