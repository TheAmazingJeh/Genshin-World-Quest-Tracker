"""UI constants for the application view and controller layers."""


class QuestType:
    """Quest hierarchy types."""
    REGION = "region"
    SERIES = "series"
    SINGLE = "single"


class CompletionButtonState:
    """Completion button display states."""
    MARK_COMPLETE = "Mark Complete"
    MARK_INCOMPLETE = "Mark Incomplete"
    DISABLED = "-"


class UIText:
    """UI text strings and placeholders."""
    REGION_SELECTOR_PLACEHOLDER = "<Select Region>"


class ConfigKey:
    """Configuration keys used by the UI."""
    COLOUR_THEME = "colourTheme"
    LAST_VIEWED_REGION = "lastViewedRegion"


class DefaultTheme:
    """Default theme values used by the UI."""
    COLOUR_THEME = "dark"
