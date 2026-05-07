from typing import Optional, Any

from tkinter import Event
from tkinter.ttk import Frame

# Types
from src.quest_types import QuestDisplayRecord
from src.gui.app_constants import (
    ConfigKey,
    DefaultTheme,
    QuestType,
    CompletionButtonState,
)

# Services
from src.services.s_world_quest_completion import QuestCompletionState, WorldQuestCompletion
from src.services.s_world_quest_navigation import WorldQuestNavigation

# Widgets
from src.widgets.w_filters import QuestCompletionFilterWidget
from src.widgets.w_general import (
    BackButton,
    OpenButton,
    RegionPathBar,
    SettingsButton,
    StatusBar,
    ToggleCompleteButton,
)
from src.widgets.w_listbox import QuestListbox
from src.widgets.w_search import QuestSearchWidget


class AppView:
    REGION_STYLE = "Big.TLabel"
    FILTER_ALL_VALUE = "All"
    PAD_SMALL = 10
    PAD_TOP = (10, 0)
    PAD_BOTTOM = (0, 10)
    PAD_LEFT = (0, 10)
    PAD_RIGHT = (10, 0)

    def __init__(
        self,
        app: Any,
        controller: Any,
        data_manager: Any,
        world_quest_completion: WorldQuestCompletion,
        navigator: WorldQuestNavigation,
    ):
        self.app = app
        self.controller = controller
        self.data_manager = data_manager
        self.world_quest_completion = world_quest_completion
        self.navigator = navigator

    # ========== INITIALIZATION ==========

    def initialize(self, regions: list[str]) -> None:
        """Initialize the application view with regions and bind all event handlers."""
        self._load_theme_colors()
        self._build_widgets(regions)
        self._layout_widgets()
        self._bind_focus_traversal_events()
        self.app.region_path_bar.focus_widget.focus_set()

    def _load_theme_colors(self) -> None:
        """Load and apply the theme colors from configuration."""
        from src.gui.g_theming import apply_app_theme

        self.app.style, self.app.theme_colors = apply_app_theme(
            self.app,
            self.app.style,
            self.controller.config_manager.get_config_value(
                ConfigKey.COLOUR_THEME,
                default=DefaultTheme.COLOUR_THEME,
            ),
        )

    # ========== WIDGET BUILDING & LAYOUT ==========

    def _build_widgets(self, regions: list[str]) -> None:
        """Create and initialize all UI widgets."""
        self.app.main_frame = Frame(self.app, padding=self.PAD_SMALL)

        self.app.region_path_bar = RegionPathBar(
            self.app.main_frame,
            regions=regions,
            on_region_selected=self.controller.on_region_selected,
            style_name=self.REGION_STYLE,
        )

        self.app.status_bar = StatusBar(
            self.app.main_frame,
            on_open_page=self.controller.on_open_wiki,
            theme_colors=self.app.theme_colors,
        )
        self.app.status_var = self.app.status_bar.status_var

        self.app.listbox = QuestListbox(
            self.app.main_frame,
            on_current_quest_data=self.controller.on_selection_changed,
            on_navigate_down=self.controller.on_navigate_down,
            on_navigate_up=self.controller.on_navigate_up,
            on_mark=self.controller.on_mark_toggle,
            style=self.app.style,
            namespace_colors=self.app.theme_colors,
        )

        self.app.top_bottom_bar = Frame(self.app.main_frame)
        self.app.bottom_bottom_bar = Frame(self.app.main_frame)

        self.app.search_widget = QuestSearchWidget(
            self.app.top_bottom_bar,
            data_manager=self.data_manager,
            on_search_result=self.controller.navigate_to_quest_name,
            theme_colors=self.app.theme_colors,
        )

        self.app.on_mark_toggle_complete_button = ToggleCompleteButton(
            self.app.top_bottom_bar,
            on_toggle=self.controller.on_mark_toggle,
        )

        self.app.quest_completion_filter = QuestCompletionFilterWidget(
            self.app.top_bottom_bar,
            on_filter_changed=self.controller.on_filter_changed,
        )

        self.app.open_button = OpenButton(
            self.app.bottom_bottom_bar,
            on_open=self.controller.on_navigate_down,
        )

        self.app.back_button = BackButton(
            self.app.bottom_bottom_bar,
            on_back=self.controller.on_navigate_up,
        )

        self.app.settings_button = SettingsButton(
            self.app.bottom_bottom_bar,
            on_open_settings=self.controller.on_open_settings,
        )

    def _layout_widgets(self) -> None:
        """Layout all widgets in the application window using pack geometry manager."""
        self.app.main_frame.pack(fill="both", expand=True)
        self.app.region_path_bar.pack(fill="x", pady=self.PAD_BOTTOM)
        self.app.status_bar.pack(anchor="w", pady=self.PAD_BOTTOM)
        self.app.listbox.pack(fill="both", expand=True, anchor="w")

        self.app.top_bottom_bar.pack(fill="x", pady=self.PAD_TOP)
        self.app.bottom_bottom_bar.pack(fill="x", pady=self.PAD_TOP)

        self.app.search_widget.pack(side="left", fill="x", expand=True)
        self.app.quest_completion_filter.pack(side="right", padx=self.PAD_RIGHT)
        self.app.on_mark_toggle_complete_button.pack(side="right", padx=self.PAD_RIGHT)
        self.app.open_button.pack(side="left", padx=self.PAD_LEFT)
        self.app.back_button.pack(side="left", padx=self.PAD_LEFT)
        self.app.settings_button.pack(side="right", padx=self.PAD_RIGHT)

    # ========== FOCUS MANAGEMENT ==========

    def _bind_focus_traversal(self, widget) -> None:
        """Bind Tab/Shift-Tab focus navigation keys to a widget."""
        widget.bind("<Tab>", self.controller.on_tab)
        widget.bind("<ISO_Left_Tab>", self.controller.on_shift_tab)
        widget.bind("<Shift-Tab>", self.controller.on_shift_tab)

    def _bind_focus_traversal_events(self) -> None:
        """Register all focusable widgets with focus traversal handlers."""
        for widget in (
            self.app.region_path_bar.focus_widget,
            self.app.listbox.focus_widget,
            self.app.search_widget.focus_widget,
            self.app.on_mark_toggle_complete_button,
            self.app.quest_completion_filter.focus_widget,
            self.app.open_button,
            self.app.back_button,
        ):
            self._bind_focus_traversal(widget)

    def focus_next(self, widget):
        """Navigate to the next focusable widget in tab order."""
        next_widget = self.app.tk.call("tk_focusNext", widget._w)
        if not next_widget:
            return None
        return self.app.nametowidget(next_widget)

    def focus_prev(self, widget):
        """Navigate to the previous focusable widget in tab order."""
        previous_widget = self.app.tk.call("tk_focusPrev", widget._w)
        if not previous_widget:
            return None
        return self.app.nametowidget(previous_widget)

    # ========== DATA & FILTERING ==========

    def _selected_completion_filter(self) -> Optional[QuestCompletionState]:
        """Get the currently selected completion filter from the filter widget."""
        selected_value = self.app.quest_completion_filter.get_selected_filter()
        filter_map = {
            self.FILTER_ALL_VALUE: None,
            QuestCompletionState.COMPLETED.value: QuestCompletionState.COMPLETED,
            QuestCompletionState.IN_PROGRESS.value: QuestCompletionState.IN_PROGRESS,
            QuestCompletionState.INCOMPLETE.value: QuestCompletionState.INCOMPLETE,
        }
        return filter_map.get(selected_value)

    def _get_selected_item_info(
        self,
    ) -> tuple[Optional[str], Optional[str], Optional[QuestDisplayRecord]]:
        """Extract name, type, and record from the currently selected listbox item.
        
        Returns:
            Tuple of (name, type, full_record) or (None, None, None) if nothing selected.
        """
        selected = self.app.listbox.get_selected()
        if not selected:
            return None, None, None

        selected_name = str(selected.get("name", ""))
        selected_type = str(selected.get("type", QuestType.SINGLE)).lower()
        return selected_name, selected_type, selected

    # ========== LIST DISPLAY & REFRESH ==========

    def show_region_selector(self) -> None:
        """Populate the listbox with all available regions."""
        region_names = self.data_manager.get_regions()
        region_data: list[QuestDisplayRecord] = [
            {
                "name": region_name,
                "type": QuestType.REGION,
                "parent": None,
                "order_index": 0,
                "completed_state": self.world_quest_completion.get_completion_state(
                    region_name
                ),
            }
            for region_name in region_names
        ]
        self.app.listbox.set_data(region_data, set_selected_first=False)

    def refresh_list(self, set_selected_first: bool = False) -> None:
        """Refresh the quest listbox with current data and update the header path.
        
        If no parent is selected, shows the region selector. Otherwise shows quests
        filtered by the current completion filter.
        """
        if not self.controller.current_parent:
            self.show_region_selector()
            self.update_active_path_header()
            self.show_no_selection()
            return

        rows = self.world_quest_completion.get_filtered_series_subquest_data(
            self.controller.current_parent,
            completion_filter=self._selected_completion_filter(),
        )
        self.app.listbox.set_data(rows, set_selected_first=set_selected_first)
        self.update_active_path_header()
        self.on_selection_changed()

    def update_active_path_header(self) -> None:
        """Update the region path bar to show the current navigation breadcrumb."""
        path_parts = self.navigator.build_active_path(
            self.controller.current_parent,
            self.controller.current_region,
        )
        self.app.region_path_bar.set_path(path_parts)

    # ========== SELECTION STATE MANAGEMENT ==========

    def on_selection_changed(self, event: Optional[Event] = None):
        """Handle selection changes in the quest listbox.
        
        Updates all UI state (buttons, status bar) based on the newly selected item.
        Called when user clicks an item or when the list is programmatically refreshed.
        """
        selected_name, selected_type, _selected = self._get_selected_item_info()
        if not selected_name or not selected_type:
            self.show_no_selection()
            return None

        self._update_selection_state(selected_name, selected_type)
        return None

    def _update_selection_state(self, selected_name: str, selected_type: str) -> None:
        """Synchronize all UI elements to reflect a new selection.
        
        Updates status bar text, navigation button states, and completion button state.
        """
        self.app.status_bar.set_text(f"Selected: {selected_name}")
        self._update_navigation_buttons(selected_type)
        self._update_completion_button(selected_name, selected_type)

    def _update_navigation_buttons(self, selected_type: str) -> None:
        """Enable/disable Open and Back buttons based on quest type.
        
        Rules:
        - Region: Open enabled, Back disabled (can't go back from region level)
        - Series: Both enabled if we have a parent, Back disabled if at root
        - Single quest: Open disabled (no children), Back enabled if parent exists
        """
        match selected_type:
            case QuestType.REGION:
                self.app.open_button.configure(state="normal")
                self.app.back_button.configure(state="disabled")
            case QuestType.SERIES:
                self.app.open_button.configure(state="normal")
                self.app.back_button.configure(
                    state="normal" if self.controller.current_parent else "disabled"
                )
            case QuestType.SINGLE:
                self.app.open_button.configure(state="disabled")
                self.app.back_button.configure(
                    state="normal" if self.controller.current_parent else "disabled"
                )
            case _:
                self.app.open_button.configure(state="normal")
                self.app.back_button.configure(state="normal")

    def _update_completion_button(self, selected_name: str, selected_type: str) -> None:
        """Update the Mark Complete/Incomplete button based on selection.
        
        Disabled for region selections (completion state is aggregate).
        Shows "Mark Complete" or "Mark Incomplete" text based on current quest state.
        """
        if selected_type == QuestType.REGION:
            self.app.on_mark_toggle_complete_button.configure(
                text=CompletionButtonState.DISABLED, state="disabled"
            )
            return

        completion_state = self.world_quest_completion.get_completion_state(
            selected_name
        )
        if completion_state == QuestCompletionState.COMPLETED:
            self.app.on_mark_toggle_complete_button.configure(
                text=CompletionButtonState.MARK_INCOMPLETE, state="normal"
            )
        else:
            self.app.on_mark_toggle_complete_button.configure(
                text=CompletionButtonState.MARK_COMPLETE, state="normal"
            )

    def show_no_selection(self) -> None:
        """Reset UI to show no quest is selected."""
        self.app.status_bar.set_text("No selection")
        self.app.on_mark_toggle_complete_button.configure(
            text=CompletionButtonState.DISABLED, state="disabled"
        )
