"""LLM call abstraction with graceful fallback.

Production deployment routes sub-agent reasoning through an LLM provider. To
keep this codebase runnable without network/model access, the default
``LLMClient`` raises ``LLMUnavailable`` on any call, which the orchestrator's
``on_error`` hook converts to a deterministic degraded result. When real
credentials are present (env ``ANTHROPIC_API_KEY`` etc.), wire the provider
here and the deterministic synthesizers are bypassed by setting
``use_llm=True`` on the client.

Implements retry/backoff per config.llm (max_retries, retry_backoff_seconds)
and a fallback to config.llm.fallback_model.
"""
from __future__ import annotations

import logging
import os
import time
from typing import Any, Callable

from .config import Config

log = logging.getLogger("sba.llm")


class LLMUnavailable(RuntimeError):
    """Raised when no LLM backend is configured / reachable."""


class LLMClient:
    """Thin abstraction. The default no-backend client always fails closed.

    Replace ``_call_provider`` with a real SDK call when credentials exist.
    """

    def __init__(self, cfg: Config, *, use_llm: bool | None = None) -> None:
        self.cfg = cfg
        self.model = cfg.get("llm", "model", default="claude-sonnet-4-5")
        self.fallback_model = cfg.get("llm", "fallback_model", default="claude-haiku-4-5")
        self.temperature = float(cfg.get("llm", "temperature", default=0.2))
        self.max_tokens = int(cfg.get("llm", "max_tokens", default=4096))
        self.timeout = int(cfg.get("llm", "timeout_seconds", default=60))
        self.max_retries = int(cfg.get("llm", "max_retries", default=3))
        self.backoff = float(cfg.get("llm", "retry_backoff_seconds", default=2))
        self.context_budget = int(cfg.get("llm", "context_budget_tokens", default=16000))
        # Auto-enable only when a key is present.
        self.use_llm = bool(use_llm) if use_llm is not None else bool(
            os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY")
        )

    def fit_context(self, messages: list[dict]) -> list[dict]:
        """Trim the assembled context to the token budget (char/4 heuristic)."""
        budget_chars = self.context_budget * 4
        kept: list[dict] = []
        running = 0
        for msg in reversed(messages):  # keep most recent
            size = len(str(msg.get("content", "")))
            if running + size > budget_chars and kept:
                break
            kept.insert(0, msg)
            running += size
        if not kept and messages:
            kept = [messages[0]]
        return kept

    def complete(self, prompt: str, *, system: str | None = None) -> str:
        if not self.use_llm:
            raise LLMUnavailable("no LLM backend configured (set ANTHROPIC_API_KEY or pass use_llm=True)")
        messages = [{"role": "system", "content": system or ""}, {"role": "user", "content": prompt}]
        messages = self.fit_context(messages)
        last_exc: Exception | None = None
        for model in (self.model, self.fallback_model):
            for attempt in range(self.max_retries + 1):
                try:
                    return self._call_provider(model, messages)
                except Exception as exc:  # network / provider error
                    last_exc = exc
                    wait = self.backoff * (2 ** attempt)
                    log.warning("LLM call to %s failed (attempt %d): %s; retry in %.1fs",
                                model, attempt + 1, exc, wait)
                    time.sleep(wait)
            log.warning("exhausted retries on %s, trying fallback model", model)
        raise LLMUnavailable(f"all LLM attempts failed: {last_exc}")

    def _call_provider(self, model: str, messages: list[dict]) -> str:
        """Provider hook. Implement with the real SDK in production.

        Raised ``LLMUnavailable`` here intentionally so the deterministic runtime
        is the only active path until a provider is wired.
        """
        raise LLMUnavailable(
            "_call_provider not wired to a real SDK. Wire anthropic.Anthropic().messages.create "
            "(or equivalent) here to enable LLM-backed sub-agents."
        )
