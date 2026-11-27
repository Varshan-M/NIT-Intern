from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    PORT: int = 8000
    ENVIRONMENT: str = "development"
    USE_MOCK_DB: bool = False
    AUTH_MODE: str = "firebase"  # "firebase" | "mock"
    FIREBASE_CREDENTIALS_PATH: str = "./firebase-service-account.json"
    FIREBASE_PROJECT_ID: str = "manufacturing-order-audit"

    FACTORY_STATE: str = "Tamil Nadu"
    FACTORY_STATE_CODE: str = "33"
    FACTORY_GSTIN: str = "33AABCS1234F1Z5"
    FACTORY_NAME: str = "Arusuvai"
    FACTORY_ADDRESS: str = "42, Industrial Estate, Tiruchirappalli, Tamil Nadu 620015"
    VARIANCE_TOLERANCE_PCT: float = 3.0
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
