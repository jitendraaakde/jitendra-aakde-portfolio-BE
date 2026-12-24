import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

MINUTE = 60
DAY = 24 * 60 * MINUTE
MAX_VISITORS = 5000


def client_ip(request: Request) -> str:
    # The hosting proxy sets this header; without a proxy, use the connection itself.
    return request.headers.get("x-real-ip") or (request.client.host if request.client else "unknown")


def rate_limit(*limits: tuple[int, int]):
    """
    Dependency that limits each visitor to `count` requests per `seconds`, for every
    (count, seconds) pair. Counts are kept in memory, so each server instance has its own.
    """
    window = max(seconds for _, seconds in limits)
    visits: dict[str, deque] = defaultdict(deque)

    async def check(request: Request):
        now = time.monotonic()
        if len(visits) > MAX_VISITORS:
            for ip in [ip for ip, times in visits.items() if not times or now - times[-1] > window]:
                del visits[ip]

        times = visits[client_ip(request)]
        while times and now - times[0] > window:
            times.popleft()
        for count, seconds in limits:
            if sum(now - t < seconds for t in times) >= count:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please try again later.",
                )
        times.append(now)

    return check
