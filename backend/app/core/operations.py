"""Request IDs, minimal operational logs and per-process IP rate limits."""
from collections import deque
import logging
from threading import Lock
from time import monotonic
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger('genai.requests')


def configure_logging():
    parent = logging.getLogger('genai')
    if not parent.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s %(message)s'))
        parent.addHandler(handler)
    parent.setLevel(logging.INFO)
    parent.propagate = False


class RateLimiter:
    def __init__(self):
        self._lock = Lock()
        self._events: dict[tuple[str, str], deque[float]] = {}

    def clear(self):
        with self._lock:
            self._events.clear()

    def accept(self, bucket: str, ip: str, limit: int, now: float | None = None) -> bool:
        now = monotonic() if now is None else now
        key = (bucket, ip)
        with self._lock:
            events = self._events.setdefault(key, deque())
            while events and events[0] <= now - 60:
                events.popleft()
            if len(events) >= limit:
                return False
            events.append(now)
            # Bound memory for long-lived services under many source IPs.
            if len(self._events) > 10000:
                self._events = {item: values for item, values in self._events.items()
                                if values and values[-1] > now - 60}
            return True


rate_limiter = RateLimiter()


def limit_for(path: str) -> tuple[str, int] | None:
    if path in {'/api/v1/auth/login', '/api/v1/auth/register', '/api/v1/auth/change-password'}:
        return 'auth', 120
    if path.startswith('/api/v1/week6/'):
        return 'week6', 120
    if path.startswith('/api/v1/workbook/questions/') and path.endswith('/events'):
        return 'workbook-events', 120
    return None


async def observe_request(request: Request, call_next):
    started = monotonic()
    request_id = uuid4().hex
    rule = limit_for(request.url.path)
    ip = request.client.host if request.client else 'unknown'
    if rule and not rate_limiter.accept(rule[0], ip, rule[1]):
        response = JSONResponse(status_code=429, content={'detail': {
            'code': 'rate_limited', 'message': 'Quá nhiều yêu cầu. Vui lòng thử lại sau.'}},
            headers={'Retry-After': '60'})
    else:
        try:
            response = await call_next(request)
        except Exception:
            logger.exception('request_failed request_id=%s path=%s', request_id, request.scope.get('route'))
            raise
    response.headers['X-Request-ID'] = request_id
    route = request.scope.get('route')
    route_name = getattr(route, 'path', 'unknown')
    logger.log(logging.ERROR if response.status_code >= 500 else logging.INFO,
               'request_complete request_id=%s route=%s status=%d duration_ms=%d',
               request_id, route_name, response.status_code, int((monotonic() - started) * 1000))
    return response
