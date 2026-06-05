"""WeChat login service."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.dependencies import create_access_token
from app.models import User, UserLoginLog
from app.services.wechat_session import jscode2session


def get_or_create_user(db: Session, openid: str) -> User:
    user = db.query(User).filter(User.openid == openid).first()
    if user:
        return user
    user = User(openid=openid, study_status="active")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def record_user_login(db: Session, user: User) -> dict:
    logged_at = datetime.now()
    user.login_count = (user.login_count or 0) + 1
    log = UserLoginLog(
        user_id=user.id,
        openid=user.openid,
        logged_at=logged_at,
    )
    db.add(log)
    db.commit()
    db.refresh(user)
    db.refresh(log)
    return {
        "login_log_id": log.id,
        "user_id": user.id,
        "openid": user.openid,
        "logged_at": logged_at.strftime("%Y-%m-%d %H:%M:%S"),
        "login_count": user.login_count,
    }


def record_user_logout(db: Session, user: User) -> dict:
    logout_at = datetime.now()
    log = (
        db.query(UserLoginLog)
        .filter(UserLoginLog.user_id == user.id, UserLoginLog.logout_at.is_(None))
        .order_by(UserLoginLog.logged_at.desc())
        .first()
    )
    if not log:
        return {
            "user_id": user.id,
            "openid": user.openid,
            "logout_at": None,
            "updated": False,
        }
    log.logout_at = logout_at
    db.commit()
    db.refresh(log)
    return {
        "login_log_id": log.id,
        "user_id": user.id,
        "openid": user.openid,
        "logged_at": log.logged_at.strftime("%Y-%m-%d %H:%M:%S"),
        "logout_at": logout_at.strftime("%Y-%m-%d %H:%M:%S"),
        "updated": True,
    }


async def wx_login(db: Session, code: str) -> dict:
    session = await jscode2session(code)
    openid = session["openid"]
    user = get_or_create_user(db, openid)
    user.session_key = session.get("session_key")
    db.commit()
    db.refresh(user)
    token = create_access_token(openid, user.id)
    return {
        "openid": openid,
        "token": token,
        "user_id": user.id,
    }
