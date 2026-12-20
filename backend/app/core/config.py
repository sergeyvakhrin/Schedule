from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Schedule SaaS"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@127.0.0.1:5433/schedule_db"

    # Настройки безопасности и JWT
    SECRET_KEY: str = "super-secret-key-change-me-in-production-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")


settings = Settings()