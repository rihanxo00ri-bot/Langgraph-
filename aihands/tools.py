
import subprocess
import webbrowser
from langchain_core.tools import tool


@tool
def open_website(url: str) -> str:
    """Open a website in the user's default browser.

    Examples:
    https://www.youtube.com
    https://www.google.com
    https://web.whatsapp.com
    """
    if not url.startswith(("https://", "http://")):
        return "Please provide a valid HTTP or HTTPS URL."

    webbrowser.open(url)
    return f"Opened {url} in browser"


@tool
def open_windows_app(app_name: str) -> str:
    """Open a Windows desktop application.

    Supported apps: notepad, calculator, vscode, whatsapp.
    """

    app_map = {
        "notepad": "notepad.exe",
        "calculator": "calc.exe",
        "vscode": "code",
        "whatsapp": 'start "" "whatsapp"'
    }

    app_name = app_name.lower().strip()

    executable = app_map.get(app_name)

    if not executable:
        return f"App '{app_name}' is not supported."

    try:
        subprocess.Popen(executable, shell=True)
        return f"Launched {app_name}"

    except Exception as e:
        return f"Could not launch {app_name}: {str(e)}"
