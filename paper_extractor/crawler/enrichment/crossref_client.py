"""plan §1 Track C / §3-3: CrossRef REST API 연계.

DOI가 확보된 논문에 한해, ORCID·피인용 수·Funder 정보처럼 CrossRef가 더
정형화된 형태로 제공하는 값을 보강한다. mailto 파라미터로 polite pool을
사용해 우선순위 높은 처리 큐에 배정되도록 한다.
"""
import logging

import requests

from crawler import config
from crawler.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class CrossrefClient:
    def __init__(self, contact_email: str = config.CONTACT_EMAIL):
        self.contact_email = contact_email
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": config.USER_AGENT})
        self._rate_limiter = RateLimiter(config.CROSSREF_DELAY_MIN, config.CROSSREF_DELAY_MAX)

    def get_work(self, doi: str) -> dict | None:
        doi = doi.strip()
        if doi.startswith("http"):
            doi = doi.split("doi.org/")[-1]

        url = f"{config.CROSSREF_API_BASE}/{doi}"
        self._rate_limiter.wait()
        try:
            resp = self._session.get(
                url, params={"mailto": self.contact_email}, timeout=config.REQUEST_TIMEOUT
            )
        except requests.RequestException as exc:
            logger.warning("crossref request failed for %s: %s", doi, exc)
            return None

        if resp.status_code == 404:
            return None
        if resp.status_code != 200:
            logger.warning("crossref returned %d for %s", resp.status_code, doi)
            return None

        message = resp.json().get("message", {})
        return self._parse_work(message)

    @staticmethod
    def _parse_work(message: dict) -> dict:
        authors = []
        for a in message.get("author", []):
            authors.append(
                {
                    "given": a.get("given"),
                    "family": a.get("family"),
                    "orcid": a.get("ORCID"),
                }
            )

        funders = []
        for f in message.get("funder", []):
            funders.append(
                {
                    "name": f.get("name"),
                    "awards": f.get("award", []),
                    "doi": f.get("DOI"),
                }
            )

        return {
            "crossref_citation_count": message.get("is-referenced-by-count"),
            "title": (message.get("title") or [None])[0],
            "authors": authors,
            "funders": funders,
        }
