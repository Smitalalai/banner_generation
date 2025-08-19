import os
from functools import lru_cache
from pydantic import BaseModel


class Settings(BaseModel):
    # Public base URL for serving assets (e.g., through a CDN or static server)
    # Example: https://cdn.example.com/storage
    public_base_url: str = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000/storage")

    # Root directory on disk where generated assets are stored
    storage_root: str = os.getenv("STORAGE_ROOT", "/workspace/storage")

    # Fonts
    default_font_family: str = os.getenv("DEFAULT_FONT_FAMILY", "DejaVuSans")

    # Optional: Google/Gemini credentials if available
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    os.makedirs(settings.storage_root, exist_ok=True)
    return settings

