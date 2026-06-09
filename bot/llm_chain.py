import os
import logging
from groq import Groq

logger = logging.getLogger(__name__)


def get_response(user_id: str, user_message: str) -> str:
    try:
        client = Groq(api_key=os.getenv("GROQ_API_KEY"))

        response = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            messages=[
                {"role": "user", "content": user_message}
            ],
            temperature=0.3,
            max_tokens=512,
        )

        return response.choices[0].message.content

    except Exception as e:
        logger.error(f"Groq error for {user_id}: {e}")
        return f"ERROR: {str(e)}"


def clear_session(user_id: str) -> None:
    pass