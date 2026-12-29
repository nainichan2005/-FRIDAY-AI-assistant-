# Actions the AI can perform. It reads each function's docstring to decide
# which one to use, so keep those descriptions clear.
import ctypes
import os
import subprocess
import webbrowser
from datetime import datetime
from urllib.parse import quote_plus

import memory

# Only apps listed here can be opened. Add your own.
APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "file explorer": "explorer.exe",
}
# Windows key codes for the volume buttons.
VOLUME_KEYS = {"up": 0xAF, "down": 0xAE, "mute": 0xAD}


def get_time_and_date() -> str:
    """Get the current time and date."""
    return datetime.now().strftime("It is %I:%M %p on %A, %d %B %Y.")


def open_site(url: str) -> str:
    """Open a website in the browser.

    Args:
        url: Full address starting with https://
    """
    # Safety check: reject anything that is not an https web address.
    if not url.startswith("https://"):
        return "I can only open secure web addresses."
    webbrowser.open(url)
    return "Opening it now."


def open_app(name: str) -> str:
    """Open an application on this computer.

    Args:
        name: One of: notepad, calculator, paint, file explorer
    """
    # Look the name up in the allowed list; unknown apps are refused.
    program = APPS.get(name.lower().strip())
    if not program:
        return "I'm not allowed to open that app yet."
    subprocess.Popen([program])
    return f"Opening {name}."


def search_web(query: str) -> str:
    """Search Google, only when the user asks to search.

    Args:
        query: What to search for
    """
    # quote_plus makes spaces and symbols safe inside a web address.
    webbrowser.open("https://www.google.com/search?q=" + quote_plus(query))
    return f"Searching for {query}."


def change_volume(action: str) -> str:
    """Turn the computer volume up or down, or mute it.

    Args:
        action: One of: up, down, mute
    """
    action = action.lower().strip()
    if action not in VOLUME_KEYS:
        return "I can turn the volume up, down or mute it."
    # Simulate a key press (flag 0) and release (flag 2). Up/down repeat 5 times.
    for _ in range(1 if action == "mute" else 5):
        ctypes.windll.user32.keybd_event(VOLUME_KEYS[action], 0, 0, 0)
        ctypes.windll.user32.keybd_event(VOLUME_KEYS[action], 0, 2, 0)
    return "Done."


def remember(fact: str) -> str:
    """Save a note or preference, only when the user asks you to remember it.

    Args:
        fact: The thing to remember
    """
    memory.add_note(fact)
    return "I'll remember that."


def set_reminder(message: str, minutes: float) -> str:
    """Remind the user about something later.

    Args:
        message: What to remind the user about
        minutes: How many minutes from now
    """
    # The AI may send the number as text, so convert it first.
    minutes = float(minutes)
    if minutes <= 0:
        return "The reminder time must be in the future."
    memory.add_reminder(message, minutes)
    return f"I'll remind you in {minutes:g} minutes."

# Places searched for folders. Add your own.
SEARCH_IN = [
    "~",
    "~/OneDrive",
    r"D:\\",
    r"D:\CODE",
]


def open_folder(name: str) -> str:
    """Open a folder on this computer, such as downloads, documents or a project.

    Args:
        name: Only the folder's name, for example: downloads, desktop, jarvis
    """
    wanted = name.lower().replace("folder", "").strip()
    for place in SEARCH_IN:
        root = os.path.expanduser(place)
        if not os.path.isdir(root):
            continue
        # Compare with the real folder names, ignoring capital letters.
        for entry in os.scandir(root):
            if entry.is_dir() and entry.name.lower() == wanted:
                os.startfile(entry.path)
                return f"Opening {entry.name}."
    return f"I couldn't find a folder called {wanted}."


# Only functions in this list are offered to the AI.
ALL_SKILLS = [get_time_and_date, open_site, open_app, search_web,
              change_volume, remember, set_reminder, open_folder]