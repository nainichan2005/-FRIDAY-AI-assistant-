# Actions the AI can perform. It reads each function's docstring to decide
# which one to use, so keep those descriptions clear.
import ctypes
import json
import os
import subprocess
import webbrowser
import xml.etree.ElementTree as ET
from datetime import datetime
from urllib.parse import quote_plus
from urllib.request import urlopen

import config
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


def list_reminders() -> str:
    """List the reminders and timers that are waiting."""
    rows = memory.list_reminders()
    if not rows:
        return "You have no reminders."
    return "Your reminders: " + "; ".join(
        f"{text} at {datetime.fromtimestamp(due):%I:%M %p}" for _, due, text in rows)


def cancel_reminder(words: str = "") -> str:
    """Cancel a reminder or timer.

    Args:
        words: Words from the reminder, "all", or empty for the newest one
    """
    rows = memory.list_reminders()
    words = words.lower().strip()
    if words == "all":
        matches = rows
    elif words:
        matches = [row for row in rows if words in row[2].lower()][:1]
    else:
        matches = sorted(rows)[-1:]  # highest id is the newest
    for row_id, _, _ in matches:
        memory.delete_reminder(row_id)
    if not matches:
        return "I found no reminder to cancel."
    return "Cancelled " + ", ".join(row[2] for row in matches) + "."


def _download(url):
    with urlopen(url, timeout=8) as response:
        return response.read()


def get_weather(city: str = "") -> str:
    """Get the current weather.

    Args:
        city: City name, or empty for the home city
    """
    city = city.strip() or config.CITY
    try:
        found = json.loads(_download(
            "https://geocoding-api.open-meteo.com/v1/search?count=1&name="
            + quote_plus(city))).get("results")
        if not found:
            return f"I couldn't find {city}."
        place = found[0]
        now = json.loads(_download(
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={place['latitude']}&longitude={place['longitude']}"
            "&current=temperature_2m,precipitation"))["current"]
    except (OSError, ValueError, KeyError):
        return "I couldn't get the weather right now."
    rain = "with rain" if now["precipitation"] > 0 else "with no rain"
    return f"{place['name']} is {now['temperature_2m']} degrees Celsius {rain}."


def get_news() -> str:
    """Get today's top news headlines."""
    try:
        feed = ET.fromstring(_download(
            "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"))
    except (OSError, ET.ParseError):
        return "I couldn't get the news right now."
    titles = [item.findtext("title") for item in feed.findall("./channel/item")]
    titles = [title for title in titles if title][:3]  # skip missing ones
    if not titles:
        return "I found no headlines."
    return "Top headlines: " + ". ".join(titles) + "."


def run_routine(name: str) -> str:
    """Run a saved routine that opens several things together.

    Args:
        name: Routine name, for example: start work
    """
    steps = config.ROUTINES.get(name.lower().strip())
    if not steps:
        return "I don't have that routine."
    actions = {"folder": open_folder, "app": open_app, "site": open_site}
    for kind, target in steps:
        actions[kind](target)
    return f"Running {name}."


# Only functions in this list are offered to the AI.
ALL_SKILLS = [get_time_and_date, open_site, open_app, search_web,
              change_volume, remember, set_reminder, open_folder,
              list_reminders, cancel_reminder, get_weather, get_news, run_routine]