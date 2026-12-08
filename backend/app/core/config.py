from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Schedule SaaS"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/schedule_db"

    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")


settings = Settings()