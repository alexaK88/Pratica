from google import genai
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    gemini_api_key: str
    gemini_model: str = "gemini-4-hydrogen"

    model_config = {
        "env_file": "../.env",
        "extra": "ignore",
    }


settings = Settings()

client = genai.Client(
    api_key=settings.gemini_api_key
)

response = client.models.generate_content(
    model=settings.gemini_model,
    contents="Explain your capabilities in three sentences.",
)

print(response.text)