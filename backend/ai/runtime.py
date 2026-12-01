import json
import logging
import subprocess
import time
from pathlib import Path
from typing import Iterator

import httpx

from backend.ai.preprocess import postprocess_text, preprocess_prompt
from backend.core.config import settings

logger = logging.getLogger("ai.runtime")


class BaseRuntime:
    name: str = "base"

    def generate(self, prompt: str, max_tokens: int, system: str | None = None) -> str:
        raise NotImplementedError

    def stream(
        self, prompt: str, max_tokens: int, system: str | None = None
    ) -> Iterator[str]:
        raise NotImplementedError


class MockRuntime(BaseRuntime):
    name: str = "mock"

    def generate(self, prompt: str, max_tokens: int, system: str | None = None) -> str:
        return json.dumps(
            {"intent": "look", "action": "observe", "target": None, "reason": "mock"}
        )

    def stream(
        self, prompt: str, max_tokens: int, system: str | None = None
    ) -> Iterator[str]:
        text = self.generate(prompt, max_tokens, system)
        for i in range(0, len(text), 8):
            yield text[i : i + 8]


class LlamaServerRuntime(BaseRuntime):
    name: str = "llama-server"

    def __init__(self):
        self._proc: subprocess.Popen | None = None
        self._base_url = f"http://127.0.0.1:{settings.ai_server_port}"
        self._ready = False

    def _ensure_server(self) -> None:
        if self._ready:
            return
        server = Path(settings.ai_server_path)
        model = Path(settings.ai_model_path)
        if not server.exists() or not model.exists():
            raise RuntimeError("llama-server or model file missing")

        cmd = [
            str(server),
            "-m",
            str(model),
            "--port",
            str(settings.ai_server_port),
            "-c",
            str(settings.ai_context),
            "-ngl",
            str(settings.ai_gpu_layers),
            "-t",
            str(settings.ai_cpu_threads),
            "--host",
            "127.0.0.1",
        ]
        logger.info("Starting llama-server: %s", " ".join(cmd))
        self._proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        deadline = time.time() + 60
        while time.time() < deadline:
            try:
                r = httpx.get(f"{self._base_url}/health", timeout=2)
                if r.status_code == 200:
                    self._ready = True
                    logger.info("llama-server ready")
                    try:
                        self.generate("Hi", 1)
                        logger.info("llama-server warmed up")
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("warmup failed: %s", exc)
                    return
            except Exception:
                pass
            time.sleep(1)

        self._restart()
        raise RuntimeError("llama-server failed to become ready")

    def _restart(self) -> None:
        if self._proc:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=5)
            except Exception:
                self._proc.kill()
        self._proc = None
        self._ready = False

    def _check_health(self) -> bool:
        try:
            r = httpx.get(f"{self._base_url}/health", timeout=2)
            return r.status_code == 200
        except Exception:
            return False

    def generate(
        self, prompt: str, max_tokens: int, system: str | None = None
    ) -> str:
        self._ensure_server()
        if not self._check_health():
            self._restart()
            self._ensure_server()
        prompt = preprocess_prompt(prompt)
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.3,
            "top_p": 0.8,
            "stream": False,
        }
        r = httpx.post(
            f"{self._base_url}/v1/chat/completions",
            json=payload,
            timeout=settings.ai_timeout,
        )
        r.raise_for_status()
        data = r.json()
        text = data["choices"][0]["message"]["content"]
        return postprocess_text(text)

    def stream(
        self, prompt: str, max_tokens: int, system: str | None = None
    ) -> Iterator[str]:
        self._ensure_server()
        if not self._check_health():
            self._restart()
            self._ensure_server()
        prompt = preprocess_prompt(prompt)
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.3,
            "top_p": 0.8,
            "stream": True,
        }
        with httpx.stream(
            "POST",
            f"{self._base_url}/v1/chat/completions",
            json=payload,
            timeout=settings.ai_timeout,
        ) as r:
            for line in r.iter_lines():
                if not line or not line.startswith("data:"):
                    continue
                chunk = line[len("data:"):]
                if chunk.strip() == "[DONE]":
                    break
                try:
                    obj = json.loads(chunk)
                    delta = obj["choices"][0]["delta"].get("content")
                    if delta:
                        yield delta
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue

    def shutdown(self) -> None:
        self._restart()


_runtime: BaseRuntime | None = None


def get_runtime() -> BaseRuntime:
    global _runtime
    if _runtime is not None:
        return _runtime

    server = Path(settings.ai_server_path)
    model = Path(settings.ai_model_path)
    if settings.ai_enabled and server.exists() and model.exists():
        logger.info("Using LlamaServerRuntime")
        _runtime = LlamaServerRuntime()
    else:
        logger.warning("Model or server binary missing; using MockRuntime")
        _runtime = MockRuntime()
    return _runtime