"""Application configuration."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_name: str = "ema"
    db_user: str = "dxw"
    db_password: str = "1qaz!QAZ"

    wechat_app_id: str = ""
    wechat_app_secret: str = ""
    mock_wx_login: bool = True

    jwt_secret: str = "ema-change-this-secret-in-production"
    jwt_expire_minutes: int = 10080

    api_prefix: str = "/api/v1"
    web_api_prefix: str = "/api/web/v1"
    cors_origins: str = "*"
    files_dir: str = "files"

    @property
    def files_path(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        path = Path(self.files_dir)
        if not path.is_absolute():
            path = root / path
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def voice_files_path(self):
        path = self.files_path / "voice"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def video_files_path(self):
        path = self.files_path / "video"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"
        )

    @property
    def server_url(self) -> str:
        """MySQL 连接 URL（不指定库名，用于建库）。"""
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/?charset=utf8mb4"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
