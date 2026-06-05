"""Sync local mini program storage to MySQL."""

import time

from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import Session

from app.models import (
    BaselineProfile,
    CheckinDayState,
    CheckinSession,
    ConsentAuthorizationLog,
    DailyTaskSnapshot,
    SkipEvent,
    StepsRecord,
    Submission,
    User,
    VideoDoneEvent,
)
from app.services.baseline_fields import baseline_to_profile_dict
from app.services.behavior_service import sync_behavior_batch
from app.services.consent_service import latest_accept_consent, record_consent_authorization
from app.services.session_fields import parse_session_id, parse_task_date
from app.services.submission_service import upsert_submission
from app.services.user_service import ResearchIdConflictError, save_baseline


def _resolve_daily_task_entry(task_date: str, tasks: dict, checkin_day: dict | None) -> tuple[int, dict]:
    if isinstance(tasks, dict) and "tasks" in tasks:
        session_id = parse_session_id(tasks)
        return session_id, tasks.get("tasks") or {}
    checkin_date = (checkin_day or {}).get("date") or ""
    session_id = parse_session_id(checkin_day) if task_date == checkin_date else 1
    return session_id, tasks if isinstance(tasks, dict) else {}


def _upsert_daily_tasks(db: Session, user_id: int, daily_tasks: dict, checkin_day: dict | None = None) -> int:
    count = 0
    now_ms = int(time.time() * 1000)
    for task_date, tasks in (daily_tasks or {}).items():
        session_id, task_payload = _resolve_daily_task_entry(task_date, tasks, checkin_day)
        existing = (
            db.query(DailyTaskSnapshot)
            .filter(
                DailyTaskSnapshot.user_id == user_id,
                DailyTaskSnapshot.task_date == task_date,
                DailyTaskSnapshot.session_id == session_id,
            )
            .first()
        )
        if existing:
            existing.tasks = task_payload
            existing.updated_at_ms = now_ms
        else:
            db.add(
                DailyTaskSnapshot(
                    user_id=user_id,
                    task_date=task_date,
                    session_id=session_id,
                    tasks=task_payload,
                    updated_at_ms=now_ms,
                )
            )
        count += 1
    return count


def _sync_submissions(db: Session, user_id: int, submissions: list) -> int:
    count = 0
    for item in submissions or []:
        client_at_ms = item.get("at") or 0
        upsert_submission(
            db,
            user_id,
            item.get("type"),
            parse_task_date(item, client_at_ms or None),
            item.get("sessionId") or 1,
            client_at_ms,
            item.get("payload") or {},
            commit=False,
        )
        count += 1
    return count


def _sync_skips(db: Session, user_id: int, media_type: str, skips: list) -> int:
    count = 0
    for item in skips or []:
        client_at_ms = item.get("at") or 0
        stmt = mysql_insert(SkipEvent).values(
            user_id=user_id,
            media_type=media_type,
            task_date=parse_task_date(item, client_at_ms or None),
            session_id=item.get("sessionId") or 1,
            reason=item.get("reason") or "skip",
            client_at_ms=client_at_ms,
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
        existing = (
            db.query(StepsRecord)
            .filter(StepsRecord.user_id == user_id, StepsRecord.task_date == task_date)
            .first()
        )
        if existing:
            existing.steps = item.get("steps") or 0
            existing.client_at_ms = item.get("at") or existing.client_at_ms
        else:
            db.add(
                StepsRecord(
                    user_id=user_id,
                    task_date=task_date,
                    steps=item.get("steps") or 0,
                    client_at_ms=item.get("at") or 0,
                )
            )
        count += 1
    return count


def _sync_checkin(db: Session, user_id: int, checkin_day: dict | None) -> int:
    if not checkin_day:
        return 0
    now_ms = int(time.time() * 1000)
    task_date = checkin_day.get("date") or ""
    existing = (
        db.query(CheckinDayState)
        .filter(CheckinDayState.user_id == user_id, CheckinDayState.task_date == task_date)
        .first()
    )
    if existing:
        existing.session_id = checkin_day.get("sessionId") or 1
        existing.state_data = checkin_day
        existing.updated_at_ms = now_ms
    else:
        db.add(
            CheckinDayState(
                user_id=user_id,
                task_date=task_date,
                session_id=checkin_day.get("sessionId") or 1,
                state_data=checkin_day,
                updated_at_ms=now_ms,
            )
        )

    sessions = checkin_day.get("sessions") or []
    for s in sessions:
        sid = s.get("id")
        if sid is None:
            continue
        row = (
            db.query(CheckinSession)
            .filter(
                CheckinSession.user_id == user_id,
                CheckinSession.task_date == task_date,
                CheckinSession.session_id == sid,
            )
            .first()
        )
        if row:
            row.started_at_ms = s.get("startedAt") or row.started_at_ms
            row.completed_at_ms = s.get("completedAt")
        else:
            db.add(
                CheckinSession(
                    user_id=user_id,
                    task_date=task_date,
                    session_id=sid,
                    started_at_ms=s.get("startedAt") or now_ms,
                    completed_at_ms=s.get("completedAt"),
                )
            )
    return 1


def _sync_video_dates(db: Session, user_id: int, video_dates: list) -> int:
    count = 0
    for ts in video_dates or []:
        db.add(VideoDoneEvent(user_id=user_id, client_at_ms=ts))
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
        client_at = payload["consent"]["at"]
        exists = (
            db.query(ConsentAuthorizationLog)
            .filter(
                ConsentAuthorizationLog.user_id == user.id,
                ConsentAuthorizationLog.status == "accept",
                ConsentAuthorizationLog.client_at_ms == client_at,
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
                    baseline.get("at") or int(time.time() * 1000),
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
    _sync_checkin(db, user.id, payload.get("checkin_day"))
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
        .order_by(Submission.client_at_ms.desc())
        .limit(300)
        .all()
    )
    return {
        "openid": user.openid,
        "research_id": user.research_id,
        "login_count": user.login_count,
        "study_status": user.study_status,
        "consent": {"at": consent.client_at_ms} if consent else None,
        "baseline": baseline_to_profile_dict(baseline) if baseline else None,
        "submissions": [
            {
                "type": s.submission_type,
                "date": s.task_date,
                "sessionId": s.session_id,
                "payload": s.payload,
                "at": s.client_at_ms,
            }
            for s in submissions
        ],
    }
