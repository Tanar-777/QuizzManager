# LLM Parameter Module — Design Spec
**Date:** 2026-04-16
**Status:** Approved

---

## 1. Goal

Add a self-contained LLM connectivity module to QuizManager. The module lets the user configure an LLM provider (Anthropic or OpenAI-compatible), store the API key securely, set optional generation defaults, and verify that the connection works — before any feature-level LLM integration is built.

---

## 2. Scope

**In scope:**
- Provider configuration (Anthropic / OpenAI-compatible)
- Secure API key storage via OS keychain (`keyring`)
- Optional global defaults (temperature, max_tokens)
- Per-profile override structure in config (reserved for future call sites)
- Test connection panel (5 sequential diagnostic checks)
- Gear button in sidebar header to open the modal

**Out of scope (future phases):**
- Per-call-site parameter profiles (structure reserved, UI deferred)
- Any actual LLM call from a feature (question generation, answer checking, etc.)

---

## 3. New Files

| File | Role |
|------|------|
| `core/llm_config.py` | `LLMConfig` dataclass + `LLMConfigManager` (load/save non-sensitive config, keyring interface) |
| `core/connection_tester.py` | `ConnectionTester` — runs 5 diagnostic checks, returns structured results |
| `ui/llm_settings_modal.py` | `LLMSettingsModal` — `CTkToplevel` with config form + test panel |

**Modified:**
| File | Change |
|------|--------|
| `ui/sidebar.py` | Add gear icon button to header; open `LLMSettingsModal` on click |
| `requirements.txt` | Add `keyring` and `httpx` |

---

## 4. Data Model

### 4.1 `app_config.json` — new `"llm"` key

```json
{
  "llm": {
    "provider": "anthropic",
    "model": "claude-sonnet-4-6",
    "base_url": "",
    "defaults": {
      "temperature": 0.7,
      "max_tokens": 1024
    },
    "profiles": {}
  }
}
```

- `provider`: `"anthropic"` | `"openai"`
- `base_url`: used only for `openai` provider (e.g. `https://api.openai.com/v1`)
- `defaults`: optional global defaults, overridable per call site
- `profiles`: empty dict now; future call sites add keys here (e.g. `"question_generation"`)

### 4.2 Keyring entries

| Service name | Username | Value |
|---|---|---|
| `QuizManager/anthropic` | `api_key` | Anthropic API key |
| `QuizManager/openai` | `api_key` | OpenAI-compatible API key |

Keys are never written to disk. The config form never pre-fills the key entry — it shows `••••••••` placeholder if a key exists in keyring, empty string otherwise.

### 4.3 `LLMConfig` dataclass

```python
@dataclass
class LLMConfig:
    provider: str          # "anthropic" | "openai"
    model: str
    base_url: str          # empty string for Anthropic
    temperature: float     # default 0.7
    max_tokens: int        # default 1024
```

---

## 5. Core Module — `LLMConfigManager`

```
load() → LLMConfig          reads from app_config.json["llm"], fills defaults for missing keys
save(config: LLMConfig)     writes non-sensitive fields back to app_config.json["llm"]
get_api_key(provider) → str | None    reads from keyring; None if not set
set_api_key(provider, key)            writes to keyring
has_api_key(provider) → bool          convenience check
```

`load()` is forward-compatible: missing keys fall back to defaults (same pattern as existing `ConfigManager`).

---

## 6. Core Module — `ConnectionTester`

Runs 5 checks sequentially. Stops at first failure.

| # | Name | Logic |
|---|------|-------|
| 1 | Clé présente | `LLMConfigManager.has_api_key(provider)` |
| 2 | Endpoint accessible | HTTP GET on `https://api.anthropic.com` (Anthropic) or the configured `base_url` (OpenAI), 5s timeout |
| 3 | Authentification | Send a minimal completion request; check HTTP status is not 401/403 |
| 4 | Format de réponse | Validate response JSON contains expected top-level fields (`content` for Anthropic, `choices` for OpenAI) |
| 5 | Aller-retour complet | Extract the response text from check 3's call; verify it is non-empty |

Checks 3–5 share a single HTTP call made in check 3 — each subsequent check only validates a deeper layer of the same response.

**`CheckResult` dataclass:**
```python
@dataclass
class CheckResult:
    name: str
    status: str   # "idle" | "running" | "pass" | "fail"
    message: str  # empty on pass, error detail on fail
```

`ConnectionTester.run(config, api_key, callback)` — runs checks one by one, calls `callback(index, result)` after each so the UI can update incrementally.

Uses `httpx` (sync) for HTTP calls — no async complexity needed at this stage.

---

## 7. UI — `LLMSettingsModal`

A `CTkToplevel` window (~420×580px), non-resizable. Opens from gear button in sidebar header.

### 7.1 Config form (top half)

```
[ Anthropic ] [ OpenAI-compatible ]   ← CTkSegmentedButton

API Key:  [••••••••••••••  👁]  [ Enregistrer la clé ]
          "Clé enregistrée" / "Aucune clé" status label

Modèle:   [________________________]

Base URL: [________________________]   ← hidden when provider = Anthropic

── Paramètres par défaut ──────────────
Température:  ←──●──→  0.7
Max tokens:   [1024    ]

                        [ Sauvegarder ]
```

- Provider switch shows/hides Base URL field.
- "Enregistrer la clé" saves key to keyring immediately; updates status label.
- "Sauvegarder" writes all non-sensitive fields to `app_config.json`.

### 7.2 Test panel (bottom half)

```
[ Tester la connexion ]

  ⟳  Clé présente
  ⟳  Endpoint accessible
     Authentification
     Format de réponse
     Aller-retour complet
```

- Button triggers `ConnectionTester.run()` in a background thread.
- Each check row updates to `✓` (green) or `✗` (red) + inline error message.
- Button is disabled while tests are running.

---

## 8. Sidebar Change

A small gear button (`⚙`) added to the sidebar header row, right-aligned, opens `LLMSettingsModal`. Styled to match existing sidebar aesthetics (transparent background, muted icon color).

---

## 9. Error Handling

| Scenario | Behaviour |
|---|---|
| `keyring` unavailable | Falls back gracefully; shows warning in modal that secure storage is unavailable |
| Network timeout | Check 2 fails with "Délai dépassé (5s)" |
| 401 / 403 | Check 3 fails with "Clé invalide ou non autorisée" |
| Unexpected JSON | Check 4 fails with "Format de réponse inattendu" |
| Any unhandled exception | Check at that step fails with the exception message |

---

## 10. Dependencies Added

| Package | Use |
|---|---|
| `keyring` | OS keychain read/write |
| `httpx` | Sync HTTP for connection tests |
