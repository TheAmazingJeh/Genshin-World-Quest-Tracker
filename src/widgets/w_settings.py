import threading
from tkinter import Toplevel, StringVar, messagebox
from tkinter.ttk import Frame, Label, Button, Combobox, LabelFrame
from typing import Dict, Callable

from src.manager.m_config import ConfigManager
from src.manager.m_quest_data import DataManager
from src.services.s_world_quest_updater import WorldQuestUpdater

from src.gui.g_general import set_window_centered
from src.gui.g_theming import set_window_theme


class PreferencesPanel(LabelFrame):
    """A labeled frame containing user preferences."""

    def __init__(self, parent, current_theme: str = "dark", **kwargs):
        super().__init__(parent, text="  Preferences  ", padding=12, **kwargs)
        self.current_theme = current_theme
        self._create_theme_selector()

    def _create_theme_selector(self) -> None:
        """Create the theme selector UI."""
        theme_frame = Frame(self)
        theme_frame.pack(fill="x", pady=(0, 10))

        theme_label = Label(theme_frame, text="Color Theme:")
        theme_label.pack(side="left", padx=(0, 10))

        self.theme_var = StringVar(value=self.current_theme.capitalize())

        self.theme_menu = Combobox(
            theme_frame,
            textvariable=self.theme_var,
            values=("Dark", "Light"),
            state="readonly",
            width=10,
        )
        self.theme_menu.bind("<<ComboboxSelected>>", lambda e: None)
        self.theme_menu.pack(side="left")

    def create_folder_selector(self) -> None:
        """Create the folder selector UI."""
        folder_frame = Frame(self)
        folder_frame.pack(fill="x", pady=(0, 20))

        folder_label = Label(folder_frame, text="Data Folder:")
        folder_label.pack(side="left", padx=(0, 10))


class DataPanel(LabelFrame):
    """A labeled frame containing data management actions."""

    def __init__(self, parent, on_download: Callable, on_repair: Callable, **kwargs):
        super().__init__(parent, text="  Data  ", padding=12, **kwargs)
        self.on_download = on_download
        self.on_repair = on_repair
        self._create_data_actions()

    def _create_data_actions(self) -> None:
        """Create data maintenance action buttons."""
        self.redownload_button = Button(
            self,
            text="Update World Quest Data",
            command=self.on_download,
            width=30,
        )
        self.redownload_button.pack(side="top", anchor="w", pady=(0, 10))

        self.repair_button = Button(
            self,
            text="Repair Completion Data",
            command=self.on_repair,
            width=30,
        )
        self.repair_button.pack(side="top", anchor="w", pady=(0, 10))


class SettingsDialog(Toplevel):
    """A settings dialog window with a theme selector."""

    WINDOW_TITLE = "Settings"
    WINDOW_WIDTH = 325
    WINDOW_HEIGHT = 325

    def __init__(
        self,
        parent,
        theme_colors: Dict[str, str],
        config_manager: ConfigManager,
        world_quest_updater: WorldQuestUpdater,
        data_manager: DataManager,
        **kwargs,
    ):
        """Initialize the settings dialog.

        Args:
            parent: Parent window.
            theme_colors: Current theme color mapping.
            config_manager: Configuration manager.
            world_quest_updater: World quest updater service.
            data_manager: Data manager.
            **kwargs: Additional Toplevel options.
        """
        super().__init__(parent, **kwargs)

        self.title(self.WINDOW_TITLE)
        self.geometry(f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}")
        self.resizable(False, False)

        self.style = parent.style  # Use the same style as the main window

        # Make it a modal dialog
        self.transient(parent)
        self.grab_set()

        # Store references
        self.parent = parent
        self.config_manager = config_manager
        self.world_quest_updater = world_quest_updater
        self.data_manager = data_manager
        
        self.theme_colors = theme_colors
        self.current_theme = self.config_manager.get_config_value(
            "colourTheme", default="dark"
        )
        self._settings_changed = False
        self._data_changed = False
        self._download_in_progress = False

        # Apply theme to the settings dialog (use set_window_theme on the popup)
        self.style, self.theme_colors = set_window_theme(
            self, self.style, self.current_theme
        )
        set_window_centered(self, self.WINDOW_WIDTH, self.WINDOW_HEIGHT)

        # Create main frame with padding
        self.main_frame = Frame(self, padding=20)
        self.main_frame.pack(fill="both", expand=True)

        # Create preferences panel
        self.preferences_panel = PreferencesPanel(
            self.main_frame,
            current_theme=self.current_theme,
        )
        self.preferences_panel.pack(fill="x", pady=(0, 10))

        # Create data panel
        self.data_panel = DataPanel(
            self.main_frame,
            on_download=self._on_download_data,
            on_repair=self._on_repair_data,
        )
        self.data_panel.pack(fill="x", pady=(0, 10))

        # Button frame
        self._create_buttons()

    def _create_buttons(self) -> None:
        """Create the dialog buttons."""
        button_frame = Frame(self.main_frame)
        button_frame.pack(fill="x", pady=(10, 0))

        self.close_button = Button(
            button_frame,
            text="Save and Exit",
            command=self._on_close,
            width=12,
        )
        self.close_button.pack(side="right", padx=(10, 0))

    def _set_download_ui_state(self, downloading: bool) -> None:
        """Toggle download progress UI and related button states."""
        self._download_in_progress = downloading

        if downloading:
            self.data_panel.redownload_button.configure(
                text="Updating...",
                state="disabled",
            )
            self.data_panel.repair_button.configure(state="disabled")
            self.close_button.configure(state="disabled")
        else:
            self.data_panel.redownload_button.configure(
                text="Update World Quest Data",
                state="normal",
            )
            self.data_panel.repair_button.configure(state="normal")
            self.close_button.configure(state="normal")

    def _on_download_data(self) -> None:
        """Delete cached files and download fresh world quest data."""
        if self._download_in_progress:
            return

        do_download = messagebox.askyesno(
            title="Download Data",
            message="Delete cached quest files and download fresh data now?",
            parent=self,
        )
        if not do_download:
            return

        self._set_download_ui_state(True)

        def _worker() -> None:
            try:
                self.world_quest_updater.refresh()
            except Exception as exc:
                error_text = str(exc)
                self.after(0, lambda: self._on_download_finished(False, error_text))
                return

            self.after(0, lambda: self._on_download_finished(True, ""))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_download_finished(self, success: bool, error_message: str) -> None:
        """Handle completion of the background data download."""
        self._set_download_ui_state(False)

        if success:
            self._data_changed = True
            messagebox.showinfo(
                title="Download Complete",
                message="Data was refreshed successfully.",
                parent=self,
            )
            return

        messagebox.showerror(
            title="Download Failed",
            message=f"Unable to refresh data: {error_message}",
            parent=self,
        )

    def _on_repair_data(self) -> None:
        """Repair completion data by removing invalid and duplicate entries."""
        from tkinter.messagebox import showinfo
        showinfo("Not Implemented", "Data repair functionality is not implemented yet.", parent=self)
        # try:
        #     summary = self.data_manager.repair_completion_data()
        # except Exception as exc:
        #     messagebox.showerror(
        #         title="Repair Failed",
        #         message=f"Unable to repair data: {exc}",
        #         parent=self,
        #     )
        #     return

        # if bool(summary.get("changed", False)):
        #     self._data_changed = True

        # messagebox.showinfo(
        #     title="Repair Complete",
        #     message=(
        #         "Repair finished.\n"
        #         f"Removed invalid entries: {summary.get('removed_invalid', 0)}\n"
        #         f"Removed duplicates: {summary.get('removed_duplicates', 0)}\n"
        #         f"Entries now: {summary.get('total_after', 0)}"
        #     ),
        #     parent=self,
        # )

    def _on_close(self) -> None:
        """Save selected theme to config and close the dialog."""
        if self._download_in_progress:
            return

        selected = self.preferences_panel.theme_var.get().lower()
        theme_changed = selected != self.current_theme
        self._settings_changed = self._data_changed or theme_changed
        try:
            # Save to config (DataManager enforces key exists and type)
            self.config_manager.set_config_value("colourTheme", selected)
        except Exception:
            self._settings_changed = self._data_changed
            pass

        self.destroy()

    def settings_changed(self) -> bool:
        """Return True when one or more settings were changed before close."""
        return self._settings_changed
