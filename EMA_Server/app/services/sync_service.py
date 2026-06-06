"""Sync local mini program storage to MySQL."""

from datetime import datetime

from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import Session

from app.models import (
    BaselineProfile,
    ConsentAuthorizationLog,
    SkipEvent,
    StepsRecord,
    Submission,
    User,
    VideoDoneEvent,
)
from app.services.baseline_fields import baseline_to_profile_dict
from app.services.behavior_service import sync_behavior_batch
from app.services.checkin_service import sync_checkin_sessions_from_state
from app.services.consent_service import latest_accept_consent, record_consent_authorization
from app.services.daily_task_service import upsert_daily_tasks_batch
from app.services.datetime_fields import datetime_to_ms, ms_to_datetime, parse_client_at
from app.services.session_fields import parse_task_date
from app.services.submission_service import upsert_submission
from app.services.user_service import ResearchIdConflictError, save_baseline


def _upsert_daily_tasks(db: Session, user_id: int, daily_tasks: dict, checkin_day: dict | None = None) -> int:
    return upsert_daily_tasks_batch(db, user_id, daily_tasks, checkin_day)


def _sync_submissions(db: Session, user_id: int, submissions: list) -> int:
    count = 0
    for item in submissions or []:
        client_at = parse_client_at(item)
        upsert_submission(
            db,
            user_id,
            item.get("type"),
            parse_task_date(item, client_at),
            item.get("sessionId") or 1,
            client_at,
            item.get("payload") or {},
            commit=False,
        )
        count += 1
    return count


def _sync_skips(db: Session, user_id: int, media_type: str, skips: list) -> int:
    count = 0
    for item in skips or []:
        client_at = parse_client_at(item)
        stmt = mysql_insert(SkipEvent).values(
            user_id=user_id,
            media_type=media_type,
            task_date=parse_task_date(item, client_at),
            session_id=item.get("sessionId") or 1,
            reason=item.get("reason") or "skip",
            client_at=client_at,
        )
        stmt = stmt.on_duplicate_key_update(reason=stmt.inserted.reason)
        db.execute(stmt)
        count += 1
    return count


def _sync_steps(db: Session, user_id: int, steps_history: list, steps_baseline: int | None) -> int:
    count = 0
    for item in steps_history or []:
        task_date = item.get("date")
        if not task_date:
            continue
        client_at = parse_client_at(item)
        existing = (
            db.query(StepsRecord)
            .filter(StepsRecord.user_id == user_id, StepsRecord.task_date == task_date)
            .first()
        )
        if existing:
            existing.steps = item.get("steps") or 0
            existing.client_at = client_at
        else:
            db.add(
                StepsRecord(
                    user_id=user_id,
                    task_date=task_date,
                    steps=item.get("steps") or 0,
                    client_at=client_at,
                )
            )
        count += 1
    return count


def _sync_video_dates(db: Session, user_id: int, video_dates: list) -> int:
    count = 0
    for ts in video_dates or []:
        client_at = ms_to_datetime(ts) or datetime.now()
        db.add(VideoDoneEvent(user_id=user_id, client_at=client_at))
        count += 1
    return count


def push_local_data(db: Session, user: User, payload: dict) -> dict:
    stats = {
        "submissions": 0,
        "daily_tasks": 0,
        "steps": 0,
        "skips": 0,
        "behavior_logs": 0,
        "video_dates": 0,
    }

    if payload.get("login_count") is not None:
        user.login_count = max(user.login_count, int(payload["login_count"]))

    if payload.get("consent") and payload["consent"].get("at"):
        client_at = ms_to_datetime(payload["consent"]["at"])
        if client_at:
            exists = (
                db.query(ConsentAuthorizationLog)
                .filter(
                    ConsentAuthorizationLog.user_id == user.id,
                    ConsentAuthorizationLog.status == "accept",
                    ConsentAuthorizationLog.client_at == client_at,
                )
                .first()
            )
            if not exists:
                record_consent_authorization(
                    db,
                    user,
                    "accept",
                    {"source": "sync"},
                    client_at,
                )

    if payload.get("baseline"):
        baseline = payload["baseline"]
        research_id = baseline.get("researchId") or baseline.get("research_id")
        if research_id:
            try:
                save_baseline(
                    db,
                    user,
                    research_id,
                    baseline,
                )
            except ResearchIdConflictError:
                raise

    stats["submissions"] = _sync_submissions(db, user.id, payload.get("submissions"))
    stats["daily_tasks"] = _upsert_daily_tasks(
        db, user.id, payload.get("daily_tasks"), payload.get("checkin_day")
    )
    stats["steps"] = _sync_steps(
        db, user.id, payload.get("steps_history"), payload.get("steps_baseline")
    )
    stats["skips"] = _sync_skips(db, user.id, "video", payload.get("video_skips"))
    stats["skips"] += _sync_skips(db, user.id, "voice", payload.get("voice_skips"))
    sync_checkin_sessions_from_state(db, user.id, payload.get("checkin_day"))
    stats["behavior_logs"] = sync_behavior_batch(
        db, user.id, payload.get("behavior_logs"), payload.get("behavior_meta")
    )
    stats["video_dates"] = _sync_video_dates(db, user.id, payload.get("video_dates"))

    db.commit()
    db.refresh(user)
    return stats


def pull_user_data(db: Session, user: User) -> dict:
    baseline = db.query(BaselineProfile).filter(BaselineProfile.user_id == user.id).first()
    consent = latest_accept_consent(db, user.id)
    submissions = (
        db.query(Submission)
        .filter(Submission.user_id == user.id)
        .order_by(Submission.client_at.desc())
        .limit(300)
        .all()
    )
    return {
        "openid": user.openid,
        "research_id": user.research_id,
        "login_count": user.login_count,
        "study_status": user.study_status,
        "consent": {"at": datetime_to_ms(consent.client_at)} if consent else None,
        "baseline": baseline_to_profile_dict(baseline) if baseline else None,
        "submissions": [
            {
                "type": s.submission_type,
                "date": s.task_date,
                "sessionId": s.session_id,
                "payload": s.payload,
                "at": datetime_to_ms(s.client_at),
            }
            for s in submissions
        ],
    }
