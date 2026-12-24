"""Read and validate the model's answer."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ValidationError

__all__ = ["InvalidOutputError", "parse_output"]


class InvalidOutputError(ValueError):
    """The model's answer did not match the expected structure."""


def _answer_text(message: Any) -> str:
    """Text of the answer: the text blocks after the last fallback switch point."""
    blocks = list(message.content or ())
    last_switch = max(
        (i for i, b in enumerate(blocks) if getattr(b, "type", None) == "fallback"), default=-1
    )
    texts = [b.text for b in blocks[last_switch + 1 :] if getattr(b, "type", None) == "text"]
    if not texts:
        raise InvalidOutputError("the answer contains no text")
    return "".join(texts)


def parse_output[T: BaseModel](message: Any, model: type[T]) -> T:
    try:
        data = json.loads(_answer_text(message))
    except json.JSONDecodeError as exc:
        raise InvalidOutputError("the answer is not valid JSON") from exc
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        fields = sorted({".".join(str(p) for p in error["loc"]) for error in exc.errors()})
        raise InvalidOutputError(f"the answer does not match the schema: {fields}") from exc
