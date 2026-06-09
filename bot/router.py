"""
bot/router.py — Escalation logic: detect when to hand off to a human agent
"""

import os
import re
import requests
import logging

logger = logging.getLogger(__name__)

# Keywords that trigger immediate human escalation
ESCALATION_KEYWORDS = [
    "human",
    "agent",
    "representative",
    "speak to someone",
    "talk to someone",
    "real person",
    "complaint",
    "angry",
    "furious",
    "unacceptable",
    "escalate",
    "escalation",
    "legal",
    "lawsuit",
    "fraud",
    "scam",
    "stolen",
    "unauthorized",
    "refund escalate",
    "supervisor",
    "manager",
]

# Regex patterns for extra detection
ESCALATION_PATTERNS = [
    r"\bi('m| am) (very |so |extremely )?(angry|upset|frustrated|disappointed)\b",
    r"\bthis is (unacceptable|ridiculous|outrageous)\b",
    r"\bspeak (with|to) (a |an )?(human|agent|person|representative)\b",
]


def should_escalate(message: str) -> bool:
    """
    Return True if the message should be escalated to a human agent.
    Checks for keywords and regex patterns (case-insensitive).
    """
    lower = message.lower()

    # Keyword check
    if any(kw in lower for kw in ESCALATION_KEYWORDS):
        logger.info(f"Escalation triggered by keyword match: '{message[:60]}'")
        return True

    # Pattern check
    for pattern in ESCALATION_PATTERNS:
        if re.search(pattern, lower):
            logger.info(f"Escalation triggered by pattern match: '{message[:60]}'")
            return True

    return False


def notify_human_agent(user_id: str, message: str) -> None:
    """
    POST escalation data to the n8n webhook so the workflow
    can notify your support team (Slack, email, CRM, etc.).
    """
    n8n_url = os.getenv("N8N_ESCALATION_WEBHOOK", "http://localhost:5678/webhook/escalate")

    payload = {
        "user_id": user_id,
        "message": message,
        "source": "whatsapp",
    }

    try:
        response = requests.post(n8n_url, json=payload, timeout=5)
        if response.status_code == 200:
            logger.info(f"Escalation sent to n8n for user {user_id}")
        else:
            logger.warning(f"n8n responded with {response.status_code}: {response.text}")
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to reach n8n escalation webhook: {e}")
