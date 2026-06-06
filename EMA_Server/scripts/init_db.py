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


def ensure_risk_session_columns() -> None:
    with engine.connect() as conn:
        result = conn.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'risk_snapshots' "
                "AND COLUMN_NAME = 'task_date'"
            )
        )
        if result.scalar() == 0:
            conn.execute(
                text(
                    "ALTER TABLE risk_snapshots "
                    "ADD COLUMN task_date VARCHAR(16) NOT NULL DEFAULT '1970-01-01' "
                    "COMMENT '任务日期 YYYY-MM-DD' AFTER user_id"
                )
            )
            conn.execute(
                text(
                    "ALTER TABLE risk_snapshots "
                    "ADD COLUMN session_id INT NOT NULL DEFAULT 1 "
                    "COMMENT '当日第几次打卡会话' AFTER task_date"
                )
            )
            conn.execute(text("ALTER TABLE risk_snapshots DROP INDEX idx_risk_user_type"))
            conn.execute(
                text(
                    "ALTER TABLE risk_snapshots "
                    "ADD UNIQUE KEY uk_risk_snapshot (user_id, task_date, session_id, snapshot_type), "
                    "ADD KEY idx_risk_user_date (user_id, task_date)"
                )
            )
            conn.commit()
            print("Added risk_snapshots.task_date and session_id columns.")


def ensure_feedback_session_columns() -> None:
    with engine.connect() as conn:
        result = conn.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'feedback_records' "
                "AND COLUMN_NAME = 'task_date'"
            )
        )
        if result.scalar() == 0:
            conn.execute(
                text(
                    "ALTER TABLE feedback_records "
                    "ADD COLUMN task_date VARCHAR(16) NOT NULL DEFAULT '1970-01-01' "
                    "COMMENT '任务日期 YYYY-MM-DD' AFTER user_id"
                )
            )
            conn.execute(
                text(
                    "ALTER TABLE feedback_records "
                    "ADD COLUMN session_id INT NOT NULL DEFAULT 1 "
                    "COMMENT '当日第几次打卡会话' AFTER task_date"
                )
            )
            conn.execute(text("ALTER TABLE feedback_records DROP INDEX idx_feedback_user"))
            conn.execute(
                text(
                    "ALTER TABLE feedback_records "
                    "ADD UNIQUE KEY uk_feedback_session (user_id, task_date, session_id, feedback_type), "
                    "ADD KEY idx_feedback_user_date (user_id, task_date)"
                )
            )
            conn.commit()
            print("Added feedback_records.task_date and session_id columns.")


def ensure_baseline_completed_at_column() -> None:
    with engine.connect() as conn:
        has_old = conn.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'baseline_profiles' "
                "AND COLUMN_NAME = 'completed_at_ms'"
            )
        ).scalar()
        has_new = conn.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'baseline_profiles' "
                "AND COLUMN_NAME = 'completed_at'"
            )
        ).scalar()
        if has_old and not has_new:
            conn.execute(
                text(
                    "ALTER TABLE baseline_profiles "
                    "ADD COLUMN completed_at DATETIME NULL COMMENT '完成时间' AFTER self_harm"
                )
            )
            conn.execute(
                text(
                    "UPDATE baseline_profiles "
                    "SET completed_at = FROM_UNIXTIME(completed_at_ms / 1000) "
                    "WHERE completed_at_ms IS NOT NULL"
                )
            )
            conn.execute(
                text(
                    "UPDATE baseline_profiles SET completed_at = CURRENT_TIMESTAMP "
                    "WHERE completed_at IS NULL"
                )
            )
            conn.execute(text("ALTER TABLE baseline_profiles DROP COLUMN completed_at_ms"))
            conn.execute(
                text(
                    "ALTER TABLE baseline_profiles "
                    "MODIFY COLUMN completed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP "
                    "COMMENT '完成时间'"
                )
            )
            conn.commit()
            print("Migrated baseline_profiles.completed_at_ms -> completed_at.")


def ensure_ms_to_datetime_columns() -> None:
    with engine.connect() as conn:
        needs = conn.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'submissions' "
                "AND COLUMN_NAME = 'client_at_ms'"
            )
        ).scalar()
        if not needs:
            return
        sql_file = ROOT / "sql" / "15_rename_ms_to_datetime.sql"
        if not sql_file.exists():
            print("Warning: submissions.client_at_ms still exists; run sql/15_rename_ms_to_datetime.sql")
            return
        raw = sql_file.read_text(encoding="utf-8")
        for stmt in raw.split(";"):
            cleaned = "\n".join(
                line for line in stmt.splitlines() if line.strip() and not line.strip().startswith("--")
            ).strip()
            if not cleaned:
                continue
            conn.execute(text(cleaned))
        conn.commit()
        print("Migrated *_ms columns to DATETIME (15_rename_ms_to_datetime.sql).")


def main() -> None:
    ensure_database()
    Base.metadata.create_all(bind=engine)
    ensure_session_key_column()
    ensure_logout_at_column()
    ensure_risk_session_columns()
    ensure_feedback_session_columns()
    ensure_baseline_completed_at_column()
    ensure_ms_to_datetime_columns()
    print("Tables created successfully.")


if __name__ == "__main__":
    main()
