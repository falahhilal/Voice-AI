from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "AwaazDesk"
    database_url: str = "sqlite:///./awaazdesk.db"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    business_name: str = "City Care Appointment Desk"
    business_timezone: str = "Asia/Karachi"
    default_slot_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
