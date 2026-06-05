"""EMA step submission: submissions table + structured ema_* tables."""

import time
from typing import Any

from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import Session

from app.models import Submission, User
from app.services.ema_diary_service import submit_ema_diary
from app.services.ema_questionnaire_service import submit_ema_questionnaire
from app.services.ema_step_service import submit_ema_step as save_ema_step_record
from app.services.ema_video_service import submit_ema_video_skip
from app.services.ema_voice_service import submit_ema_voice_skip
from app.services.session_fields import parse_session_id, parse_task_date

VALID_SUBMISSION_TYPES = frozenset({"questionnaire", "diary", "voice", "video", "steps"})


def upsert_submission(
    db: Session,
    user_id: int,
    submission_type: str,
    task_date: str,
    session_id: int,
    client_at_ms: int,
    payload: dict[str, Any] | None = None,
    *,
    commit: bool = True,
) -> None:
    stmt = mysql_insert(Submission).values(
        user_id=user_id,
        submission_type=submission_type,
        task_date=task_date,
        session_id=session_id,
        payload=payload or {},
        client_at_ms=client_at_ms,
    )
    stmt = stmt.on_duplicate_key_update(payload=stmt.inserted.payload)
    db.execute(stmt)
    if commit:
        db.commit()


def record_submission_for_step(
    db: Session,
    user_id: int,
    submission_type: str,
    task_date: str,
    session_id: int,
    client_at_ms: int,
    payload: dict[str, Any] | None = None,
) -> None:
    upsert_submission(
        db, user_id, submission_type, task_date, session_id, client_at_ms, payload, commit=True
    )


def submit_ema_submission(db: Session, user: User, body: dict[str, Any]) -> dict[str, Any]:
    step_type = (body.get("type") or "").strip()
    if step_type not in VALID_SUBMISSION_TYPES:
        raise ValueError(f"type 须为 {', '.join(sorted(VALID_SUBMISSION_TYPES))}")

    payload = body.get("payload") or {}
    client_at_ms = body.get("client_at_ms") or body.get("at") or int(time.time() * 1000)
    session_id = parse_session_id(body)
    task_date = parse_task_date(body, client_at_ms)
    meta = {
        "session_id": session_id,
        "task_date": task_date,
        "client_at_ms": client_at_ms,
    }

    if step_type == "questionnaire":
        answers = payload.get("answers") or {}
        if not answers:
            raise ValueError("payload.answers 不能为空")
        structured = submit_ema_questionnaire(
            db,
            user,
            {**answers, **meta, "answered_at_ms": client_at_ms},
        )
        sub_payload = payload
    elif step_type == "diary":
        structured = submit_ema_diary(
            db,
            user,
            {
                "text": payload.get("text"),
                "length": payload.get("length"),
                **meta,
                "written_at_ms": client_at_ms,
            },
        )
        sub_payload = payload
    elif step_type == "steps":
        structured = save_ema_step_record(
            db,
            user,
            {
                "steps": payload.get("steps"),
                "source": payload.get("source") or "manual",
                **meta,
                "recorded_at_ms": client_at_ms,
            },
        )
        sub_payload = payload
    elif step_type == "voice":
        if not payload.get("skip"):
            raise ValueError("语音文件请使用 /ema/voice/submit-log 上传；跳过请传 payload.skip=true")
        structured = submit_ema_voice_skip(db, user, client_at_ms, session_id, task_date)
        sub_payload = {}
    elif step_type == "video":
        if not payload.get("skip"):
            raise ValueError("视频文件请使用 /ema/video/submit-log 上传；跳过请传 payload.skip=true")
        structured = submit_ema_video_skip(db, user, client_at_ms, session_id, task_date)
        sub_payload = {}
    else:
        raise ValueError(f"不支持的 type: {step_type}")

    record_submission_for_step(
        db, user.id, step_type, task_date, session_id, client_at_ms, sub_payload
    )

    return {
        **structured,
        "submission_type": step_type,
        "submission_payload": sub_payload,
    }
