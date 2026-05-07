"""
Search widget for finding and navigating to quests by name.
"""

from tkinter.ttk import Entry, Frame
from tkinter import StringVar, Event, Listbox, Toplevel
from typing import Callable, Optional, List, Tuple, Dict

from src.manager.m_quest_data import DataManager


class QuestSearchWidget(Frame):
    """
    A predictive search widget that finds quests by name and shows suggestions as you type.
    """

    MAX_SUGGESTIONS = 5
    PLACEHOLDER_TEXT = "Search for quest..."

    def __init__(
        self,
        master,
        data_manager: DataManager,
        on_search_result: Callable[[str], None],
        theme_colors: Optional[Dict[str, str]] = None,
        **kwargs,
    ):
        """
        Initialize the search widget.

        Args:
            master: Parent widget
            data_manager: DataManager instance for accessing quest data
            on_search_result: Callback function that receives the quest name when found
                            The app should use this to navigate to and select the quest
            **kwargs: Other Frame options
        """
        super().__init__(master, **kwargs)

        self.data_manager = data_manager
        self.on_search_result = on_search_result
        self.theme_colors = theme_colors or {}
        self.placeholder_fg = self.theme_colors.get("-disfg", "#808080")
        self.normal_fg = self.theme_colors.get("-fg", "")
        self.all_quests = self._build_quest_list()
        self.toplevel_window = None

        # Create search entry
        self.search_var = StringVar()
        self.search_entry = Entry(
            self, textvariable=self.search_var, width=30, takefocus=True
        )
        self.search_entry.pack(side="left", fill="x", expand=True)

        # Bind events for predictive search
        self.search_entry.bind("<KeyRelease>", self.on_search_input)
        self.search_entry.bind("<Return>", self.on_select_first)
        self.search_entry.bind("<Down>", self.on_suggestion_down)
        self.search_entry.bind("<Up>", self.on_suggestion_up)
        self.search_entry.bind("<Escape>", self.on_suggestion_close)
        self.search_entry.bind("<FocusIn>", self.on_entry_focus_in)
        self.search_entry.bind("<FocusOut>", self.on_entry_focus_out)

        self.current_suggestions: List[str] = []
        self.suggestions_listbox: Optional[Listbox] = None
        self._is_placeholder_active = False

        self._show_placeholder()

    # region Basic Search Logic

    def _build_quest_list(self) -> List[Tuple[str, str]]:
        """
        Build a list of all quest and region names from the data.
        Only includes each unique quest name once.

        Returns:
            List of tuples (quest_name, quest_type)
        """
        seen_names = set()
        quests = []
        for quest in self.data_manager.world_quests:
            name = str(quest.get("name", ""))
            quest_type = str(quest.get("type", "")).lower()
            if name and name not in seen_names:
                quests.append((name, quest_type))
                seen_names.add(name)
        return quests

    def on_select_first(self, event: Event) -> None:
        """Select the first suggestion when pressing Enter in the entry field."""
        if self._is_placeholder_active:
            return
        if self.current_suggestions:
            self.on_suggestion_select(0)
        return

    def on_search_input(self, event: Event) -> None:
        """Handle input in the search field and show suggestions."""
        if self._is_placeholder_active:
            self.close_suggestions_window()
            self.current_suggestions = []
            return

        query = self.search_var.get()

        if not query.strip():
            self.close_suggestions_window()
            self.current_suggestions = []
            return

        # Find suggestions
        suggestions = self._find_suggestions(query)
        self.current_suggestions = suggestions

        if suggestions:
            self.show_suggestions(suggestions)
        else:
            self.close_suggestions_window()

    # endregion
    # region Search Scoring
    def _score_match(self, query: str, text: str) -> int:
        """
        Score a match based on relevance.
        Higher scores = better matches.
        
        Match range: 0 (no match) to 1000 (exact match)
        """
        query_lower = query.lower()
        text_lower = text.lower()

        # Exact match gets highest score
        if text_lower == query_lower:
            return 1000

        # Starts with query gets high score
        if text_lower.startswith(query_lower):
            return 500 + (1000 - len(text))  # Bonus for shorter matches

        # Contains query word boundary
        words = text_lower.split()
        for word in words:
            if word.startswith(query_lower):
                return 300 + (1000 - len(text))

        # Contains query anywhere
        if query_lower in text_lower:
            index = text_lower.find(query_lower)
            return 100 + (1000 - index - len(text))  # Bonus for early matches

        return 0

    def _find_suggestions(self, query: str) -> List[str]:
        """
        Find the top suggestions matching the query.
        Returns list of matching quest names (up to `MAX_SUGGESTIONS`)
        """
        if not query.strip():
            return []

        # Score all quests
        scored = [
            (name, self._score_match(query, name), quest_type)
            for name, quest_type in self.all_quests
        ]

        # Filter and sort by score (descending), then by name
        matches = [name for name, score, quest_type in scored if score > 0]
        matches.sort(
            key=lambda name: (
                -self._score_match(query, name),  # Sort by score (descending)
                name.lower(),  # Then alphabetically
            )
        )

        return matches[: self.MAX_SUGGESTIONS]

    # endregion
    # region Suggestions Window Handling

    def show_suggestions(self, suggestions: List[str]) -> None:
        """Show suggestions in a toplevel window."""
        # Close existing window if any
        self.close_suggestions_window()

        # Create a new toplevel window
        self.toplevel_window = Toplevel(self.winfo_toplevel())
        self.toplevel_window.wm_overrideredirect(True)  # Remove window decorations
        self.toplevel_window.wm_attributes("-topmost", True)  # Always on top

        # Create listbox in the toplevel
        self.suggestions_listbox = Listbox(
            self.toplevel_window,
            height=min(len(suggestions), self.MAX_SUGGESTIONS),
        )
        self.suggestions_listbox.pack(fill="both", expand=True)
        self.suggestions_listbox.bind("<ButtonRelease-1>", self.on_suggestion_clicked)
        self.suggestions_listbox.bind("<Return>", self.on_suggestion_selected)
        self.suggestions_listbox.bind("<Down>", self.on_listbox_down)
        self.suggestions_listbox.bind("<Up>", self.on_listbox_up)
        self.suggestions_listbox.bind("<Escape>", self.on_listbox_escape)

        # Populate suggestions
        for suggestion in suggestions:
            self.suggestions_listbox.insert("end", suggestion)

        # Position window below the entry
        self.search_entry.update_idletasks()
        self.toplevel_window.update_idletasks()
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        popup_width = self.search_entry.winfo_width()
        popup_height = self.suggestions_listbox.winfo_reqheight()
        self.toplevel_window.geometry(f"{popup_width}x{popup_height}+{x}+{y}")

        # Keep focus on the search entry so user can continue typing
        self.search_entry.focus_set()

    def close_suggestions_window(self) -> None:
        """Close the suggestions toplevel window."""
        if self.toplevel_window:
            try:
                self.toplevel_window.destroy()
            except Exception:
                pass
            self.toplevel_window = None
            self.suggestions_listbox = None

    def on_suggestion_close(self, event: Event) -> None:
        """Close suggestions on Escape."""
        self.close_suggestions_window()
        self.search_entry.focus_set()
        return

    def on_suggestion_clicked(self, event: Event) -> None:
        """Handle click on a suggestion."""
        if not self.suggestions_listbox:
            return
        clicked_index = self.suggestions_listbox.nearest(event.y)
        if 0 <= clicked_index < len(self.current_suggestions):
            self.suggestions_listbox.selection_clear(0, "end")
            self.suggestions_listbox.selection_set(clicked_index)
            self.on_suggestion_select(clicked_index)

    def on_suggestion_selected(self, event: Event) -> None:
        """Handle Enter key on suggestion listbox."""
        if not self.suggestions_listbox:
            return
        selection = self.suggestions_listbox.curselection()
        if selection:
            self.on_suggestion_select(selection[0])
        return

    def on_suggestion_select(self, index: int) -> None:
        """Select a suggestion and trigger search."""
        if 0 <= index < len(self.current_suggestions):
            quest_name = self.current_suggestions[index]
            self.close_suggestions_window()
            self.search_var.set("")
            self.current_suggestions = []
            self.on_search_result(quest_name)

    def on_suggestion_up(self, event: Event) -> None:
        """Handle Up arrow in entry - does nothing (stay in entry)."""
        return

    def on_suggestion_down(self, event: Event) -> None:
        """Handle Down arrow in entry to move to suggestions."""
        if self._is_placeholder_active:
            return

        if not self.suggestions_listbox:
            return

        # Move focus to listbox and select first item
        self.suggestions_listbox.focus_set()
        self.suggestions_listbox.selection_set(0)
        self.suggestions_listbox.see(0)

        return

    # endregion
    # region Suggestions Listbox Navigation

    def on_listbox_down(self, event: Event) -> None:
        """Handle Down arrow in listbox to navigate suggestions."""
        if not self.suggestions_listbox:
            return

        selection = self.suggestions_listbox.curselection()
        if selection:
            current = selection[0]
            if current < len(self.current_suggestions) - 1:
                self.suggestions_listbox.selection_clear(0, "end")
                self.suggestions_listbox.selection_set(current + 1)
                self.suggestions_listbox.see(current + 1)
        else:
            self.suggestions_listbox.selection_set(0)
            self.suggestions_listbox.see(0)

        return

    def on_listbox_up(self, event: Event) -> None:
        """Handle Up arrow in listbox to navigate suggestions."""
        if not self.suggestions_listbox:
            return

        selection = self.suggestions_listbox.curselection()
        if selection:
            current = selection[0]
            if current > 0:
                self.suggestions_listbox.selection_clear(0, "end")
                self.suggestions_listbox.selection_set(current - 1)
                self.suggestions_listbox.see(current - 1)

        return

    def on_listbox_escape(self, event: Event) -> None:
        """Handle Escape in listbox to close suggestions."""
        self.close_suggestions_window()
        self.search_entry.focus_set()
        return

    # endregion
    # region Clear and Focus

    def _show_placeholder(self) -> None:
        """Show placeholder text when the entry is empty and unfocused."""
        if self.search_var.get().strip():
            return
        self._is_placeholder_active = True
        self.search_entry.configure(foreground=self.placeholder_fg)
        self.search_var.set(self.PLACEHOLDER_TEXT)
        self.close_suggestions_window()
        self.current_suggestions = []

    def _clear_placeholder(self) -> None:
        """Clear placeholder text before user input."""
        if not self._is_placeholder_active:
            return
        self._is_placeholder_active = False
        self.search_entry.configure(foreground=self.normal_fg)
        self.search_var.set("")

    def on_entry_focus_in(self, _event: Event) -> None:
        """Clear placeholder when entry receives focus."""
        self._clear_placeholder()

    def on_entry_focus_out(self, _event: Event) -> None:
        """Restore placeholder when entry loses focus and is empty."""
        if not self.search_var.get().strip():
            self._show_placeholder()

    def clear(self) -> None:
        """Clear the search entry and suggestions."""
        self._is_placeholder_active = False
        self.search_var.set("")
        self.search_entry.selection_clear()
        self.close_suggestions_window()
        self.current_suggestions = []

        if self.search_entry.focus_get() != self.search_entry:
            self._show_placeholder()

    @property
    def focus_widget(self):
        return self.search_entry

    # endregion
