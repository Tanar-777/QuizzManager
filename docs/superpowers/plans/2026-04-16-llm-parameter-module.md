# LLM Parameter Module Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a provider-agnostic LLM configuration module with secure key storage and a 5-step connection test UI.

**Architecture:** `core/llm_config.py` owns the dataclass and config manager (file I/O + keyring). `core/connection_tester.py` owns the diagnostic logic. `ui/llm_settings_modal.py` owns the CTkToplevel form + test panel. The sidebar gets a gear button that opens the modal.

**Tech Stack:** Python 3.11+, customtkinter, keyring (OS keychain), httpx (sync HTTP), pytest

---

## File Map

| Action | Path | Responsibility |
|--------|------|----------------|
| Create | `core/llm_config.py` | `LLMConfig` dataclass + `LLMConfigManager` |
| Create | `core/connection_tester.py` | `CheckResult` dataclass + `ConnectionTester` |
| Create | `ui/llm_settings_modal.py` | `LLMSettingsModal` CTkToplevel |
| Create | `tests/test_llm_config.py` | Unit tests for config manager |
| Create | `tests/test_connection_tester.py` | Unit tests for connection tester |
| Modify | `requirements.txt` | Add `keyring` and `httpx` |
| Modify | `ui/sidebar.py` | Add gear button to header |
| Modify | `ui/app_window.py` | Instantiate `LLMConfigManager`, pass to `Sidebar` |

---

## Task 1: Add Dependencies

**Files:**
- Modify: `requirements.txt`

- [ ] **Step 1: Update requirements.txt**

Replace the file content with:

```
customtkinter>=5.2.0
pytest>=8.0.0
keyring>=24.0.0
httpx>=0.27.0
```

- [ ] **Step 2: Install dependencies**

```bash
pip install keyring>=24.0.0 httpx>=0.27.0
```

Expected: both packages install without error.

- [ ] **Step 3: Verify imports work**

```bash
python -c "import keyring; import httpx; print('OK')"
```

Expected: `OK`

- [ ] **Step 4: Commit**

```bash
git add requirements.txt
git commit -m "chore: add keyring and httpx dependencies"
```

---

## Task 2: LLMConfig Dataclass + LLMConfigManager

**Files:**
- Create: `core/llm_config.py`
- Create: `tests/test_llm_config.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_llm_config.py`:

```python
import json
from pathlib import Path
from unittest.mock import patch
import pytest
from core.llm_config import LLMConfig, LLMConfigManager


class _FakeCfg:
    """Minimal stand-in for ConfigManager that redirects to a temp file."""
    def __init__(self, path: Path):
        self._path = path
    def get_config_path(self) -> Path:
        return self._path


def test_load_returns_defaults_when_no_file(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    cfg = mgr.load()
    assert cfg.provider == "anthropic"
    assert cfg.model == "claude-sonnet-4-6"
    assert cfg.base_url == ""
    assert cfg.temperature == 0.7
    assert cfg.max_tokens == 1024


def test_load_reads_existing_llm_section(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({
        "llm": {
            "provider": "openai",
            "model": "gpt-4o",
            "base_url": "https://api.openai.com/v1",
            "defaults": {"temperature": 0.3, "max_tokens": 512},
            "profiles": {},
        }
    }))
    mgr = LLMConfigManager(_FakeCfg(p))
    cfg = mgr.load()
    assert cfg.provider == "openai"
    assert cfg.model == "gpt-4o"
    assert cfg.base_url == "https://api.openai.com/v1"
    assert cfg.temperature == 0.3
    assert cfg.max_tokens == 512


def test_save_writes_llm_section(tmp_path):
    p = tmp_path / "config.json"
    mgr = LLMConfigManager(_FakeCfg(p))
    mgr.save(LLMConfig(
        provider="anthropic", model="claude-haiku-4-5-20251001",
        base_url="", temperature=0.5, max_tokens=512,
    ))
    data = json.loads(p.read_text())
    assert data["llm"]["provider"] == "anthropic"
    assert data["llm"]["defaults"]["temperature"] == 0.5
    assert data["llm"]["defaults"]["max_tokens"] == 512


def test_save_preserves_other_top_level_keys(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({"courses": ["some/path"], "settings": {"randomize_order": False}}))
    mgr = LLMConfigManager(_FakeCfg(p))
    mgr.save(LLMConfig(provider="anthropic", model="claude-sonnet-4-6",
                       base_url="", temperature=0.7, max_tokens=1024))
    data = json.loads(p.read_text())
    assert data["courses"] == ["some/path"]
    assert data["settings"]["randomize_order"] is False


def test_save_preserves_existing_profiles(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({
        "llm": {"profiles": {"question_gen": {"temperature": 0.2}}}
    }))
    mgr = LLMConfigManager(_FakeCfg(p))
    mgr.save(LLMConfig(provider="anthropic", model="claude-sonnet-4-6",
                       base_url="", temperature=0.7, max_tokens=1024))
    data = json.loads(p.read_text())
    assert data["llm"]["profiles"]["question_gen"]["temperature"] == 0.2


def test_has_api_key_false_when_keyring_returns_none(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.get_password", return_value=None):
        assert mgr.has_api_key("anthropic") is False


def test_has_api_key_true_when_keyring_has_value(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.get_password", return_value="sk-ant-xxx"):
        assert mgr.has_api_key("anthropic") is True


def test_get_api_key_calls_correct_service(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.get_password", return_value="sk-ant-xxx") as mock_get:
        result = mgr.get_api_key("anthropic")
        mock_get.assert_called_once_with("QuizManager/anthropic", "api_key")
        assert result == "sk-ant-xxx"


def test_set_api_key_calls_correct_service(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.set_password") as mock_set:
        mgr.set_api_key("openai", "sk-openai-xxx")
        mock_set.assert_called_once_with("QuizManager/openai", "api_key", "sk-openai-xxx")


def test_keyring_unavailable_get_returns_none(tmp_path):
    import keyring.errors
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.get_password", side_effect=Exception("No backend")):
        assert mgr.get_api_key("anthropic") is None


def test_keyring_unavailable_set_does_not_raise(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.set_password", side_effect=Exception("No backend")):
        mgr.set_api_key("anthropic", "sk-xxx")  # must not raise
```

- [ ] **Step 2: Run tests — verify they all fail**

```bash
pytest tests/test_llm_config.py -v
```

Expected: `ImportError: cannot import name 'LLMConfig' from 'core.llm_config'` (file doesn't exist yet).

- [ ] **Step 3: Create `core/llm_config.py`**

```python
import json
import keyring
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from core.config_manager import ConfigManager

_KEYRING_USER = "api_key"
_DEFAULTS = {
    "provider": "anthropic",
    "model": "claude-sonnet-4-6",
    "base_url": "",
    "temperature": 0.7,
    "max_tokens": 1024,
}


@dataclass
class LLMConfig:
    provider: str    # "anthropic" | "openai"
    model: str
    base_url: str    # empty for Anthropic
    temperature: float
    max_tokens: int


class LLMConfigManager:
    def __init__(self, config_manager: "ConfigManager") -> None:
        self._path: Path = config_manager.get_config_path()

    # ── File I/O ──────────────────────────────────────────────────────────────

    def _read_raw(self) -> dict:
        if not self._path.exists():
            return {}
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def _write_raw(self, data: dict) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self._path)

    # ── Public API ────────────────────────────────────────────────────────────

    def load(self) -> LLMConfig:
        llm = self._read_raw().get("llm", {})
        defaults = llm.get("defaults", {})
        return LLMConfig(
            provider=llm.get("provider", _DEFAULTS["provider"]),
            model=llm.get("model", _DEFAULTS["model"]),
            base_url=llm.get("base_url", _DEFAULTS["base_url"]),
            temperature=defaults.get("temperature", _DEFAULTS["temperature"]),
            max_tokens=defaults.get("max_tokens", _DEFAULTS["max_tokens"]),
        )

    def save(self, config: LLMConfig) -> None:
        raw = self._read_raw()
        existing_profiles = raw.get("llm", {}).get("profiles", {})
        raw["llm"] = {
            "provider": config.provider,
            "model": config.model,
            "base_url": config.base_url,
            "defaults": {
                "temperature": config.temperature,
                "max_tokens": config.max_tokens,
            },
            "profiles": existing_profiles,
        }
        self._write_raw(raw)

    # ── Keyring ───────────────────────────────────────────────────────────────

    def get_api_key(self, provider: str) -> Optional[str]:
        try:
            return keyring.get_password(f"QuizManager/{provider}", _KEYRING_USER)
        except Exception:
            return None

    def set_api_key(self, provider: str, key: str) -> None:
        try:
            keyring.set_password(f"QuizManager/{provider}", _KEYRING_USER, key)
        except Exception:
            pass  # keyring unavailable; caller checks has_api_key after

    def has_api_key(self, provider: str) -> bool:
        return bool(self.get_api_key(provider))
```

- [ ] **Step 4: Run tests — verify they all pass**

```bash
pytest tests/test_llm_config.py -v
```

Expected: 11 tests PASSED.

- [ ] **Step 5: Commit**

```bash
git add core/llm_config.py tests/test_llm_config.py
git commit -m "feat: add LLMConfig dataclass and LLMConfigManager"
```

---

## Task 3: ConnectionTester

**Files:**
- Create: `core/connection_tester.py`
- Create: `tests/test_connection_tester.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_connection_tester.py`:

```python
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
```

- [ ] **Step 2: Run tests — verify they all fail**

```bash
pytest tests/test_connection_tester.py -v
```

Expected: `ImportError: cannot import name 'CheckResult' from 'core.connection_tester'`

- [ ] **Step 3: Create `core/connection_tester.py`**

```python
from dataclasses import dataclass
from typing import Callable, Optional

import httpx

from core.llm_config import LLMConfig

_ANTHROPIC_BASE = "https://api.anthropic.com"
_ANTHROPIC_MESSAGES = "https://api.anthropic.com/v1/messages"
_ANTHROPIC_VERSION = "2023-06-01"

CHECK_NAMES = [
    "Clé présente",
    "Endpoint accessible",
    "Authentification",
    "Format de réponse",
    "Aller-retour complet",
]


@dataclass
class CheckResult:
    name: str
    status: str   # "idle" | "running" | "pass" | "fail"
    message: str

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, CheckResult):
            return NotImplemented
        return self.name == other.name and self.status == other.status and self.message == other.message


class ConnectionTester:
    def run(
        self,
        config: LLMConfig,
        api_key: Optional[str],
        callback: Callable[[int, "CheckResult"], None],
    ) -> None:
        # Check 1 — key present
        if not api_key:
            callback(0, CheckResult(CHECK_NAMES[0], "fail", "Aucune clé API enregistrée"))
            return
        callback(0, CheckResult(CHECK_NAMES[0], "pass", ""))

        if config.provider == "anthropic":
            health_url = _ANTHROPIC_BASE
            completion_url = _ANTHROPIC_MESSAGES
        else:
            base = config.base_url.rstrip("/")
            health_url = base
            completion_url = f"{base}/chat/completions"

        with httpx.Client(timeout=5.0) as client:
            # Check 2 — endpoint reachable
            try:
                client.get(health_url)
                callback(1, CheckResult(CHECK_NAMES[1], "pass", ""))
            except httpx.TimeoutException:
                callback(1, CheckResult(CHECK_NAMES[1], "fail", "Délai dépassé (5s)"))
                return
            except Exception as exc:
                callback(1, CheckResult(CHECK_NAMES[1], "fail", str(exc)))
                return

            # Check 3 — auth (also retrieves response for checks 4-5)
            try:
                if config.provider == "anthropic":
                    headers = {
                        "x-api-key": api_key,
                        "anthropic-version": _ANTHROPIC_VERSION,
                        "content-type": "application/json",
                    }
                else:
                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "content-type": "application/json",
                    }
                payload = {
                    "model": config.model,
                    "max_tokens": 10,
                    "messages": [{"role": "user", "content": "Say OK"}],
                }
                response = client.post(completion_url, json=payload, headers=headers)
                if response.status_code in (401, 403):
                    callback(2, CheckResult(CHECK_NAMES[2], "fail",
                                            "Clé invalide ou non autorisée"))
                    return
                callback(2, CheckResult(CHECK_NAMES[2], "pass", ""))
            except Exception as exc:
                callback(2, CheckResult(CHECK_NAMES[2], "fail", str(exc)))
                return

            # Check 4 — response format
            try:
                data = response.json()
                if config.provider == "anthropic":
                    if "content" not in data:
                        callback(3, CheckResult(CHECK_NAMES[3], "fail",
                                                "Format de réponse inattendu (champ 'content' manquant)"))
                        return
                else:
                    if "choices" not in data:
                        callback(3, CheckResult(CHECK_NAMES[3], "fail",
                                                "Format de réponse inattendu (champ 'choices' manquant)"))
                        return
                callback(3, CheckResult(CHECK_NAMES[3], "pass", ""))
            except Exception as exc:
                callback(3, CheckResult(CHECK_NAMES[3], "fail",
                                        f"Format de réponse inattendu: {exc}"))
                return

            # Check 5 — non-empty text
            try:
                if config.provider == "anthropic":
                    text = data["content"][0].get("text", "")
                else:
                    text = data["choices"][0]["message"].get("content", "")
                if not text.strip():
                    callback(4, CheckResult(CHECK_NAMES[4], "fail", "Réponse vide reçue"))
                    return
                callback(4, CheckResult(CHECK_NAMES[4], "pass", ""))
            except Exception as exc:
                callback(4, CheckResult(CHECK_NAMES[4], "fail", str(exc)))
```

- [ ] **Step 4: Run tests — verify they all pass**

```bash
pytest tests/test_connection_tester.py -v
```

Expected: 12 tests PASSED.

- [ ] **Step 5: Run full test suite to check for regressions**

```bash
pytest -v
```

Expected: all tests PASSED.

- [ ] **Step 6: Commit**

```bash
git add core/connection_tester.py tests/test_connection_tester.py
git commit -m "feat: add ConnectionTester with 5-step diagnostic checks"
```

---

## Task 4: LLMSettingsModal UI

**Files:**
- Create: `ui/llm_settings_modal.py`

No automated tests for this task — CTk widgets require a display. Manual smoke test described in step 3.

- [ ] **Step 1: Create `ui/llm_settings_modal.py`**

```python
import threading
from typing import TYPE_CHECKING

import customtkinter as ctk

from core.connection_tester import CHECK_NAMES, CheckResult, ConnectionTester
from ui.theme import (
    ACCENT, ACCENT_HOVER, BG_SIDEBAR,
    FONT_BUTTON, FONT_SMALL, FONT_SIDEBAR, FONT_TINY,
    TEXT_DIM, TEXT_PRIMARY, TEXT_SECONDARY,
)

if TYPE_CHECKING:
    from core.llm_config import LLMConfigManager

_CHECK_ICON_IDLE    = "   "
_CHECK_ICON_RUNNING = "⟳  "
_CHECK_ICON_PASS    = "✓  "
_CHECK_ICON_FAIL    = "✗  "
_COLOR_PASS = "#22c55e"
_COLOR_FAIL = "#ef4444"
_COLOR_IDLE = "#5a6680"


class LLMSettingsModal(ctk.CTkToplevel):
    def __init__(self, parent, llm_config_manager: "LLMConfigManager"):
        super().__init__(parent)
        self._mgr = llm_config_manager
        self._tester = ConnectionTester()
        self._key_visible = False

        self.title("Configuration LLM")
        self.geometry("440x600")
        self.resizable(False, False)
        self.configure(fg_color=BG_SIDEBAR)
        self.grab_set()  # modal behaviour

        self._build()
        self._load()

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build(self):
        # Title
        ctk.CTkLabel(
            self, text="Paramètres LLM",
            text_color=TEXT_PRIMARY, font=FONT_SIDEBAR,
            anchor="w",
        ).pack(fill="x", padx=16, pady=(14, 10))

        ctk.CTkFrame(self, height=1, fg_color="#2a3347").pack(fill="x")

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=8)

        # ── Provider ──────────────────────────────────────────────────────────
        self._section(inner, "Fournisseur")
        self._provider_btn = ctk.CTkSegmentedButton(
            inner,
            values=["Anthropic", "OpenAI-compatible"],
            command=self._on_provider_change,
            font=FONT_SMALL,
        )
        self._provider_btn.set("Anthropic")
        self._provider_btn.pack(fill="x", pady=(2, 8))

        # ── API Key ───────────────────────────────────────────────────────────
        self._section(inner, "Clé API")
        key_row = ctk.CTkFrame(inner, fg_color="transparent")
        key_row.pack(fill="x", pady=(2, 0))
        key_row.columnconfigure(0, weight=1)

        self._key_entry = ctk.CTkEntry(
            key_row, show="•", placeholder_text="Aucune clé enregistrée",
            font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
        )
        self._key_entry.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self._eye_btn = ctk.CTkButton(
            key_row, text="👁", width=32, fg_color="transparent",
            hover_color="#2d3448", font=FONT_SMALL,
            command=self._toggle_key_visibility,
        )
        self._eye_btn.grid(row=0, column=1)

        self._save_key_btn = ctk.CTkButton(
            inner, text="Enregistrer la clé",
            fg_color=ACCENT, hover_color=ACCENT_HOVER, font=FONT_SMALL,
            command=self._save_key,
        )
        self._save_key_btn.pack(fill="x", pady=(4, 0))

        self._key_status = ctk.CTkLabel(
            inner, text="", text_color=TEXT_DIM, font=FONT_TINY, anchor="w",
        )
        self._key_status.pack(fill="x", pady=(2, 6))

        # ── Model ─────────────────────────────────────────────────────────────
        self._section(inner, "Modèle")
        self._model_entry = ctk.CTkEntry(
            inner, placeholder_text="claude-sonnet-4-6",
            font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
        )
        self._model_entry.pack(fill="x", pady=(2, 8))

        # ── Base URL (OpenAI only) ────────────────────────────────────────────
        self._base_url_label = ctk.CTkLabel(
            inner, text="BASE URL", text_color=TEXT_DIM,
            font=FONT_TINY, anchor="w",
        )
        self._base_url_entry = ctk.CTkEntry(
            inner, placeholder_text="https://api.openai.com/v1",
            font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
        )

        # ── Defaults ─────────────────────────────────────────────────────────
        ctk.CTkFrame(inner, height=1, fg_color="#2a3347").pack(fill="x", pady=(4, 4))
        self._section(inner, "Paramètres par défaut")

        temp_row = ctk.CTkFrame(inner, fg_color="transparent")
        temp_row.pack(fill="x", pady=(2, 0))
        ctk.CTkLabel(temp_row, text="Température", text_color=TEXT_SECONDARY,
                     font=FONT_SMALL).pack(side="left")
        self._temp_val = ctk.CTkLabel(temp_row, text="0.7", text_color=TEXT_PRIMARY,
                                      font=FONT_SMALL, width=30)
        self._temp_val.pack(side="right")
        self._temp_slider = ctk.CTkSlider(
            inner, from_=0.0, to=1.0, number_of_steps=10,
            command=self._on_temp_change,
        )
        self._temp_slider.set(0.7)
        self._temp_slider.pack(fill="x", pady=(2, 6))

        tok_row = ctk.CTkFrame(inner, fg_color="transparent")
        tok_row.pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(tok_row, text="Max tokens", text_color=TEXT_SECONDARY,
                     font=FONT_SMALL).pack(side="left")
        self._tokens_entry = ctk.CTkEntry(
            inner, placeholder_text="1024", width=80,
            font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
        )
        self._tokens_entry.pack(anchor="w", pady=(0, 4))

        ctk.CTkButton(
            inner, text="Sauvegarder",
            fg_color=ACCENT, hover_color=ACCENT_HOVER, font=FONT_BUTTON,
            command=self._save_config,
        ).pack(fill="x", pady=(4, 0))

        # ── Separator ────────────────────────────────────────────────────────
        ctk.CTkFrame(self, height=1, fg_color="#2a3347").pack(fill="x", pady=(8, 0))

        # ── Test panel ────────────────────────────────────────────────────────
        test_frame = ctk.CTkFrame(self, fg_color="transparent")
        test_frame.pack(fill="x", padx=16, pady=8)

        self._test_btn = ctk.CTkButton(
            test_frame, text="Tester la connexion",
            fg_color="#1e3a5f", hover_color="#1a3255", font=FONT_BUTTON,
            command=self._run_tests,
        )
        self._test_btn.pack(fill="x", pady=(0, 8))

        self._check_rows: list[tuple[ctk.CTkLabel, ctk.CTkLabel]] = []
        for name in CHECK_NAMES:
            row = ctk.CTkFrame(test_frame, fg_color="transparent")
            row.pack(fill="x", pady=1)
            icon_lbl = ctk.CTkLabel(
                row, text=_CHECK_ICON_IDLE, text_color=_COLOR_IDLE,
                font=FONT_SMALL, width=24, anchor="w",
            )
            icon_lbl.pack(side="left")
            name_lbl = ctk.CTkLabel(
                row, text=name, text_color=TEXT_DIM,
                font=FONT_SMALL, anchor="w",
            )
            name_lbl.pack(side="left", fill="x", expand=True)
            self._check_rows.append((icon_lbl, name_lbl))

        self._error_label = ctk.CTkLabel(
            test_frame, text="", text_color=_COLOR_FAIL,
            font=FONT_TINY, anchor="w", wraplength=380,
        )
        self._error_label.pack(fill="x", pady=(4, 0))

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _section(self, parent, text: str):
        ctk.CTkLabel(
            parent, text=text.upper(),
            text_color=TEXT_DIM, font=FONT_TINY, anchor="w",
        ).pack(fill="x", pady=(4, 0))

    # ── Load saved config ─────────────────────────────────────────────────────

    def _load(self):
        cfg = self._mgr.load()
        provider_label = "Anthropic" if cfg.provider == "anthropic" else "OpenAI-compatible"
        self._provider_btn.set(provider_label)
        self._on_provider_change(provider_label)

        self._model_entry.delete(0, "end")
        self._model_entry.insert(0, cfg.model)

        if cfg.base_url:
            self._base_url_entry.delete(0, "end")
            self._base_url_entry.insert(0, cfg.base_url)

        self._temp_slider.set(cfg.temperature)
        self._temp_val.configure(text=f"{cfg.temperature:.1f}")

        self._tokens_entry.delete(0, "end")
        self._tokens_entry.insert(0, str(cfg.max_tokens))

        has_key = self._mgr.has_api_key(cfg.provider)
        self._key_status.configure(
            text="Clé enregistrée ✓" if has_key else "Aucune clé",
            text_color=_COLOR_PASS if has_key else TEXT_DIM,
        )

    # ── Event handlers ────────────────────────────────────────────────────────

    def _on_provider_change(self, value: str):
        is_openai = value == "OpenAI-compatible"
        if is_openai:
            self._base_url_label.pack(fill="x", pady=(4, 0))
            self._base_url_entry.pack(fill="x", pady=(2, 8))
        else:
            self._base_url_label.pack_forget()
            self._base_url_entry.pack_forget()

        provider = "openai" if is_openai else "anthropic"
        has_key = self._mgr.has_api_key(provider)
        self._key_status.configure(
            text="Clé enregistrée ✓" if has_key else "Aucune clé",
            text_color=_COLOR_PASS if has_key else TEXT_DIM,
        )

    def _toggle_key_visibility(self):
        self._key_visible = not self._key_visible
        self._key_entry.configure(show="" if self._key_visible else "•")

    def _on_temp_change(self, value: float):
        self._temp_val.configure(text=f"{value:.1f}")

    def _save_key(self):
        key = self._key_entry.get().strip()
        if not key:
            return
        provider = self._current_provider()
        self._mgr.set_api_key(provider, key)
        self._key_entry.delete(0, "end")
        has_key = self._mgr.has_api_key(provider)
        self._key_status.configure(
            text="Clé enregistrée ✓" if has_key else "Échec de l'enregistrement",
            text_color=_COLOR_PASS if has_key else _COLOR_FAIL,
        )

    def _save_config(self):
        from core.llm_config import LLMConfig
        try:
            max_tokens = int(self._tokens_entry.get().strip() or "1024")
        except ValueError:
            max_tokens = 1024
        cfg = LLMConfig(
            provider=self._current_provider(),
            model=self._model_entry.get().strip() or "claude-sonnet-4-6",
            base_url=self._base_url_entry.get().strip(),
            temperature=round(self._temp_slider.get(), 1),
            max_tokens=max_tokens,
        )
        self._mgr.save(cfg)

    def _current_provider(self) -> str:
        return "openai" if self._provider_btn.get() == "OpenAI-compatible" else "anthropic"

    # ── Connection test ───────────────────────────────────────────────────────

    def _run_tests(self):
        self._test_btn.configure(state="disabled")
        self._error_label.configure(text="")
        for icon_lbl, name_lbl in self._check_rows:
            icon_lbl.configure(text=_CHECK_ICON_IDLE, text_color=_COLOR_IDLE)
            name_lbl.configure(text_color=TEXT_DIM)

        # Use current UI values (not saved config) so test reflects what the user sees
        from core.llm_config import LLMConfig
        try:
            max_tokens = int(self._tokens_entry.get().strip() or "1024")
        except ValueError:
            max_tokens = 1024
        provider = self._current_provider()
        cfg = LLMConfig(
            provider=provider,
            model=self._model_entry.get().strip() or "claude-sonnet-4-6",
            base_url=self._base_url_entry.get().strip(),
            temperature=round(self._temp_slider.get(), 1),
            max_tokens=max_tokens,
        )
        api_key = self._mgr.get_api_key(provider)

        threading.Thread(
            target=self._tester.run,
            args=(cfg, api_key, self._on_check_result),
            daemon=True,
        ).start()

    def _on_check_result(self, index: int, result: CheckResult):
        # Schedule UI update on main thread
        self.after(0, self._apply_check_result, index, result)

    def _apply_check_result(self, index: int, result: CheckResult):
        icon_lbl, name_lbl = self._check_rows[index]
        if result.status == "pass":
            icon_lbl.configure(text=_CHECK_ICON_PASS, text_color=_COLOR_PASS)
            name_lbl.configure(text_color=TEXT_PRIMARY)
        elif result.status == "fail":
            icon_lbl.configure(text=_CHECK_ICON_FAIL, text_color=_COLOR_FAIL)
            name_lbl.configure(text_color=_COLOR_FAIL)
            if result.message:
                self._error_label.configure(text=result.message)
        # Re-enable button when last check is done or any failure
        if index == len(CHECK_NAMES) - 1 or result.status == "fail":
            self._test_btn.configure(state="normal")
```

- [ ] **Step 2: Commit**

```bash
git add ui/llm_settings_modal.py
git commit -m "feat: add LLMSettingsModal with config form and test panel"
```

---

## Task 5: Wire Sidebar Gear Button + AppWindow

**Files:**
- Modify: `ui/sidebar.py` (lines 59-67 — `_build` header section)
- Modify: `ui/app_window.py` (lines 13-33 — imports and `__init__`)

- [ ] **Step 1: Update `ui/sidebar.py`**

Add `LLMConfigManager` import and `llm_config_manager` parameter. Replace the `_build` header section to add a gear button right-aligned.

Change the imports at the top of `ui/sidebar.py`:

```python
from pathlib import Path
from tkinter import filedialog
import tkinter.messagebox as mb
from typing import Callable
import customtkinter as ctk

from core.file_manager import FileManager
from core.llm_config import LLMConfigManager
from ui.settings_panel import SettingsPanel
from ui.theme import (
    BG_SIDEBAR, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, TEXT_QUIZ_BTN,
    ACCENT, ACCENT_HOVER, SIDEBAR_HOVER,
    DIFF_ICONS, DIFF_COLORS,
    FONT_SIDEBAR, FONT_SMALL, FONT_TINY,
)
```

Change `__init__` signature:

```python
    def __init__(
        self,
        parent,
        on_quiz_selected: Callable[[str, str], None],
        on_settings_changed: Callable[[dict], None],
        file_manager: FileManager,
        llm_config_manager: LLMConfigManager,
        **kwargs,
    ):
        super().__init__(parent, **kwargs)
        self._on_quiz_selected = on_quiz_selected
        self._on_settings_changed = on_settings_changed
        self._fm = file_manager
        self._llm_mgr = llm_config_manager
        self._connected_paths: set[str] = set()
        self._build()
```

Replace `_build` with a version that adds the gear button in the header row:

```python
    def _build(self):
        self.configure(fg_color=BG_SIDEBAR, width=240)
        self.pack_propagate(False)

        # Header row: course button + gear icon
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(12, 8))
        header.columnconfigure(0, weight=1)

        ctk.CTkButton(
            header, text="+ Ouvrir un dossier cours",
            command=self._open_course, font=FONT_SIDEBAR,
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        ctk.CTkButton(
            header, text="⚙", width=32,
            fg_color="transparent", hover_color=SIDEBAR_HOVER,
            font=FONT_SIDEBAR,
            command=self._open_llm_settings,
        ).grid(row=0, column=1)

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=6, pady=4)

        self._settings_panel = SettingsPanel(
            self,
            on_settings_changed=self._on_settings_changed,
        )
        self._settings_panel.pack(fill="x", side="bottom")
```

Add `_open_llm_settings` method at the end of the class (before `_render_course`):

```python
    def _open_llm_settings(self):
        from ui.llm_settings_modal import LLMSettingsModal
        LLMSettingsModal(self, self._llm_mgr)
```

- [ ] **Step 2: Update `ui/app_window.py`**

Replace the imports block at the top of `ui/app_window.py`:

```python
import logging
from typing import Optional
import customtkinter as ctk

from core.config_manager import ConfigManager
from core.file_manager import FileManager
from core.llm_config import LLMConfigManager
from core.models import Question
from core.quiz_engine import QuizEngine
from core.quiz_validator import QuizValidator
from ui.quiz_view import QuizView
from ui.sidebar import Sidebar
```

In `AppWindow.__init__`, add `LLMConfigManager` instantiation and pass it to `Sidebar`:

```python
    def __init__(self):
        super().__init__()
        self.title("QuizManager")
        self.geometry("1160x720")
        self.minsize(860, 520)

        self._fm = FileManager()
        self._engine = QuizEngine()
        self._cfg = ConfigManager()
        self._llm_cfg = LLMConfigManager(self._cfg)
        self._validator = QuizValidator()

        # Current quiz state
        self._current_course_path: Optional[str] = None
        self._current_quiz_path: Optional[str] = None
        self._current_meta: dict = {}
        self._current_questions: list[Question] = []
        self._current_issues: list = []
        self._current_session = None

        self._build()
        self._restore_config()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
```

In `_build`, pass `llm_config_manager` to `Sidebar`:

```python
    def _build(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._sidebar = Sidebar(
            self,
            on_quiz_selected=self._on_quiz_selected,
            on_settings_changed=self._on_settings_changed,
            file_manager=self._fm,
            llm_config_manager=self._llm_cfg,
        )
        self._sidebar.grid(row=0, column=0, sticky="nsw")

        self._quiz_view = QuizView(
            self,
            on_save=self._on_save,
        )
        self._quiz_view.grid(row=0, column=1, sticky="nsew")
```

- [ ] **Step 3: Run full test suite**

```bash
pytest -v
```

Expected: all tests PASSED. No regressions.

- [ ] **Step 4: Manual smoke test**

```bash
python main.py
```

Verify:
- App launches with a `⚙` button in the sidebar header (right of the course button)
- Clicking `⚙` opens the LLMSettingsModal
- Switching between "Anthropic" and "OpenAI-compatible" shows/hides the Base URL field
- Entering a key and clicking "Enregistrer la clé" updates the status label
- Clicking "Tester la connexion" runs the 5 checks sequentially and shows `⟳` then `✓` or `✗`

- [ ] **Step 5: Commit**

```bash
git add ui/sidebar.py ui/app_window.py
git commit -m "feat: wire LLM settings gear button in sidebar"
```
