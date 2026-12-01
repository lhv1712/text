import json
import logging
import time
from typing import Iterator

from backend.ai.prompts import JSON_INSTRUCTION, SYSTEM_PROMPT, build_prompt
from backend.ai.runtime import BaseRuntime, get_runtime

logger = logging.getLogger("ai.inference")


def generate(prompt: str, max_tokens: int = 256) -> dict:
    runtime: BaseRuntime = get_runtime()
    start = time.perf_counter()
    text = runtime.generate(prompt, max_tokens, SYSTEM_PROMPT)
    duration_ms = int((time.perf_counter() - start) * 1000)
    tokens = max(1, len(text) // 4)
    tps = round(tokens / (duration_ms / 1000), 1) if duration_ms > 0 else 0.0
    logger.info("generate runtime=%s tokens=%d duration_ms=%d tps=%.1f", runtime.name, tokens, duration_ms, tps)
    return {
        "text": text,
        "tokens": tokens,
        "duration_ms": duration_ms,
        "tokens_per_sec": tps,
        "runtime": runtime.name,
    }


def generate_json(prompt: str, max_tokens: int = 256) -> dict:
    return generate_json_with_system(SYSTEM_PROMPT, prompt, max_tokens)


def generate_with_system(system: str, prompt: str, max_tokens: int = 256) -> dict:
    runtime: BaseRuntime = get_runtime()
    start = time.perf_counter()
    text = runtime.generate(prompt, max_tokens, system)
    duration_ms = int((time.perf_counter() - start) * 1000)
    tokens = max(1, len(text) // 4)
    tps = round(tokens / (duration_ms / 1000), 1) if duration_ms > 0 else 0.0
    logger.info("generate_with_system runtime=%s duration_ms=%d", runtime.name, duration_ms)
    return {
        "text": text,
        "tokens": tokens,
        "duration_ms": duration_ms,
        "tokens_per_sec": tps,
        "runtime": runtime.name,
    }


def generate_json_with_system(
    system: str, prompt: str, max_tokens: int = 256
) -> dict:
    runtime: BaseRuntime = get_runtime()
    start = time.perf_counter()
    text = runtime.generate(prompt + JSON_INSTRUCTION, max_tokens, system)
    duration_ms = int((time.perf_counter() - start) * 1000)
    parsed = _parse_json(text)
    logger.info("generate_json runtime=%s duration_ms=%d ok=%s", runtime.name, duration_ms, parsed is not None)
    return {
        "json": parsed,
        "text": text,
        "duration_ms": duration_ms,
        "runtime": runtime.name,
    }


def stream(
    prompt: str, max_tokens: int = 256, system: str = SYSTEM_PROMPT
) -> Iterator[str]:
    runtime: BaseRuntime = get_runtime()
    yield from runtime.stream(prompt, max_tokens, system)


def _parse_json(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        return None
    candidate = text[start : end + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None