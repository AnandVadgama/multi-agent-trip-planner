"""Shared LLM client and prompt/JSON parsing helpers."""

from functools import lru_cache
import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from tripmate.config import GROQ_API_KEY, GROQ_MODEL, require_env


@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    """Return the shared ChatGroq model instance."""
    api_key = require_env("GROQ_API_KEY", GROQ_API_KEY)
    return ChatGroq(
        model=GROQ_MODEL,
        api_key=api_key,
    )


def llm_text(system_prompt: str, user_prompt: str) -> str:
    """Invoke the shared LLM with system and user prompts and return text."""
    response = get_llm().invoke(
        [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
    )
    return str(response.content)


def json_from_llm(text: str) -> dict[str, Any]:
    """Extract the first complete JSON object returned by the model."""
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end < start:
        raise ValueError("The model did not return a JSON object.")

    return json.loads(text[start : end + 1])
