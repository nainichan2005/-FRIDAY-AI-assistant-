# Instant commands, handled without waiting for the AI.
import re
import webbrowser

import config
import skills

SITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "claude": "https://claude.ai",
    "github": "https://github.com",
}
UNIT_MINUTES = {"second": 1 / 60, "minute": 1, "hour": 60}
ASK = r"(?:(?:what's|what is|how's|tell me|read me|read) )?(?:the )?"

# (pattern, action). The pattern must match the whole sentence.
COMMANDS = [
    (r"what(?:'s| is)? (?:the )?(?:time|date)(?: is it| today)?",
     lambda m: skills.get_time_and_date()),
    (r"(?:turn )?(?:the )?volume (up|down)", lambda m: skills.change_volume(m[1])),
    (r"mute(?: the volume)?", lambda m: skills.change_volume("mute")),
    (rf"open ({'|'.join(skills.APPS)})", lambda m: skills.open_app(m[1])),
    (r"remind me in (\d+) (second|minute|hour)s? to (.+)",
     lambda m: skills.set_reminder(m[3], int(m[1]) * UNIT_MINUTES[m[2]])),
    (r"(?:set (?:a )?)?timer for (\d+) (second|minute|hour)s?",
     lambda m: skills.set_reminder("timer finished", int(m[1]) * UNIT_MINUTES[m[2]])),
    (r"(?:list|show)(?: my)? (?:reminders|timers)", lambda m: skills.list_reminders()),
    (r"cancel (?:all )(?:my )?(?:reminders|timers)",
     lambda m: skills.cancel_reminder("all")),
    (r"cancel (?:that(?: one)?|(?:the |my )?last (?:reminder|timer))",
     lambda m: skills.cancel_reminder()),
    (ASK + r"weather(?: like)?(?: in (.+?))?(?: today)?",
     lambda m: skills.get_weather(m[1] or "")),
    (ASK + r"(?:latest )?(?:news|headlines)(?: today)?", lambda m: skills.get_news()),
]


# Return True if the command was handled, False so the AI can handle it.
def processCommand(command, speak):
    command = command.strip(" .!?")
    command = re.sub(r"^(?:(?:can|could) you )?(?:please )?| please$", "", command)
    if command in config.ROUTINES:
        speak(skills.run_routine(command))
        return True
    for name, url in SITES.items():
        if command == f"open {name}":
            speak(f"Opening {name}.")
            webbrowser.open(url)
            return True
    for pattern, action in COMMANDS:
        match = re.fullmatch(pattern, command)
        if match:
            speak(action(match))
            return True
    return False