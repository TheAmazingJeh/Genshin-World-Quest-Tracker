"""
Filter widgets for quest type and completion status.
"""

from tkinter import StringVar
from tkinter.ttk import Combobox, Frame, Label
from typing import Callable

from src.services.s_world_quest_completion import QuestCompletionState

class QuestCompletionFilterWidget(Frame):
    """
    Filter widget for quest completion status (Completed, Incomplete, In-Progress).
    """

    def __init__(
        self,
        master,
        on_filter_changed: Callable[[str], None],
        label_text: str = "Status:",
        **kwargs,
    ):
        """
        Initialize the quest completion filter widget.

        Args:
            master: Parent widget
            on_filter_changed: Callback function that receives the selected filter value
            label_text: Label text for the filter
            **kwargs: Other Frame options
        """
        super().__init__(master, **kwargs)

        self.on_filter_changed = on_filter_changed

        filter_options = [e.value for e in QuestCompletionState] + ["All"]
        self.label = Label(self, text=label_text)
        self.label.pack(side="left", padx=(0, 5))

        self.filter_var = StringVar()
        self.filter_dropdown = Combobox(
            self,
            textvariable=self.filter_var,
            values=filter_options,
            state="readonly",
            width=9,
            takefocus=True,
        )
        self.filter_dropdown.pack(side="left")
        self.filter_dropdown.set("All")
        self.filter_dropdown.bind(
            "<<ComboboxSelected>>", lambda _event: self._on_selection_changed()
        )
        self.filter_dropdown.bind(
            "<Return>", lambda _event: self._on_selection_changed()
        )

    def _on_selection_changed(self) -> None:
        """Handle filter selection change."""
        self.on_filter_changed(self.filter_var.get())

    def get_selected_filter(self) -> str:
        """Get the currently selected filter value."""
        return self.filter_var.get()

    def get_filter(self) -> str:
        """Get the currently selected filter value."""
        return self.get_selected_filter()

    def set_filter(self, filter_value: str) -> None:
        """Set the filter to a specific value."""
        self.filter_var.set(filter_value)

    @property
    def current_combobox(self):
        return self.filter_dropdown

    @property
    def focus_widget(self):
        return self.filter_dropdown
