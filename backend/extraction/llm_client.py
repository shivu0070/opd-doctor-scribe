"""The only file that talks to an LLM provider (Google Gemini)."""

import os
import time

import httpx
from pydantic import ValidationError

from backend import config
from backend.models.prescription import Rx


class LLMError(Exception):
    """The model gave no usable prescription. The message is safe to show."""


ERROR_MESSAGES = {
    401: "The AI key was rejected.",
    403: "The AI key was rejected.",
    429: "The free AI limit is reached. Try again later.",
    503: "The AI service is busy. Try again in a minute.",
}


def inline_refs(node, definitions: dict):
    """Replaces every $ref with its definition and closes every object."""
    if isinstance(node, list):
        return [inline_refs(item, definitions) for item in node]
    if not isinstance(node, dict):
        return node
    if "$ref" in node:
        return inline_refs(definitions[node["$ref"].rsplit("/", 1)[1]], definitions)
    result = {key: inline_refs(value, definitions) for key, value in node.items() if key != "$defs"}
    if result.get("type") == "object":
        result["additionalProperties"] = False
    return result


def rx_schema() -> dict:
    schema = Rx.model_json_schema()
    return inline_refs(schema, schema.get("$defs", {}))


def read_prescription(system_prompt: str, numbered_transcript: str, model: str) -> Rx:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise LLMError("No AI key is set on the server.")

    body = {
        "model": model,
        "system_instruction": system_prompt,
        "input": numbered_transcript,
        # Do not keep the dictation as a stored interaction.
        "store": False,
        "generation_config": {
            "thinking_level": config.STRONG_MODEL_THINKING,
            "max_output_tokens": config.LLM_MAX_TOKENS,
        },
        "response_format": {"type": "text", "mime_type": "application/json", "schema": rx_schema()},
    }
    response = post_with_one_retry(body, key)

    if response.status_code != 200:
        message = ERROR_MESSAGES.get(
            response.status_code, f"The AI service returned error {response.status_code}."
        )
        # The reason goes to the server log. It does not contain the key.
        print(f"Gemini {response.status_code}: {response.text[:500]}")
        raise LLMError(message)

    try:
        reply = response.json()
        status = reply["status"]
        content = "".join(
            part["text"]
            for step in reply.get("steps", [])
            if step["type"] == "model_output"
            for part in step["content"]
            if part["type"] == "text"
        )
    except (ValueError, KeyError, TypeError) as error:
        raise LLMError("The AI reply was not understood.") from error

    if status != "completed" or not content:
        raise LLMError(f"The AI gave no usable reply ({status}).")
    try:
        return Rx.model_validate_json(content)
    except ValidationError as error:
        print(f"Gemini reply did not match the schema: {error.error_count()} errors")
        raise LLMError("The AI reply was incomplete.") from error


def post_with_one_retry(body: dict, key: str) -> httpx.Response:
    """The free tier often answers 503 for a moment, so that is tried once more."""
    try:
        for attempt in (1, 2):
            response = httpx.post(
                config.GEMINI_URL,
                headers={"x-goog-api-key": key, "Api-Revision": "2026-05-20"},
                json=body,
                timeout=config.LLM_TIMEOUT_SECONDS,
            )
            if response.status_code != 503 or attempt == 2:
                return response
            time.sleep(1)
    except httpx.TimeoutException as error:
        raise LLMError("The AI service took too long.") from error
    except httpx.HTTPError as error:
        raise LLMError("Could not reach the AI service.") from error
