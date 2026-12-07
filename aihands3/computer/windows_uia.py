
import re

from pywinauto import Desktop
from langchain_core.tools import tool


def get_desktop():
    return Desktop(backend="uia")


def find_window(window_title: str):

    desktop = get_desktop()

    window = desktop.window(
        title_re=f".*{re.escape(window_title)}.*"
    )

    window.wait(
        "exists visible",
        timeout=8
    )

    return window


# TOOL 1: Discover open Windows applications

@tool
def inspect_windows():
    """List currently visible Windows desktop applications."""

    desktop = get_desktop()

    results = []

    for window in desktop.windows():

        try:
            name = window.window_text()

            if name.strip():
                results.append({
                    "title": name,
                    "class": window.class_name()
                })

        except Exception:
            continue

    return results[:50]


# TOOL 2: Inspect accessibility tree

@tool
def inspect_window_controls(window_title: str):
    """
    Inspect controls inside a Windows application.

    Returns names, control types, automation IDs,
    visibility and element information.
    """

    window = find_window(window_title)

    controls = []

    for element in window.descendants():

        try:
            info = element.element_info

            rect = element.rectangle()

            controls.append({
                "name": info.name,
                "control_type": info.control_type,
                "automation_id": info.automation_id,
                "class_name": info.class_name,
                "visible": info.visible,
                "enabled": info.enabled,
                "rectangle": {
                    "left": rect.left,
                    "top": rect.top,
                    "right": rect.right,
                    "bottom": rect.bottom
                }
            })

        except Exception:
            continue

    return controls[:100]


# TOOL 3: Click Windows element

@tool
def click_windows_element(
    window_title: str,
    element_name: str,
    control_type: str
):
    """
    Click a Windows element using its accessible name
    and control type.
    """

    window = find_window(window_title)

    element = window.child_window(
        title=element_name,
        control_type=control_type
    ).wrapper_object()

    if not element.is_enabled():
        return "Element is disabled."

    if not element.is_visible():
        return "Element is not visible."

    element.click_input()

    return f"Clicked {element_name}"


# TOOL 4: Type into Windows element

@tool
def type_windows_text(
    window_title: str,
    element_name: str,
    text: str
):
    """
    Type text into an accessible Windows input element.
    """

    window = find_window(window_title)

    element = window.child_window(
        title=element_name,
        control_type="Edit"
    ).wrapper_object()

    if not element.is_enabled():
        return "Input is disabled."

    if not element.is_visible():
        return "Input is not visible."

    element.click_input()

    # Use native UIA text setting when supported.
    try:
        element.set_edit_text(text)

    except Exception:
        # Fallback for controls without set_edit_text.
        import pyperclip
        import pyautogui

        pyperclip.copy(text)
        pyautogui.hotkey("ctrl", "v")

    return f"Entered text into {element_name}"
