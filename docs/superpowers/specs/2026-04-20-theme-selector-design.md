# Theme Selector — Design Spec

**Date:** 2026-04-20
**Status:** Approved

## Problem

QuizManager uses a single fixed dark-blue color palette defined in `ui/theme.py`. There is no way for the user to change the visual style of the application.

## Goal

Add a theme selector with 4 color palettes, accessible from a new "Apparence" tab in the existing LLM settings modal. The selected theme is saved to the config JSON and applied on next launch.

---

## Themes

| ID | Display Name | Background | Accent | Text Primary |
|----|-------------|------------|--------|--------------|
| `blue_night` | Bleu Nuit | `#111827` | `#2563eb` | `#e8eef8` |
| `violet_deep` | Violet Profond | `#0d0d1a` | `#7c3aed` | `#ede9f8` |
| `emerald_dark` | Émeraude Sombre | `#0a1612` | `#059669` | `#e8f5ee` |
| `copper_charcoal` | Charbon Cuivré | `#141210` | `#c2622a` | `#f5ede4` |

Each theme defines the full set of token values currently in `ui/theme.py`.

---

## Architecture

### Approach: Save + Restart

The selected theme is persisted in the app config JSON. On next launch, `apply_theme()` is called before any widget is constructed — widgets receive the correct colors at creation time.

This keeps the widget construction architecture unchanged and eliminates runtime color-patching complexity.

### Theme Definition (`ui/theme.py`)

```python
THEMES: dict[str, dict[str, Any]] = {
    "blue_night": { "BG_APP": "#111827", "ACCENT": "#2563eb", ... },
    "violet_deep": { ... },
    "emerald_dark": { ... },
    "copper_charcoal": { ... },
}

def apply_theme(name: str) -> None:
    palette = THEMES.get(name, THEMES["blue_night"])
    globals().update(palette)
```

### Config (`core/config_manager.py`)

Add `"theme": "blue_night"` to `_DEFAULT_SETTINGS`. The existing merge-with-defaults pattern handles forward compatibility automatically.

### App Startup (`ui/app_window.py`)

Before any widget construction in `__init__`:
```python
theme.apply_theme(self._config_manager.load()["settings"].get("theme", "blue_night"))
```

---

## UI: Apparence Tab

Added as a 3rd tab in the `ctk.CTkTabview` in `ui/llm_settings_modal.py`.

**Layout:**
- Section label: "Thème de l'interface" (TEXT_DIM, uppercase, small)
- 2×2 grid of swatch cards (`ctk.CTkFrame`, clickable)
  - Each card: row of 4 color squares (16×16px) + theme name + optional sub-label
  - Active theme: accent-colored border + `✓` checkmark in top-right corner
  - Inactive themes: `#2a3347` border, slightly reduced opacity via text color
- Restart notice (hidden by default, shown after selection):
  - Tinted background, `↻` icon, text: "Redémarrez l'application pour appliquer le thème."

**On swatch click:**
1. Update visual selection state (border + checkmark)
2. Save via `ConfigManager` — updates `settings["theme"]` in the JSON
3. Show the restart notice

---

## Files Changed

| File | Change |
|------|--------|
| `ui/theme.py` | Add `THEMES` dict + `apply_theme()` function |
| `core/config_manager.py` | Add `"theme": "blue_night"` to `_DEFAULT_SETTINGS` |
| `ui/app_window.py` | Call `apply_theme()` at startup before widget construction |
| `ui/llm_settings_modal.py` | Add "Apparence" tab with swatch selector |

## Files Unchanged

`ui/note_widgets.py` and `ui/renderers/*.py` have a few hardcoded colors for callout blocks and borders. These are left unchanged in v1 — they are minor decorative elements that don't break visual coherence across themes.

---

## Verification

1. Launch app → default Bleu Nuit theme visible
2. Open settings modal → "Apparence" tab present as 3rd tab
3. Click "Charbon Cuivré" swatch → accent border + restart notice appear
4. Close and relaunch app → Charbon Cuivré palette applied throughout
5. Repeat for all 4 themes
6. Check `app_config.json` contains `"theme": "copper_charcoal"` after selection
