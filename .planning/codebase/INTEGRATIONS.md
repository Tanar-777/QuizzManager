# External Integrations

**Analysis Date:** 2026-05-08

## APIs & External Services

**LLM Providers:**
- Anthropic Claude API - Primary model provider
  - SDK/Client: httpx (native HTTP client)
  - Endpoint: `https://api.anthropic.com/v1/messages`
  - Version header: `2023-06-01`
  - Auth: `x-api-key` header
  - Default model: `claude-sonnet-4-6`
  - Config file: `core/llm_config.py`, `core/llm_client.py`

- OpenAI-compatible APIs - Fallback provider support
  - SDK/Client: httpx
  - Endpoint: User-configured `base_url` + `/chat/completions`
  - Auth: `Authorization: Bearer {api_key}` header
  - Config file: `core/llm_config.py`, `core/llm_client.py`

## Data Storage

**Databases:**
- None - Application uses file-based JSON storage only

**File Storage:**
- Local filesystem only
- Course structure:
  - `03_COURS/` - Course notes (Markdown files)
  - `04_EXERCICES/templates/` - Quiz templates (JSON format)
  - `04_EXERCICES/Réponses/` - Session results (JSON format)
  - `02_EXTRACTION/` - PDF extraction outputs (text + PNG assets)
- Config: `ConfigManager` in `core/config_manager.py`

**Caching:**
- None - No caching layer detected

## Authentication & Identity

**Auth Provider:**
- None - Application uses API key authentication only

**Credential Storage:**
- System keyring integration via `keyring` library
- Keys stored under namespace: `QuizManager/{provider}`
- Supports: Windows Credential Manager, macOS Keychain, Linux Secret Service
- Implementation: `core/llm_config.py` `LLMConfigManager.get_api_key()` / `set_api_key()`

## Monitoring & Observability

**Error Tracking:**
- None detected

**Logs:**
- File-based logging to `quizmanager_debug.log`
- Console + file handlers
- Format: `%(asctime)s %(levelname)-8s  %(name)s — %(message)s`
- Level: DEBUG
- Config: `main.py` lines 13-20

## CI/CD & Deployment

**Hosting:**
- Desktop application (no server deployment)
- Runs locally on user machine

**CI Pipeline:**
- None detected (no GitHub Actions, GitLab CI, or equivalent)
- Tests run locally via pytest

## Environment Configuration

**Required env vars:**
- None - All config stored in local JSON file + system keyring

**Secrets location:**
- API keys: System keyring (via `keyring` library)
- Config file path: Platform-specific local directories (Windows AppData, Unix ~/.config)

## Webhooks & Callbacks

**Incoming:**
- None

**Outgoing:**
- None

## API Call Patterns

**LLM Chat Completions:**
- Single-turn: `make_claude_fn()` in `core/llm_client.py`
  - Returns `Callable[[str], str]` - takes prompt, returns response text
  - Timeout: 60 seconds
  - Uses httpx.Client for POST request

- Multi-turn: `make_multi_turn_fn()` in `core/llm_client.py`
  - Returns `Callable[[list[dict[str, str]]], str]` - takes message history
  - Supports conversation context
  - Timeout: 60 seconds

**API Diagnostic Testing:**
- `ConnectionTester` in `core/connection_tester.py`
- 5-step health check:
  1. API key presence check
  2. Endpoint reachability (GET request, 5s timeout)
  3. Authentication validation (POST with test payload)
  4. Response format verification
  5. Non-empty response validation

## PDF Processing

**PDF Extraction:**
- `PdfExtractor` in `core/pdf_extractor.py`
- Uses PyMuPDF (fitz) for text extraction
- Exports image-only slides as PNG to `02_EXTRACTION/assets/{filename}/`
- Progress callback support for UI feedback

---

*Integration audit: 2026-05-08*
