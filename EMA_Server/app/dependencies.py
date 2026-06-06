"""Auth dependencies and JWT helpers."""

from datetime import datetime, timedelta, timezone

from fastapi import Depends, Header, HTTPException, status
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import User

settings = get_settings()
ALGORITHM = "HS256"


def create_access_token(openid: str, user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": openid, "uid": user_id, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def get_current_user(
    authorization: str | None = Header(default=None),
    x_user_openid: str | None = Header(default=None, alias="X-User-Openid"),
    db: Session = Depends(get_db),
) -> User:
    openid = None
    user_id = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
            openid = payload.get("sub")
            raw_uid = payload.get("uid")
            if raw_uid is not None:
                user_id = int(raw_uid)
        except JWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效 token") from exc
    elif x_user_openid:
        openid = x_user_openid

    if not openid and user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未登录")

    user = None
    if user_id is not None:
        user = db.query(User).filter(User.id == user_id).first()
        if user and openid and user.openid != openid:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token 与用户不匹配")
    if not user and openid:
        user = (
            db.query(User)
            .filter(User.openid == openid, User.study_status == "active")
            .order_by(User.id.desc())
            .first()
        )
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    return user
