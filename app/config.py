from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AwaazDesk"
    database_url: str = "sqlite:///./awaazdesk.db"

    # Free-tier LLM providers. Groq is the default; Gemini is an alternative.
    llm_provider: str = "groq"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Kept for compatibility with the original Part 1 configuration.
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    business_name: str = "City Care Appointment Desk"
    business_timezone: str = "Asia/Karachi"
    default_slot_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
