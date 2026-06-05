"""Non-diagnostic feedback, resource recommendation, referral placeholders."""

import time

from sqlalchemy.orm import Session

from app.models import FeedbackRecord, ReferralRecord, User
from app.services.risk_service import compute_risk_assessment

CAMPUS_RESOURCES = [
    {
        "title": "校内心理中心",
        "desc": "research@example.edu.cn（请替换为实际预约方式）",
        "type": "campus",
    },
    {
        "title": "全国心理援助热线",
        "phone": "12356",
        "desc": "24 小时",
        "type": "hotline",
    },
]


def build_feedback(db: Session, user: User) -> dict:
    risk = compute_risk_assessment(db, user, save_snapshot=False)
    level = risk.get("current", {}).get("level", "unknown") if risk.get("hasAssessment") else "unknown"

    messages = {
        "low": "近期状态整体平稳。规律打卡有助于研究团队更好理解您的日常变化。",
        "medium": "部分指标出现波动，这并不等同于诊断。建议适当休息，并可浏览资源页自助练习。",
        "high": "系统检测到需重点关注的信号。本反馈仅供科研参考，不构成临床诊断，建议主动联系心理支持资源。",
        "unknown": "数据尚不足，完成基线测评与 EMA 打卡后可获得个性化反馈。",
    }

    content = {
        "disclaimer": "本反馈为非诊断性信息，不能替代专业医疗或心理咨询。",
        "level": level,
        "message": messages.get(level, messages["unknown"]),
        "resources": CAMPUS_RESOURCES,
    }

    db.add(FeedbackRecord(user_id=user.id, feedback_type="non_diagnostic", content=content))

    if level == "high":
        db.add(
            ReferralRecord(
                user_id=user.id,
                risk_level=level,
                status="pending",
                note="自动触发：高风险信号，待人工转介审核",
                referred_at_ms=int(time.time() * 1000),
            )
        )
    db.commit()
    return content
