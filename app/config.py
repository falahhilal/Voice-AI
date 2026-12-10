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

    # Pipecat browser voice providers. Voice mode remains disabled until both
    # speech services and a conversational model are configured.
    deepgram_api_key: str = ""
    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = ""
    elevenlabs_model: str = "eleven_flash_v2_5"
    pipecat_voice_url: str = "http://127.0.0.1:7860/start"

    # Kept for compatibility with the original Part 1 configuration.
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    business_name: str = "City Care Appointment Desk"
    business_timezone: str = "Asia/Karachi"
    default_slot_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
