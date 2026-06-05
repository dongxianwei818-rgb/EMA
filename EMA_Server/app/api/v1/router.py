"""FastAPI route handlers."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import (
    ApiResponse,
    BaselineSubmitRequest,
    BehaviorTrackRequest,
    ConsentAuthorizationLogRequest,
    EmaDiarySubmitRequest,
    EmaQuestionnaireSubmitRequest,
    EmaStepSubmitRequest,
    EmaSubmissionSubmitRequest,
    SyncPushRequest,
    UserProfileResponse,
    WeRunDecryptRequest,
    WxLoginRequest,
)
from app.services.auth_service import record_user_login, record_user_logout, wx_login
from app.services.baseline_service import submit_baseline_log
from app.services.behavior_service import record_behavior_event
from app.services.consent_service import record_consent_authorization, user_has_consent
from app.services.ema_diary_service import submit_ema_diary
from app.services.ema_questionnaire_service import submit_ema_questionnaire
from app.services.ema_step_service import submit_ema_step
from app.services.ema_video_service import submit_ema_video, submit_ema_video_skip
from app.services.ema_voice_service import submit_ema_voice, submit_ema_voice_skip
from app.services.feedback_service import CAMPUS_RESOURCES, build_feedback
from app.services.risk_service import compute_risk_assessment
from app.services.sync_service import pull_user_data, push_local_data
from app.services.user_service import ResearchIdConflictError, exit_study
from app.services.werun_service import decrypt_werun_steps
from app.services.session_fields import parse_task_date
from app.services.submission_service import submit_ema_submission

router = APIRouter()


@router.post("/auth/wx-login", response_model=ApiResponse)
async def auth_wx_login(body: WxLoginRequest, db: Session = Depends(get_db)):
    try:
        data = await wx_login(db, body.code)
        return ApiResponse(data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/auth/login-log", response_model=ApiResponse)
def auth_login_log(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = record_user_login(db, user)
    return ApiResponse(data=data, message="已记录登录信息")


@router.post("/auth/logout-log", response_model=ApiResponse)
def auth_logout_log(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = record_user_logout(db, user)
    message = "已记录登出信息" if data.get("updated") else "无未结束的登录会话"
    return ApiResponse(data=data, message=message)


@router.post("/behavior/track-log", response_model=ApiResponse)
def behavior_track_log(
    body: BehaviorTrackRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = record_behavior_event(
        db,
        user.id,
        module=body.module,
        action=body.action,
        extra=body.extra,
        route=body.route,
        hour=body.hour,
        client_at_ms=body.client_at_ms,
        behavior_meta=body.behavior_meta,
    )
    return ApiResponse(data=data, message="已记录行为打点")


@router.get("/users/me", response_model=ApiResponse)
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import BaselineProfile

    has_baseline = db.query(BaselineProfile).filter(BaselineProfile.user_id == user.id).count() > 0
    return ApiResponse(
        data=UserProfileResponse(
            openid=user.openid,
            research_id=user.research_id,
            login_count=user.login_count,
            study_status=user.study_status,
            has_consent=user_has_consent(db, user.id),
            has_baseline=has_baseline,
        )
    )


@router.post("/consent/accept-log", response_model=ApiResponse)
def consent_accept_log(
    body: ConsentAuthorizationLogRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = record_consent_authorization(
            db, user, "accept", body.event_info, body.client_at_ms
        )
        return ApiResponse(data=data, message="已记录知情同意")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/consent/revoke-log", response_model=ApiResponse)
def consent_revoke_log(
    body: ConsentAuthorizationLogRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = record_consent_authorization(
            db, user, "revoke", body.event_info, body.client_at_ms
        )
        return ApiResponse(data=data, message="已记录撤回授权")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/consent/exit-log", response_model=ApiResponse)
def consent_exit_log(
    body: ConsentAuthorizationLogRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = exit_study(db, user, body.event_info, body.client_at_ms)
        return ApiResponse(data=data, message="已记录退出研究")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/consent/accept", response_model=ApiResponse)
def accept_consent(
    body: ConsentAuthorizationLogRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = record_consent_authorization(db, user, "accept", body.event_info, body.client_at_ms)
    return ApiResponse(data=data, message="已记录知情同意")


@router.post("/consent/revoke", response_model=ApiResponse)
def revoke_consent(
    body: ConsentAuthorizationLogRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = record_consent_authorization(db, user, "revoke", body.event_info, body.client_at_ms)
    return ApiResponse(data=data, message="已记录撤回授权")


@router.post("/baseline/submit-log", response_model=ApiResponse)
def baseline_submit_log(
    body: BaselineSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = submit_baseline_log(db, user, body.model_dump(exclude_none=True))
        return ApiResponse(data=data, message="基线测评已保存")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ResearchIdConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/baseline", response_model=ApiResponse)
def submit_baseline(
    body: dict,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = submit_baseline_log(db, user, body)
        return ApiResponse(data={"research_id": data["research_id"]}, message="基线测评已保存")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ResearchIdConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/ema/submission/submit", response_model=ApiResponse)
def ema_submission_submit(
    body: EmaSubmissionSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = submit_ema_submission(db, user, body.model_dump(exclude_none=True))
        return ApiResponse(data=data, message="EMA 步骤已同步")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ema/questionnaire/submit-log", response_model=ApiResponse)
def ema_questionnaire_submit_log(
    body: EmaQuestionnaireSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = submit_ema_questionnaire(db, user, body.model_dump(exclude_none=True))
        return ApiResponse(data=data, message="EMA 问卷已保存")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ema/diary/submit-log", response_model=ApiResponse)
def ema_diary_submit_log(
    body: EmaDiarySubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = submit_ema_diary(db, user, body.model_dump(exclude_none=True))
        return ApiResponse(data=data, message="文本日志已保存")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ema/step/submit-log", response_model=ApiResponse)
def ema_step_submit_log(
    body: EmaStepSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = submit_ema_step(db, user, body.model_dump(exclude_none=True))
        return ApiResponse(data=data, message="步数打卡已保存")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ema/voice/submit-log", response_model=ApiResponse)
async def ema_voice_submit_log(
    skip: bool = Form(False),
    file: UploadFile | None = File(default=None),
    duration_sec: int = Form(0),
    recorded_at_ms: int | None = Form(default=None),
    session_id: int = Form(1),
    task_date: str | None = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sid = session_id if session_id >= 1 else 1
    td = parse_task_date({"task_date": task_date}, recorded_at_ms)
    try:
        if skip:
            data = submit_ema_voice_skip(db, user, recorded_at_ms, sid, td)
            return ApiResponse(data=data, message="已记录跳过录音")
        if file is None:
            raise HTTPException(status_code=400, detail="未上传录音文件")
        data = await submit_ema_voice(db, user, file, duration_sec, recorded_at_ms, sid, td)
        return ApiResponse(data=data, message="语音录音已保存")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ema/video/submit-log", response_model=ApiResponse)
async def ema_video_submit_log(
    skip: bool = Form(False),
    file: UploadFile | None = File(default=None),
    duration_sec: int = Form(0),
    recorded_at_ms: int | None = Form(default=None),
    session_id: int = Form(1),
    task_date: str | None = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sid = session_id if session_id >= 1 else 1
    td = parse_task_date({"task_date": task_date}, recorded_at_ms)
    try:
        if skip:
            data = submit_ema_video_skip(db, user, recorded_at_ms, sid, td)
            return ApiResponse(data=data, message="已记录跳过视频")
        if file is None:
            raise HTTPException(status_code=400, detail="未上传视频文件")
        data = await submit_ema_video(db, user, file, duration_sec, recorded_at_ms, sid, td)
        return ApiResponse(data=data, message="视频录制已保存")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/study/exit", response_model=ApiResponse)
def study_exit(
    body: ConsentAuthorizationLogRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = exit_study(db, user, body.event_info, body.client_at_ms)
    return ApiResponse(data=data, message="已退出研究，研究编号绑定已解除")


@router.post("/sync/push", response_model=ApiResponse)
def sync_push(
    body: SyncPushRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        stats = push_local_data(db, user, body.model_dump())
        return ApiResponse(data=stats, message="同步成功")
    except ResearchIdConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/sync/pull", response_model=ApiResponse)
def sync_pull(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse(data=pull_user_data(db, user))


@router.get("/risk/assessment", response_model=ApiResponse)
def risk_assessment(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse(data=compute_risk_assessment(db, user))


@router.get("/feedback", response_model=ApiResponse)
def get_feedback(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse(data=build_feedback(db, user))


@router.get("/resources", response_model=ApiResponse)
def get_resources():
    return ApiResponse(data=CAMPUS_RESOURCES)


@router.post("/steps/werun", response_model=ApiResponse)
async def decrypt_werun(
    body: WeRunDecryptRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = await decrypt_werun_steps(
            db, user, body.code, body.encryptedData, body.iv
        )
        return ApiResponse(data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
