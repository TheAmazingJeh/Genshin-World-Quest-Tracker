import sys

from pathlib import Path
from tkinter import Tk
from tkinter.ttk import Style

from src.manager.m_config import ConfigManager
from src.manager.m_quest_data import DataManager
from src.services.s_world_quest_updater import WorldQuestUpdater
from src.services.s_world_quest_completion import WorldQuestCompletion
from src.services.s_world_quest_actions import WorldQuestActions
from src.services.s_world_quest_navigation import WorldQuestNavigation
from src.gui.app_controller import AppController
from src.gui.g_general import set_window_centered, set_window_icon


class App(Tk):
    WINDOW_NAME = "Genshin World Quest Tracker"
    WINDOW_DIMENSIONS = "700x800"

    @staticmethod
    def _external_dir() -> Path:
        """Return the external directory for user data.
        - Frozen executables: The directory containing the executable, which is writable.
        - Script mode: The same directory as the script."""
        if getattr(sys, "frozen", False):
            return Path(sys.executable).parent
        return Path(__file__).parent

    @staticmethod
    def _internal_dir() -> Path:
        """Return the internal directory for bundled resources.
        - Frozen executables: Temporary folder created by PyInstaller which contains bundled files.
        - Script mode: The same directory as the script."""
        if getattr(sys, "frozen", False) and getattr(sys, "_MEIPASS", None) is not None:
            return Path(sys._MEIPASS)  # type: ignore[attr-defined]
        return Path(__file__).parent

    def __init__(self):
        self.INTERNAL_DIR = self._internal_dir()
        self.EXTERNAL_DIR = self._external_dir()

        self.DATA_DIR = self.EXTERNAL_DIR / "data"
        self.IMG_DIR = self.INTERNAL_DIR / "img"
        self.CONFIG_DIR = self.EXTERNAL_DIR

        super().__init__()
        self.iconify()
        self.title(self.WINDOW_NAME)
        self.geometry(self.WINDOW_DIMENSIONS)
        self.resizable(False, False)

        set_window_centered(self, *map(int, self.WINDOW_DIMENSIONS.split("x")))
        set_window_icon(self, self.IMG_DIR / "icon.ico")

        # Config lives next to the exe by passing the same writable data directory.
        self.data_manager = DataManager(
            data_dir=self.DATA_DIR,
            allow_missing_world_quest_data=True,
        )
        self.world_quest_updater = WorldQuestUpdater(self.data_manager)
        self.world_quest_completion = WorldQuestCompletion(self.data_manager)
        self.world_quest_actions = WorldQuestActions(
            self.data_manager,
            self.world_quest_completion,
        )
        self.navigator = WorldQuestNavigation(self.data_manager)
        self.config_manager = ConfigManager(
            config_dir=self.CONFIG_DIR,
        )

        self.controller = AppController(
            self,
            self.data_manager,
            self.world_quest_updater,
            self.world_quest_completion,
            self.world_quest_actions,
            self.navigator,
            self.config_manager,
        )

        if not self.controller._ensure_data_ready():
            self.destroy()
            return

        self.style = Style(self)
        self.controller.initialize(self.data_manager.get_regions())


if __name__ == "__main__":
    app = App()
    app.mainloop()
