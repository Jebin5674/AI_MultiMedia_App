from groq import Groq
from app.core.config import settings
import os

client = Groq(api_key=settings.GROQ_API_KEY)

def transcribe_audio(file_path: str):
    """Transcribes audio using Groq Whisper and returns segments with timestamps."""
    with open(file_path, "rb") as file:
        transcription = client.audio.transcriptions.create(
            file=(os.path.basename(file_path), file.read()),
            model=settings.WHISPER_MODEL,
            response_format="verbose_json", # Crucial for timestamps
        )
    return transcription.segments # Returns list of dicts with 'start', 'end', 'text'