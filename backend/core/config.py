from pathlib import Path

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    llm_provider: str = "gemini"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-4-hydrogen"

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    geoapify_api_key: str = ""

    demo_mode: bool = False
    demo_session_secret: str = ""
    demo_secure_cookie: bool = True
    demo_password: str = ""
    demo_ai_budget: int = 40
    demo_session_ai_budget: int = 12


settings = Settings()