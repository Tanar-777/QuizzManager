# Centralized design tokens for QuizManager UI
# All UI files import from here — never hardcode colors or fonts elsewhere.

# ── Fonts ─────────────────────────────────────────────────────────────────────
_F = "Segoe UI"

FONT_TITLE   = (_F, 14, "bold")   # quiz/section titles
FONT_BODY    = (_F, 13)           # question text
FONT_OPTION  = (_F, 12)           # radio button labels
FONT_META    = (_F, 11)           # meta lines, score, last-score
FONT_SMALL   = (_F, 10)           # badges, topic labels, tiny captions
FONT_BUTTON  = (_F, 12, "bold")   # primary action buttons
FONT_SIDEBAR = (_F, 11)           # sidebar course name, CTA button
FONT_TINY    = (_F, 9)            # "Templates" section header

# ── Backgrounds ───────────────────────────────────────────────────────────────
BG_APP        = "#111827"   # main window
BG_SIDEBAR    = "#1a1f2e"   # sidebar frame
BG_HEADER     = "#1a2235"   # header / footer bars
BG_CARD       = "#1e2a3a"   # question card
BG_OPTION     = "#1d3557"   # option row (unselected)
BG_EXPLAIN    = "#0c1929"   # explanation block

# ── Text colors ───────────────────────────────────────────────────────────────
TEXT_PRIMARY   = "#e8eef8"   # titles, question text
TEXT_SECONDARY = "#8b98b8"   # meta, labels (was #6b7a99 — slightly brighter)
TEXT_DIM       = "#5a6680"   # very dim captions, placeholders (was #4b5563)
TEXT_OPTION    = "#d0d8ec"   # radio button labels (was #a8b4c8 — better contrast)
TEXT_SCORE     = "#34d399"   # green score / last score
TEXT_EXPLAIN   = "#93c5fd"   # explanation text (light blue)
TEXT_QUIZ_BTN  = "#93c5fd"   # quiz name in sidebar

# ── Interactive / accent ──────────────────────────────────────────────────────
ACCENT         = "#2563eb"   # primary blue (buttons, radio)
ACCENT_HOVER   = "#1d4ed8"
ACCENT_RADIO   = "#3b82f6"
SIDEBAR_HOVER  = "#2d3448"

# ── Difficulty colors (border + badge) ───────────────────────────────────────
DIFF_COLORS = {
    "easy":   "#22c55e",
    "medium": "#eab308",
    "hard":   "#ef4444",
    "mixed":  "#a78bfa",
}
DIFF_ICONS = {
    "easy":   "🟢",
    "medium": "🟡",
    "hard":   "🔴",
    "mixed":  "⚪",
}

# ── Correction colors ─────────────────────────────────────────────────────────
CORRECT_BG   = "#052e16"
CORRECT_TEXT = "#86efac"
WRONG_BG     = "#2d0a0a"
WRONG_TEXT   = "#fca5a5"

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
