from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request

from src.config import Settings
from src.infrastructure.llm.base import LLMClient, LLMError, LLMTimeoutError
from src.infrastructure.logging_config import log_llm_request

logger = logging.getLogger(__name__)


class OllamaClient(LLMClient):
    """Local Ollama chat client (no API key required)."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self.base_url = settings.ollama_base_url.rstrip("/")

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
    ) -> str:
        log_llm_request(
            logger,
            model=self.model,
            provider="ollama",
            token_estimate=self.estimate_tokens(messages),
        )

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }
        if json_mode:
            payload["format"] = "json"

        def _call() -> str:
            request = urllib.request.Request(
                url=f"{self.base_url}/api/chat",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(
                    request, timeout=self.timeout_seconds
                ) as response:
                    body = json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                raise LLMError(f"Ollama HTTP error ({exc.code}): {exc.reason}") from exc
            except TimeoutError as exc:
                raise LLMTimeoutError("Ollama request timed out") from exc
            except urllib.error.URLError as exc:
                raise LLMError(
                    f"Cannot reach Ollama at {self.base_url}. Is Ollama running?"
                ) from exc

            content = body.get("message", {}).get("content")
            if not content:
                raise LLMError("Ollama returned empty response")
            return str(content)

        return self._with_retry(_call)
