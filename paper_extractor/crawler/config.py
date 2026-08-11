"""crawling_pipeline_plan.md §3-2 요청 프로토콜을 코드 상수로 옮긴 설정 모듈."""
import os
from pathlib import Path

BASE_URL = "https://www.e-rvs.org"
ISSUE_PATH = "/articles/current.php"
ARTICLE_PATH = "/journal/view.php"

# 2026-08-10 결정: 키워드 트렌드 분석(Pillar 2)의 표본 확보를 위해 5개년(vol.20-24)에서
# 10개년(vol.15-24, 2016-2025)으로 확장. vol15=2016 실측 확인됨.
DEFAULT_VOL_START = 15
DEFAULT_VOL_END = 24
DEFAULT_ISSUE_START = 1
DEFAULT_ISSUE_END = 4

# plan §3-2: 요청 간 지연 2-4초 랜덤 지터, 동시 연결 1
REQUEST_DELAY_MIN = 2.0
REQUEST_DELAY_MAX = 4.0

# plan §3-2: 재시도 정책 - 429/5xx exponential backoff, 최대 5회, 기본 대기 10s
MAX_RETRIES = 5
RETRY_BASE_DELAY = 10.0
RETRY_STATUS_CODES = {429, 500, 502, 503, 504}

REQUEST_TIMEOUT = 20  # seconds

CONTACT_EMAIL = os.environ.get("CRAWLER_CONTACT_EMAIL", "11015khw@gmail.com")
USER_AGENT = f"RVS-Bibliometric-Research/1.0 (academic, non-commercial; mailto:{CONTACT_EMAIL})"

# CrossRef REST API (Track C) - plan §3-3: mailto 파라미터로 polite pool 사용
CROSSREF_API_BASE = "https://api.crossref.org/works"
CROSSREF_DELAY_MIN = 0.5
CROSSREF_DELAY_MAX = 1.5

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_HTML_DIR = DATA_DIR / "raw_html"
PROCESSED_DIR = DATA_DIR / "processed"
DEFAULT_DB_PATH = DATA_DIR / "rvs.db"
SCHEMA_PATH = PROJECT_ROOT / "crawler" / "storage" / "schema.sql"
