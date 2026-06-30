import logging
import time
from typing import Any

from fastapi import Request, Response, status
from redis import Redis
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.config import settings

logger = logging.getLogger("rate_limiter")


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Custom high-performance Redis Rate Limiting Middleware with graceful memory-based fallback."""

    def __init__(
        self,
        app: Any,
        requests_per_minute: int = 100,
    ) -> None:
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.redis_client: Redis | None = None
        self._local_cache: dict[
            str, list[float]
        ] = {}  # Memory fallback when Redis is offline

        # Safely attempt to initialize Redis connection
        try:
            self.redis_client = Redis.from_url(
                settings.REDIS_URL, socket_connect_timeout=1
            )
            self.redis_client.ping()
            logger.info("Rate limiter successfully connected to Redis cluster.")
        except Exception as e:
            logger.warning(
                f"Rate limiter Redis connection offline, falling back to in-memory rate limiting: {e}"
            )
            self.redis_client = None

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Skip rate limiting for testing or health checks
        if settings.ENVIRONMENT == "testing" or request.url.path == "/health":
            return await call_next(request)

        # Identify client by IP (or user credentials if available)
        client_ip = request.client.host if request.client else "unknown"
        rate_key = f"rate_limit:{client_ip}"

        is_allowed = True
        now = time.time()

        if self.redis_client:
            try:
                # Use a performant atomic sliding window transaction in Redis
                pipe = self.redis_client.pipeline()
                pipe.zadd(rate_key, {str(now): now})
                pipe.zremrangebyscore(rate_key, 0, now - 60)
                pipe.zcard(rate_key)
                pipe.expire(rate_key, 60)
                _, _, request_count, _ = pipe.execute()  # type: ignore[no-untyped-call]

                if request_count > self.requests_per_minute:
                    is_allowed = False
            except Exception as e:
                logger.error(
                    f"Redis rate check failed: {e}. Falling back to local cache."
                )
                is_allowed = self._check_in_memory(client_ip, now)
        else:
            is_allowed = self._check_in_memory(client_ip, now)

        if not is_allowed:
            return Response(
                content="Too Many Requests. Rate limit exceeded.",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                media_type="text/plain",
            )

        return await call_next(request)

    def _check_in_memory(self, identifier: str, now: float) -> bool:
        """Fallback in-memory sliding window check."""
        timestamps = self._local_cache.get(identifier, [])
        # Filter timestamps outside of the 1-minute window
        timestamps = [
            t for timestamps in [timestamps] for t in timestamps if t > now - 60
        ]
        timestamps.append(now)
        self._local_cache[identifier] = timestamps

        return len(timestamps) <= self.requests_per_minute
