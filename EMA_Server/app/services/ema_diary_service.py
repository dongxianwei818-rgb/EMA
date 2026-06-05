"""文本日志提交服务."""

import time
from typing import Any

from sqlalchemy.orm import Session

from app.models import EmaDiary, User
from app.services.session_fields import parse_session_id, parse_task_date

DIARY_MIN_LEN = 30
DIARY_MAX_LEN = 100


def submit_ema_diary(db: Session, user: User, body: dict[str, Any]) -> dict[str, Any]:
    text = (body.get("text") or "").strip()
    if not text:
        raise ValueError("日记内容不能为空")

    char_len = len(text)
    if char_len < DIARY_MIN_LEN or char_len > DIARY_MAX_LEN:
        raise ValueError(f"日记长度须在 {DIARY_MIN_LEN}-{DIARY_MAX_LEN} 字之间")

    client_length = body.get("length")
    if client_length is not None and int(client_length) != char_len:
        raise ValueError("length 与 text 实际字数不一致")

    written_at_ms = body.get("written_at_ms") or body.get("client_at_ms") or int(time.time() * 1000)

    record = EmaDiary(
        user_id=user.id,
        openid=user.openid,
        session_id=parse_session_id(body),
        task_date=parse_task_date(body, written_at_ms),
        written_at_ms=written_at_ms,
        text=text,
        length=char_len,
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
        "written_at_ms": record.written_at_ms,
        "text": record.text,
        "length": record.length,
        "created_at": record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }
