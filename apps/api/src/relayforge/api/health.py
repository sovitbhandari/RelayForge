from fastapi import APIRouter, Depends
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.orm import Session

from relayforge.config import Settings, get_settings
from relayforge.db import get_db
from relayforge.errors import AppError
from relayforge.rate_limit import get_redis
from relayforge.schemas import HealthResponse, ReadyResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/ready", response_model=ReadyResponse)
def ready(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> ReadyResponse:
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except Exception as exc:
        raise AppError("not_ready", "Database is unavailable.", 503) from exc
    try:
        get_redis(settings).ping()
        redis_status = "ok"
    except RedisError as exc:
        raise AppError("not_ready", "Redis is unavailable.", 503) from exc
    return ReadyResponse(status="ok", database=database, redis=redis_status)
