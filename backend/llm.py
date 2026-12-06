import json
import os
import re
import time

from openai import (APIConnectionError, AuthenticationError, BadRequestError,
                    NotFoundError, OpenAI, RateLimitError)


class LLMError(Exception):
    """A problem talking to the AI service, with a message a person can read."""


def model_name():
    return os.environ.get("LLM_MODEL", "openai/gpt-oss-120b")


def _client():
    key = os.environ.get("LLM_API_KEY") or os.environ.get("GROQ_API_KEY")
    if not key:
        raise LLMError("No AI key found. Add GROQ_API_KEY to the .env file and restart the server")
    base = os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    return OpenAI(api_key=key, base_url=base, timeout=90)


def parse_json(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text).strip()
    try:
        return json.loads(text)
    except ValueError:
        match = re.search(r"\{.*\}", text, re.S)
        if match:
            return json.loads(match.group(0))
        raise ValueError("The AI did not return valid JSON")


def chat_json(system, user):
    """Ask the model for a JSON answer. Retries when the service is busy or the JSON is broken."""
    client = _client()
    model = model_name()
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    last = "The AI service failed"
    for extra in ({"response_format": {"type": "json_object"}}, {}):
        for attempt in range(3):
            try:
                resp = client.chat.completions.create(model=model, messages=messages,
                                                      temperature=0, **extra)
                return parse_json(resp.choices[0].message.content)
            except RateLimitError:
                last = "The AI service is busy (rate limit). Wait a minute and try again"
                time.sleep(3 * (attempt + 1))
            except AuthenticationError:
                raise LLMError("The AI key was rejected. Check GROQ_API_KEY in the .env file")
            except NotFoundError:
                raise LLMError(f"The model {model} was not found. Set LLM_MODEL in the .env file "
                               "to a current model name")
            except BadRequestError as e:
                last = f"The AI service rejected the request: {e}"
                break  # try again without JSON mode
            except APIConnectionError:
                raise LLMError("Cannot reach the AI service. Check your internet connection")
            except ValueError as e:
                last = str(e)
    raise LLMError(last)


def check():
    """Used by the admin check page: is the key valid and is the model available?"""
    client = _client()
    try:
        ids = sorted(m.id for m in client.models.list().data)
    except AuthenticationError:
        raise LLMError("The AI key was rejected. Check GROQ_API_KEY in the .env file")
    except APIConnectionError:
        raise LLMError("Cannot reach the AI service. Check your internet connection")
    return {"model": model_name(), "model_available": model_name() in ids, "available_models": ids}
