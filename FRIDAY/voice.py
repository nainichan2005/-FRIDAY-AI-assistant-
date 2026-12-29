# Text to speech.
import io
import os
import wave
import winsound

import config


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

    def speak(self, text):
        print(f"{config.NAME.upper()}: {text}")
        if not self.piper:
            self.sapi.Speak(text)
            return
        # Piper writes the audio into memory, then Windows plays it.
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            self.piper.synthesize_wav(text, wav_file)
        winsound.PlaySound(buffer.getvalue(), winsound.SND_MEMORY)
