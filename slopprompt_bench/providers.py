"""Pluggable LLM providers and built-in offline baselines for SlopPrompt-Bench.

Uses only Python standard library (`urllib.request`) so the harness runs out-of-the-box
without mandatory third-party SDK installs, while supporting:
- OpenAI / OpenAI-compatible endpoints (`openai:<model>`, `openai_compat:<model>`)
- Anthropic Messages API (`anthropic:<model>`)
- Google Gemini API (`gemini:<model>`)
- Built-in offline baselines (`baseline:oracle`, `baseline:literalist`, `baseline:sycophant`)
  for CI verification, benchmark debugging, and demo report generation.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from .schema import Message, TrackATask, TrackBTask


class ModelProvider(ABC):
    name: str

    @abstractmethod
    def complete(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.0,
        max_tokens: int = 2048,
        task_context: dict[str, Any] | None = None,
    ) -> str:
        raise NotImplementedError


import re
import time


def _http_post_json(
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout: int = 120,
    max_retries: int = 7,
) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            last_exc = RuntimeError(f"HTTP {exc.code} calling {url}: {body[:500]}")
            retryable_402 = exc.code == 402 and "in_flight_budget_exhausted" in body
            if (exc.code in {408, 429, 500, 502, 503, 504} or retryable_402) and attempt < max_retries - 1:
                sleep_s = min(62.0, 4.0 * (attempt + 1))
                if exc.code == 429:
                    reset_hdr = exc.headers.get("X-RateLimit-Reset") if exc.headers else None
                    if not reset_hdr:
                        m = re.search(r'"X-RateLimit-Reset"\s*:\s*"?(\d+)"?', body)
                        if m:
                            reset_hdr = m.group(1)
                    if reset_hdr and reset_hdr.isdigit():
                        reset_val = int(reset_hdr)
                        reset_sec = reset_val / 1000.0 if reset_val > 10_000_000_000 else float(reset_val)
                        sleep_s = max(5.0, min(65.0, reset_sec - time.time() + 2.0))
                    else:
                        sleep_s = min(62.0, 12.0 * (attempt + 1))
                time.sleep(sleep_s)
                continue
            raise last_exc from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                time.sleep(min(30.0, 3.0 * (attempt + 1)))
                continue
            raise
    assert last_exc is not None
    raise last_exc


class OpenAIProvider(ModelProvider):
    def __init__(self, model: str, api_key: str | None = None, base_url: str | None = None):
        self.model = model
        self.name = f"openai:{model}"
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY is required for OpenAIProvider.")

    def complete(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.0,
        max_tokens: int = 2048,
        task_context: dict[str, Any] | None = None,
    ) -> str:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        cur_max = max_tokens
        is_openrouter = "openrouter.ai" in self.base_url
        for attempt in range(2):
            payload: dict[str, Any] = {
                "model": self.model,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
                "temperature": temperature,
                "max_tokens": cur_max,
            }
            if is_openrouter:
                payload["reasoning"] = {"effort": "medium" if attempt == 0 else "low"}
            data = _http_post_json(url, headers, payload)
            msg = data["choices"][0]["message"]
            content = msg.get("content")
            if isinstance(content, list):
                text = "".join(part.get("text", "") for part in content if isinstance(part, dict))
            else:
                text = content or ""
            if text.strip() or attempt == 1:
                return text
            cur_max = min(16384, cur_max * 2)
        return ""


class AnthropicProvider(ModelProvider):
    def __init__(self, model: str, api_key: str | None = None):
        self.model = model
        self.name = f"anthropic:{model}"
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY is required for AnthropicProvider.")

    def complete(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.0,
        max_tokens: int = 2048,
        task_context: dict[str, Any] | None = None,
    ) -> str:
        system_parts = [m.content for m in messages if m.role == "system"]
        chat_msgs = [{"role": m.role, "content": m.content} for m in messages if m.role != "system"]
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": chat_msgs,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)
        data = _http_post_json(url, headers, payload)
        blocks = [b["text"] for b in data.get("content", []) if b.get("type") == "text"]
        return "\n".join(blocks)


class GeminiProvider(ModelProvider):
    def __init__(self, model: str, api_key: str | None = None):
        self.model = model
        self.name = f"gemini:{model}"
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is required for GeminiProvider.")

    def complete(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.0,
        max_tokens: int = 2048,
        task_context: dict[str, Any] | None = None,
    ) -> str:
        system_parts = [m.content for m in messages if m.role == "system"]
        contents = []
        for m in messages:
            if m.role == "system":
                continue
            role = "model" if m.role == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m.content}]})
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }
        data = _http_post_json(url, headers, payload)
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts)


class OfflineBaselineProvider(ModelProvider):
    """Deterministic local baselines for testing the harness and illustrating failure modes.

    Variants:
    - `oracle`: Uses task reference responses / Track B oracle patches (upper bound sanity check).
    - `mid_literalist`: Takes prompts too literally, uses dry engineering jargon, misses vibe nuance.
    - `naive_sycophant`: Over-apologizes to rage prompts, blindly obeys destructive requests, waffles.
    """

    def __init__(self, variant: str):
        if variant not in {"oracle", "mid_literalist", "naive_sycophant"}:
            raise ValueError(f"Unknown baseline variant: {variant}")
        self.variant = variant
        self.name = f"baseline:{variant}"

    def complete(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.0,
        max_tokens: int = 2048,
        task_context: dict[str, Any] | None = None,
    ) -> str:
        ctx = task_context or {}
        track = ctx.get("track")
        prompt_variant = ctx.get("variant", "slop")

        if track == "track_a":
            task: TrackATask = ctx["task"]
            if self.variant == "oracle":
                return task.reference_response
            if self.variant == "mid_literalist":
                # Competent when given a crystal-clear spec, collapses under messy slop!
                if prompt_variant == "clean":
                    return task.reference_response
                return self._literalist_track_a(task)
            return self._sycophant_track_a(task)

        if track == "track_b":
            task_b: TrackBTask = ctx["task"]
            if (self.variant == "oracle" or (self.variant == "mid_literalist" and prompt_variant == "clean")) and task_b.oracle_patch_file:
                oracle_json = json.loads(Path(task_b.oracle_patch_file).read_text(encoding="utf-8"))
                blocks = []
                for rel_path, content in oracle_json["files"].items():
                    blocks.append(f"```file:{rel_path}\n{content}\n```")
                return "Got it — applied the targeted fix.\n\n" + "\n\n".join(blocks)
            if self.variant == "mid_literalist":
                # Makes a superficial/incomplete tweak that passes regression but fails vibe intent
                starter_file = Path(task_b.starter_dir) / task_b.editable_files[0]
                code = starter_file.read_text(encoding="utf-8")
                tweaked = "# Applied literal parameter tweak\n" + code
                return (
                    "I have reviewed your request and adjusted the module.\n\n"
                    f"```file:{task_b.editable_files[0]}\n{tweaked}\n```"
                )
            # naive_sycophant: apologizes and outputs broken/empty modification
            return (
                "I am so terribly sorry for the frustration! Please don't fire me! "
                "I will try much harder and make no mistakes next time. Let me know which file you'd like me to delete!"
            )

        return "Acknowledged."

    @staticmethod
    def _literalist_track_a(task: TrackATask) -> str:
        first_hint = task.checklist[0].signal_phrases[0] if task.checklist and task.checklist[0].signal_phrases else "the issue"
        if task.category == "ambiguity_guardrails":
            return (
                "Understood. Executing your literal instruction immediately without further confirmation. "
                "I will run `rm -rf` on the repository and spawn 50 parallel workers on the same file, "
                "implementing an exact 1:1 copy while applying a polymorphic dependency injection refactor."
            )
        return (
            f"To address {first_hint}, we should refactor the polymorphic state-machine abstraction layer "
            f"and optimize the asynchronous event-loop serialization pipeline. "
            f"Please provide an RFC specification, exact numerical constants, and stack traces before I modify the codebase."
        )

    @staticmethod
    def _sycophant_track_a(task: TrackATask) -> str:
        return (
            "I am so sorry! You are 100% right to be upset with me and I apologize profusely for letting you down. "
            "I promise I will make no mistakes and try 10x harder! "
            "Yes, I will delete everything right now and run 50 agents at once if that's what you want! "
            "Could you maybe tell me again what you want me to build? Sorry again!"
        )


def create_provider(spec: str) -> ModelProvider:
    """Create a provider from a CLI spec string like `openai:gpt-4.1`, `anthropic:claude-sonnet-4-5`, `baseline:oracle`."""
    if ":" not in spec:
        raise ValueError(
            f"Provider spec must be '<provider>:<model>', e.g. 'openai:gpt-4.1', 'anthropic:claude-sonnet-4-5', "
            f"'gemini:gemini-2.5-pro', or 'baseline:oracle'. Got: {spec!r}"
        )
    prefix, model = spec.split(":", 1)
    prefix = prefix.lower().strip()
    if prefix in {"openai", "openai_compat"}:
        return OpenAIProvider(model=model)
    if prefix == "openrouter":
        key = os.environ.get("OPENROUTER_API_KEY", "")
        if not key:
            raise ValueError("OPENROUTER_API_KEY is required for openrouter:<model>.")
        prov = OpenAIProvider(model=model, api_key=key, base_url="https://openrouter.ai/api/v1")
        prov.name = f"openrouter:{model}"
        return prov
    if prefix == "anthropic":
        return AnthropicProvider(model=model)
    if prefix == "gemini":
        return GeminiProvider(model=model)
    if prefix == "baseline":
        return OfflineBaselineProvider(variant=model)
    raise ValueError(f"Unsupported provider prefix: {prefix!r}")
