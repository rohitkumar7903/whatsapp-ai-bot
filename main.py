"""
main.py — FastAPI app with WhatsApp webhook handler
"""

import os
import logging
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse
from dotenv import load_dotenv

from bot.llm_chain import get_response
from bot.router import should_escalate, notify_human_agent
from bot.whatsapp import send_whatsapp_message, parse_incoming_message

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="WhatsApp AI Customer Support Bot")


# ── Webhook verification (GET) ──────────────────────────────────────────────
@app.get("/webhook")
async def verify_webhook(request: Request):
    params = dict(request.query_params)
    verify_token = os.getenv("VERIFY_TOKEN")

    if (
        params.get("hub.mode") == "subscribe"
        and params.get("hub.verify_token") == verify_token
    ):
        logger.info("Webhook verified successfully.")
        return PlainTextResponse(content=params["hub.challenge"])

    raise HTTPException(status_code=403, detail="Verification failed")


# ── Incoming message handler (POST) ─────────────────────────────────────────
@app.post("/webhook")
async def receive_message(request: Request):
    data = await request.json()

    try:
        user_id, text = parse_incoming_message(data)
    except (KeyError, IndexError, TypeError):
        # Not a text message event — ignore silently
        return {"status": "ignored"}

    logger.info(f"Message from {user_id}: {text}")

    if should_escalate(text):
        notify_human_agent(user_id, text)
        reply = (
            "I understand you need extra help. I've alerted our support team "
            "and someone will reach out to you shortly. Thank you for your patience!"
        )
    else:
        reply = get_response(user_id, text)

    send_whatsapp_message(user_id, reply)
    logger.info(f"Replied to {user_id}: {reply[:80]}...")

    return {"status": "ok"}


# ── Health check ─────────────────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "running"}
