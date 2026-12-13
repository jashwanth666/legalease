"""Unit tests for LLMService provider selection, Groq/Gemini error handling, and health status."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from pydantic import BaseModel
import pytest

from backend.config import Settings
from backend.main import create_app
from backend.services.llm_service import (
    LLMInvocationError,
    LLMService,
    LLMUnavailableError,
    classify_llm_exception,
    reset_provider_connectivity,
)


class _DummyOutput(BaseModel):
    summary: str
    score: int


@pytest.fixture(autouse=True)
def _clear_connectivity_cache():
    reset_provider_connectivity()
    yield
    reset_provider_connectivity()


def test_groq_provider_selected_when_configured():
    settings = Settings(
        groq_api_key="gsk_test_groq_key_123",
        groq_model="qwen/qwen3.8-27b",
        gemini_api_key="AIza_test_gemini_key",
        gemini_model="gemini-2.5-flash",
    )
    with patch("backend.services.llm_service.get_settings", return_value=settings):
        svc = LLMService()
        assert svc.provider == "groq"
        assert svc.model_name == "qwen/qwen3.8-27b"
        assert svc.is_available is True


def test_gemini_fallback_when_groq_missing():
    settings = Settings(
        groq_api_key="",
        gemini_api_key="AIza_test_gemini_key",
        gemini_model="gemini-2.5-flash",
    )
    with patch("backend.services.llm_service.get_settings", return_value=settings):
        svc = LLMService()
        assert svc.provider == "gemini"
        assert svc.model_name == "gemini-2.5-flash"
        assert svc.is_available is True


def test_missing_api_key_raises_llm_unavailable():
    settings = Settings(groq_api_key="", gemini_api_key="")
    with patch("backend.services.llm_service.get_settings", return_value=settings):
        svc = LLMService()
        assert svc.is_available is False
        assert svc.last_status == "missing_key"
        with pytest.raises(LLMUnavailableError) as exc_info:
            svc.invoke_text("sys", "user")
        assert exc_info.value.status_label == "missing_key"


def test_provider_aware_exception_classification():
    status_g, reason_g = classify_llm_exception(Exception("401 Invalid API key"), provider="groq")
    assert status_g == "invalid_credentials"
    assert reason_g.startswith("Groq ")
    assert "Gemini" not in reason_g

    status_gem, reason_gem = classify_llm_exception(Exception("403 PermissionDenied"), provider="gemini")
    assert status_gem == "invalid_credentials"
    assert reason_gem.startswith("Gemini ")

    status_rl, reason_rl = classify_llm_exception(Exception("429 rate_limit exceeded"), provider="groq")
    assert status_rl == "rate_limited"
    assert reason_rl == "Groq API rate limit or quota exceeded."


def test_groq_invalid_credentials_and_rate_limit_invocation():
    settings = Settings(groq_api_key="gsk_test_groq_key", groq_model="qwen/qwen3.8-27b")
    mock_chat = MagicMock()
    mock_chat.invoke.side_effect = Exception("401 Invalid API key provided")

    with patch("backend.services.llm_service.get_settings", return_value=settings), patch(
        "langchain_openai.ChatOpenAI", return_value=mock_chat
    ):
        svc = LLMService()
        with pytest.raises(LLMInvocationError) as exc_info:
            svc.invoke_text("sys", "user")
        assert exc_info.value.status_label == "invalid_credentials"
        assert "Groq" in exc_info.value.reason
        assert "Gemini" not in exc_info.value.reason

    # Rate limit retries and surfaces Groq-specific error
    mock_rl_chat = MagicMock()
    mock_rl_chat.invoke.side_effect = Exception("429 rate_limit_exceeded")
    with patch("backend.services.llm_service.get_settings", return_value=settings), patch(
        "langchain_openai.ChatOpenAI", return_value=mock_rl_chat
    ):
        svc = LLMService()
        with pytest.raises(LLMInvocationError) as rl_exc:
            svc.invoke_text("sys", "user")
        assert rl_exc.value.status_label == "rate_limited"
        assert rl_exc.value.reason == "Groq API rate limit or quota exceeded."
        assert mock_rl_chat.invoke.call_count == 3


def test_groq_structured_pydantic_output():
    settings = Settings(groq_api_key="gsk_test_groq_key", groq_model="qwen/qwen3.8-27b")
    expected = _DummyOutput(summary="Verified contract", score=85)
    mock_structured = MagicMock()
    mock_structured.invoke.return_value = expected
    mock_chat = MagicMock()
    mock_chat.with_structured_output.return_value = mock_structured

    with patch("backend.services.llm_service.get_settings", return_value=settings), patch(
        "langchain_openai.ChatOpenAI", return_value=mock_chat
    ) as chat_cls:
        svc = LLMService()
        out = svc.invoke_structured("sys", "user", _DummyOutput)
        assert isinstance(out, _DummyOutput)
        assert out.summary == "Verified contract"
        assert out.score == 85
        assert svc.last_status == "ok"
        assert chat_cls.call_args.kwargs["base_url"] == "https://api.groq.com/openai/v1"
        assert chat_cls.call_args.kwargs["model"] == "qwen/qwen3.8-27b"


def test_health_distinguishes_configured_connected_and_unavailable():
    # 1. Not configured
    no_key = Settings(groq_api_key="", gemini_api_key="")
    with patch("backend.main.get_settings", return_value=no_key), patch(
        "backend.services.llm_service.get_settings", return_value=no_key
    ):
        client = TestClient(create_app())
        data = client.get("/health").json()
        assert data["llm_status"] == "not_configured"

    # 2. Configured (unverified)
    with_key = Settings(groq_api_key="gsk_test_key", groq_model="qwen/qwen3.8-27b")
    with patch("backend.main.get_settings", return_value=with_key), patch(
        "backend.services.llm_service.get_settings", return_value=with_key
    ):
        client = TestClient(create_app())
        data = client.get("/health").json()
        assert data["llm_status"] == "configured"
        assert data["groq_configured"] is True

        # 3. Connected when verify_llm=true succeeds
        mock_chat = MagicMock()
        mock_chat.invoke.return_value = SimpleNamespace(content="OK")
        with patch("langchain_openai.ChatOpenAI", return_value=mock_chat):
            verified = client.get("/health?verify_llm=true").json()
            assert verified["llm_status"] == "connected"

        # 4. Unavailable when verify_llm=true fails
        bad_chat = MagicMock()
        bad_chat.invoke.side_effect = Exception("401 Invalid API key")
        with patch("langchain_openai.ChatOpenAI", return_value=bad_chat):
            failed = client.get("/health?verify_llm=true").json()
            assert failed["llm_status"] == "unavailable"
            assert "Groq" in failed["llm_status_detail"]


def test_pipeline_nodes_select_groq_when_configured():
    """Pipeline runtime resolution must route to Groq when GROQ_API_KEY is configured."""
    from backend.graph.nodes import _resolve_runtime_paths

    groq_only = Settings(
        groq_api_key="gsk_pipeline_test_key",
        groq_model="qwen/qwen3.8-27b",
        gemini_api_key="",
    )
    with patch("backend.graph.nodes.get_settings", return_value=groq_only), patch(
        "backend.services.llm_service.get_settings", return_value=groq_only
    ):
        resolved = _resolve_runtime_paths(
            {
                "runtime_config": {
                    "groq_api_key": groq_only.groq_api_key,
                    "groq_model": groq_only.groq_model,
                    "gemini_api_key": "",
                    "gemini_model": groq_only.gemini_model,
                }
            }
        )
        llm = LLMService(api_key=resolved["api_key"], model_name=resolved["model_name"])
        assert llm.provider == "groq"
        assert llm.model_name == "qwen/qwen3.8-27b"
        assert llm.is_available is True
