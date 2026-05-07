from typing import Optional, Any
from tkinter import Event, Toplevel, messagebox

from src.gui.app_view import AppView
from src.gui.app_constants import ConfigKey, QuestType, UIText
from src.manager.m_quest_data import DataManager
from src.manager.m_config import ConfigManager
from src.services.s_world_quest_actions import WorldQuestActions
from src.services.s_world_quest_completion import (
    QuestCompletionState,
    WorldQuestCompletion,
)
from src.services.s_world_quest_navigation import WorldQuestNavigation
from src.widgets.w_settings import SettingsDialog


class AppController:
    """Manages application logic, navigation state, and UI updates.
    
    Bridges the view (UI) and services (data/logic) layers. Handles all user-initiated
    events and updates both internal state and view display accordingly.
    """

    def __init__(
        self,
        app: Any,
        data_manager: DataManager,
        world_quest_updater: Any,
        world_quest_completion: WorldQuestCompletion,
        world_quest_actions: WorldQuestActions,
        navigator: WorldQuestNavigation,
        config_manager: ConfigManager,
    ):
        self.app = app
        self.data_manager = data_manager
        self.world_quest_updater = world_quest_updater
        self.world_quest_completion = world_quest_completion
        self.world_quest_actions = world_quest_actions
        self.navigator = navigator
        self.config_manager = config_manager

        self.current_region: Optional[str] = None
        self.current_parent: Optional[str] = None

        self.view = AppView(
            app=self.app,
            controller=self,
            data_manager=self.data_manager,
            world_quest_completion=self.world_quest_completion,
            navigator=self.navigator,
        )

    # ========== INITIALIZATION ==========

    def initialize(self, regions: list[str]) -> None:
        """Initialize the controller and show the main window."""
        self.view.initialize(regions)
        if not self._restore_last_viewed_region(regions):
            self.set_region(regions[0] if regions else None)
        self.app.deiconify()

    def _ensure_data_ready(self) -> bool:
        """Ensure world quest data is available, prompting download if needed.
        
        Returns:
            True if data is ready or successfully downloaded, False if user declines.
        """
        if self.data_manager.is_world_quest_data_valid():
            return True

        # Use a separate Toplevel to force dialogs to the front while keeping main window hidden.
        prompt_parent = Toplevel(self.app)
        prompt_parent.withdraw()
        prompt_parent.attributes("-topmost", True)
        prompt_parent.update_idletasks()

        if not messagebox.askyesno(
            title="Initial Data Setup",
            message=(
                "World quest data file was not found.\n\n"
                "Would you like to download it now?"
            ),
            parent=prompt_parent,
        ):
            prompt_parent.destroy()
            return False

        try:
            self.world_quest_updater.update()
            prompt_parent.destroy()
            return True
        except Exception as error:
            messagebox.showerror(
                title="Download Failed",
                message=(f"Failed to download world quest data.\n\nError: {error}"),
                parent=prompt_parent,
            )
            prompt_parent.destroy()
            return False

    # ========== FOCUS & SELECTION EVENTS ==========

    def on_selection_changed(self, event: Optional[Event] = None):
        """Handle when a quest is selected in the listbox."""
        return self.view.on_selection_changed(event)

    def on_tab(self, event: Event):
        """Handle forward tab navigation."""
        next_widget = self.view.focus_next(event.widget)
        if next_widget is not None:
            next_widget.focus_set()
            return "break"

    def on_shift_tab(self, event: Event):
        """Handle backward tab navigation."""
        previous_widget = self.view.focus_prev(event.widget)
        if previous_widget is not None:
            previous_widget.focus_set()
            return "break"

    # ========== NAVIGATION ==========

    def on_region_selected(self, event: Optional[Event] = None):
        """Handle region selection from the region path bar dropdown."""
        selected_region = self.app.region_path_bar.region_var.get().strip()
        if selected_region == UIText.REGION_SELECTOR_PLACEHOLDER:
            selected_region = ""
        self.set_region(selected_region or None)

    def set_region(self, region_name: Optional[str]) -> None:
        """Set the active region and refresh the quest list.
        
        Args:
            region_name: The region to activate, or None to clear selection.
        """
        try:
            new_region, new_parent, changed = self.navigator.set_region(
                self.current_region,
                self.current_parent,
                region_name,
            )
        except ValueError as error:
            messagebox.showerror(title="Invalid Region", message=str(error))
            return

        if not changed:
            return

        self._apply_navigation_change(new_region, new_parent, region_name)

    def on_navigate_down(self, event: Optional[Event] = None) -> None:
        """Handle opening/drilling into a selected region or quest series."""
        selected_name, selected_type = self._get_selected_name_and_type()
        if not selected_name or not selected_type:
            return

        new_region, new_parent, changed = self.navigator.navigate_down(
            self.current_region,
            self.current_parent,
            selected_name,
            selected_type,
        )

        if not changed:
            return

        self._apply_navigation_change(new_region, new_parent, selected_name)

    def on_navigate_up(self, event: Optional[Event] = None) -> None:
        """Handle navigating back to the parent level or region selector."""
        new_region, new_parent, previous_container, show_selector = (
            self.navigator.navigate_up(
                self.current_region,
                self.current_parent,
            )
        )

        if previous_container is None:
            return

        if show_selector:
            self._reset_to_region_selector(previous_container)
            return

        self._apply_navigation_change(new_region, new_parent, new_region)
        self.app.listbox.set_selected_by_name(previous_container)

    def _apply_navigation_change(
        self, region: Optional[str], parent: Optional[str], display_name: Optional[str]
    ) -> None:
        """Apply navigation state changes and refresh the view.
        
        Helper method to reduce duplication in navigation methods.
        
        Args:
            region: The new region to set as current.
            parent: The new parent (series) to set as current.
            display_name: The quest name to display in the region selector (if region is set).
        """
        self.current_region = region
        self.current_parent = parent

        # Only update the region selector when the active region is selected.
        # Drill-down into a series should keep the selected region displayed.
        if region is not None and parent == region and display_name is not None:
            self.app.region_path_bar.set_region(display_name)

        self.view.refresh_list(set_selected_first=True)
        self._save_last_viewed_region()

    def _get_selected_name_and_type(self) -> tuple[Optional[str], Optional[str]]:
        """Return the currently selected quest name and type, if valid."""
        selected_name, selected_type, _selected = self.view._get_selected_item_info()
        if not selected_name or not selected_type:
            return None, None
        return selected_name, selected_type

    def _save_last_viewed_region(self) -> None:
        """Persist the current viewed region to configuration."""
        self.config_manager.set_config_value(
            ConfigKey.LAST_VIEWED_REGION,
            self.current_region or "",
        )

    def _restore_last_viewed_region(self, regions: list[str]) -> bool:
        """Restore the previously viewed region from configuration."""
        last_viewed_region = self.config_manager.get_config_value(
            ConfigKey.LAST_VIEWED_REGION,
            default="",
        )
        if not last_viewed_region:
            return False

        if last_viewed_region in regions:
            self.set_region(last_viewed_region)
            return True

        return False

    def _refresh_list(self, set_selected_first: bool = False) -> None:
        """Refresh the listbox with the current UI state."""
        self.view.refresh_list(set_selected_first=set_selected_first)

    def _reset_to_region_selector(self, previous_container: str) -> None:
        """Reset view state to the region selector and restore the previous selection."""
        self.view.show_region_selector()
        self.current_parent = None
        self.current_region = None
        self.app.region_path_bar.region_var.set(UIText.REGION_SELECTOR_PLACEHOLDER)
        self._save_last_viewed_region()
        self._refresh_list(set_selected_first=False)
        self.app.listbox.set_selected_by_name(previous_container)

    # ========== FILTERING ==========

    def on_filter_changed(self, _value: str) -> None:
        """Handle completion filter changes."""
        self._refresh_list(set_selected_first=False)

    # ========== QUEST COMPLETION ==========

    def on_mark_toggle(self) -> None:
        """Handle marking a quest as complete or incomplete.
        
        For series, prompts for confirmation before marking all subquests.
        """
        selected_name, selected_type = self._get_selected_name_and_type()
        if not selected_name or not selected_type:
            return

        if selected_type == QuestType.REGION:
            return

        current_state = self.world_quest_completion.get_completion_state(selected_name)
        should_mark_complete = current_state != QuestCompletionState.COMPLETED

        series_confirm = True
        if selected_type == QuestType.SERIES:
            subquest_count = self.world_quest_actions.get_series_subquest_count(
                selected_name
            )
            action = "complete" if should_mark_complete else "incomplete"
            series_confirm = messagebox.askyesno(
                title="Confirm Series Update",
                message=(
                    f"Mark {subquest_count} subquests in '{selected_name}' as {action}?"
                ),
            )

        self.world_quest_actions.toggle_completion(
            selected_name,
            set_completed=should_mark_complete,
            series_mark_confirm=series_confirm,
        )
        self._refresh_list(set_selected_first=False)

    # ========== EXTERNAL ACTIONS ==========

    def on_open_wiki(self) -> None:
        """Open the selected quest's wiki page in the browser."""
        quest_name, _selected_type = self._get_selected_name_and_type()
        if not quest_name:
            messagebox.showinfo("Open Wiki", "No quest selected.")
            return

        quest_name = quest_name.strip()
        if not quest_name:
            messagebox.showerror("Open Wiki", "Selected item has no quest name.")
            return

        do_open = messagebox.askyesno(
            "Open Wiki",
            f"Open wiki page for '{quest_name}' in your browser?",
        )
        if not do_open:
            return

        import webbrowser

        url = self.world_quest_actions.build_wiki_url(quest_name)
        webbrowser.open(url)

    def on_open_settings(self) -> None:
        """Open the settings dialog and apply any changes."""
        dialog = SettingsDialog(
            self.app,
            theme_colors=self.app.theme_colors,
            config_manager=self.config_manager,
            world_quest_updater=self.world_quest_updater,
            data_manager=self.data_manager,
        )
        self.app.wait_window(dialog)

        if dialog.settings_changed():
            messagebox.showinfo(
                title="Restart Required",
                message="Settings were saved. Please restart the program for changes to take effect.",
                parent=self.app,
            )
            self.app.destroy()

    # ========== SEARCH & NAVIGATION ==========

    def navigate_to_quest_name(self, quest_name: str) -> None:
        """Navigate to and select a quest by name from search results.
        
        Args:
            quest_name: The name of the quest to navigate to.
        """
        try:
            quest = self.data_manager.get_quest_data(quest_name)
        except ValueError:
            messagebox.showerror("Search Error", f"Quest '{quest_name}' not found.")
            return

        quest_type = str(quest.get("type", "")).lower()

        if quest_type == QuestType.REGION:
            self.set_region(quest_name)
            self.app.search_widget.clear()
            return

        parent_name = quest.get("parent")
        if parent_name is None:
            messagebox.showerror(
                "Search Error", f"Parent for '{quest_name}' not found."
            )
            return

        region_name = self.navigator.resolve_region_for_parent(str(parent_name))

        if region_name:
            self.set_region(region_name)

        self.current_parent = str(parent_name)
        self._refresh_list(set_selected_first=False)

        for idx, item in enumerate(self.app.listbox.data):
            if item["name"] == quest_name:
                self.app.listbox.set_selected_index(idx)
                break

        self.app.search_widget.clear()
