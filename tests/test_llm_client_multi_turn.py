# tests/test_llm_client_multi_turn.py
from unittest.mock import MagicMock, patch
import pytest
from core.llm_client import make_multi_turn_fn
from core.llm_config import LLMConfig


def _cfg_anthropic():
    return LLMConfig(provider="anthropic", model="claude-sonnet-4-6",
                     base_url="", temperature=0.7, max_tokens=1024)


def _cfg_openai():
    return LLMConfig(provider="openai", model="gpt-4o",
                     base_url="https://api.openai.com/v1",
                     temperature=0.7, max_tokens=1024)


def _mock_client(return_json):
    mock_resp = MagicMock()
    mock_resp.json.return_value = return_json
    mock_resp.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.post.return_value = mock_resp

    ctx = MagicMock()
    ctx.__enter__ = MagicMock(return_value=mock_client)
    ctx.__exit__ = MagicMock(return_value=False)
    return ctx, mock_client


def test_anthropic_multi_turn_returns_text():
    ctx, mock_client = _mock_client({"content": [{"text": "Réponse IA"}]})
    with patch("httpx.Client", return_value=ctx):
        fn = make_multi_turn_fn(_cfg_anthropic(), "sk-ant-test")
        result = fn([{"role": "user", "content": "Bonjour"}])
    assert result == "Réponse IA"


def test_anthropic_passes_full_history():
    ctx, mock_client = _mock_client({"content": [{"text": "ok"}]})
    messages = [
        {"role": "user", "content": "Question 1"},
        {"role": "assistant", "content": "Réponse 1"},
        {"role": "user", "content": "Question 2"},
    ]
    with patch("httpx.Client", return_value=ctx):
        fn = make_multi_turn_fn(_cfg_anthropic(), "sk-ant-test")
        fn(messages)
    call_payload = mock_client.post.call_args[1]["json"]
    assert call_payload["messages"] == messages


def test_openai_compatible_returns_text():
    ctx, mock_client = _mock_client(
        {"choices": [{"message": {"content": "OpenAI reply"}}]}
    )
    with patch("httpx.Client", return_value=ctx):
        fn = make_multi_turn_fn(_cfg_openai(), "sk-openai-test")
        result = fn([{"role": "user", "content": "Hello"}])
    assert result == "OpenAI reply"


def test_multi_turn_does_not_break_make_claude_fn():
    """make_claude_fn doit rester fonctionnel après l'ajout de make_multi_turn_fn."""
    from core.llm_client import make_claude_fn
    ctx, mock_client = _mock_client({"content": [{"text": "single turn"}]})
    with patch("httpx.Client", return_value=ctx):
        fn = make_claude_fn(_cfg_anthropic(), "sk-ant-test")
        result = fn("prompt simple")
    assert result == "single turn"
