"""Per-key limits in Valkey: RPM, chars/min, concurrency (F-007). 429 only; exhausted credits are 402 (R8)."""

import time

from redis.asyncio import Redis

from .auth import Principal
from .errors import ApiError
from .plans import plan_for


async def check(cache: Redis, p: Principal, characters: int) -> dict[str, str]:
    plan = plan_for(p.plan)
    window = int(time.time() // 60)
    reset = (window + 1) * 60
    rpm_key, chars_key = f"rl:rpm:{p.key_id}:{window}", f"rl:chars:{p.key_id}:{window}"
    pipe = cache.pipeline()
    pipe.incr(rpm_key)
    pipe.expire(rpm_key, 120)
    pipe.incrby(chars_key, characters)
    pipe.expire(chars_key, 120)
    used, _, chars, _ = await pipe.execute()
    retry_after = str(max(1, reset - int(time.time())))
    headers = {
        "X-RateLimit-Limit": str(plan.rpm),
        "X-RateLimit-Remaining": str(max(0, plan.rpm - int(used))),
        "X-RateLimit-Reset": str(reset),
    }
    if int(used) > plan.rpm:
        raise ApiError(
            429,
            "rate_limit_exceeded",
            "Requests per minute exceeded.",
            "rpm_exceeded",
            headers=headers | {"Retry-After": retry_after},
        )
    if int(chars) > plan.chars_per_min:
        raise ApiError(
            429,
            "rate_limit_exceeded",
            "Characters per minute exceeded.",
            "chars_per_minute_exceeded",
            headers=headers | {"Retry-After": retry_after},
        )
    return headers


class Concurrency:
    def __init__(self, cache: Redis, p: Principal) -> None:
        self.cache, self.key, self.limit = cache, f"rl:conc:{p.key_id}", plan_for(p.plan).concurrency

    async def __aenter__(self) -> None:
        n = await self.cache.incr(self.key)
        await self.cache.expire(self.key, 300)
        if n > self.limit:
            await self.cache.decr(self.key)
            raise ApiError(
                429,
                "rate_limit_exceeded",
                "Concurrency limit exceeded.",
                "concurrency_exceeded",
                headers={"Retry-After": "1"},
            )

    async def __aexit__(self, *exc: object) -> None:
        await self.cache.decr(self.key)
