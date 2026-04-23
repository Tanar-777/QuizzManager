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
