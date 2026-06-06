"""知情同意与授权记录服务."""

from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models import ConsentAuthorizationLog, User
from app.services.datetime_fields import datetime_to_ms, format_datetime


def record_consent_authorization(
    db: Session,
    user: User,
    status: str,
    event_info: dict[str, Any] | None = None,
    client_at: datetime | None = None,
) -> dict[str, Any]:
    if status not in ("accept", "revoke", "exit"):
        raise ValueError("status 必须为 accept、revoke 或 exit")

    at = client_at or datetime.now()
    info = event_info or {}

    db.add(
        ConsentAuthorizationLog(
            user_id=user.id,
            openid=user.openid,
            status=status,
            event_info=info,
            client_at=at,
        )
    )
    if status == "accept":
        user.study_status = "active"
    elif status == "revoke":
        user.study_status = "consent_revoked"
    elif status == "exit":
        user.study_status = "exited"
        user.research_id = None
    db.commit()
    db.refresh(user)

    latest = (
        db.query(ConsentAuthorizationLog)
        .filter(ConsentAuthorizationLog.user_id == user.id)
        .order_by(ConsentAuthorizationLog.id.desc())
        .first()
    )
    return {
        "user_id": user.id,
        "openid": user.openid,
        "status": status,
        "event_info": info,
        "client_at": format_datetime(at),
        "at": datetime_to_ms(at),
        "created_at": latest.created_at.strftime("%Y-%m-%d %H:%M:%S") if latest else "",
    }


def user_has_consent(db: Session, user_id: int) -> bool:
    latest = (
        db.query(ConsentAuthorizationLog)
        .filter(ConsentAuthorizationLog.user_id == user_id)
        .order_by(ConsentAuthorizationLog.id.desc())
        .first()
    )
    return bool(latest and latest.status == "accept")


def latest_accept_consent(db: Session, user_id: int) -> ConsentAuthorizationLog | None:
    return (
        db.query(ConsentAuthorizationLog)
        .filter(ConsentAuthorizationLog.user_id == user_id, ConsentAuthorizationLog.status == "accept")
        .order_by(ConsentAuthorizationLog.client_at.desc())
        .first()
    )
