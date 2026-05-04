# Theme Selector Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a 4-theme color selector (visual swatches) to the "Apparence" tab of the LLM settings modal, persisted in the JSON config and applied at app startup.

**Architecture:** Themes are defined as complete palette dicts in `ui/theme.py`. `apply_theme(name)` updates module-level globals before any widget is built. The user picks a theme via swatches in a new modal tab; the choice is written directly to the config JSON by the modal. At next launch, AppWindow reads the saved theme name and calls `apply_theme()` before constructing widgets.

**Tech Stack:** Python 3.x, customtkinter (`ctk`), existing `ConfigManager` (JSON persistence)

---

## File Map

| File | Change |
|------|--------|
| `ui/theme.py` | Add `THEMES` dict + `apply_theme()` function |
| `core/config_manager.py` | Add `"theme": "blue_night"` to `_DEFAULT_SETTINGS` |
| `ui/app_window.py` | Call `apply_theme()` before `_build()`; preserve theme in `_on_close()` |
| `ui/llm_settings_modal.py` | Add `ConfigManager`, "Apparence" tab with swatch grid |
| `tests/test_theme.py` | New — tests for `apply_theme()` |
| `tests/test_config_manager.py` | New — tests for theme key in config |

---

## Task 1: Define themes and `apply_theme()` in `ui/theme.py`

**Files:**
- Modify: `ui/theme.py`
- Create: `tests/test_theme.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_theme.py`:

```python
import importlib
import pytest
from ui import theme


def test_apply_theme_blue_night_sets_accent():
    theme.apply_theme("blue_night")
    assert theme.ACCENT == "#2563eb"


def test_apply_theme_copper_charcoal_sets_accent():
    theme.apply_theme("copper_charcoal")
    assert theme.ACCENT == "#c2622a"
    assert theme.BG_APP == "#141210"


def test_apply_theme_violet_deep_sets_accent():
    theme.apply_theme("violet_deep")
    assert theme.ACCENT == "#7c3aed"
    assert theme.BG_SIDEBAR == "#130f24"


def test_apply_theme_emerald_dark_sets_accent():
    theme.apply_theme("emerald_dark")
    assert theme.ACCENT == "#059669"
    assert theme.BG_APP == "#0a1612"


def test_apply_theme_unknown_falls_back_to_blue_night():
    theme.apply_theme("nonexistent_theme")
    assert theme.ACCENT == "#2563eb"


def test_themes_dict_has_all_four_themes():
    assert set(theme.THEMES.keys()) == {"blue_night", "violet_deep", "emerald_dark", "copper_charcoal"}


def test_each_theme_defines_required_tokens():
    required = {
        "BG_APP", "BG_SIDEBAR", "BG_HEADER", "BG_CARD", "BG_OPTION", "BG_EXPLAIN",
        "TEXT_PRIMARY", "TEXT_SECONDARY", "TEXT_DIM", "TEXT_OPTION",
        "TEXT_SCORE", "TEXT_EXPLAIN", "TEXT_QUIZ_BTN",
        "ACCENT", "ACCENT_HOVER", "ACCENT_RADIO", "SIDEBAR_HOVER",
        "CORRECT_BG", "CORRECT_TEXT", "WRONG_BG", "WRONG_TEXT",
    }
    for name, palette in theme.THEMES.items():
        missing = required - palette.keys()
        assert not missing, f"Theme '{name}' missing tokens: {missing}"
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_theme.py -v
```
Expected: all 7 tests FAIL (no `THEMES`, no `apply_theme`)

- [ ] **Step 3: Add `THEMES` dict and `apply_theme()` to `ui/theme.py`**

Append to the **end** of `ui/theme.py` (after the `WRONG_TEXT` line):

```python

# ── Theme palettes ────────────────────────────────────────────────────────────
THEMES: dict[str, dict] = {
    "blue_night": {
        "BG_APP": "#111827", "BG_SIDEBAR": "#1a1f2e", "BG_HEADER": "#1a2235",
        "BG_CARD": "#1e2a3a", "BG_OPTION": "#1d3557", "BG_EXPLAIN": "#0c1929",
        "TEXT_PRIMARY": "#e8eef8", "TEXT_SECONDARY": "#8b98b8", "TEXT_DIM": "#5a6680",
        "TEXT_OPTION": "#d0d8ec", "TEXT_SCORE": "#34d399",
        "TEXT_EXPLAIN": "#93c5fd", "TEXT_QUIZ_BTN": "#93c5fd",
        "ACCENT": "#2563eb", "ACCENT_HOVER": "#1d4ed8",
        "ACCENT_RADIO": "#3b82f6", "SIDEBAR_HOVER": "#2d3448",
        "CORRECT_BG": "#052e16", "CORRECT_TEXT": "#86efac",
        "WRONG_BG": "#2d0a0a", "WRONG_TEXT": "#fca5a5",
    },
    "violet_deep": {
        "BG_APP": "#0d0d1a", "BG_SIDEBAR": "#130f24", "BG_HEADER": "#1a1530",
        "BG_CARD": "#1e1a35", "BG_OPTION": "#231a45", "BG_EXPLAIN": "#0a0818",
        "TEXT_PRIMARY": "#ede9f8", "TEXT_SECONDARY": "#9d8ec4", "TEXT_DIM": "#5a4e80",
        "TEXT_OPTION": "#cdc5e8", "TEXT_SCORE": "#34d399",
        "TEXT_EXPLAIN": "#c4b5fd", "TEXT_QUIZ_BTN": "#c4b5fd",
        "ACCENT": "#7c3aed", "ACCENT_HOVER": "#6d28d9",
        "ACCENT_RADIO": "#8b5cf6", "SIDEBAR_HOVER": "#2a2040",
        "CORRECT_BG": "#052e16", "CORRECT_TEXT": "#86efac",
        "WRONG_BG": "#2d0a0a", "WRONG_TEXT": "#fca5a5",
    },
    "emerald_dark": {
        "BG_APP": "#0a1612", "BG_SIDEBAR": "#071410", "BG_HEADER": "#0a1a15",
        "BG_CARD": "#0f2318", "BG_OPTION": "#0f2d1e", "BG_EXPLAIN": "#050e08",
        "TEXT_PRIMARY": "#e8f5ee", "TEXT_SECONDARY": "#6b9c80", "TEXT_DIM": "#3a6050",
        "TEXT_OPTION": "#c8e8d4", "TEXT_SCORE": "#34d399",
        "TEXT_EXPLAIN": "#6ee7b7", "TEXT_QUIZ_BTN": "#6ee7b7",
        "ACCENT": "#059669", "ACCENT_HOVER": "#047857",
        "ACCENT_RADIO": "#10b981", "SIDEBAR_HOVER": "#0f2820",
        "CORRECT_BG": "#052e16", "CORRECT_TEXT": "#86efac",
        "WRONG_BG": "#2d0a0a", "WRONG_TEXT": "#fca5a5",
    },
    "copper_charcoal": {
        "BG_APP": "#141210", "BG_SIDEBAR": "#100e0b", "BG_HEADER": "#1a150f",
        "BG_CARD": "#271f18", "BG_OPTION": "#2a1e12", "BG_EXPLAIN": "#0c0a07",
        "TEXT_PRIMARY": "#f5ede4", "TEXT_SECONDARY": "#a08060", "TEXT_DIM": "#6a5040",
        "TEXT_OPTION": "#e8d5c0", "TEXT_SCORE": "#34d399",
        "TEXT_EXPLAIN": "#fbbf24", "TEXT_QUIZ_BTN": "#fbbf24",
        "ACCENT": "#c2622a", "ACCENT_HOVER": "#a8521f",
        "ACCENT_RADIO": "#d97706", "SIDEBAR_HOVER": "#2a1e12",
        "CORRECT_BG": "#052e16", "CORRECT_TEXT": "#86efac",
        "WRONG_BG": "#2d0a0a", "WRONG_TEXT": "#fca5a5",
    },
}


def apply_theme(name: str) -> None:
    palette = THEMES.get(name, THEMES["blue_night"])
    globals().update(palette)
```

- [ ] **Step 4: Run tests to verify they pass**

```
pytest tests/test_theme.py -v
```
Expected: all 7 PASS

- [ ] **Step 5: Commit**

```bash
git add ui/theme.py tests/test_theme.py
git commit -m "feat: add THEMES dict and apply_theme() to theme.py"
```

---

## Task 2: Add `"theme"` key to config defaults

**Files:**
- Modify: `core/config_manager.py`
- Create: `tests/test_config_manager.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_config_manager.py`:

```python
import json
import pytest
from core.config_manager import ConfigManager


def test_load_returns_default_theme_when_no_file(tmp_path, monkeypatch):
    mgr = ConfigManager()
    monkeypatch.setattr(mgr, "get_config_path", lambda: tmp_path / "config.json")
    config = mgr.load()
    assert config["settings"]["theme"] == "blue_night"


def test_load_restores_saved_theme(tmp_path, monkeypatch):
    mgr = ConfigManager()
    monkeypatch.setattr(mgr, "get_config_path", lambda: tmp_path / "config.json")
    (tmp_path / "config.json").write_text(
        json.dumps({"settings": {"theme": "copper_charcoal"}}),
        encoding="utf-8",
    )
    config = mgr.load()
    assert config["settings"]["theme"] == "copper_charcoal"


def test_save_and_reload_preserves_theme(tmp_path, monkeypatch):
    mgr = ConfigManager()
    monkeypatch.setattr(mgr, "get_config_path", lambda: tmp_path / "config.json")
    mgr.save({"courses": [], "settings": {"theme": "violet_deep"}})
    config = mgr.load()
    assert config["settings"]["theme"] == "violet_deep"
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_config_manager.py -v
```
Expected: all 3 FAIL (`theme` key not in defaults)

- [ ] **Step 3: Add `"theme"` to `_DEFAULT_SETTINGS` in `core/config_manager.py`**

In `core/config_manager.py`, change line 8 (`_DEFAULT_SETTINGS`) — add `"theme"` as the last key:

```python
_DEFAULT_SETTINGS: dict[str, Any] = {
    "randomize_order": True,
    "correction_mode": "final",       # "final" | "direct"
    "difficulties": ["easy", "medium", "hard", "mixed"],
    "question_types": ["mcq"],
    "theme": "blue_night",
}
```

- [ ] **Step 4: Run tests to verify they pass**

```
pytest tests/test_config_manager.py -v
```
Expected: all 3 PASS

- [ ] **Step 5: Run full test suite to check for regressions**

```
pytest --tb=short -q
```
Expected: all tests PASS (no regressions)

- [ ] **Step 6: Commit**

```bash
git add core/config_manager.py tests/test_config_manager.py
git commit -m "feat: add theme key to config defaults"
```

---

## Task 3: Apply theme at startup and preserve it on close in `ui/app_window.py`

**Files:**
- Modify: `ui/app_window.py`

There are two changes needed:

**Change A:** Call `apply_theme()` before `_build()` so widgets are created with the correct palette.

**Change B:** Preserve the `theme` key in `_on_close()`. Currently `_on_close()` overwrites the entire settings dict with values from `Sidebar.get_settings()`, which doesn't include `theme`. Without this fix, closing the app resets the theme to `blue_night`.

- [ ] **Step 1: Add theme import to `ui/app_window.py`**

At the top of `ui/app_window.py`, add `theme` to the imports (after the existing `from ui.sidebar import Sidebar` line):

```python
from ui import theme
```

- [ ] **Step 2: Apply theme before `_build()` in `AppWindow.__init__`**

In `AppWindow.__init__`, insert the `apply_theme` call between the `self._prompt_mgr = PromptManager()` line and `self._build()`:

```python
        self._prompt_mgr = PromptManager()

        # Apply saved color theme before building any widgets
        _startup_cfg = self._cfg.load()
        theme.apply_theme(_startup_cfg["settings"].get("theme", "blue_night"))

        self._build()
```

- [ ] **Step 3: Preserve `theme` in `_on_close()`**

Replace the existing `_on_close` method body so it reads the current theme from config before overwriting settings:

```python
    def _on_close(self):
        existing = self._cfg.load()
        settings = self._sidebar.get_settings()
        settings["theme"] = existing["settings"].get("theme", "blue_night")
        self._cfg.save({
            "courses": self._sidebar.get_connected_paths(),
            "settings": settings,
        })
        self.destroy()
```

- [ ] **Step 4: Run the full test suite**

```
pytest --tb=short -q
```
Expected: all tests PASS

- [ ] **Step 5: Launch the app and verify it starts with the default theme**

```
python main.py
```
Expected: app opens with Bleu Nuit palette (unchanged from before)

- [ ] **Step 6: Commit**

```bash
git add ui/app_window.py
git commit -m "feat: apply saved theme at startup, preserve theme key on close"
```

---

## Task 4: Add "Apparence" tab with swatch selector to `ui/llm_settings_modal.py`

**Files:**
- Modify: `ui/llm_settings_modal.py`

- [ ] **Step 1: Add `ConfigManager` import and instance**

At the top of `ui/llm_settings_modal.py`, add `ConfigManager` to the imports (after the existing core imports):

```python
from core.config_manager import ConfigManager
```

In `LLMSettingsModal.__init__`, after `self._prompt_mgr = PromptManager()`, add:

```python
        self._app_cfg = ConfigManager()
```

- [ ] **Step 2: Add "Apparence" tab in `_build()`**

In the `_build` method, after `self._build_prompts_tab(prompt_tab)`, add:

```python
        apparence_tab = tabs.add("Apparence")
        self._build_apparence_tab(apparence_tab)
```

- [ ] **Step 3: Add `_build_apparence_tab()` method**

Add this method after `_build_prompts_tab` in the class:

```python
    def _build_apparence_tab(self, parent):
        from ui.theme import THEMES
        inner = ctk.CTkFrame(parent, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=8, pady=8)

        self._section(inner, "Thème de l'interface")

        # Load currently saved theme
        current_theme = self._app_cfg.load()["settings"].get("theme", "blue_night")

        # Display names for each theme ID
        _THEME_LABELS = {
            "blue_night":      ("Bleu Nuit", "Actuel"),
            "violet_deep":     ("Violet Profond", ""),
            "emerald_dark":    ("Émeraude Sombre", ""),
            "copper_charcoal": ("Charbon Cuivré", ""),
        }
        # Preview: 4 representative colors per theme [bg_app, bg_card, accent, text_primary]
        _THEME_SWATCHES = {
            "blue_night":      ("#111827", "#1e2a3a", "#2563eb", "#e8eef8"),
            "violet_deep":     ("#0d0d1a", "#1e1a35", "#7c3aed", "#ede9f8"),
            "emerald_dark":    ("#0a1612", "#0f2318", "#059669", "#e8f5ee"),
            "copper_charcoal": ("#141210", "#271f18", "#c2622a", "#f5ede4"),
        }

        grid = ctk.CTkFrame(inner, fg_color="transparent")
        grid.pack(fill="x", pady=(6, 0))
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        self._swatch_frames: dict[str, ctk.CTkFrame] = {}
        self._active_theme = current_theme

        theme_ids = list(_THEME_LABELS.keys())
        for i, theme_id in enumerate(theme_ids):
            row, col = divmod(i, 2)
            label, sublabel = _THEME_LABELS[theme_id]
            colors = _THEME_SWATCHES[theme_id]
            is_active = (theme_id == current_theme)

            card = ctk.CTkFrame(
                grid,
                fg_color=colors[0],
                border_color=THEMES[theme_id]["ACCENT"] if is_active else "#2a3347",
                border_width=2,
                corner_radius=8,
            )
            card.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")
            self._swatch_frames[theme_id] = card

            # Color dots row
            dots_row = ctk.CTkFrame(card, fg_color="transparent")
            dots_row.pack(padx=10, pady=(10, 4), anchor="w")
            for color in colors:
                dot = ctk.CTkFrame(
                    dots_row, width=16, height=16,
                    fg_color=color, corner_radius=3,
                    border_width=1 if color == colors[0] else 0,
                    border_color="#444",
                )
                dot.pack(side="left", padx=2)
                dot.pack_propagate(False)

            ctk.CTkLabel(
                card, text=label, text_color=colors[3],
                font=("Segoe UI", 11, "bold"), anchor="w",
            ).pack(padx=10, fill="x")

            ctk.CTkLabel(
                card, text=sublabel if sublabel else " ",
                text_color=THEMES[theme_id]["TEXT_DIM"],
                font=("Segoe UI", 9), anchor="w",
            ).pack(padx=10, pady=(0, 8), fill="x")

            # Checkmark label (visible only when active)
            check = ctk.CTkLabel(
                card, text="✓",
                text_color=THEMES[theme_id]["ACCENT"],
                font=("Segoe UI", 13, "bold"),
            )
            check.place(relx=1.0, rely=0.0, anchor="ne", x=-6, y=4)
            check.configure(fg_color="transparent")
            if not is_active:
                check.place_forget()
            self._swatch_frames[theme_id + "_check"] = check

            # Bind click on card and all its children
            self._bind_swatch_click(card, theme_id)

        # Restart notice (hidden until a theme is selected)
        self._restart_notice = ctk.CTkFrame(
            inner,
            fg_color="#1e1408",
            border_color="#c2622a44",
            border_width=1,
            corner_radius=6,
        )
        notice_inner = ctk.CTkFrame(self._restart_notice, fg_color="transparent")
        notice_inner.pack(padx=12, pady=8, fill="x")
        ctk.CTkLabel(
            notice_inner, text="↻",
            text_color="#c2622a", font=("Segoe UI", 14),
        ).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(
            notice_inner,
            text="Redémarrez l'application pour appliquer le thème.",
            text_color="#a08060", font=("Segoe UI", 11),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

    def _bind_swatch_click(self, widget: ctk.CTkFrame, theme_id: str) -> None:
        widget.bind("<Button-1>", lambda e: self._on_theme_selected(theme_id))
        for child in widget.winfo_children():
            child.bind("<Button-1>", lambda e, t=theme_id: self._on_theme_selected(t))
            for grandchild in child.winfo_children():
                grandchild.bind("<Button-1>", lambda e, t=theme_id: self._on_theme_selected(t))

    def _on_theme_selected(self, theme_id: str) -> None:
        from ui.theme import THEMES
        if theme_id == self._active_theme:
            return

        # Deselect old
        old = self._active_theme
        self._swatch_frames[old].configure(border_color="#2a3347")
        self._swatch_frames[old + "_check"].place_forget()

        # Select new
        self._active_theme = theme_id
        self._swatch_frames[theme_id].configure(
            border_color=THEMES[theme_id]["ACCENT"]
        )
        check = self._swatch_frames[theme_id + "_check"]
        check.place(relx=1.0, rely=0.0, anchor="ne", x=-6, y=4)

        # Save to config
        config = self._app_cfg.load()
        config["settings"]["theme"] = theme_id
        self._app_cfg.save(config)

        # Show restart notice
        self._restart_notice.pack(fill="x", pady=(12, 0))
```

- [ ] **Step 4: Run the full test suite**

```
pytest --tb=short -q
```
Expected: all tests PASS

- [ ] **Step 5: Launch the app and verify the Apparence tab**

```
python main.py
```

Verify:
1. Open settings modal (gear icon in sidebar)
2. Three tabs visible: "Config", "Prompts", "Apparence"
3. "Apparence" tab shows 2×2 swatch grid
4. "Bleu Nuit" swatch has accent border and ✓ checkmark
5. Click "Charbon Cuivré" → its border turns copper, checkmark appears, restart notice shows
6. Close app, reopen → app renders in Charbon Cuivré palette
7. Open settings → "Charbon Cuivré" swatch is selected
8. Repeat for all 4 themes

- [ ] **Step 6: Commit**

```bash
git add ui/llm_settings_modal.py
git commit -m "feat: add Apparence tab with theme swatch selector to settings modal"
```

---

## Done

All 4 tasks complete. The theme selector is fully functional.

**Quick smoke test after all tasks:**
```
pytest --tb=short -q
python main.py
```
- Open settings → Apparence tab → select each theme → restart → verify palette change
- Verify `%APPDATA%\Local\QuizManager\app_config.json` contains `"theme": "<selected>"` after selection
