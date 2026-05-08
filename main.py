import logging
import customtkinter as ctk

# Apply the saved theme before UI modules are imported so that their
# module-level `from ui.theme import XYZ` picks up the right palette.
from core.config_manager import ConfigManager
from ui import theme as _theme
_theme.apply_theme(ConfigManager().load()["settings"].get("theme", "blue_night"))

from ui.app_window import AppWindow


logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)-8s  %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("quizmanager_debug.log", encoding="utf-8", mode="w"),
    ],
)


def main():
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    app = AppWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
