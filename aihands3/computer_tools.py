
import pyautogui
import pyperclip

from langchain_core.tools import tool


# Safety: move mouse to top-left corner to stop PyAutoGUI
pyautogui.FAILSAFE = True

# Mouse movement
@tool
def move_mouse(x: int, y: int):
    """Move mouse cursor to screen coordinates x and y."""

    pyautogui.moveTo(x, y, duration=0.3)

    return f"Mouse moved to {x}, {y}"


# Mouse click
@tool
def mouse_click(x: int, y: int):
    """Click at screen coordinates x and y."""

    pyautogui.click(x, y)

    return f"Clicked at {x}, {y}"


# Keyboard typing
@tool
def type_text(text: str):
    """Type text into the currently focused input field."""

    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "v")

    return "Text entered successfully."


# Keyboard press
@tool
def press_key(key: str):
    """Press an allowed keyboard key."""

    allowed_keys = {
        "enter", "tab", "esc", "backspace",
        "space", "up", "down", "left", "right"
    }

    key = key.lower().strip()

    if key not in allowed_keys:
        return "This keyboard key is not permitted."

    pyautogui.press(key)

    return f"Pressed {key}"


# Keyboard shortcuts
@tool
def keyboard_shortcut(shortcut: str):
    """Execute an allowed keyboard shortcut."""

    allowed = {
        "ctrl+l": ["ctrl", "l"],
        "ctrl+t": ["ctrl", "t"],
        "ctrl+w": ["ctrl", "w"],
        "ctrl+f": ["ctrl", "f"],
        "alt+tab": ["alt", "tab"]
    }

    keys = allowed.get(shortcut.lower().strip())

    if not keys:
        return "Shortcut not permitted."

    pyautogui.hotkey(*keys)

    return f"Executed {shortcut}"
