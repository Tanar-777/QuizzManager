from unittest.mock import patch, MagicMock
import httpx
import pytest
from core.llm_config import LLMConfig
from core.connection_tester import CheckResult, ConnectionTester

_ANTHROPIC = LLMConfig(
    provider="anthropic", model="claude-haiku-4-5-20251001",
    base_url="", temperature=0.7, max_tokens=10,
)
_OPENAI = LLMConfig(
    provider="openai", model="gpt-4o",
    base_url="https://api.openai.com/v1", temperature=0.7, max_tokens=10,
)


def _run(config, api_key, get_return=None, post_return=None,
         get_side=None, post_side=None):
    results = []
    with patch("httpx.Client") as mock_cls:
        client = MagicMock()
        mock_cls.return_value.__enter__.return_value = client
        mock_cls.return_value.__exit__.return_value = False
        if get_side:
            client.get.side_effect = get_side
        elif get_return is not None:
            client.get.return_value = get_return
        if post_side:
            client.post.side_effect = post_side
        elif post_return is not None:
            client.post.return_value = post_return
        ConnectionTester().run(config, api_key, lambda i, r: results.append((i, r)))
    return results


def test_check1_fails_when_api_key_is_none():
    results = _run(_ANTHROPIC, None)
    assert len(results) == 1
    assert results[0] == (0, CheckResult("Clé présente", "fail", "Aucune clé API enregistrée"))


def test_check1_passes_with_key():
    get_ok = MagicMock(status_code=200)
    post_ok = MagicMock(status_code=200)
    post_ok.json.return_value = {"content": [{"type": "text", "text": "OK"}]}
    results = _run(_ANTHROPIC, "sk-ant-xxx", get_return=get_ok, post_return=post_ok)
    assert results[0][1].status == "pass"


def test_check2_fails_on_timeout():
    results = _run(_ANTHROPIC, "sk-ant-xxx",
                   get_side=httpx.TimeoutException("timeout"))
    assert len(results) == 2
    assert results[1][1].status == "fail"
    assert "Délai dépassé" in results[1][1].message


def test_check2_fails_on_connection_error():
    results = _run(_ANTHROPIC, "sk-ant-xxx",
                   get_side=httpx.ConnectError("refused"))
    assert results[1][1].status == "fail"


def test_check3_fails_on_401():
    get_ok = MagicMock(status_code=200)
    post_401 = MagicMock(status_code=401)
    results = _run(_ANTHROPIC, "bad-key", get_return=get_ok, post_return=post_401)
    assert results[2][1].status == "fail"
    assert "Clé invalide" in results[2][1].message


def test_check3_fails_on_403():
    get_ok = MagicMock(status_code=200)
    post_403 = MagicMock(status_code=403)
    results = _run(_ANTHROPIC, "bad-key", get_return=get_ok, post_return=post_403)
    assert results[2][1].status == "fail"


def test_check4_fails_when_content_key_missing_anthropic():
    get_ok = MagicMock(status_code=200)
    post_ok = MagicMock(status_code=200)
    post_ok.json.return_value = {"unexpected_key": []}
    results = _run(_ANTHROPIC, "sk-ant-xxx", get_return=get_ok, post_return=post_ok)
    assert results[3][1].status == "fail"
    assert "content" in results[3][1].message


def test_check4_fails_when_choices_key_missing_openai():
    get_ok = MagicMock(status_code=200)
    post_ok = MagicMock(status_code=200)
    post_ok.json.return_value = {"unexpected_key": []}
    results = _run(_OPENAI, "sk-xxx", get_return=get_ok, post_return=post_ok)
    assert results[3][1].status == "fail"
    assert "choices" in results[3][1].message


def test_check5_fails_when_text_is_empty_anthropic():
    get_ok = MagicMock(status_code=200)
    post_ok = MagicMock(status_code=200)
    post_ok.json.return_value = {"content": [{"type": "text", "text": ""}]}
    results = _run(_ANTHROPIC, "sk-ant-xxx", get_return=get_ok, post_return=post_ok)
    assert results[4][1].status == "fail"


def test_all_pass_anthropic():
    get_ok = MagicMock(status_code=200)
    post_ok = MagicMock(status_code=200)
    post_ok.json.return_value = {"content": [{"type": "text", "text": "OK"}]}
    results = _run(_ANTHROPIC, "sk-ant-xxx", get_return=get_ok, post_return=post_ok)
    assert len(results) == 5
    assert all(r.status == "pass" for _, r in results)


def test_all_pass_openai():
    get_ok = MagicMock(status_code=200)
    post_ok = MagicMock(status_code=200)
    post_ok.json.return_value = {"choices": [{"message": {"content": "OK"}}]}
    results = _run(_OPENAI, "sk-xxx", get_return=get_ok, post_return=post_ok)
    assert len(results) == 5
    assert all(r.status == "pass" for _, r in results)


def test_callback_called_in_order():
    get_ok = MagicMock(status_code=200)
    post_ok = MagicMock(status_code=200)
    post_ok.json.return_value = {"content": [{"type": "text", "text": "OK"}]}
    results = _run(_ANTHROPIC, "sk-ant-xxx", get_return=get_ok, post_return=post_ok)
    assert [i for i, _ in results] == [0, 1, 2, 3, 4]
