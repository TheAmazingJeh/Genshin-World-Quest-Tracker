import uuid

from tkinter import Tk
from tkinter.ttk import Frame, Style, Treeview, Scrollbar
from typing import Optional, List, Callable

from src.manager.m_keybinds import KeybindManager
from src.quest_types import QuestDisplayRecord

from src.services.s_world_quest_completion import QuestCompletionState

COMPLETION_STATE_GLYPH_MAP = {
    QuestCompletionState.COMPLETED: "✓",
    QuestCompletionState.IN_PROGRESS: "~",
    QuestCompletionState.INCOMPLETE: " ",
}


class QuestListbox(Frame):
    """
    A ttk-based Listbox-like widget using a single-column Treeview and a vertical scrollbar.
    Provides a subset of the tkinter.Listbox API: insert, delete, get, size, curselection,
    selection_set, selection_clear, bind, activate, index, see, clear.
    """

    # region Constants

    WIDTH_COMPLETE_PX = 20  # Width in pixels for the completion state column
    WIDTH_QUESTNAME_PX = 250  # Width in pixels for the quest name column
    WIDTH_ADJUST_PX = 50

    def __init__(
        self,
        master: Tk | Frame,
        on_current_quest_data: Callable,
        on_navigate_down: Callable,
        on_navigate_up: Callable,
        on_mark: Callable,
        style: Style,
        namespace_colors: Optional[dict[str, str]] = None,
        **kwargs,
    ):
        """
        master: parent widget
        on_current_quest_data: function to call when selection changes, passed the selection event
        on_navigate_down: function to call when navigating down (Enter/double-click), passed the event
        on_navigate_up: function to call when navigating up (Backspace), passed the event
        on_mark: function to call when marking/unmarking a quest
        
        """
        super().__init__(master, **kwargs)

        self.data: List[QuestDisplayRecord] = []
        self.style = style

        if namespace_colors:
            required = ["-selbg", "-fg", "-accent"]
            if any(k not in namespace_colors for k in required):
                raise ValueError(
                    "namespace_colors must contain '-selbg', '-fg', and '-accent' keys"
                )
            self.COL_LISTBOX_SELECT = namespace_colors.get("-selbg")
            self.COL_LISTBOX_TEXT_DEFAULT = namespace_colors.get("-fg")
            self.COL_LISTBOX_TEXT_ALT = namespace_colors.get("-accent")
            self.COL_LISTBOX_TEXT_REGION = namespace_colors.get("-warning", "#f3c969")
        else:
            self.COL_LISTBOX_SELECT = "#42b355"
            self.COL_LISTBOX_TEXT_DEFAULT = "white"
            self.COL_LISTBOX_TEXT_ALT = "#00B3FF"
            self.COL_LISTBOX_TEXT_REGION = "#f3c969"

        # Treeview styling: remove expand/collapse indicators and ensure selection shows only row background.
        # Tag-configured foreground colors (series/single) should remain visible when selected.
        self.style.configure("Treeview.Item", indicatorsize=0)
        self.style.map(
            "Treeview.Item",
            background=[("selected", self.COL_LISTBOX_SELECT)],
        )
        self.style.map("Treeview", foreground=[])

        self._tree = Treeview(
            self,
            columns=("complete", "questName"),
            show="headings",
            selectmode="browse",
            takefocus=True,
        )

        # Configure the columns and headings
        self._tree.heading("complete", text="✓")
        self._tree.column(
            "complete", width=self.WIDTH_COMPLETE_PX, anchor="center", stretch=False
        )

        self._tree.heading("questName", text="World Quest Name")
        self._tree.column("questName", width=self.WIDTH_QUESTNAME_PX, anchor="w")

        # Block resizing of columns by user and ignore clicks on the header
        def handle_click(event):
            # Identify the region under the pointer: block separators and headings
            region = self._tree.identify_region(event.x, event.y)
            if region in ("separator", "heading"):
                return "break"

        # Use a custom bindtag placed before the widget's normal bindtags so we can
        # intercept and cancel header/separator clicks (including double-clicks)
        _no_header_tag = f"noHeaderClick_{uuid.uuid4().hex}"
        current_bindtags = list(self._tree.bindtags())
        if _no_header_tag not in current_bindtags:
            self._tree.bindtags((_no_header_tag,) + tuple(current_bindtags))
        # Bind at class/tag level so later individual widget bindings (like navigation)
        # cannot override this interception. Intercept both single and double clicks.
        self._tree.bind_class(_no_header_tag, "<Button-1>", handle_click)
        self._tree.bind_class(_no_header_tag, "<Double-1>", handle_click)

        self._vscroll = Scrollbar(self, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=self._vscroll.set)

        # Layout: tree on left, scrollbar on right
        self._tree.grid(row=0, column=0, sticky="nsew", padx=(0, 0))
        self._vscroll.grid(row=0, column=1, sticky="ns", padx=(0, 0))
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)

        self._tree.tag_configure("series", foreground=self.COL_LISTBOX_TEXT_ALT)  # type: ignore
        self._tree.tag_configure("single", foreground=self.COL_LISTBOX_TEXT_DEFAULT)  # type: ignore
        self._tree.tag_configure("region", foreground=self.COL_LISTBOX_TEXT_REGION)  # type: ignore

        # Bind events
        # Wrap callbacks so we force keyboard focus to the tree whenever selection/navigation happens.
        def _on_select(event):
            # Force keyboard focus to the tree when selection changes so list bindings work.
            self._tree.focus_set()
            if callable(on_current_quest_data):
                return on_current_quest_data(event)

        def _on_navigate_down_internal(event):
            # Ensure tree has focus before handling Enter/double-click navigation.
            self._tree.focus_set()
            if callable(on_navigate_down):
                return on_navigate_down(event)

        def _on_navigate_up_internal(event):
            # Ensure tree has focus before handling Backspace navigation.
            self._tree.focus_set()
            if callable(on_navigate_up):
                return on_navigate_up(event)

        def bindCommandWrapper(event):
            # Ensure tree has focus before handling mark command.
            self._tree.focus_set()
            self._tree.event_generate(event)

        self._tree.bind(KeybindManager.SELECTION_CHANGED, _on_select)
        self._tree.bind(KeybindManager.NAVIGATE_DOWN_MOUSE, _on_navigate_down_internal)
        self._tree.bind(KeybindManager.NAVIGATE_DOWN_PRIMARY, _on_navigate_down_internal)
        self._tree.bind(KeybindManager.NAVIGATE_UP_PRIMARY, _on_navigate_up_internal)

        for main_bind, alias_binds in KeybindManager.KEYBIND_PAIRS:
            for alias in alias_binds:
                self._tree.bind(alias, lambda e, mb=main_bind: bindCommandWrapper(mb))

        self._tree.bind(
            KeybindManager.MARK_QUEST, lambda e: (self._tree.focus_set(), on_mark())
        )

    def clear(self):
        """Clear all items from the listbox and `self.data`."""
        self._tree.delete(*self._tree.get_children())
        self.data = []

    def set_data(self, data: List[QuestDisplayRecord], set_selected_first: bool = False):
        """
        `WANTS DATA FROM `get_filtered_series_subquest_data()`
        
        Set the data to be displayed in the listbox.
        data: list of dicts with the fields needed by the listbox
        """
        def _insert_item(item: QuestDisplayRecord, tags=()):
            item_iid = str(len(self.data)) # Use current length of self.data as the IID for the new item, ensuring it matches the index in self.data
            self.data.append(item)
            completed_state = item.get("completed_state")
            completion_glyph = (
                COMPLETION_STATE_GLYPH_MAP.get(completed_state, "!")
                if isinstance(completed_state, QuestCompletionState)
                else "!"
            )
            self._tree.insert(
                parent="",
                index="end",
                iid=item_iid,
                values=(
                    completion_glyph,
                    item["name"],
                ),
                tags=tags,
            )

        # Store previous selection and view position to attempt to restore after repopulating.
        # This is called when marking quests, so selection should remain on the same quest.
        prev_selected = self._tree.selection()
        prev_selected_iid = prev_selected[0] if prev_selected else None
        prev_view = self._tree.yview()

        self.clear()

        for item in data:
            if "completed_state" not in item:
                raise ValueError("Data items must include 'completed_state' key. This probably means the data is not being fetched with the correct function. Expected data from get_filtered_series_subquest_data().")
            
            
            item_type = str(item.get("type", "single")).lower()
            tag = (
                "region" if item_type == "region"
                else "series" if item_type == "series"
                else "single"
            )
            
            _insert_item(item, tags=(tag,))
            

        # Select first item by default
        if set_selected_first and data:
            first_iid = self._tree.get_children()[0]
            self._tree.selection_set(first_iid)
            self._tree.focus(first_iid)
            self._tree.focus_set()  # Force keyboard focus so list bindings are immediately active.
        else:
            # Restore previous selection if possible
            if prev_selected_iid and self._tree.exists(prev_selected_iid):
                self._tree.selection_set(prev_selected_iid)
                self._tree.focus(prev_selected_iid)
                self._tree.focus_set()  # Force keyboard focus so restored selection has active bindings.
            # Restore previous view position
            self._tree.yview_moveto(prev_view[0])

    def get_selected(self) -> Optional[QuestDisplayRecord]:
        """Return the selected item, if any."""
        selected = self._tree.selection()
        selected_item = None
        if selected:
            selected_index = self._tree.index(selected[0])
            if 0 <= selected_index < len(self.data):
                selected_item = self.data[selected_index]

        return selected_item

    def set_selected_index(self, index: int):
        """Select the item at the given index."""
        if 0 <= index < len(self.data):
            item_iid = str(index)
            self._tree.selection_set(item_iid)
            self._tree.focus(item_iid)
            self._tree.see(item_iid)
            self._tree.focus_set()  # Force keyboard focus so list bindings (Enter/Backspace) work immediately.

    @property
    def focus_widget(self):
        return self._tree

    def set_selected_by_name(self, name: str) -> bool:
        """Select the first item whose display name matches the given name."""
        for index, item in enumerate(self.data):
            if str(item.get("name", "")) == name:
                self.set_selected_index(index)
                return True
        return False
