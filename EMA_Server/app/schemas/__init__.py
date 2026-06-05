"""Pydantic schemas."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class ApiResponse(BaseModel):
    code: int = 0
    message: str = "ok"
    data: Any = None


class WxLoginRequest(BaseModel):
    code: str


class WxLoginResponse(BaseModel):
    openid: str
    token: str
    user_id: int


class LoginLogResponse(BaseModel):
    login_log_id: int
    user_id: int
    openid: str
    logged_at: str
    login_count: int


class LogoutLogResponse(BaseModel):
    login_log_id: Optional[int] = None
    user_id: int
    openid: str
    logged_at: Optional[str] = None
    logout_at: Optional[str] = None
    updated: bool


class ConsentPayload(BaseModel):
    at: int = Field(..., description="同意时间戳（毫秒）")


class ConsentAuthorizationLogRequest(BaseModel):
    event_info: Optional[dict[str, Any]] = None
    client_at_ms: Optional[int] = None


class ConsentAuthorizationLogResponse(BaseModel):
    user_id: int
    openid: str
    status: str
    event_info: dict[str, Any]
    client_at_ms: int
    created_at: str


class BaselinePayload(BaseModel):
    research_id: str
    profile: dict[str, Any]
    at: Optional[int] = None


class BaselineSubmitRequest(BaseModel):
    researchId: str
    age: Optional[Any] = None
    grade: Optional[str] = None
    major: Optional[str] = None
    gender: Optional[str] = None
    onlyChild: Optional[str] = None
    housing: Optional[str] = None
    course_pressure: Optional[str] = None
    exam_pressure: Optional[str] = None
    gpa_pressure: Optional[str] = None
    job_pressure: Optional[str] = None
    sleep_habit: Optional[str] = None
    exercise_freq: Optional[str] = None
    social_freq: Optional[str] = None
    phq9_1: Optional[str] = None
    phq9_2: Optional[str] = None
    gad7_1: Optional[str] = None
    gad7_2: Optional[str] = None
    pss_1: Optional[str] = None
    isi_1: Optional[str] = None
    ucla_1: Optional[str] = None
    counsel_before: Optional[str] = None
    treatment_now: Optional[str] = None
    self_harm: Optional[str] = None
    client_at_ms: Optional[int] = None


class BehaviorTrackRequest(BaseModel):
    module: str = Field(..., min_length=1, max_length=32)
    action: str = Field(..., min_length=1, max_length=64)
    extra: Optional[dict[str, Any]] = None
    route: Optional[str] = Field(default=None, max_length=128)
    hour: Optional[int] = Field(default=None, ge=0, le=23)
    client_at_ms: int
    behavior_meta: Optional[dict[str, Any]] = None


class SyncPushRequest(BaseModel):
    consent: Optional[dict[str, Any]] = None
    baseline: Optional[dict[str, Any]] = None
    login_count: Optional[int] = None
    submissions: list[dict[str, Any]] = Field(default_factory=list)
    daily_tasks: dict[str, Any] = Field(default_factory=dict)
    steps_history: list[dict[str, Any]] = Field(default_factory=list)
    steps_baseline: Optional[int] = None
    video_skips: list[dict[str, Any]] = Field(default_factory=list)
    voice_skips: list[dict[str, Any]] = Field(default_factory=list)
    checkin_day: Optional[dict[str, Any]] = None
    video_dates: list[int] = Field(default_factory=list)
    behavior_logs: list[dict[str, Any]] = Field(default_factory=list)
    behavior_meta: Optional[dict[str, Any]] = None


class UserProfileResponse(BaseModel):
    openid: str
    research_id: Optional[str]
    login_count: int
    study_status: str
    has_consent: bool
    has_baseline: bool


class WeRunDecryptRequest(BaseModel):
    code: str
    encryptedData: str
    iv: str


class EmaQuestionnaireSubmitRequest(BaseModel):
    mood: int = Field(..., ge=0, le=10)
    stress: int = Field(..., ge=0, le=10)
    anxiety: int = Field(..., ge=0, le=10)
    lonely: int = Field(..., ge=0, le=10)
    sleep: int = Field(..., ge=0, le=10)
    fatigue: int = Field(..., ge=0, le=10)
    function: int = Field(..., ge=0, le=10)
    negative: str
    session_id: Optional[int] = Field(default=1, ge=1)
    task_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    answered_at_ms: Optional[int] = None
    client_at_ms: Optional[int] = None


class EmaDiarySubmitRequest(BaseModel):
    text: str = Field(..., min_length=30, max_length=100)
    length: int = Field(..., ge=30, le=100)
    session_id: Optional[int] = Field(default=1, ge=1)
    task_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    written_at_ms: Optional[int] = None
    client_at_ms: Optional[int] = None


class EmaStepSubmitRequest(BaseModel):
    steps: int = Field(..., ge=0)
    source: str = Field(default="manual", pattern="^(werun|manual|mock)$")
    session_id: Optional[int] = Field(default=1, ge=1)
    task_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    recorded_at_ms: Optional[int] = None
    client_at_ms: Optional[int] = None


class EmaSubmissionSubmitRequest(BaseModel):
    type: str = Field(..., pattern="^(questionnaire|diary|voice|video|steps)$")
    payload: dict[str, Any] = Field(default_factory=dict)
    session_id: Optional[int] = Field(default=1, ge=1)
    task_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    client_at_ms: Optional[int] = None
