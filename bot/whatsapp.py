"""
bot/whatsapp.py — WhatsApp Business API helpers
"""

import os
import requests
import logging

logger = logging.getLogger(__name__)

GRAPH_API_VERSION = "v18.0"


def send_whatsapp_message(to: str, text: str) -> None:
    """Send a text message to a WhatsApp user."""
    phone_number_id = os.getenv("PHONE_NUMBER_ID")
    token = os.getenv("WHATSAPP_TOKEN")

    url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": text},
    }

    response = requests.post(url, json=payload, headers=headers, timeout=10)

    if response.status_code != 200:
        logger.error(f"WhatsApp send failed: {response.status_code} — {response.text}")
    else:
        logger.info(f"Message sent to {to}")


def parse_incoming_message(data: dict) -> tuple[str, str]:
    """
    Extract (user_phone, message_text) from a WhatsApp webhook payload.
    Raises KeyError/IndexError if the payload doesn't contain a text message.
    """
    entry = data["entry"][0]
    change = entry["changes"][0]["value"]
    message = change["messages"][0]

    if message.get("type") != "text":
        raise KeyError("Not a text message")

    user_id = message["from"]
    text = message["text"]["body"]
    return user_id, text


def send_typing_indicator(to: str) -> None:
    """Mark a conversation as 'typing' (read receipt + typing bubble)."""
    phone_number_id = os.getenv("PHONE_NUMBER_ID")
    token = os.getenv("WHATSAPP_TOKEN")

    url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{phone_number_id}/messages"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": to,
    }
    requests.post(url, json=payload, headers=headers, timeout=5)
