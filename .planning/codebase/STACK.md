# Technology Stack

**Analysis Date:** 2026-05-08

## Languages

**Primary:**
- Python 3.x - Core application logic, backend services, desktop UI

## Runtime

**Environment:**
- Python runtime (version unspecified in configuration files)

**Package Manager:**
- pip (PEP 508 standard)
- Lockfile: `requirements.txt` (simple flat list, not pinned versions)

## Frameworks

**Core:**
- CustomTkinter 5.2.0+ - Desktop GUI framework (Tkinter wrapper with modern theming)

**Testing:**
- pytest 8.0.0+ - Unit and integration test framework
- Config: `pytest.ini`

**Build/Dev:**
- None detected (no build tooling, runs directly as Python)

## Key Dependencies

**Critical:**
- `customtkinter>=5.2.0` - Modern Tkinter-based GUI with theming and widgets
- `pymupdf>=1.24.0` (fitz) - PDF text extraction and image rendering
- `httpx>=0.27.0` - Async/sync HTTP client for LLM API calls
- `keyring>=24.0.0` - System keyring integration for secure credential storage
- `Pillow>=10.0.0` - Image processing and PIL support

**Testing/Development:**
- `pytest>=8.0.0` - Test runner and framework

## Configuration

**Environment:**
- Platform-specific config storage:
  - Windows: `%LOCALAPPDATA%/QuizManager/app_config.json` (AppData/Local)
  - Unix/macOS: `~/.config/quizmanager/app_config.json`
- Config managed by `ConfigManager` in `core/config_manager.py`
- Settings include: theme, quiz correction mode, question types, difficulty filters

**LLM Configuration:**
- Stored in same config file under `llm` key
- Supports multiple providers: Anthropic (primary), OpenAI-compatible APIs
- Default model: `claude-sonnet-4-6`
- API keys stored in system keyring (via `keyring` library)

**Build:**
- No build configuration files detected
- Direct Python execution: `python main.py`

## Platform Requirements

**Development:**
- Python 3.x (version constraint not specified)
- Windows/Linux/macOS (cross-platform via pathlib)
- System keyring backend (Windows Credential Manager, macOS Keychain, Linux Secret Service)

**Production:**
- Same as development (desktop application)
- Requires working system keyring for API key storage

---

*Stack analysis: 2026-05-08*
