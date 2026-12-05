
import webbrowser
import subprocess

from langchain_core.tools import tool


@tool
def web_search(url: str):
    """Open a valid website in the default browser."""

    if not url.startswith(("https://", "http://")):
        return "Please provide a valid HTTP or HTTPS URL."

    try:
        webbrowser.open(url)
        return f"Opened website: {url}"

    except Exception as e:
        return f"Could not open website: {str(e)}"


@tool
def windows_app(app_name: str):
    """Open an allowed Windows application."""

    app_map = {
        "NOTEPAD": ["notepad.exe"],
        "CALCULATOR": ["calc.exe"],
        "FILE EXPLORER": ["explorer.exe"],
        "PHOTOS": ["cmd", "/c", "start", "", "ms-photos:"],
        "CALENDAR": ["cmd", "/c", "start", "", "outlookcal:"]
    }

    app_name = app_name.upper().strip()

    executable = app_map.get(app_name)

    if not executable:
        return f"This application is not permitted: {app_name}"

    try:
        subprocess.Popen(executable)
        return f"Successfully launched {app_name}"

    except Exception as e:
        return f"Could not launch {app_name}: {str(e)}"
