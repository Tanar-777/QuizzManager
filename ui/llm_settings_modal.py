import os
import subprocess
import sys
import threading
from typing import TYPE_CHECKING

import customtkinter as ctk

from core.config_manager import ConfigManager
from core.connection_tester import CHECK_NAMES, CheckResult, ConnectionTester
from ui.theme import (
    ACCENT, ACCENT_HOVER, BG_SIDEBAR, SIDEBAR_HOVER,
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
        self.geometry("600x680")
        self.resizable(False, False)
        self.configure(fg_color=BG_SIDEBAR)
        self.grab_set()  # modal behaviour

        from core.prompt_manager import PromptManager
        self._prompt_mgr = PromptManager()
        self._current_prompt_name: str = ""
        self._app_cfg = ConfigManager()

        self._build()
        self._load()

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build(self):
        ctk.CTkLabel(
            self, text="Paramètres LLM",
            text_color=TEXT_PRIMARY, font=FONT_SIDEBAR, anchor="w",
        ).pack(fill="x", padx=16, pady=(14, 6))

        ctk.CTkFrame(self, height=1, fg_color="#2a3347").pack(fill="x")

        tabs = ctk.CTkTabview(self, fg_color=BG_SIDEBAR, segmented_button_fg_color="#1a1f2e")
        tabs.pack(fill="both", expand=True, padx=8, pady=8)

        cfg_tab = tabs.add("Config")
        self._build_config_tab(cfg_tab)

        prompt_tab = tabs.add("Prompts")
        self._build_prompts_tab(prompt_tab)

        apparence_tab = tabs.add("Apparence")
        self._build_apparence_tab(apparence_tab)

    def _build_config_tab(self, parent):
        inner = ctk.CTkFrame(parent, fg_color="transparent")
        inner.pack(fill="x", padx=8, pady=4)

        # Provider
        self._section(inner, "Fournisseur")
        self._provider_btn = ctk.CTkSegmentedButton(
            inner, values=["Anthropic", "OpenAI-compatible"],
            command=self._on_provider_change, font=FONT_SMALL,
        )
        self._provider_btn.set("Anthropic")
        self._provider_btn.pack(fill="x", pady=(2, 8))

        # API Key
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

        # Model
        self._section(inner, "Modèle")
        self._model_entry = ctk.CTkEntry(
            inner, placeholder_text="claude-sonnet-4-6",
            font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
        )
        self._model_entry.pack(fill="x", pady=(2, 8))

        # Base URL (OpenAI only)
        self._base_url_label = ctk.CTkLabel(
            inner, text="BASE URL", text_color=TEXT_DIM,
            font=FONT_TINY, anchor="w",
        )
        self._base_url_entry = ctk.CTkEntry(
            inner, placeholder_text="https://api.openai.com/v1",
            font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
        )

        # Defaults
        ctk.CTkFrame(inner, height=1, fg_color="#2a3347").pack(fill="x", pady=(4, 4))
        self._section(inner, "Paramètres par défaut")

        temp_row = ctk.CTkFrame(inner, fg_color="transparent")
        temp_row.pack(fill="x", pady=(2, 0))
        ctk.CTkLabel(temp_row, text="Température",
                     text_color=TEXT_SECONDARY, font=FONT_SMALL).pack(side="left")
        self._temp_val = ctk.CTkLabel(temp_row, text="0.7",
                                      text_color=TEXT_PRIMARY, font=FONT_SMALL, width=30)
        self._temp_val.pack(side="right")
        self._temp_slider = ctk.CTkSlider(
            inner, from_=0.0, to=1.0, number_of_steps=10,
            command=self._on_temp_change,
        )
        self._temp_slider.set(0.7)
        self._temp_slider.pack(fill="x", pady=(2, 6))

        tok_row = ctk.CTkFrame(inner, fg_color="transparent")
        tok_row.pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(tok_row, text="Max tokens",
                     text_color=TEXT_SECONDARY, font=FONT_SMALL).pack(side="left")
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

        # Test panel
        ctk.CTkFrame(inner, height=1, fg_color="#2a3347").pack(fill="x", pady=(8, 0))
        test_frame = ctk.CTkFrame(inner, fg_color="transparent")
        test_frame.pack(fill="x", pady=8)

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
            icon_lbl = ctk.CTkLabel(row, text=_CHECK_ICON_IDLE,
                                    text_color=_COLOR_IDLE, font=FONT_SMALL, width=24, anchor="w")
            icon_lbl.pack(side="left")
            name_lbl = ctk.CTkLabel(row, text=name,
                                    text_color=TEXT_DIM, font=FONT_SMALL, anchor="w")
            name_lbl.pack(side="left", fill="x", expand=True)
            self._check_rows.append((icon_lbl, name_lbl))

        self._error_label = ctk.CTkLabel(
            test_frame, text="", text_color=_COLOR_FAIL,
            font=FONT_TINY, anchor="w", wraplength=540,
        )
        self._error_label.pack(fill="x", pady=(4, 0))

    def _build_prompts_tab(self, parent):
        top = ctk.CTkFrame(parent, fg_color="transparent")
        top.pack(fill="x", padx=8, pady=(8, 4))
        top.columnconfigure(0, weight=1)

        names = self._prompt_mgr.list_prompts()
        self._current_prompt_name = names[0] if names else ""

        self._prompt_dropdown = ctk.CTkOptionMenu(
            top, values=names, font=FONT_SMALL,
            fg_color="#111827", button_color=ACCENT, button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=BG_SIDEBAR, text_color=TEXT_PRIMARY,
            command=self._on_prompt_selected,
        )
        self._prompt_dropdown.set(self._current_prompt_name)
        self._prompt_dropdown.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        def open_folder():
            folder = str(self._prompt_mgr._base)
            if sys.platform == "win32":
                os.startfile(folder)
            else:
                subprocess.Popen(["xdg-open", folder])

        ctk.CTkButton(
            top, text="F", width=32, fg_color="transparent",
            hover_color=SIDEBAR_HOVER, font=FONT_SMALL, command=open_folder,
        ).grid(row=0, column=1)

        ctk.CTkFrame(parent, height=1, fg_color="#2a3347").pack(fill="x", padx=8)

        self._prompt_editor = ctk.CTkTextbox(
            parent, font=("Courier New", 11),
            fg_color="#111827", border_color="#2a3347",
            wrap="word",
        )
        self._prompt_editor.pack(fill="both", expand=True, padx=8, pady=8)

        btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        btn_row.pack(fill="x", padx=8, pady=(0, 8))
        btn_row.columnconfigure(0, weight=1)
        btn_row.columnconfigure(1, weight=1)

        ctk.CTkButton(
            btn_row, text="Rétablir défaut",
            fg_color="transparent", border_width=1, border_color="#2a3347",
            hover_color=SIDEBAR_HOVER, font=FONT_SMALL,
            command=self._reset_prompt,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        ctk.CTkButton(
            btn_row, text="Sauvegarder",
            fg_color=ACCENT, hover_color=ACCENT_HOVER, font=FONT_SMALL,
            command=self._save_prompt,
        ).grid(row=0, column=1, sticky="ew")

        self._on_prompt_selected(self._current_prompt_name)

    def _build_apparence_tab(self, parent):
        from ui.theme import THEMES
        inner = ctk.CTkFrame(parent, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=8, pady=8)

        self._section(inner, "Thème de l'interface")

        current_theme = self._app_cfg.load()["settings"].get("theme", "blue_night")

        _THEME_LABELS = {
            "blue_night":      ("Bleu Nuit", "Actuel"),
            "violet_deep":     ("Violet Profond", ""),
            "emerald_dark":    ("Émeraude Sombre", ""),
            "copper_charcoal": ("Charbon Cuivré", ""),
        }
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

            check = ctk.CTkLabel(
                card, text="✓",
                text_color=THEMES[theme_id]["ACCENT"],
                font=("Segoe UI", 13, "bold"),
                fg_color="transparent",
            )
            check.place(relx=1.0, rely=0.0, anchor="ne", x=-6, y=4)
            if not is_active:
                check.place_forget()
            self._swatch_frames[theme_id + "_check"] = check

            self._bind_swatch_click(card, theme_id)

        self._restart_notice = ctk.CTkFrame(
            inner,
            fg_color="#1e1408",
            border_color="#c2622a",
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

    def _bind_swatch_click(self, widget, theme_id: str) -> None:
        widget.bind("<Button-1>", lambda e, t=theme_id: self._on_theme_selected(t))
        for child in widget.winfo_children():
            child.bind("<Button-1>", lambda e, t=theme_id: self._on_theme_selected(t))
            for grandchild in child.winfo_children():
                grandchild.bind("<Button-1>", lambda e, t=theme_id: self._on_theme_selected(t))

    def _on_theme_selected(self, theme_id: str) -> None:
        from ui.theme import THEMES
        if theme_id == self._active_theme:
            return

        old = self._active_theme
        self._swatch_frames[old].configure(border_color="#2a3347")
        self._swatch_frames[old + "_check"].place_forget()

        self._active_theme = theme_id
        self._swatch_frames[theme_id].configure(border_color=THEMES[theme_id]["ACCENT"])
        check = self._swatch_frames[theme_id + "_check"]
        check.place(relx=1.0, rely=0.0, anchor="ne", x=-6, y=4)

        config = self._app_cfg.load()
        config["settings"]["theme"] = theme_id
        self._app_cfg.save(config)

        self._restart_notice.pack(fill="x", pady=(12, 0))

    def _on_prompt_selected(self, name: str) -> None:
        self._current_prompt_name = name
        try:
            content = self._prompt_mgr.load(name)
        except Exception:
            content = ""
        self._prompt_editor.delete("1.0", "end")
        self._prompt_editor.insert("1.0", content)

    def _save_prompt(self) -> None:
        content = self._prompt_editor.get("1.0", "end-1c")
        self._prompt_mgr.save(self._current_prompt_name, content)

    def _reset_prompt(self) -> None:
        content = self._prompt_mgr.reset_to_default(self._current_prompt_name)
        self._prompt_editor.delete("1.0", "end")
        self._prompt_editor.insert("1.0", content)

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
