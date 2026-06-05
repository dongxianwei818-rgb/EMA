"""Create database and tables from ORM models."""

import sys
from pathlib import Path

from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_settings  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.models import *  # noqa: F401,F403,E402


def ensure_database() -> None:
    settings = get_settings()
    server_engine = create_engine(settings.server_url, isolation_level="AUTOCOMMIT")
    try:
        with server_engine.connect() as conn:
            conn.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{settings.db_name}` "
                    "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            )
        print(f"Database `{settings.db_name}` is ready.")
    finally:
        server_engine.dispose()


def ensure_session_key_column() -> None:
    with engine.connect() as conn:
        result = conn.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'users' "
                "AND COLUMN_NAME = 'session_key'"
            )
        )
        if result.scalar() == 0:
            conn.execute(
                text("ALTER TABLE users ADD COLUMN session_key VARCHAR(128) NULL AFTER study_status")
            )
            conn.commit()
            print("Added users.session_key column.")


def ensure_logout_at_column() -> None:
    with engine.connect() as conn:
        result = conn.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'user_login_logs' "
                "AND COLUMN_NAME = 'logout_at'"
            )
        )
        if result.scalar() == 0:
            conn.execute(
                text(
                    "ALTER TABLE user_login_logs "
                    "ADD COLUMN logout_at DATETIME NULL COMMENT '登出时间（小程序进入后台时写入）' "
                    "AFTER logged_at"
                )
            )
            conn.commit()
            print("Added user_login_logs.logout_at column.")


def main():
    ensure_database()
    Base.metadata.create_all(bind=engine)
    ensure_session_key_column()
    ensure_logout_at_column()
    print("Tables created successfully.")


if __name__ == "__main__":
    main()
