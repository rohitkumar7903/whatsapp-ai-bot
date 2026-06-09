"""
scripts/test_bot.py
Test the AI response pipeline locally — no WhatsApp needed.

Usage:
    python scripts/test_bot.py
    python scripts/test_bot.py --user test_user_123
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

import argparse
from bot.llm_chain import get_response
from bot.router import should_escalate


def main():
    parser = argparse.ArgumentParser(description="Local bot tester")
    parser.add_argument("--user", default="local_test_user", help="Simulated user ID")
    args = parser.parse_args()

    print(f"\n🤖  WhatsApp AI Bot — Local Test Mode")
    print(f"    Simulating user: {args.user}")
    print(f"    Type 'quit' to exit, 'clear' to reset conversation\n")
    print("-" * 60)

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not user_input:
            continue
        if user_input.lower() == "quit":
            break
        if user_input.lower() == "clear":
            from bot.llm_chain import clear_session
            clear_session(args.user)
            print("🗑️  Conversation cleared.\n")
            continue

        escalate = should_escalate(user_input)
        if escalate:
            print("⚠️  [Escalation triggered — would notify human agent]")
            print("Bot: I've alerted our support team and someone will be with you shortly.\n")
        else:
            print("⏳  Thinking...")
            reply = get_response(args.user, user_input)
            print(f"Bot: {reply}\n")


if __name__ == "__main__":
    main()
