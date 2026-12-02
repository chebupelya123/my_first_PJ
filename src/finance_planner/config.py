from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "sqlite+aiosqlite:///./finance.db"
    log_level: str = "INFO"
    groq_api_key: str = ""
    llm_model: str = "openai/gpt-oss-120b" # ← новое поле

settings = Settings()
