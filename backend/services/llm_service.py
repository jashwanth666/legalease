"""LLM integration service wrapping local Ollama, Groq and Google Gemini via LangChain with safe fallbacks."""

import asyncio
import logging
import re
import threading
import time
from typing import TypeVar

from pydantic import BaseModel
from tenacity import retry, retry_if_exception

from backend.config import get_settings


logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

# In-memory connectivity status per provider ("connected", "unavailable")
_PROVIDER_CONNECTIVITY: dict[str, tuple[str, str | None]] = {}


def record_provider_connectivity(provider: str, status: str, detail: str | None = None) -> None:
    """Record latest verified connectivity state for an LLM provider."""
    _PROVIDER_CONNECTIVITY[provider.lower()] = (status, detail)


def get_provider_connectivity(provider: str) -> tuple[str, str | None] | None:
    """Return latest verified connectivity state (status, detail) for a provider, if any."""
    return _PROVIDER_CONNECTIVITY.get(provider.lower())


def reset_provider_connectivity() -> None:
    """Clear cached provider connectivity states (primarily for tests)."""
    _PROVIDER_CONNECTIVITY.clear()


def _format_provider_name(provider: str | None) -> str:
    norm = (provider or "LLM").strip().lower()
    if norm == "groq":
        return "Groq"
    if norm == "gemini":
        return "Gemini"
    if norm == "ollama":
        return "Ollama"
    return "LLM"


_PACER_LOCK = threading.Lock()
_NEXT_SLOT: dict[str, float] = {}


def _reserve_slot(provider: str, requests_per_minute: int) -> float:
    """Reserve the next call slot for a provider and return how long to wait for it (process-wide)."""
    if requests_per_minute <= 0:
        return 0.0
    with _PACER_LOCK:
        now = time.monotonic()
        slot = max(now, _NEXT_SLOT.get(provider, 0.0))
        _NEXT_SLOT[provider] = slot + 60.0 / requests_per_minute
        return slot - now


def reset_llm_pacer() -> None:
    """Forget reserved call slots (tests)."""
    with _PACER_LOCK:
        _NEXT_SLOT.clear()


def parse_retry_after(message: str) -> float | None:
    """Read the wait a provider asks for in a rate-limit error ("retry in 12.4s", "retryDelay: '12s'")."""
    match = re.search(r"(?:retry in|try again in|retrydelay\W{1,6})\s*(?:(\d+)m)?\s*([\d.]+)\s*s", message, re.I)
    if not match:
        return None
    return int(match.group(1) or 0) * 60 + float(match.group(2))


def _is_daily_quota(message: str) -> bool:
    """A per-day quota will not recover within a retry window, so retrying only wastes time."""
    return bool(re.search(r"per ?day|requests per day|\brpd\b|\btpd\b", message, re.I))


def _has_status_code(message: str, code: str) -> bool:
    """Match an HTTP status code as a whole number, not as digits inside e.g. "12.4031s"."""
    return re.search(rf"(?<![\d.]){code}(?!\d|\.\d)", message) is not None


def classify_llm_exception(exc: BaseException, provider: str = "LLM") -> tuple[str, str]:
    """Map an LLM exception into an explicit status label and provider-aware safe diagnostic reason."""
    if isinstance(exc, LLMUnavailableError):
        return exc.status_label, exc.reason
    if isinstance(exc, LLMInvocationError):
        return exc.status_label, exc.reason

    label = _format_provider_name(provider)
    msg = str(exc).lower()
    exc_name = type(exc).__name__.lower()

    if label == "Ollama":
        if any(tok in msg for tok in ("connection refused", "connecterror", "failed to connect", "actively refused", "10061")) or "connecterror" in exc_name:
            return "transient_error", "Local Ollama server is not reachable. Start Ollama (ollama serve) and retry."
        if "not found" in msg and ("model" in msg or "pull" in msg):
            return "model_error", "Configured Ollama model is not installed. Run 'ollama pull <model>' first."

    if any(tok in msg or tok in exc_name for tok in ("ratelimit", "rate_limit", "rate limit", "resourceexhausted", "resource_exhausted", "quota")) or _has_status_code(msg, "429"):
        return "rate_limited", f"{label} API rate limit or quota exceeded."
    if any(tok in msg for tok in ("api_key_invalid", "invalid api key", "api key not valid", "unauthenticated", "permissiondenied", "permission_denied")) or _has_status_code(msg, "401") or _has_status_code(msg, "403"):
        return "invalid_credentials", f"{label} API credentials were rejected or lack permission."
    if any(tok in msg for tok in ("notfound", "not_found", "model is not found", "model_not_found", "does not exist", "invalidargument", "invalid_argument")) or _has_status_code(msg, "404"):
        return "model_error", f"Configured {label} model is invalid or unavailable."
    if any(tok in exc_name or tok in msg for tok in ("validationerror", "outputparserexception", "jsondecodeerror", "malformed", "none was returned")):
        return "malformed_output", f"{label} returned malformed or invalid structured output."
    if isinstance(exc, (TimeoutError, ConnectionError, OSError)) or any(
        tok in exc_name or tok in msg
        for tok in ("connect", "timeout", "remoteprotocol", "unavailable", "503", "502", "504")
    ):
        return "transient_error", f"Temporary network or timeout error reaching {label} API."
    return "unknown_error", f"{label} request failed ({type(exc).__name__})."


def _is_transient_error(exc: BaseException) -> bool:
    if isinstance(exc, (LLMUnavailableError, LLMInvocationError)):
        return exc.status_label in {"rate_limited", "transient_error"}
    status_label, _ = classify_llm_exception(exc)
    return status_label in {"rate_limited", "transient_error"}


def _retry_wait(retry_state) -> float:
    exc = retry_state.outcome.exception()
    if getattr(exc, "status_label", None) == "rate_limited":
        asked = getattr(exc, "retry_after", None)
        delay = asked + 1.0 if asked else 10.0 * retry_state.attempt_number
        return min(delay, 65.0)
    if getattr(exc, "status_label", None) == "transient_error":
        # Overload (503) spikes usually clear in seconds, not milliseconds: 3s, 6s, 12s
        return min(3.0 * (2 ** (retry_state.attempt_number - 1)), 15.0)
    return min(0.5 * (2 ** (retry_state.attempt_number - 1)), 4.0)


def _retry_stop(retry_state) -> bool:
    exc = retry_state.outcome.exception()
    if getattr(exc, "status_label", None) == "rate_limited":
        if not getattr(exc, "retryable", True):
            return True
        return retry_state.attempt_number > get_settings().llm_rate_limit_retries
    return retry_state.attempt_number >= (4 if getattr(exc, "status_label", None) == "transient_error" else 3)


class LLMUnavailableError(Exception):
    """Raised when LLM credentials are missing or the LLM client cannot be initialized."""

    def __init__(self, reason: str = "LLM API key is not configured.", status_label: str = "missing_key") -> None:
        super().__init__(reason)
        self.reason = reason
        self.status_label = status_label


class LLMInvocationError(Exception):
    """Raised when an LLM invocation fails with a categorized diagnostic status."""

    def __init__(
        self, status_label: str, reason: str, retry_after: float | None = None, retryable: bool = True
    ) -> None:
        super().__init__(reason)
        self.status_label = status_label
        self.reason = reason
        self.retry_after = retry_after
        self.retryable = retryable


class LLMService:
    """Provides structured and plain-text calls to local Ollama, Groq or Google Gemini via LangChain."""

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str | None = None,
        provider: str | None = None,
    ) -> None:
        settings = get_settings()
        self.ollama_base_url = settings.ollama_base_url
        self.ollama_num_ctx = settings.ollama_num_ctx
        self.ollama_timeout = settings.ollama_timeout_seconds
        if (provider or "").lower() == "ollama" or (
            provider is None and api_key is None and settings.active_llm_provider == "ollama"
        ):
            # Local model: no API key needed; "ollama" is a placeholder so is_available is True.
            self.provider = "ollama"
            self.api_key = "ollama"
            self.model_name = model_name or settings.ollama_model
        elif api_key is not None:
            self.api_key = api_key.strip()
            self.provider = "groq" if self.api_key.startswith("gsk_") else "gemini"
            self.model_name = model_name or (settings.groq_model if self.provider == "groq" else settings.gemini_model)
        elif settings.has_groq_key and settings.active_llm_provider != "gemini":
            self.provider = "groq"
            self.api_key = settings.groq_api_key.strip()
            self.model_name = model_name or settings.groq_model
        else:
            self.provider = "gemini"
            self.api_key = (settings.gemini_api_key or "").strip()
            self.model_name = model_name or settings.gemini_model

        self.last_status: str = "ok" if self.is_available else "missing_key"
        self.last_error_reason: str | None = None if self.is_available else "LLM API key is not configured."

    def _pacing_delay(self) -> float:
        if self.provider not in {"groq", "gemini"}:
            return 0.0
        return _reserve_slot(self.provider, get_settings().llm_requests_per_minute)

    def _throttle(self) -> None:
        delay = self._pacing_delay()
        if delay > 0:
            time.sleep(delay)

    async def _athrottle(self) -> None:
        delay = self._pacing_delay()
        if delay > 0:
            await asyncio.sleep(delay)

    def _invocation_error(self, status_label: str, reason: str, exc: BaseException) -> "LLMInvocationError":
        raw = str(exc).replace(self.api_key, "<KEY>") if self.api_key else str(exc)
        logger.warning("%s call failed (%s): %s", _format_provider_name(self.provider), status_label, raw[:600])
        return LLMInvocationError(
            status_label, reason, retry_after=parse_retry_after(raw), retryable=not _is_daily_quota(raw)
        )

    def preferred_batch_size(self, default: int) -> int:
        """Clauses per call: Gemini takes larger batches, which means far fewer quota-limited calls."""
        if getattr(self, "provider", None) == "gemini":
            return max(default, get_settings().gemini_batch_size)
        return default

    def _structured_output_kwargs(self) -> dict:
        return {"method": "json_schema"} if self.provider == "ollama" else {}

    @property
    def is_available(self) -> bool:
        return bool(self.api_key and self.api_key not in {"your_gemini_api_key_here", "your_groq_api_key_here"})

    def _build_chat_model(self, temperature: float = 0.1):
        if not self.is_available:
            self.last_status = "missing_key"
            self.last_error_reason = "LLM API key is not configured."
            raise LLMUnavailableError(self.last_error_reason, status_label="missing_key")

        if self.provider == "ollama":
            try:
                from langchain_ollama import ChatOllama
            except ImportError as exc:
                self.last_status = "dependency_missing"
                self.last_error_reason = "langchain-ollama is not installed."
                raise LLMUnavailableError(self.last_error_reason, status_label="dependency_missing") from exc

            return ChatOllama(
                base_url=self.ollama_base_url,
                model=self.model_name,
                temperature=temperature,
                num_ctx=self.ollama_num_ctx,
                client_kwargs={"timeout": self.ollama_timeout},
            )

        if self.provider == "groq":
            try:
                from langchain_openai import ChatOpenAI
            except ImportError as exc:
                self.last_status = "dependency_missing"
                self.last_error_reason = "langchain-openai is not installed."
                raise LLMUnavailableError(self.last_error_reason, status_label="dependency_missing") from exc

            return ChatOpenAI(
                base_url="https://api.groq.com/openai/v1",
                api_key=self.api_key,
                model=self.model_name,
                temperature=temperature,
                max_retries=1,
            )

        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError as exc:
            self.last_status = "dependency_missing"
            self.last_error_reason = "langchain-google-genai is not installed."
            raise LLMUnavailableError(self.last_error_reason, status_label="dependency_missing") from exc

        return ChatGoogleGenerativeAI(
            model=self.model_name,
            google_api_key=self.api_key,
            temperature=temperature,
            max_retries=1,
        )

    @retry(
        reraise=True,
        stop=_retry_stop,
        wait=_retry_wait,
        retry=retry_if_exception(_is_transient_error),
    )
    def invoke_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
        temperature: float = 0.1,
    ) -> T:
        """Invoke Gemini with strict Pydantic structured output validation."""
        from langchain_core.messages import HumanMessage, SystemMessage

        llm = self._build_chat_model(temperature=temperature)
        structured_llm = llm.with_structured_output(schema, **self._structured_output_kwargs())
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        try:
            self._throttle()
            result = structured_llm.invoke(messages)
            if result is None:
                raise LLMInvocationError(
                    "malformed_output",
                    f"{_format_provider_name(self.provider)} returned an empty structured response.",
                )
            validated = result if isinstance(result, schema) else schema.model_validate(result)
            self.last_status = "ok"
            self.last_error_reason = None
            record_provider_connectivity(self.provider, "connected")
            return validated
        except (LLMUnavailableError, LLMInvocationError) as exc:
            self.last_status = exc.status_label
            self.last_error_reason = exc.reason
            record_provider_connectivity(self.provider, "unavailable", exc.reason)
            raise
        except Exception as exc:
            status_label, reason = classify_llm_exception(exc, provider=self.provider)
            self.last_status = status_label
            self.last_error_reason = reason
            record_provider_connectivity(self.provider, "unavailable", reason)
            raise self._invocation_error(status_label, reason, exc) from exc




    @retry(
        reraise=True,
        stop=_retry_stop,
        wait=_retry_wait,
        retry=retry_if_exception(_is_transient_error),
    )
    def invoke_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> str:
        """Invoke Gemini for plain-text generation."""
        from langchain_core.messages import HumanMessage, SystemMessage

        llm = self._build_chat_model(temperature=temperature)
        try:
            self._throttle()
            response = llm.invoke(
                [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt),
                ]
            )
            content = getattr(response, "content", response)
            if isinstance(content, list):
                parts = [
                    part.get("text", str(part)) if isinstance(part, dict) else str(part)
                    for part in content
                ]
                text_out = "\n".join(parts).strip()
            else:
                text_out = str(content).strip()
            self.last_status = "ok"
            self.last_error_reason = None
            record_provider_connectivity(self.provider, "connected")
            return text_out
        except (LLMUnavailableError, LLMInvocationError) as exc:
            self.last_status = exc.status_label
            self.last_error_reason = exc.reason
            record_provider_connectivity(self.provider, "unavailable", exc.reason)
            raise
        except Exception as exc:
            status_label, reason = classify_llm_exception(exc, provider=self.provider)
            self.last_status = status_label
            self.last_error_reason = reason
            record_provider_connectivity(self.provider, "unavailable", reason)
            raise self._invocation_error(status_label, reason, exc) from exc

    @retry(
        reraise=True,
        stop=_retry_stop,
        wait=_retry_wait,
        retry=retry_if_exception(_is_transient_error),
    )
    async def ainvoke_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
        temperature: float = 0.1,
    ) -> T:
        """Asynchronously invoke Gemini with strict Pydantic structured output validation."""
        from langchain_core.messages import HumanMessage, SystemMessage

        llm = self._build_chat_model(temperature=temperature)
        structured_llm = llm.with_structured_output(schema, **self._structured_output_kwargs())
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        try:
            await self._athrottle()
            result = await structured_llm.ainvoke(messages)
            if result is None:
                raise LLMInvocationError(
                    "malformed_output",
                    f"{_format_provider_name(self.provider)} returned an empty structured response.",
                )
            validated = result if isinstance(result, schema) else schema.model_validate(result)
            self.last_status = "ok"
            self.last_error_reason = None
            record_provider_connectivity(self.provider, "connected")
            return validated
        except (LLMUnavailableError, LLMInvocationError) as exc:
            self.last_status = exc.status_label
            self.last_error_reason = exc.reason
            record_provider_connectivity(self.provider, "unavailable", exc.reason)
            raise
        except Exception as exc:
            status_label, reason = classify_llm_exception(exc, provider=self.provider)
            self.last_status = status_label
            self.last_error_reason = reason
            record_provider_connectivity(self.provider, "unavailable", reason)
            raise self._invocation_error(status_label, reason, exc) from exc

    @retry(
        reraise=True,
        stop=_retry_stop,
        wait=_retry_wait,
        retry=retry_if_exception(_is_transient_error),
    )
    async def ainvoke_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> str:
        """Asynchronously invoke Gemini for plain-text generation."""
        from langchain_core.messages import HumanMessage, SystemMessage

        llm = self._build_chat_model(temperature=temperature)
        try:
            await self._athrottle()
            response = await llm.ainvoke(
                [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt),
                ]
            )
            content = getattr(response, "content", response)
            if isinstance(content, list):
                parts = [
                    part.get("text", str(part)) if isinstance(part, dict) else str(part)
                    for part in content
                ]
                text_out = "\n".join(parts).strip()
            else:
                text_out = str(content).strip()
            self.last_status = "ok"
            self.last_error_reason = None
            record_provider_connectivity(self.provider, "connected")
            return text_out
        except (LLMUnavailableError, LLMInvocationError) as exc:
            self.last_status = exc.status_label
            self.last_error_reason = exc.reason
            record_provider_connectivity(self.provider, "unavailable", exc.reason)
            raise
        except Exception as exc:
            status_label, reason = classify_llm_exception(exc, provider=self.provider)
            self.last_status = status_label
            self.last_error_reason = reason
            record_provider_connectivity(self.provider, "unavailable", reason)
            raise self._invocation_error(status_label, reason, exc) from exc



    def verify_connectivity(self) -> tuple[str, str | None]:
        """Run a lightweight live probe to distinguish Configured, Connected, and Unavailable."""
        if not self.is_available:
            return "not_configured", "No LLM API key is configured."
        try:
            self.invoke_text("Reply with OK.", "OK", temperature=0.0)
            return "connected", None
        except (LLMUnavailableError, LLMInvocationError) as exc:
            return "unavailable", exc.reason
        except Exception as exc:
            _, reason = classify_llm_exception(exc, provider=self.provider)
            record_provider_connectivity(self.provider, "unavailable", reason)
            return "unavailable", reason
