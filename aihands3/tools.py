
import pywhatkit
import webbrowser
import subprocess
from urllib.parse import quote_plus

from langchain_core.tools import tool


@tool
def windows_app(app_name:str):
    """Open a Windows desktop application.
    
        Supported apps: notepad, calculator, vscode, whatsapp.
        """
    apps_map={
        "CALCULATOR":"calc.exe",
        "NOTEPAD":"notepad.exe"
        }
    app_name= app_name.upper().strip()
    execute= apps_map[app_name]
    if not execute:
        return f"This app {app_name} is not Permitted"   
        
    try:
        subprocess.Popen(execute, shell=True)
        return f"Launched {app_name}"
    except:
        return f"Could not launch {app_name}"
              



@tool
def web_search(query: str):
    """Search Google for information about a given topic."""

    search_url = f"https://www.google.com/search?q={quote_plus(query)}"

    webbrowser.open(search_url)

    return f"Searching Google for: {query}"


@tool
def youtube_search(query: str):
    """Search YouTube and display the search results without playing a video."""

    search_url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"

    webbrowser.open(search_url)

    return f"Showing YouTube search results for: {query}"


@tool
def play_youtube_video(query: str):
    """Find and play the first matching YouTube video for a given topic."""

    pywhatkit.playonyt(query)

    return f"Playing '{query}' on YouTube."


@tool
def open_website(url: str):
    """Open a website using its HTTP or HTTPS URL."""

    if not url.startswith(("https://", "http://")):
        return "Please provide a valid HTTP or HTTPS URL."

    webbrowser.open(url)

    return f"Opened website: {url}"
