"""e-rvs.org current.php (호별 논문 목록) 파서.

plan §1 Track A Step 1: 논문 목록/카테고리/View·Download 수/저자명(원문)을 수집한다.
Keyword·Funding·ORCID는 이 페이지에서는 논문별로 매핑되지 않고(필터 사이드바에
집계된 형태로만 존재) view.php 상세 페이지에서만 신뢰성 있게 얻을 수 있으므로
article_parser의 몫으로 남겨둔다.
"""
import re

from bs4 import BeautifulSoup, Tag

_NUMBER_RE = re.compile(r"[\d,]+")


def _parse_int(text: str | None) -> int | None:
    if not text:
        return None
    m = _NUMBER_RE.search(text)
    if not m:
        return None
    return int(m.group(0).replace(",", ""))


def _extract_paper_id(href: str) -> int | None:
    m = re.search(r"number=(\d+)", href)
    return int(m.group(1)) if m else None


def _parse_article_data(ul: Tag) -> dict:
    out = {"view_count": None, "download_count": None, "erv_citation_count_raw": None}
    for li in ul.find_all("li"):
        span = li.find("span")
        count_text = span.get_text(strip=True) if span else None
        label = li.get_text(" ", strip=True)
        if count_text:
            label = label.replace(count_text, "", 1).strip()
        label_lower = label.lower()
        count = _parse_int(count_text)
        if label_lower.startswith("view"):
            out["view_count"] = count
        elif label_lower.startswith("download"):
            out["download_count"] = count
        elif label_lower.startswith("crossref"):
            out["erv_citation_count_raw"] = count
    return out


def _parse_brief(dl: Tag) -> dict:
    title_a = dl.select_one("dt a[href*='view.php']")
    title = title_a.get_text(strip=True) if title_a else None
    paper_id = _extract_paper_id(title_a["href"]) if title_a else None

    doi = None
    pub_info_raw = None
    authors_raw: list[str] = []

    authors_found = False
    for dd in dl.find_all("dd", recursive=False):
        classes = dd.get("class") or []
        if "doi" in classes:
            a = dd.find("a")
            doi_text = a.get_text(strip=True) if a else dd.get_text(strip=True)
            doi_text = doi_text.replace("DOI:", "").strip()
            # article_parser(citation_doi meta)와 저장 포맷을 맞추기 위해 접두 URL 제거
            doi = re.sub(r"^https?://doi\.org/", "", doi_text) or None
        elif dd.find("em"):
            pub_info_raw = dd.get_text(" ", strip=True)
        elif not authors_found and dd.get_text(strip=True):
            authors_raw = [n.strip() for n in dd.get_text(strip=True).split(",") if n.strip()]
            authors_found = True

    return {
        "paper_id": paper_id,
        "title": title,
        "doi": doi,
        "pub_info_raw": pub_info_raw,
        "authors_raw": authors_raw,
    }


def parse_issue_page(html: str, vol: int, no: int) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    contents = soup.find("div", class_="contents")
    if contents is None:
        return []

    articles = []
    current_category = None

    for child in contents.find_all("div", recursive=False):
        classes = child.get("class") or []
        if "articleItem" in classes:
            brief_dl = child.find("dl", class_="brief")
            if brief_dl is None:
                continue
            article = _parse_brief(brief_dl)
            if article["paper_id"] is None:
                continue
            article["category"] = current_category
            article["volume"] = vol
            article["issue"] = no
            data_ul = child.find("ul", class_="articleData")
            if data_ul is not None:
                article.update(_parse_article_data(data_ul))
            articles.append(article)
        else:
            text = child.get_text(strip=True)
            if text:
                current_category = text

    return articles
