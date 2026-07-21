"""
Thin wrapper around the Groq chat completions API (Llama 3.3 70B).

Design choice: every AI agent in this platform must work end-to-end with
ZERO external API calls, because a judge/evaluator should be able to clone
the repo and see full functionality with no key configured. The Groq call
is an *enhancement layer* that turns structured findings into natural
language explanations / synthesized answers. If GROQ_API_KEY is not set,
or the call fails/times out, every caller falls back to a deterministic
template built from the same structured data. Nothing in the platform's
core logic (compliance scoring, risk scoring, CPM, retrieval ranking)
depends on the LLM being available.
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


def llm_available() -> bool:
    return bool(GROQ_API_KEY)


def generate(system_prompt: str, user_prompt: str, max_tokens: int = 400, fallback: str = "") -> dict:
    """
    Returns {"text": str, "source": "llm" | "rule_based"}
    Never raises - always returns something usable by the caller.
    """
    if not GROQ_API_KEY:
        return {"text": fallback, "source": "rule_based"}

    try:
        resp = requests.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": max_tokens,
                "temperature": 0.2,
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["choices"][0]["message"]["content"].strip()
        return {"text": text, "source": "llm"}
    except Exception:
        # Network disabled, no key, rate-limited, or malformed response.
        # Degrade gracefully to the rule-based text the caller already computed.
        return {"text": fallback, "source": "rule_based"}
