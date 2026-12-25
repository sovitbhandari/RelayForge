from redis import Redis
from redis.exceptions import RedisError

from relayforge.config import Settings
from relayforge.errors import AppError


def get_redis(settings: Settings) -> Redis:  # type: ignore[type-arg]
    return Redis.from_url(settings.redis_url, decode_responses=True)


def enforce_connector_rate_limit(settings: Settings, organization_id: str) -> None:
    try:
        client = get_redis(settings)
        key = f"rl:connector:{organization_id}"
        current = client.incr(key)
        if current == 1:
            client.expire(key, settings.connector_rate_window_seconds)
        if current > settings.connector_rate_limit:
            raise AppError("rate_limited", "Too many connector requests. Try again later.", 429)
    except AppError:
        raise
    except RedisError as exc:
        raise AppError("dependency_unavailable", "Rate limiting is unavailable.", 503) from exc


def enforce_login_rate_limit(settings: Settings, identifier: str) -> None:
    try:
        client = get_redis(settings)
        key = f"rl:login:{identifier}"
        current = client.incr(key)
        if current == 1:
            client.expire(key, settings.login_rate_window_seconds)
        if current > settings.login_rate_limit:
            raise AppError("rate_limited", "Too many authentication attempts. Try again later.", 429)
    except AppError:
        raise
    except RedisError as exc:
        raise AppError("dependency_unavailable", "Rate limiting is unavailable.", 503) from exc
