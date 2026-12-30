# Text to speech.
import io
import os
import tempfile
import wave
import winsound

import config
import ui


class Voice:
    """Uses Piper if the voice file is present, otherwise Windows SAPI."""

    def __init__(self):
        self.piper = None
        # Use Piper if its voice file is in the current folder, else the Windows voice.
        if os.path.exists(config.PIPER_VOICE):
            from piper import PiperVoice
            self.piper = PiperVoice.load(config.PIPER_VOICE)
        else:
            import win32com.client
            self.sapi = win32com.client.Dispatch("SAPI.SpVoice")
            # SAPI's rate runs from -10 to 10, with 0 as normal.
            self.sapi.Rate = round((config.SPEECH_SPEED - 1) * 8)

    def speak(self, text):
        print(f"{config.NAME.upper()}: {text}")
        if ui.stop.is_set():
            return
        if not self.piper:
            self.sapi.Speak(text, 1)  # 1 = don't block
            while not self.sapi.WaitUntilDone(100):
                if ui.stop.is_set():
                    self.sapi.Speak("", 3)  # 3 = clear the current speech
            return
        # Piper writes a file, which can be played and stopped part-way.
        path = os.path.join(tempfile.gettempdir(), "friday_speech.wav")
        with wave.open(path, "wb") as wav_file:
            from piper import SynthesisConfig
            speed = SynthesisConfig(length_scale=1 / config.SPEECH_SPEED)
            self.piper.synthesize_wav(text, wav_file, syn_config=speed)
        with wave.open(path, "rb") as wav_file:
            seconds = wav_file.getnframes() / wav_file.getframerate()
        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        ui.stop.wait(seconds + 0.2)  # returns early if Stop is pressed
        winsound.PlaySound(None, 0)