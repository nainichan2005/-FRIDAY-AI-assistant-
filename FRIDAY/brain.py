# The thinking part: sends your words to the local AI and runs any skill it picks.
import re

import ollama

import config
import memory
import skills
import ui

# Map each skill's name to its function.
TOOLS = {f.__name__: f for f in skills.ALL_SKILLS}


def think(command, say):
    """Ask the AI, speaking each sentence as soon as it is ready."""
    system = (
        f"You are {config.NAME}, a friendly voice assistant. "
        "Answer in one or two short sentences. "
        "Use a tool only when the user asks for that action."
    )
    saved = memory.notes()
    if saved:
        system += " Things the user asked you to remember: " + "; ".join(saved)

    stream = ollama.chat(
        model=config.LLM_MODEL,
        messages=[{"role": "system", "content": system},
                  *memory.recent_messages(),
                  {"role": "user", "content": command}],
        tools=list(TOOLS.values()),
        stream=True,
        options={"num_predict": config.MAX_REPLY_TOKENS},
        keep_alive="30m",  # keep the model loaded between questions
    )

    said, buffer, calls = [], "", []

    def speak(text):
        said.append(text)
        say(text)

    for part in stream:
        if ui.stop.is_set():
            break
        calls += part.message.tool_calls or []
        buffer += part.message.content or ""
        # Everything before the last piece is a finished sentence.
        *sentences, buffer = re.split(r"(?<=[.!?])\s+", buffer)
        for sentence in sentences:
            if not ui.stop.is_set():
                speak(sentence)
    if buffer.strip() and not ui.stop.is_set():
        speak(buffer.strip())

    # Run every skill the AI chose, even if speech was stopped.
    for call in calls:
        tool = TOOLS.get(call.function.name)
        if tool:
            speak(tool(**call.function.arguments))

    if not said and not ui.stop.is_set():
        speak("Sorry, I don't have an answer for that.")
    memory.add_message("user", command)
    memory.add_message("assistant", " ".join(said))