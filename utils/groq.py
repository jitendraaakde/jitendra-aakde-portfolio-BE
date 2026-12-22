import requests
from config import Config
from utils.logger import logger


GROQ_API_KEY = Config.GROQ_API_KEY
GROQ_MODEL = Config.GROQ_MODEL
GROQ_FALLBACK_MODEL = Config.GROQ_FALLBACK_MODEL
GROQ_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"


def _request_groq(messages: list, temperature: float) -> str | None:
    """
    Send messages to Groq, trying the fallback model if the main one fails.
    Rate limits are per model, so the fallback still works when the main one is used up.
    """
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    for model in dict.fromkeys([GROQ_MODEL, GROQ_FALLBACK_MODEL]):
        if not model:
            continue
        try:
            logger.info(f"Groq Request: model={model}, messages_count={len(messages)}")
            response = requests.post(
                GROQ_BASE_URL,
                headers=headers,
                json={"model": model, "messages": messages, "temperature": temperature},
                timeout=30
            )

            if response.status_code != 200:
                logger.error(f"Groq API error ({model}): {response.status_code} - {response.text}")
                continue

            choices = response.json().get("choices")
            text = (choices[0]["message"].get("content") or "").strip() if choices else ""
            if not text:
                logger.warning(f"Empty Groq response ({model})")
                continue

            logger.info(f"Groq Response ({model}): {text}")
            return text
        except Exception as e:
            logger.error(f"Groq API error ({model}): {e}")

    return None


def call_groq(system_instructions: str, user_conversations: list, temperature: float = 0.5) -> str | None:
    """
    Call Groq API with the configured model.
    Uses OpenAI-compatible API format.
    """
    try:
        if not GROQ_API_KEY:
            logger.error("Groq API key not configured")
            return None
            
        logger.info("Calling Groq API")
        
        # Build messages in OpenAI format
        messages = [{"role": "system", "content": system_instructions}]
        
        for msg in user_conversations:
            role = msg["role"]
            # Convert "model" to "assistant" if needed
            if role == "model":
                role = "assistant"
            messages.append({"role": role, "content": msg["content"]})
        
        return _request_groq(messages, temperature)

    except Exception as e:
        logger.error(f"Groq API error: {e}")
        return None


def call_docs_groq(system_instructions: str, document_text: str, temperature: float = 0.5) -> str | None:
    """
    Call Groq API with document text included in the prompt.
    Since Groq doesn't have native PDF support, we include the text in the prompt.
    """
    try:
        if not GROQ_API_KEY:
            logger.error("Groq API key not configured")
            return None
            
        logger.info("Calling Groq API with document context")
        
        # Include document content in the system prompt
        enhanced_prompt = f"""{system_instructions}

Here is the document content to reference:
---
{document_text}
---

Based on the above document, answer the user's query."""
        
        messages = [{"role": "system", "content": enhanced_prompt}]
        
        return _request_groq(messages, temperature)

    except Exception as e:
        logger.error(f"Groq Docs API error: {e}")
        return None
