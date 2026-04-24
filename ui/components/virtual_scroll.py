from __future__ import annotations

import tkinter as tk
from typing import Callable

import customtkinter as ctk

from ui.theme import BG_APP, FONT_TINY, SIDEBAR_HOVER, TEXT_DIM


class VirtualScroll(ctk.CTkFrame):
    """
    Canvas-based virtual scroll container for SlideWidgets.
    Only renders widgets for slides visible in the viewport + BUFFER_PX around it.
    Preserves inline editing: user clicks slide header, types, content is captured
    before widget is recycled.
    """

    BUFFER_PX = 600
    ESTIMATED_H = 400
    AUTOSAVE_MS = 800

    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color=BG_APP, **kwargs)

        self._slides: list = []
        self._content: dict[int, str] = {}
        self._on_disk: dict[int, str] = {}
        self._dirty: set[int] = set()
        self._widgets: dict[int, tuple[tk.Frame, int]] = {}
        self._heights: dict[int, int] = {}
        self._positions: list[int] = []
        self._active_idx: int | None = None
        self._debounce_id = None
        self._on_chat: Callable | None = None
        self._save_fn: Callable | None = None
        self._spawn_queue: list[int] = []
        self._spawn_job = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(0, weight=1)

        self._canvas = tk.Canvas(self, bg=BG_APP, highlightthickness=0)
        self._canvas.grid(row=0, column=0, sticky="nsew")

        self._scrollbar = ctk.CTkScrollbar(self, orientation="vertical")
        self._scrollbar.grid(row=0, column=1, sticky="nsew")

        self._canvas.configure(yscrollcommand=self._on_yscroll)
        self._scrollbar.configure(command=self._canvas.yview)

        self._canvas.bind("<MouseWheel>", self._on_mousewheel)
        self._canvas.bind("<Configure>", self._on_canvas_configure)

    def _on_yscroll(self, *args):
        self._scrollbar.set(*args)
        self._update_viewport()

    def _on_mousewheel(self, event):
        self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_canvas_configure(self, event):
        self._update_scrollregion()
        self._resize_all_windows()
        self._update_viewport()

    def _recalculate_positions(self) -> None:
        pos = [0]
        GAP = 8
        for i in range(len(self._slides)):
            h = self._heights.get(i, self.ESTIMATED_H)
            pos.append(pos[-1] + h + GAP)
        self._positions = pos

    def _update_scrollregion(self) -> None:
        total_h = self._positions[-1] if len(self._positions) > 1 else 0
        w = self._canvas.winfo_width()
        self._canvas.configure(scrollregion=(0, 0, w, total_h + 20))

    def _update_viewport(self) -> None:
        if not self._slides or not self._positions:
            return
        y1, y2 = self._canvas.yview()
        total = self._positions[-1] if len(self._positions) > 1 else 1
        top_px = y1 * total
        bot_px = y2 * total

        needed: set[int] = set()
        for i in range(len(self._slides)):
            slide_top = self._positions[i]
            slide_bot = self._positions[i + 1] if i + 1 < len(self._positions) else slide_top + self.ESTIMATED_H
            if slide_bot > top_px - self.BUFFER_PX and slide_top < bot_px + self.BUFFER_PX:
                needed.add(i)

        for idx in list(self._widgets.keys()):
            if idx not in needed:
                self._recycle(idx)

        to_spawn = sorted(idx for idx in needed if idx not in self._widgets)
        if to_spawn:
            self._spawn_queue = to_spawn
            self._ensure_spawn_running()

    def _ensure_spawn_running(self) -> None:
        if self._spawn_job is None and self._spawn_queue:
            self._spawn_job = self.after(0, self._process_spawn_queue)

    def _process_spawn_queue(self) -> None:
        self._spawn_job = None
        if not self._spawn_queue:
            return
        idx = self._spawn_queue.pop(0)
        if idx not in self._widgets and idx < len(self._slides):
            self._spawn(idx)
        if self._spawn_queue:
            self._spawn_job = self.after(0, self._process_spawn_queue)

    def _spawn(self, idx: int) -> None:
        from core.md_block_parser import SlideBlock as SB
        from ui.note_widgets import SlideWidget

        original = self._slides[idx]
        block = SB(
            number=original.number,
            title=original.title,
            raw_markdown=self._content[idx],
            inner_blocks=original.inner_blocks,  # carry pre-parsed blocks
        )

        container = tk.Frame(self._canvas, bg=BG_APP)

        slide_w = SlideWidget(
            container,
            block=block,
            on_edit_start=lambda w, i=idx: self._on_edit_start(i, w),
        )
        slide_w.pack(fill="x")

        def _on_exit(new_raw: str, i: int = idx) -> None:
            self._content[i] = new_raw
            if new_raw != self._on_disk.get(i, ""):
                self._dirty.add(i)
                self._schedule_autosave()
        slide_w._on_exit_edit = _on_exit

        note_btn = ctk.CTkButton(
            container, text="+ note", width=70, height=22,
            font=FONT_TINY,
            fg_color="transparent",
            border_width=1, border_color="#2a3347",
            hover_color=SIDEBAR_HOVER,
            text_color=TEXT_DIM,
            command=lambda i=idx: self._fire_chat(i),
        )
        note_btn.pack(anchor="e", padx=12, pady=(0, 8))

        y_pos = self._positions[idx]
        canvas_w = max(self._canvas.winfo_width() - 8, 10)
        win_id = self._canvas.create_window(4, y_pos, anchor="nw", window=container, width=canvas_w)
        self._widgets[idx] = (container, win_id)

        def _on_first_configure(event, i=idx):
            container.unbind("<Configure>")
            actual_h = event.height
            if actual_h > 10 and actual_h != self._heights.get(i, 0):
                self._heights[i] = actual_h
                self._recalculate_positions()
                self._update_scrollregion()
                self._reposition_all()
                # Re-evaluate viewport with corrected positions so the queue
                # reflects what's actually visible after the height update.
                self.after(0, self._update_viewport)
        container.bind("<Configure>", _on_first_configure)

    def _resize_all_windows(self) -> None:
        canvas_w = max(self._canvas.winfo_width() - 8, 10)
        for idx, (container, win_id) in self._widgets.items():
            self._canvas.itemconfigure(win_id, width=canvas_w)

    def _reposition_all(self) -> None:
        for idx, (container, win_id) in self._widgets.items():
            y_pos = self._positions[idx]
            self._canvas.coords(win_id, 4, y_pos)

    def _recycle(self, idx: int) -> None:
        if idx not in self._widgets:
            return
        container, win_id = self._widgets[idx]

        if self._active_idx == idx:
            self._active_idx = None

        self._canvas.delete(win_id)
        container.destroy()
        del self._widgets[idx]

    def _on_edit_start(self, idx: int, widget) -> None:
        from ui.note_widgets import SlideWidget
        if self._active_idx is not None and self._active_idx != idx:
            prev = self._widgets.get(self._active_idx)
            if prev:
                prev_container, _ = prev
                for child in prev_container.winfo_children():
                    if isinstance(child, SlideWidget):
                        new_raw = child.exit_edit_mode()
                        self._content[self._active_idx] = new_raw
                        if new_raw != self._on_disk.get(self._active_idx, ""):
                            self._dirty.add(self._active_idx)
                            self._schedule_autosave()
                        break
        self._active_idx = idx

    def _capture_active(self) -> None:
        from ui.note_widgets import SlideWidget
        if self._active_idx is None:
            return
        widgets = self._widgets.get(self._active_idx)
        if not widgets:
            return
        container, _ = widgets
        for child in container.winfo_children():
            if isinstance(child, SlideWidget) and child._edit_box is not None:
                new_raw = child._edit_box.get("1.0", "end-1c")
                self._content[self._active_idx] = new_raw
                break

    def _schedule_autosave(self) -> None:
        if self._debounce_id:
            self.after_cancel(self._debounce_id)
        self._debounce_id = self.after(self.AUTOSAVE_MS, self._autosave)

    def _autosave(self) -> None:
        self._debounce_id = None
        self._capture_active()
        if not self._save_fn:
            return
        for idx in list(self._dirty):
            new_raw = self._content[idx]
            old_raw = self._on_disk.get(idx, "")
            if new_raw != old_raw:
                self._save_fn(idx, new_raw, old_raw)
                self._on_disk[idx] = new_raw
        self._dirty.clear()

    def _fire_chat(self, idx: int) -> None:
        from core.md_block_parser import SlideBlock as SB
        self._capture_active()
        if self._on_chat:
            block = SB(
                number=self._slides[idx].number,
                title=self._slides[idx].title,
                raw_markdown=self._content[idx],
            )
            self._on_chat(block)

    def set_slides(
        self,
        slides: list,
        on_chat: Callable,
        save_fn: Callable[[int, str, str], None],
    ) -> None:
        self.flush_dirty()
        self.clear()
        self._slides = list(slides)
        self._on_chat = on_chat
        self._save_fn = save_fn
        self._content = {i: s.raw_markdown for i, s in enumerate(slides)}
        self._on_disk = {i: s.raw_markdown for i, s in enumerate(slides)}
        self._heights = {i: self.ESTIMATED_H for i in range(len(slides))}
        self._recalculate_positions()
        self._update_scrollregion()
        self.after(0, self._update_viewport)

    def scroll_to(self, idx: int) -> None:
        if not self._positions or idx < 0 or idx >= len(self._slides):
            return
        total = self._positions[-1]
        if total <= 0:
            return
        fraction = self._positions[idx] / total
        self._canvas.yview_moveto(fraction)

    def get_slide_content(self, idx: int) -> str:
        self._capture_active()
        return self._content.get(idx, "")

    def flush_dirty(self) -> None:
        if self._debounce_id:
            self.after_cancel(self._debounce_id)
            self._debounce_id = None
        self._capture_active()
        if not self._save_fn:
            return
        for idx in list(self._dirty):
            new_raw = self._content[idx]
            old_raw = self._on_disk.get(idx, "")
            if new_raw != old_raw:
                self._save_fn(idx, new_raw, old_raw)
                self._on_disk[idx] = new_raw
        self._dirty.clear()

    def clear(self) -> None:
        if self._spawn_job:
            self.after_cancel(self._spawn_job)
            self._spawn_job = None
        self._spawn_queue.clear()
        for idx in list(self._widgets.keys()):
            container, win_id = self._widgets[idx]
            self._canvas.delete(win_id)
            container.destroy()
        self._widgets.clear()
        self._slides = []
        self._content = {}
        self._on_disk = {}
        self._dirty = set()
        self._heights = {}
        self._positions = []
        self._active_idx = None
