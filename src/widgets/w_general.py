from tkinter import StringVar
from tkinter.ttk import Button, Combobox, Frame, Label
from typing import Callable, Optional


class SimpleButton(Button):
    """Base class for simple button widgets with consistent styling."""
    def __init__(
        self,
        master,
        text: str,
        command: Callable[[], None],
        width: Optional[int] = None,
        **kwargs,
    ):
        super().__init__(
            master,
            text=text,
            command=command,
            takefocus=True,
            width=width if width is not None else 12,
            **kwargs,
        )


class RegionPathBar(Frame):
    """Widget displaying region selector and breadcrumb path navigation."""
    def __init__(
        self,
        master,
        regions: list[str],
        on_region_selected: Callable[[], None],
        style_name: str = "Header.TLabel",
        **kwargs,
    ):
        super().__init__(master, **kwargs)

        self.region_var = StringVar()
        self.region_dropdown = Combobox(
            self,
            textvariable=self.region_var,
            values=regions,
            state="readonly",
            width=15,
            takefocus=True,
        )
        self.region_dropdown.pack(side="left")
        self.region_dropdown.bind(
            "<<ComboboxSelected>>", lambda _event: on_region_selected()
        )
        self.region_dropdown.bind(
            "<Return>", lambda _event: on_region_selected()
        )

        self.path_var = StringVar(value="/")
        self.path_header = Label(self, textvariable=self.path_var, style=style_name)
        self.path_header.pack(side="left", padx=(12, 0))

    def set_region(self, region_name: Optional[str]) -> None:
        if region_name is None:
            self.region_var.set("<Select Region>")
        else:
            self.region_var.set(region_name)

    def get_region(self) -> str:
        return self.region_var.get()

    @property
    def current_combobox(self):
        return self.region_dropdown

    def set_path(self, path_parts: list[str]) -> None:
        self.path_var.set("> " + " > ".join(path_parts) if path_parts else " ")

    @property
    def focus_widget(self):
        return self.region_dropdown

class OpenButton(SimpleButton):
    def __init__(self, master, on_open: Callable[[], None], **kwargs):
        super().__init__(master, "Open", on_open, width=None, **kwargs)


class BackButton(SimpleButton):
    def __init__(self, master, on_back: Callable[[], None], **kwargs):
        super().__init__(master, "Back", on_back, width=None, **kwargs)
        

class ToggleCompleteButton(SimpleButton):
    def __init__(self, master, on_toggle: Callable[[], None], **kwargs):
        super().__init__(master, "Mark Complete", on_toggle, width=16, **kwargs)


class StatusBar(Frame):
    """Widget displaying status information and clickable wiki page link."""
    def __init__(
        self,
        master,
        on_open_page: Callable[[], None],
        theme_colors: dict[str, str],
        **kwargs,
    ):
        super().__init__(master, **kwargs)

        self.status_var = StringVar(value="")
        self.status_label = Label(self, textvariable=self.status_var)
        self.status_label.pack(side="left", anchor="w")

        self.separator_label = Label(self, text="|")
        self.separator_label.pack(side="left", padx=(8, 8))

        self.open_page_label = Label(
            self,
            text="Open Page",
            cursor="hand2",
            # fg is accent colour
            foreground = theme_colors.get('-accent', '#007acc'),
        )
        self.open_page_label.pack(side="left")
        self.open_page_label.bind("<Button-1>", lambda _event: on_open_page())

    def set_text(self, text: str) -> None:
        self.status_var.set(text)

class SettingsButton(SimpleButton):
    def __init__(self, master, on_open_settings: Callable[[], None], **kwargs):
        super().__init__(master, "Settings", on_open_settings, width=12, **kwargs)