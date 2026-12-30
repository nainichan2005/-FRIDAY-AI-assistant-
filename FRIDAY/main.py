# Starting point: wake word -> record -> transcribe -> act -> speak.
import json                  # for Vosk results
import os                        # for os._exit
import re                       # for regex
import threading               # for running the assistant in a separate thread
import time                   # for time.time()

import pythoncom # for COM initialization on Windows
import speech_recognition as sr

import brain
import config
import memory
import open_source
import ui
from voice import Voice


def transcribe(recognizer, audio):
    """Turn recorded audio into clean lowercase text using Google."""
    try:
        # en-IN = Indian English
        text = recognizer.recognize_google(audio, language="en-IN").lower()
    except sr.UnknownValueError:
        return ""  # speech was not understood
    # Remove punctuation and extra spaces.
    return " ".join(re.sub(r"[^\w\s']", " ", text).split())


def heard_wake(model, audio):
    """Check for the wake word on this computer, without sending audio away."""
    from vosk import KaldiRecognizer
    rec = KaldiRecognizer(model, 16000)
    text = ""
    if rec.AcceptWaveform(audio.get_raw_data(convert_rate=16000, convert_width=2)):
        text = json.loads(rec.Result())["text"]
    text += " " + json.loads(rec.FinalResult())["text"]
    return config.WAKE_PHRASE.lower() in text.split()


def extract_command(text):
    """Return the command spoken with the wake word, or None if it wasn't said."""
    match = re.search(rf"\b{config.WAKE_PHRASE.lower()}\b", text)
    if not match:
        return None
    after = text[match.end():].strip()
    before = re.sub(r"\b(hey|hi|ok|okay)$", "", text[:match.start()].strip()).strip()
    # "Friday, what time is it" or "what time is it, Friday"
    return after or before


# The main loop. It runs in a background thread so the window stays responsive.
def assistant():
    pythoncom.CoInitialize()  # needed for SAPI inside a thread
    # Load everything once at startup.
    memory.setup()
    voice = Voice()
    r = sr.Recognizer()
    r.pause_threshold = 0.8  # seconds of silence that end a command

    # Load the offline wake word model, if it has been downloaded.
    wake_model = None
    if os.path.isdir(config.VOSK_MODEL):
        from vosk import Model
        wake_model = Model(config.VOSK_MODEL)

    # Open the chosen microphone.
    def open_mic():
        return sr.Microphone(device_index=config.MIC_INDEX)

    # Show the status, then speak.
    def say(text):
        ui.set_status("Speaking")
        ui.add_message(config.NAME, text)
        start = time.time()
        voice.speak(text)
        print(f"[speaking took {time.time() - start:.1f}s]")
        ui.set_status("Thinking")  # until the next sentence or listening

    # Act on one command, whether it was spoken or typed.
    def handle(command):
        ui.add_message("You", command)
        ui.set_status("Thinking")
        # Exit words close the program.
        if command.lower() in ("exit", "goodbye", "stop listening"):
            say("Goodbye!")
            os._exit(0)
        # Try the website shortcuts first, then ask the AI.
        if not open_source.processCommand(command.lower(), say):
            brain.think(command, say)

    # Measure background noise once.
    # Without a working microphone, typed commands still work.
    try:
        with open_mic() as source:
            r.adjust_for_ambient_noise(source, duration=1)
        say(f"{config.NAME} is ready. Say {config.WAKE_PHRASE} to wake me.")
    except (OSError, AttributeError) as e:
        print("Microphone error:", e)
        ui.set_mic(False)
        say("I can't use the microphone, so please type your commands.")
    # Time until which no wake word is needed (0 = it is needed now).
    active_until = 0

    # Each pass handles reminders, then one sentence.
    while True:
        try:
            ui.stop.clear()  # a past Stop doesn't mute new speech
            for text in memory.due_reminders():
                say(f"Reminder: {text}")

            # Typed commands need no wake word.
            if not ui.typed.empty():
                handle(ui.typed.get())
                continue
            if not ui.mic_on:
                ui.set_status("Mic off")
                time.sleep(0.2)
                continue

            # After the follow-up time, the wake word is needed again.
            waiting = time.time() >= active_until
            ui.set_status("Waiting" if waiting else "Listening")
            # the mic is closed while speaking, so it doesn't hear itself
            with open_mic() as source:
                audio = r.listen(source, timeout=3, phrase_time_limit=6)

            if not ui.mic_on:
                continue  # switched off while recording
            if waiting and wake_model and not heard_wake(wake_model, audio):
                continue  # nothing is sent to Google
            start = time.time()
            text = transcribe(r, audio)
            print(f"[Google took {time.time() - start:.1f}s]")
            if not text:
                continue
            if config.DEBUG_WAKE:
                print("Heard:", text)

            command = extract_command(text)
            if command is None:
                if waiting:
                    continue  # not meant for the assistant
                command = text
            active_until = time.time() + config.FOLLOW_UP_SECONDS
            if not command:
                say("Yes?")
                continue
            print("You said:", command)
            handle(command)
            active_until = time.time() + config.FOLLOW_UP_SECONDS

        # Nobody spoke: go round again.
        except sr.WaitTimeoutError:
            continue
        # Google could not be reached.
        except sr.RequestError as e:
            print("Google API error:", e)
            say("I can't reach the speech service. Check your internet.")
            time.sleep(10)  # don't repeat the warning constantly
        # Report other errors and keep running.
        except Exception as e:
            print("Error:", e)
            ui.set_status("Error")
            say("Sorry, something went wrong.")
            time.sleep(5)  # don't repeat the error constantly


def run_assistant():
    try:
        assistant()
    except Exception as e:  # startup failed
        print("Startup error:", e)
        ui.set_status("Error")
        ui.add_message(config.NAME, f"Startup error: {e}")


# Tkinter must run on the main thread, so the assistant gets its own.
if __name__ == "__main__":
    threading.Thread(target=run_assistant, daemon=True).start()
    ui.run(config.NAME)