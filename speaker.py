# speaker.py
# This script uses the pyttsx3 library to access system-installed voices.

import sys
import pyttsx3

def speak_with_system_voice(text):
    """
    Initializes the text-to-speech engine, selects a male voice if available,
    and speaks the given text.
    """
    if not text:
        print("Speaker Error: No text provided.")
        return

    try:
        engine = pyttsx3.init()

        # --- Find and select a male voice ---
        voices = engine.getProperty('voices')
        male_voice_id = None
        for voice in voices:
            # On Windows, gender information is often available.
            if voice.gender == 'male':
                male_voice_id = voice.id
                break
        
        if male_voice_id:
            print(f"Found and set male voice: {male_voice_id}")
            engine.setProperty('voice', male_voice_id)

        # Adjust the speaking rate (words per minute)
        engine.setProperty('rate', 180)

        # Speak the text
        engine.say(text)
        engine.runAndWait()

    except Exception as e:
        print(f"An error occurred in the speaker script: {e}")


if __name__ == "__main__":
    # The text to be spoken is passed as a command-line argument
    if len(sys.argv) > 1:
        text_to_speak = " ".join(sys.argv[1:]) # Join all arguments to form the full sentence
        speak_with_system_voice(text_to_speak)
    else:
        print("Speaker Error: No text argument provided to speaker.py")
