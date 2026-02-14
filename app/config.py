from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

    ENVIRONMENT: str = Field(default="production", description="Execution environment (development, production)")
    LOG_LEVEL: str = Field(default="INFO", description="Log level (DEBUG, INFO, WARNING, ERROR)")
    DATABASE_URL: str = Field(..., description="Database connection URL")
    BANK_API_BASE: str = Field(..., description="Base URL for the bank API")
    LEDGER_WEBHOOK_URL: str = Field(..., description="URL of the ledger webhook")
    SERVICE_NAME: str = Field(default="gerald-gateway", description="Name of the service")


settings = Settings()
