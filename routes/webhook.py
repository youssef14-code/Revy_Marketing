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
PAGE_ACCESS_TOKEN = os.getenv("FB_PAGE_ACCESS_TOKEN", "EAAKyPEYX9gkBRZC6eOlymVrQbcGlXwkuqYyUEOSZC1QMXbGZC9brZAd8vZABAZA7ZAQVbHRWWiE6ZCcK1pAlHW9ZBc1OQMIj0Rmw4xW0liusufZCQiUKE33yJnUIDuiwPMDoJxZC74Jibm8YcmzuS3lamlVLZBvHr5zrIFWPYGyIT1f1Xjv3bJ8FxUJzvKlbmuvLZAjpJ9i2blJyRlQZDZD")
FB_API_URL = "https://graph.facebook.com/v19.0/me/messages"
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