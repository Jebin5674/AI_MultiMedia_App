from moviepy import VideoFileClip # New v2.x import style
import os
import uuid

def extract_audio(video_path: str) -> str:
    """Extracts audio from video and returns the path to the audio file."""
    # Ensure the temp directory exists
    os.makedirs("temp_storage", exist_ok=True)
    
    audio_path = f"temp_storage/{uuid.uuid4()}.mp3"
    
    # New v2.x way to load and write
    with VideoFileClip(video_path) as clip:
        # clip.audio is the AudioFileClip object
        clip.audio.write_audiofile(audio_path, logger=None)
    
    return audio_path