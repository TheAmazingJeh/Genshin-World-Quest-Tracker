import sys
import sv_ttk
import pywinstyles
from tkinter import Tk, Toplevel
from tkinter.ttk import Style
from typing import Dict


def apply_theme_to_titlebar(root, theme_colors: Dict[str, str]):
    if sys.platform != "win32":
        return
    if not hasattr(sys, "getwindowsversion"):
        return

    version = sys.getwindowsversion()

    if version.major == 10 and version.build >= 22000:
        pywinstyles.change_header_color(root, theme_colors.get("-bg", "#000000"))
    elif version.major == 10:
        pywinstyles.apply_style(
            root, "dark" if sv_ttk.get_theme() == "dark" else "normal"
        )


def colors_from_tcl_namespace(
    root: Tk | Toplevel |None = None,
    namespace: str = "ttk::theme::sv_dark",
    array_name: str = "colors",
) -> Dict[str, str]:
    """Load sv_ttk theme into Tcl and read the Tcl array containing color hex values.

    Returns a dict mapping keys like '-fg' -> {'hex': '#fafafa', 'rgb': (250,250,250)}
    """
    # sv_ttk._load_theme strictly requires a ttk.Style whose master is a Tk instance.
    # Create a temporary hidden Tk just to load the theme Tcl namespace and extract colors.
    theme_root = Tk()
    theme_root.withdraw()

    style = Style(master=theme_root)
    sv_ttk._load_theme(style)

    tcl_cmd = f"namespace eval {namespace} {{array get {array_name}}}"
    raw = theme_root.tk.eval(tcl_cmd)
    items = theme_root.tk.splitlist(raw) if raw else ()

    out: Dict[str, str] = {}
    for i in range(0, len(items), 2):
        k = items[i]
        v = items[i + 1] if i + 1 < len(items) else ""
        hexcol = v.lower()
        out[k] = hexcol

    theme_root.destroy()

    return out


def set_window_theme(
    root: Tk | Toplevel, style: Style, theme: str
) -> tuple[Style, Dict[str, str]]:
    """Set the sv_ttk theme for the given Tk root window and return the style and extracted colors."""
    theme_colors = colors_from_tcl_namespace(root, namespace=f"ttk::theme::sv_{theme}")
    theme_colors.setdefault(
        "-error", "#ff99a4"
    )  # Color inspected from sv_ttk entry error sprite

    match theme:
        case "dark":
            theme_colors.setdefault("-border", "#2f2f2f")
            theme_colors.setdefault(
                "-warning", "#ffb86c"
            )  # Color inspected from sv_ttk entry warning sprite
        case "light":
            theme_colors.setdefault("-border", "#e7e7e7")
            theme_colors.setdefault(
                "-warning", "#b4732d"
            )  # Color inspected from sv_ttk entry warning sprite

    sv_ttk.set_theme(theme)
    apply_theme_to_titlebar(root, theme_colors)

    return (style, theme_colors)


def apply_app_theme(
    root: Tk | Toplevel, style: Style, theme: str
) -> tuple[Style, Dict[str, str]]:
    """Apply app theme and shared style overrides used across the UI."""
    style, theme_colors = set_window_theme(root, style, theme)

    # Shared app style overrides
    style.configure("Nav.Accent.TButton", font=("TkDefaultFont", 16))
    style.configure("Nav.TButton", font=("TkDefaultFont", 16))
    style.configure("Big.TLabel", font=("TkDefaultFont", 14, "bold"))

    return (style, theme_colors)
