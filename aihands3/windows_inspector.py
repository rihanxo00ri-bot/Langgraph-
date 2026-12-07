
from pywinauto import Desktop

# Connect to Windows desktop
desktop = Desktop(backend="uia")

# Get visible top-level windows
windows = desktop.windows()

for window in windows:

    try:
        print("Window:", window.window_text())
        print("Class:", window.class_name())

    except Exception:
        continue
