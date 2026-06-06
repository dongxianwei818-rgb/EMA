"""User and study lifecycle."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models import BaselineProfile, ConsentRecord, User
from app.services.baseline_fields import apply_baseline_fields, parse_baseline_profile


class ResearchIdConflictError(Exception):
    pass


def assert_research_id_available(db: Session, research_id: str, user_id: int) -> None:
    other = (
        db.query(User)
        .filter(User.research_id == research_id, User.id != user_id, User.study_status == "active")
        .first()
    )
    if other:
        raise ResearchIdConflictError("该研究编号已被其他用户绑定")

    baseline_other = (
        db.query(BaselineProfile)
        .filter(BaselineProfile.research_id == research_id, BaselineProfile.user_id != user_id)
        .first()
    )
    if baseline_other:
        raise ResearchIdConflictError("该研究编号已被其他用户绑定")


def record_consent(db: Session, user: User, action: str, client_at: datetime) -> None:
    """遗留：仅用于 exit 等非 accept/revoke 场景。"""
    db.add(ConsentRecord(user_id=user.id, action=action, client_at=client_at))
    db.commit()


def save_baseline(db: Session, user: User, research_id: str, profile: dict) -> BaselineProfile:
    assert_research_id_available(db, research_id, user.id)
    fields = parse_baseline_profile(profile)
    fields["research_id"] = research_id

    existing = db.query(BaselineProfile).filter(BaselineProfile.user_id == user.id).first()
    if existing:
        apply_baseline_fields(existing, fields)
        existing.completed_at = datetime.now()
        baseline = existing
    else:
        baseline = BaselineProfile(user_id=user.id, **fields)
        db.add(baseline)

    user.research_id = research_id
    user.study_status = "active"
    db.commit()
    db.refresh(baseline)
    return baseline


def exit_study(
    db: Session,
    user: User,
    event_info: dict | None = None,
    client_at: datetime | None = None,
) -> dict:
    from app.services.consent_service import record_consent_authorization

    return record_consent_authorization(db, user, "exit", event_info, client_at)
