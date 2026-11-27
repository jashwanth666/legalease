"""LLM integration service wrapping Groq and Google Gemini via LangChain with safe fallbacks."""

import logging
from typing import TypeVar

from pydantic import BaseModel
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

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
    return "LLM"


def classify_llm_exception(exc: BaseException, provider: str = "LLM") -> tuple[str, str]:
    """Map an LLM exception into an explicit status label and provider-aware safe diagnostic reason."""
    if isinstance(exc, LLMUnavailableError):
        return exc.status_label, exc.reason
    if isinstance(exc, LLMInvocationError):
        return exc.status_label, exc.reason

    label = _format_provider_name(provider)
    msg = str(exc).lower()
    exc_name = type(exc).__name__.lower()

    if any(tok in msg for tok in ("api_key_invalid", "invalid api key", "api key not valid", "401", "unauthenticated", "permissiondenied", "permission_denied", "403")):
        return "invalid_credentials", f"{label} API credentials were rejected or lack permission."
    if any(tok in msg or tok in exc_name for tok in ("ratelimit", "rate_limit", "resourceexhausted", "resource_exhausted", "quota", "429")):
        return "rate_limited", f"{label} API rate limit or quota exceeded."
    if any(tok in msg for tok in ("notfound", "not_found", "404", "model is not found", "model_not_found", "does not exist", "invalidargument", "invalid_argument")):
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


class LLMUnavailableError(Exception):
    """Raised when LLM credentials are missing or the LLM client cannot be initialized."""

    def __init__(self, reason: str = "LLM API key is not configured.", status_label: str = "missing_key") -> None:
        super().__init__(reason)
        self.reason = reason
        self.status_label = status_label


class LLMInvocationError(Exception):
    """Raised when an LLM invocation fails with a categorized diagnostic status."""

    def __init__(self, status_label: str, reason: str) -> None:
        super().__init__(reason)
        self.status_label = status_label
        self.reason = reason


class LLMService:
    """Provides structured and plain-text calls to Groq or Google Gemini via LangChain."""

    def __init__(self, api_key: str | None = None, model_name: str | None = None) -> None:
        settings = get_settings()
        if api_key is not None:
            self.api_key = api_key.strip()
            self.provider = "groq" if self.api_key.startswith("gsk_") else "gemini"
            self.model_name = model_name or (settings.groq_model if self.provider == "groq" else settings.gemini_model)
        elif settings.has_groq_key:
            self.provider = "groq"
            self.api_key = settings.groq_api_key.strip()
            self.model_name = model_name or settings.groq_model
        else:
            self.provider = "gemini"
            self.api_key = (settings.gemini_api_key or "").strip()
            self.model_name = model_name or settings.gemini_model

        self.last_status: str = "ok" if self.is_available else "missing_key"
        self.last_error_reason: str | None = None if self.is_available else "LLM API key is not configured."

    @property
    def is_available(self) -> bool:
        return bool(self.api_key and self.api_key not in {"your_gemini_api_key_here", "your_groq_api_key_here"})

    def _build_chat_model(self, temperature: float = 0.1):
        if not self.is_available:
            self.last_status = "missing_key"
            self.last_error_reason = "LLM API key is not configured."
            raise LLMUnavailableError(self.last_error_reason, status_label="missing_key")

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
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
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
        structured_llm = llm.with_structured_output(schema)
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        try:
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
            raise LLMInvocationError(status_label, reason) from exc




    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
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
            raise LLMInvocationError(status_label, reason) from exc

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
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
        structured_llm = llm.with_structured_output(schema)
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        try:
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
            raise LLMInvocationError(status_label, reason) from exc

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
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
            raise LLMInvocationError(status_label, reason) from exc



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
