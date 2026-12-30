# All settings live here, so you can change behaviour without editing the logic.
import os
import sys

# Folder containing this file, so files are found wherever you run from.
# A packaged app keeps its files next to the .exe.
FOLDER = os.path.dirname(os.path.abspath(
    sys.executable if getattr(sys, "frozen", False) else __file__))

# The assistant's name, used in its speech and window title.
NAME = "Friday"
# Ollama model that answers questions and chooses skills.
LLM_MODEL = "llama3.2"
# The word that wakes the assistant, recognised by Google.
WAKE_PHRASE = "Friday"
# Seconds you can keep talking without repeating the wake word.
FOLLOW_UP_SECONDS = 15
# How many past messages are sent to the AI.
HISTORY_LIMIT = 10
# Voice file for Piper, and the database file.
PIPER_VOICE = os.path.join(FOLDER, "en_US-lessac-medium.onnx")
DB_FILE = os.path.join(FOLDER, "friday.db")
# None = Windows default microphone. Set a number to pick another one.
MIC_INDEX = None
# Offline wake word: folder holding an unzipped Vosk model.
VOSK_MODEL = os.path.join(FOLDER, "vosk-model")
# City used for the weather when you don't name one.
CITY = "Dehradun"
# Each routine is a list of (kind, target): folder, app or site.
ROUTINES = {
    "start work": [("folder", "code"), ("app", "notepad"),
                   ("site", "https://github.com")],
}
# Speaking speed: 1.0 is normal, higher is faster.
SPEECH_SPEED = 1.25
# Longest AI reply, in tokens (roughly three quarters of a word each).
MAX_REPLY_TOKENS = 100
# Print everything that is heard. Set False once it works.
DEBUG_WAKE = True