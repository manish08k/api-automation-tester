"""
Test framework configuration.

Reads environment variables so the SAME test suite can run against
dev / test / staging by only changing environment variables (e.g. in CI,
in a local `.env`, or exported in the shell) -- no test code changes needed.
"""
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class TestConfig:
    environment: str = os.getenv("TEST_ENV", "dev")
    base_url: str = os.getenv("API_BASE_URL", "http://localhost:8000")
    database_url: str = os.getenv(
        "TEST_DATABASE_URL",
        "postgresql+psycopg2://postgres:postgres@localhost:5432/ecommerce_dev",
    )
    request_timeout: float = float(os.getenv("REQUEST_TIMEOUT", "10"))
    default_admin_email: str = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@example.com")
    default_admin_password: str = os.getenv("DEFAULT_ADMIN_PASSWORD", "AdminPass123")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


def get_config() -> TestConfig:
    return TestConfig()
