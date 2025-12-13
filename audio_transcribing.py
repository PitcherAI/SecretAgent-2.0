from langchain.tools import tool
import speech_recognition as sr
from pydub import AudioSegment
import os

@tool
def transcribe_audio(file_path: str) -> str:
    """
    Transcribe an MP3 or WAV audio file into text using Google's Web Speech API.

    Args:
        file_path (str): Path to the input audio file (.mp3 or .wav).

    Returns:
        str: The transcribed text from the audio.

    Notes:
        - MP3 files are automatically converted to WAV.
        - Requires `pydub` and `speech_recognition` packages.
        - Uses Google's free recognize_google() API (requires internet).
    """
    try:
        # Convert MP3/OPUS → WAV if needed
        file_path = os.path.join("LLMFiles", file_path)
        final_path = file_path
        
        ext = os.path.splitext(file_path)[1].lower()
        if ext in [".mp3", ".opus", ".ogg"]:
            sound = AudioSegment.from_file(file_path) # pydub handles format detection
            final_path = file_path.rsplit(".", 1)[0] + ".wav"
            sound.export(final_path, format="wav")

        # Speech recognition
        recognizer = sr.Recognizer()
        with sr.AudioFile(final_path) as source:
            audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data)


        # If we converted the file, remove temp wav
        if final_path != file_path and os.path.exists(final_path):
            os.remove(final_path)

        # Post-processing: Convert digits to words
        # The task requires "two one nine" not "219"
        digit_map = {
            "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
            "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine"
        }
        words = []
        for word in text.split():
            if word.isdigit():
                # Convert each digit in the number to a word
                # e.g., "219" -> "two one nine"
                converted = " ".join([digit_map.get(d, d) for d in word])
                words.append(converted)
            else:
                words.append(word)
        
        text = " ".join(words)

        return text
    except Exception as e:
        return f"Error occurred: {e}"