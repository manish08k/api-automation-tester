"""
Application configuration.

Reads settings from environment variables (see .env.example).
Supports dev / test / staging environments via ENVIRONMENT var.
"""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    environment: str = os.getenv("ENVIRONMENT", "dev")

    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:postgres@localhost:5432/ecommerce_dev",
    )

    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "insecure-dev-secret-change-me")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )

    app_name: str = "E-Commerce API"
    app_version: str = "1.0.0"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
