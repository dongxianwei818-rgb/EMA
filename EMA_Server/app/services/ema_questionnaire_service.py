"""每日 EMA 问卷提交服务."""

import time
from typing import Any

from sqlalchemy.orm import Session

from app.models import EmaQuestion, User
from app.services.session_fields import parse_session_id, parse_task_date

SCALE_FIELDS = ("mood", "stress", "anxiety", "lonely", "sleep", "fatigue", "function")
NEGATIVE_OPTIONS = {"是", "否", "不愿回答"}


def _validate_scale(value: Any, field: str) -> int:
    try:
        num = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} 必须为 0-10 的整数") from exc
    if num < 0 or num > 10:
        raise ValueError(f"{field} 必须在 0-10 之间")
    return num


def submit_ema_questionnaire(db: Session, user: User, body: dict[str, Any]) -> dict[str, Any]:
    answered_at_ms = body.get("answered_at_ms") or body.get("client_at_ms") or int(time.time() * 1000)
    negative = body.get("negative")
    if not negative or str(negative) not in NEGATIVE_OPTIONS:
        raise ValueError("negative 必须为：是 / 否 / 不愿回答")

    scales = {field: _validate_scale(body.get(field), field) for field in SCALE_FIELDS}
    session_id = parse_session_id(body)
    task_date = parse_task_date(body, answered_at_ms)

    record = EmaQuestion(
        user_id=user.id,
        openid=user.openid,
        session_id=session_id,
        task_date=task_date,
        answered_at_ms=answered_at_ms,
        negative=str(negative),
        **scales,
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
        "answered_at_ms": record.answered_at_ms,
        "mood": record.mood,
        "stress": record.stress,
        "anxiety": record.anxiety,
        "lonely": record.lonely,
        "sleep": record.sleep,
        "fatigue": record.fatigue,
        "function": record.function,
        "negative": record.negative,
        "created_at": record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }
