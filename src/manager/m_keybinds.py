"""
Keybinding management for the Quest Listbox widget.
Defines all keyboard shortcuts and their aliases for navigation, selection, and marking.
"""


class KeybindManager:
    """Manages keybindings for the listbox widget."""

    # Primary keybindings
    NAVIGATE_DOWN_PRIMARY = "<Return>"
    NAVIGATE_UP_PRIMARY = "<BackSpace>"
    NAVIGATE_DOWN_MOUSE = "<Double-1>"
    MARK_QUEST = "<m>"

    # Keybinding aliases for navigation
    NAVIGATE_DOWN_ALIASES = ("<Right>", "<d>", "<l>")
    NAVIGATE_UP_ALIASES = ("<Left>", "<a>", "<h>")
    NAVIGATE_UP_DIRECTION_ALIASES = ("<w>", "<k>")
    NAVIGATE_DOWN_DIRECTION_ALIASES = ("<s>", "<j>")

    # Selection event
    SELECTION_CHANGED = "<<TreeviewSelect>>"

    # Bundled keybind pairs (primary + aliases)
    KEYBIND_PAIRS = (
        (NAVIGATE_DOWN_PRIMARY, NAVIGATE_DOWN_ALIASES),
        (NAVIGATE_UP_PRIMARY, NAVIGATE_UP_ALIASES),
        ("<Up>", NAVIGATE_UP_DIRECTION_ALIASES),
        ("<Down>", NAVIGATE_DOWN_DIRECTION_ALIASES),
    )

    @classmethod
    def get_all_keybinds(cls) -> dict:
        """
        Return a dictionary of all keybindings organized by function.
        
        Returns:
            dict: A dictionary with keybinding groups
        """
        return {
            "navigate_down": {
                "primary": cls.NAVIGATE_DOWN_PRIMARY,
                "mouse": cls.NAVIGATE_DOWN_MOUSE,
                "aliases": cls.NAVIGATE_DOWN_ALIASES,
            },
            "navigate_up": {
                "primary": cls.NAVIGATE_UP_PRIMARY,
                "aliases": cls.NAVIGATE_UP_ALIASES,
            },
            "navigate_vertical": {
                "up_aliases": cls.NAVIGATE_UP_DIRECTION_ALIASES,
                "down_aliases": cls.NAVIGATE_DOWN_DIRECTION_ALIASES,
            },
            "mark_quest": {
                "primary": cls.MARK_QUEST,
            },
            "selection": {
                "changed": cls.SELECTION_CHANGED,
            },
        }
