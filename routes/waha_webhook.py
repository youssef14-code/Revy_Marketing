"""
routes/waha_webhook.py
"""

import os
import requests
from flask import Blueprint, request, jsonify
from graph.graph import run_graph

waha_bp = Blueprint("waha_webhook", __name__)

WAHA_API_URL = os.getenv("WAHA_API_URL", "http://waha_1:3000")
WAHA_API_KEY = os.getenv("WAHA_API_KEY", "key123")
WAHA_SESSION = os.getenv("WAHA_SESSION", "default")

HEADERS = {
    "Content-Type": "application/json",
    "X-Api-Key": WAHA_API_KEY,
}


@waha_bp.route("/waha_webhook", methods=["POST"])
def waha_webhook():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"status": "no_data"}), 200

    payload = data.get("payload", {})

    # تجاهل الرسائل الصادرة منك (البوت نفسه)
    if payload.get("fromMe"):
        return jsonify({"status": "ignored_outgoing"}), 200

    sender_id = payload.get("from")
    text = payload.get("body")

    if not sender_id:
        return jsonify({"status": "no_sender"}), 200

    # تجاهل المجموعات / القنوات / البرودكاست
    if "@g.us" in sender_id or "@newsletter" in sender_id or "@broadcast" in sender_id:
        return jsonify({"status": "ignored_group"}), 200

    if not text:
        send_whatsapp_message(sender_id, "معلش، بقدر أرد بس على الرسايل النصية دلوقتي.")
        return jsonify({"status": "no_text"}), 200

    try:
        reply = run_graph(sender_id, text)
    except Exception as e:
        print(f"❌ [WAHA Webhook] run_graph error: {e}")
        reply = "عذرًا، حدث خطأ مؤقت. حاول مرة أخرى."

    try:
        send_whatsapp_message(sender_id, reply)
    except Exception as e:
        print(f"❌ [WAHA Webhook] send_whatsapp_message error: {e}")

    return jsonify({"status": "ok"}), 200


def send_whatsapp_message(chat_id: str, text: str):
    if not text or str(text).strip() == "":
        print("[WARNING] Attempted to send empty text, skipping...")
        return None

    url = f"{WAHA_API_URL}/api/sendText"
    payload = {
        "session": WAHA_SESSION,
        "chatId": chat_id,
        "text": str(text),
    }

    try:
        r = requests.post(url, json=payload, headers=HEADERS, timeout=20)
        if r.status_code not in (200, 201):
            print(f"❌ WAHA send error: {r.status_code} {r.text}")
        return r
    except Exception as e:
        print(f"❌ [WAHA] Failed to connect to WAHA: {e}")
        return None