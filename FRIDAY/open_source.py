# Instant shortcuts for common websites, without waiting for the AI.
import webbrowser

SITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "claude": "https://claude.ai",
    "github": "https://github.com",
}


# Return True if a known site was opened, False so the AI can handle it.
def processCommand(command, speak):
    for name, url in SITES.items():
        if f"open {name}" in command:
            speak(f"Opening {name}.")
            webbrowser.open(url)
            return True
    return False