import sys
from pathlib import Path

def set_window_centered(window, width: int, height: int) -> None:
    """Set the given window's geometry to be centered on the screen with the given width and height."""
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()

    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)

    window.geometry(f"{width}x{height}+{x}+{y}")
    

def set_window_icon(window, icon_path: Path) -> None:
    """Set the given window's icon to the image at the given path."""
    try:
        # Check if _MEIPASS exists before using it
        if getattr(sys, 'frozen', False):
            # Access _MEIPASS only if it exists in a PyInstaller environment
            base_path = Path(getattr(sys, '_MEIPASS')) if getattr(sys, '_MEIPASS', None) is not None else Path(__file__).parent
            icon_path = base_path / "img" / "icon.ico"  # Assuming icon is inside the "img" folder
        
        window.iconbitmap(str(icon_path))
    except Exception as e:
        print(f"Failed to set window icon: {e}")