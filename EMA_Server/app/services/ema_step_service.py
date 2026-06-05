"""步数打卡提交服务."""

import time
from typing import Any

from sqlalchemy.orm import Session

from app.models import EmaStep, User
from app.services.session_fields import parse_session_id, parse_task_date

ALLOWED_SOURCES = {"werun", "manual", "mock"}


def submit_ema_step(db: Session, user: User, body: dict[str, Any]) -> dict[str, Any]:
    steps = body.get("steps")
    if steps is None:
        raise ValueError("步数不能为空")
    steps = int(steps)
    if steps < 0:
        raise ValueError("步数不能为负数")

    source = (body.get("source") or "manual").strip().lower()
    if source not in ALLOWED_SOURCES:
        raise ValueError("source 须为 werun、manual 或 mock")

    recorded_at_ms = body.get("recorded_at_ms") or body.get("client_at_ms") or int(time.time() * 1000)

    record = EmaStep(
        user_id=user.id,
        openid=user.openid,
        session_id=parse_session_id(body),
        task_date=parse_task_date(body, recorded_at_ms),
        recorded_at_ms=recorded_at_ms,
        steps=steps,
        source=source,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "user_id": record.user_id,
        "openid": record.openid,
        "session_id": record.session_id,
        "task_date": record.task_date,
        "recorded_at_ms": record.recorded_at_ms,
        "steps": record.steps,
        "source": record.source,
        "created_at": record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }
