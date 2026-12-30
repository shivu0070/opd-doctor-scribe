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
            "thinking_level": config.THINKING.get(model, "low"),
            "max_output_tokens": config.LLM_MAX_TOKENS,
        },
        "response_format": {"type": "text", "mime_type": "application/json", "schema": rx_schema()},
    }
    return read_with_retries(body, key)


# Worth another attempt: the same request can succeed a moment later.
RETRY_STATUSES = {500, 502, 503, 504}


class TryAgain(LLMError):
    """A failure that may not happen twice."""


def read_with_retries(body: dict, key: str) -> Rx:
    deadline = time.monotonic() + config.LLM_DEADLINE_SECONDS
    for attempt in range(1, config.LLM_ATTEMPTS + 1):
        timeout = min(config.LLM_TIMEOUT_SECONDS, deadline - time.monotonic())
        try:
            return read_once(body, key, timeout)
        except TryAgain as error:
            pause = attempt  # 1 s, then 2 s
            # No new attempt unless it has a useful amount of time left.
            if attempt == config.LLM_ATTEMPTS or deadline - time.monotonic() < pause + 3:
                raise LLMError(str(error)) from error
            print(f"{body['model']}: attempt {attempt} failed ({error}) Trying again.")
            time.sleep(pause)


def read_once(body: dict, key: str, timeout: float) -> Rx:
    try:
        response = httpx.post(
            config.GEMINI_URL,
            headers={"x-goog-api-key": key, "Api-Revision": "2026-05-20"},
            json=body,
            timeout=timeout,
        )
    except httpx.TimeoutException as error:
        raise TryAgain("The AI service took too long.") from error
    except httpx.HTTPError as error:
        raise TryAgain("Could not reach the AI service.") from error

    if response.status_code != 200:
        message = ERROR_MESSAGES.get(
            response.status_code, f"The AI service returned error {response.status_code}."
        )
        # The reason goes to the server log. It does not contain the key.
        print(f"Gemini {response.status_code}: {response.text[:500]}")
        raise (TryAgain if response.status_code in RETRY_STATUSES else LLMError)(message)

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
        raise TryAgain("The AI reply was not understood.") from error

    if status != "completed" or not content:
        raise TryAgain(f"The AI gave no usable reply ({status}).")
    try:
        return Rx.model_validate_json(content)
    except ValidationError as error:
        print(f"Gemini reply did not match the schema: {error.error_count()} errors")
        raise TryAgain("The AI reply was incomplete.") from error
