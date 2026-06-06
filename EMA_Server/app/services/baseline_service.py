"""基线测评提交服务."""

from typing import Any

from sqlalchemy.orm import Session

from app.models import User
from app.services.baseline_fields import baseline_to_profile_dict
from app.services.user_service import save_baseline


def submit_baseline_log(db: Session, user: User, profile: dict[str, Any]) -> dict[str, Any]:
    research_id = profile.get("researchId") or profile.get("research_id")
    if not research_id:
        raise ValueError("缺少 researchId")

    baseline = save_baseline(db, user, str(research_id), profile)
    data = baseline_to_profile_dict(baseline)
    return {
        "user_id": user.id,
        "openid": user.openid,
        "research_id": baseline.research_id,
        "completed_at": baseline.completed_at.strftime("%Y-%m-%d %H:%M:%S"),
        **data,
    }
