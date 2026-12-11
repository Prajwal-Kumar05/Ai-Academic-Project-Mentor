"""Shared structured-output parsing and validation for all agents."""
import json
import logging
import re
from typing import TypeVar, Type
from pydantic import BaseModel, ValidationError
from ai_engine.llm_client import generate_text

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def _loads_with_repair(candidate: str) -> object:
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        # Remove trailing commas before closing braces/brackets produced by some LLMs.
        cleaned = re.sub(r",\s*([}\]])", r"\1", candidate)
        return json.loads(cleaned)


def extract_json(raw: str) -> dict:
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    try:
        value = _loads_with_repair(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("Model response did not contain a JSON object.")
        try:
            value = _loads_with_repair(text[start:end + 1])
        except json.JSONDecodeError as exc:
            raise ValueError("Model response contained malformed JSON.") from exc
    if not isinstance(value, dict):
        raise ValueError("Model response must be a JSON object.")
    return value


def generate_structured(prompt: str, schema: Type[T], *, max_repairs: int = 1) -> T:
    raw = generate_text(prompt)
    last_error: Exception | None = None
    for attempt in range(max_repairs + 1):
        try:
            data = extract_json(raw)
            return schema.model_validate(data)
        except (ValueError, ValidationError) as exc:
            last_error = exc
            if attempt >= max_repairs:
                break
            logger.warning(
                "Structured output repair attempt %s for %s: %s",
                attempt + 1,
                schema.__name__,
                exc,
            )
            repair_prompt = (
                f"Your previous response failed JSON/schema validation for {schema.__name__}.\n"
                f"Validation error: {exc}\n"
                f"Return ONLY a valid JSON object matching this exact schema: {schema.model_json_schema()}\n"
                f"Previous output to fix:\n{raw[:3500]}"
            )
            raw = generate_text(repair_prompt)

    raise ValueError(f"Model output failed {schema.__name__} validation: {last_error}") from last_error
