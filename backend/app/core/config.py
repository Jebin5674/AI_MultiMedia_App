from pydantic_settings import BaseSettings
import os

class Settings(BaseSettings):
    GROQ_API_KEY: str 
    MODEL_NAME: str = "llama-3.1-8b-instant"
    WHISPER_MODEL: str = "whisper-large-v3"
    
    class Config:
        env_file = ".env"

settings = Settings()