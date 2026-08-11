"""crawling_pipeline_plan.md §3-2: 요청 간 지연(2-4초 랜덤 지터), 동시 연결 1을 구현."""
import random
import time


class RateLimiter:
    def __init__(self, delay_min: float, delay_max: float):
        self.delay_min = delay_min
        self.delay_max = delay_max
        self._last_request_at: float | None = None

    def wait(self) -> None:
        if self._last_request_at is None:
            self._last_request_at = time.monotonic()
            return
        delay = random.uniform(self.delay_min, self.delay_max)
        elapsed = time.monotonic() - self._last_request_at
        remaining = delay - elapsed
        if remaining > 0:
            time.sleep(remaining)
        self._last_request_at = time.monotonic()
