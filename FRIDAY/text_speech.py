# Standalone test: type text and hear it spoken. main.py does not use this file.
# It needs: pip install pyttsx3
import speech_recognition as sr

r = sr.Recognizer()
# Not needed for text to speech; these mic lines can be deleted.
with sr.Microphone() as source:
    r.adjust_for_ambient_noise(source)
import pyttsx3

# Create the offline speech engine.
engine = pyttsx3.init()

# Queue the text and wait until it has been spoken.
def speak(text):
    engine.say(text)
    engine.runAndWait()

# Ask for a sentence and speak it.
def main():
    speak(input("Please enter the text you want to convert to speech: "))

if __name__ == "__main__":
    main()

