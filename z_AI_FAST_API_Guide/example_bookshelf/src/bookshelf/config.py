"""Settings, read from environment variables and the .env file."""

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    db_host: str = "127.0.0.1"
    db_port: int = 5432
    db_name: str = "bookshelf"
    db_user: str
    db_password: SecretStr
    api_key: SecretStr

    @property
    def database_url(self) -> URL:
        # URL.create escapes special characters in the password; an f-string would not.
        return URL.create(
            "postgresql+psycopg",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )


def get_settings() -> Settings:
    return Settings()
