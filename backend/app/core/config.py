from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str
    db_password: SecretStr
    db_name: str = "midiviai_db"
    test_db_name: str = "midiviai_test"
    field_encryption_key: SecretStr = SecretStr("")
    jwt_secret_key: SecretStr = SecretStr("")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    max_failed_login_attempts: int = 5
    login_lockout_minutes: int = 15
    upload_dir: str = "uploads"
    storage_bucket: str = "local_private"
    max_upload_size_bytes: int = 10 * 1024 * 1024
    ai_provider: str = "gemini"
    ai_api_key: SecretStr = SecretStr("")
    gemini_api_key: SecretStr = SecretStr("")
    google_api_key: SecretStr = SecretStr("")
    ai_model: str = "gemini-3.5-flash-lite"
    ai_base_url: str = ""
    ai_timeout_seconds: int = 45
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"

    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    def resolved_ai_api_key(self) -> str:
        for secret in (self.ai_api_key, self.gemini_api_key, self.google_api_key):
            val = secret.get_secret_value().strip()
            if val:
                return val
        return ""

    def upload_root(self) -> Path:
        root = Path(self.upload_dir)
        if not root.is_absolute():
            root = Path(__file__).resolve().parents[2] / root
        return root.resolve()

    def database_url(self, name: str | None = None) -> URL:
        # URL.create escapes special characters in the password.
        return URL.create(
            "mysql+pymysql",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=name or self.db_name,
            query={"charset": "utf8mb4"},
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
