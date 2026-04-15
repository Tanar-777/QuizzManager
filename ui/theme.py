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
