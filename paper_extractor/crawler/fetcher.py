"""crawling_pipeline_plan.md §3-2: 재시도(backoff) + 로컬 HTML 캐싱을 갖춘 요청 래퍼.

파서 로직을 고칠 때마다 서버에 재요청하지 않도록, 성공적으로 받은 HTML은
캐시 파일에 저장하고 이후 호출은 캐시를 우선 사용한다.
"""
import logging
import time
from dataclasses import dataclass
from pathlib import Path

import requests

from crawler import config
from crawler.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


@dataclass
class FetchResult:
    url: str
    text: str
    status_code: int
    elapsed_ms: int
    attempts: int
    from_cache: bool


class Fetcher:
    def __init__(
        self,
        cache_dir: Path = config.RAW_HTML_DIR,
        delay_min: float = config.REQUEST_DELAY_MIN,
        delay_max: float = config.REQUEST_DELAY_MAX,
        max_retries: int = config.MAX_RETRIES,
        use_cache: bool = True,
    ):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.max_retries = max_retries
        self.use_cache = use_cache
        self._rate_limiter = RateLimiter(delay_min, delay_max)
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": config.USER_AGENT})

    def _cache_path(self, cache_key: str) -> Path:
        safe_key = cache_key.replace("/", "_").replace("?", "_").replace("&", "_")
        return self.cache_dir / f"{safe_key}.html"

    def fetch(self, url: str, cache_key: str) -> FetchResult:
        cache_path = self._cache_path(cache_key)
        if self.use_cache and cache_path.exists():
            return FetchResult(
                url=url,
                text=cache_path.read_text(encoding="utf-8"),
                status_code=200,
                elapsed_ms=0,
                attempts=0,
                from_cache=True,
            )

        attempt = 0
        last_exc: Exception | None = None
        while attempt < self.max_retries:
            attempt += 1
            self._rate_limiter.wait()
            start = time.monotonic()
            try:
                resp = self._session.get(url, timeout=config.REQUEST_TIMEOUT)
            except requests.RequestException as exc:
                last_exc = exc
                logger.warning("fetch failed (attempt %d/%d) %s: %s", attempt, self.max_retries, url, exc)
                time.sleep(config.RETRY_BASE_DELAY * attempt)
                continue

            elapsed_ms = int((time.monotonic() - start) * 1000)

            if resp.status_code in config.RETRY_STATUS_CODES:
                logger.warning(
                    "fetch got status %d (attempt %d/%d) %s", resp.status_code, attempt, self.max_retries, url
                )
                time.sleep(config.RETRY_BASE_DELAY * attempt)
                continue

            # e-rvs.org의 HTTP 응답 헤더는 charset을 선언하지 않아(Content-Type: text/html)
            # requests가 RFC 2616 기본값인 ISO-8859-1로 잘못 추정한다. 페이지 HTML의
            # <meta charset="utf-8"> 선언(실측 확인됨)이 실제 인코딩이므로 강제 지정한다.
            if "charset" not in resp.headers.get("Content-Type", "").lower():
                resp.encoding = "utf-8"
            text = resp.text

            if resp.status_code == 200 and self.use_cache:
                cache_path.write_text(text, encoding="utf-8")

            return FetchResult(
                url=url,
                text=text,
                status_code=resp.status_code,
                elapsed_ms=elapsed_ms,
                attempts=attempt,
                from_cache=False,
            )

        raise RuntimeError(f"fetch exhausted retries for {url}: {last_exc}")
