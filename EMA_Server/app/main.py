"""EMA FastAPI application entry."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router as wechat_router
from app.api.web.router import router as web_router
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="EMA Server",
    description="大学生心理健康 EMA 监测后端",
    version="0.1.0",
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(wechat_router, prefix=settings.api_prefix, tags=["mini-program"])
app.include_router(web_router, prefix=settings.web_api_prefix, tags=["web-reserved"])


@app.get("/health")
def health():
    return {"status": "ok"}
