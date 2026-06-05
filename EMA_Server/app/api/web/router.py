"""Reserved web admin / researcher API."""

from fastapi import APIRouter

from app.schemas import ApiResponse

router = APIRouter()


@router.get("/health", response_model=ApiResponse)
def web_health():
    return ApiResponse(message="web api ready")
