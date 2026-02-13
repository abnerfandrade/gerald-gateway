from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

    DATABASE_URL: str = Field(..., description="URL de conexão com o banco de dados")
    BANK_API_BASE: str = Field(..., description="URL base da API do banco")
    LEDGER_WEBHOOK_URL: str = Field(..., description="URL de webhook do ledger")
    SERVICE_NAME: str = Field(default="gerald-gateway", description="Nome do serviço")


settings = Settings()
