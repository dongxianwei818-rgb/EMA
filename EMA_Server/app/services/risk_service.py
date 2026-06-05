"""Risk assessment service (server-side, mirrors mini program rules)."""

import time
from typing import Any

from sqlalchemy.orm import Session

from app.models import BaselineProfile, BehaviorMeta, RiskSnapshot, SkipEvent, StepsRecord, Submission, User
from app.services.baseline_fields import baseline_to_profile_dict


LEVEL_META = {
    "unknown": {"label": "待评估", "summary": "数据不足，暂无法给出风险评估。"},
    "low": {"label": "低风险", "summary": "当前信号整体稳定，请继续保持规律打卡。"},
    "medium": {"label": "中等关注", "summary": "部分指标出现波动，建议关注自身状态并善用资源页。"},
    "high": {"label": "需重点关注", "summary": "检测到较高风险信号，建议及时寻求支持或联系心理中心。"},
}


def _latest_questionnaire(db: Session, user_id: int) -> Submission | None:
    return (
        db.query(Submission)
        .filter(Submission.user_id == user_id, Submission.submission_type == "questionnaire")
        .order_by(Submission.client_at_ms.desc())
        .first()
    )


def _score_baseline(profile: dict) -> tuple[int, list]:
    score = 0
    factors = []
    if profile.get("self_harm") == "是":
        score += 4
        factors.append({"label": "基线自伤想法筛查", "value": "阳性", "source": "基线测评"})
    if profile.get("phq9_1") == "几乎每天" or profile.get("phq9_2") == "几乎每天":
        score += 2
        factors.append({"label": "PHQ-9 筛查", "value": "偏高", "source": "基线测评"})
    if profile.get("gad7_1") == "几乎每天" or profile.get("gad7_2") == "几乎每天":
        score += 2
        factors.append({"label": "GAD-7 筛查", "value": "偏高", "source": "基线测评"})
    if profile.get("treatment_now") == "是":
        score += 1
        factors.append({"label": "当前治疗/用药", "value": "是", "source": "基线测评"})
    return score, factors


def _resolve_level(total: int, critical: bool) -> str:
    if critical or total >= 6:
        return "high"
    if total >= 3:
        return "medium"
    return "low"


def _collect_alerts(db: Session, user_id: int, answers: dict | None) -> tuple[int, list]:
    score = 0
    alerts = []
    if answers:
        mood = answers.get("mood")
        if isinstance(mood, (int, float)) and mood <= 3:
            score += 2
            alerts.append({"id": "low_mood", "level": "warn", "title": "心情偏低", "desc": f"今日心情 {mood}/10"})
        if answers.get("negative") == "是":
            score += 3
            alerts.append(
                {
                    "id": "negative_thoughts",
                    "level": "danger",
                    "title": "出现消极想法",
                    "desc": "今日报告出现明显消极想法，如有需要请使用资源页热线。",
                }
            )
    voice_skips = db.query(SkipEvent).filter(SkipEvent.user_id == user_id, SkipEvent.media_type == "voice").count()
    video_skips = db.query(SkipEvent).filter(SkipEvent.user_id == user_id, SkipEvent.media_type == "video").count()
    if voice_skips >= 3 or video_skips >= 3:
        score += 1
        alerts.append(
            {
                "id": "task_skip",
                "level": "warn",
                "title": "任务跳过偏多",
                "desc": f"语音跳过 {voice_skips} 次，视频跳过 {video_skips} 次。",
            }
        )
    return score, alerts


def _build_forecast(current_score: int, critical: bool) -> dict:
    days = []
    peak = "low"
    for i in range(1, 8):
        projected = min(15, current_score + i // 3)
        level = _resolve_level(projected, critical and i <= 3)
        if level == "high":
            peak = "high"
        elif level == "medium" and peak != "high":
            peak = "medium"
        days.append(
            {
                "dayIndex": i,
                "score": projected,
                "level": level,
                "levelLabel": LEVEL_META[level]["label"],
            }
        )
    return {
        "days": days,
        "trendLabel": "上升" if current_score >= 4 else "平稳",
        "summary": LEVEL_META[peak]["summary"],
        "peakLevelLabel": LEVEL_META[peak]["label"],
    }


def compute_risk_assessment(db: Session, user: User, save_snapshot: bool = True) -> dict[str, Any]:
    baseline = db.query(BaselineProfile).filter(BaselineProfile.user_id == user.id).first()
    latest = _latest_questionnaire(db, user.id)
    if not baseline and not latest:
        return {
            "hasAssessment": False,
            "current": LEVEL_META["unknown"],
            "forecast": {},
            "alerts": [],
        }

    profile = baseline_to_profile_dict(baseline) if baseline else {}
    b_score, factors = _score_baseline(profile)
    answers = latest.payload.get("answers") if latest and latest.payload else None
    e_score, alerts = _collect_alerts(db, user.id, answers)
    critical = profile.get("self_harm") == "是" or (answers and answers.get("negative") == "是")
    total = b_score + e_score
    level = _resolve_level(total, critical)

    result = {
        "hasAssessment": True,
        "current": {
            "level": level,
            "levelLabel": LEVEL_META[level]["label"],
            "score": total,
            "summary": LEVEL_META[level]["summary"],
            "factors": factors,
        },
        "forecast": _build_forecast(total, critical),
        "alerts": alerts,
        "alertCount": len(alerts),
    }

    now_ms = int(time.time() * 1000)
    if save_snapshot:
        for snap_type, data in [
            ("current", result["current"]),
            ("forecast", result["forecast"]),
            ("alerts", {"alerts": alerts, "alertCount": len(alerts)}),
        ]:
            db.add(
                RiskSnapshot(
                    user_id=user.id,
                    snapshot_type=snap_type,
                    result_data=data,
                    computed_at_ms=now_ms,
                )
            )
        db.commit()
    return result
