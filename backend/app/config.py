from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    # Groq is the failover provider used when Gemini is unavailable or quota-limited.
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    DB_URL: str = "sqlite:///./ains.db"
    APP_ENV: str = "dev"
    CORS_ORIGINS: str = "http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def gemini_enabled(self) -> bool:
        return bool(self.GEMINI_API_KEY.strip())

    @property
    def groq_enabled(self) -> bool:
        return bool(self.GROQ_API_KEY.strip())

    @property
    def llm_enabled(self) -> bool:
        return self.gemini_enabled or self.groq_enabled


@lru_cache
def get_settings() -> Settings:
    return Settings()
