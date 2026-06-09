"""
tests/test_bot.py — Unit tests for router, webhook parsing, and API endpoints
Run with: pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from bot.router import should_escalate
from bot.whatsapp import parse_incoming_message
from main import app

client = TestClient(app)


# ── Router tests ─────────────────────────────────────────────────────────────

class TestEscalationRouter:
    def test_keyword_human(self):
        assert should_escalate("I want to speak to a human") is True

    def test_keyword_agent(self):
        assert should_escalate("Can I talk to an agent please?") is True

    def test_keyword_complaint(self):
        assert should_escalate("I have a complaint about my order") is True

    def test_keyword_angry(self):
        assert should_escalate("I am very angry about this situation") is True

    def test_keyword_refund_escalate(self):
        assert should_escalate("I need to refund escalate this issue") is True

    def test_normal_message_no_escalation(self):
        assert should_escalate("What is your return policy?") is False

    def test_normal_order_query(self):
        assert should_escalate("How do I track my order?") is False

    def test_greeting(self):
        assert should_escalate("Hello, I need help") is False

    def test_case_insensitive(self):
        assert should_escalate("SPEAK TO SOMEONE NOW") is True

    def test_pattern_angry(self):
        assert should_escalate("I am extremely frustrated with this service") is True


# ── WhatsApp parsing tests ────────────────────────────────────────────────────

class TestMessageParsing:
    def _make_payload(self, user_id, text):
        return {
            "entry": [{
                "changes": [{
                    "value": {
                        "messages": [{
                            "from": user_id,
                            "type": "text",
                            "text": {"body": text}
                        }]
                    }
                }]
            }]
        }

    def test_parse_valid_message(self):
        payload = self._make_payload("919876543210", "Hello!")
        uid, text = parse_incoming_message(payload)
        assert uid == "919876543210"
        assert text == "Hello!"

    def test_parse_non_text_message_raises(self):
        payload = {
            "entry": [{
                "changes": [{
                    "value": {
                        "messages": [{
                            "from": "91123",
                            "type": "image",
                            "image": {}
                        }]
                    }
                }]
            }]
        }
        with pytest.raises(KeyError):
            parse_incoming_message(payload)


# ── FastAPI endpoint tests ────────────────────────────────────────────────────

class TestWebhookEndpoints:
    def test_webhook_verification_success(self, monkeypatch):
        monkeypatch.setenv("VERIFY_TOKEN", "test_token")
        response = client.get("/webhook", params={
            "hub.mode": "subscribe",
            "hub.verify_token": "test_token",
            "hub.challenge": "challenge_123"
        })
        assert response.status_code == 200
        assert "challenge_123" in response.text

    def test_webhook_verification_failure(self, monkeypatch):
        monkeypatch.setenv("VERIFY_TOKEN", "test_token")
        response = client.get("/webhook", params={
            "hub.mode": "subscribe",
            "hub.verify_token": "wrong_token",
            "hub.challenge": "challenge_123"
        })
        assert response.status_code == 403

    def test_health_endpoint(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "running"

    @patch("main.get_response", return_value="Here is the return policy...")
    @patch("main.send_whatsapp_message")
    def test_post_webhook_normal_message(self, mock_send, mock_get):
        payload = {
            "entry": [{
                "changes": [{
                    "value": {
                        "messages": [{
                            "from": "919876543210",
                            "type": "text",
                            "text": {"body": "What is your refund policy?"}
                        }]
                    }
                }]
            }]
        }
        response = client.post("/webhook", json=payload)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
        mock_send.assert_called_once()

    @patch("main.notify_human_agent")
    @patch("main.send_whatsapp_message")
    def test_post_webhook_escalation(self, mock_send, mock_notify):
        payload = {
            "entry": [{
                "changes": [{
                    "value": {
                        "messages": [{
                            "from": "919876543210",
                            "type": "text",
                            "text": {"body": "I want to speak to a human agent!"}
                        }]
                    }
                }]
            }]
        }
        response = client.post("/webhook", json=payload)
        assert response.status_code == 200
        mock_notify.assert_called_once()
        mock_send.assert_called_once()
