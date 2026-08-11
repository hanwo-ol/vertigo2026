"""e-rvs.org view.php (논문 상세) 파서.

plan §1 Track A Step 2 + §5(참고문헌 구조화)의 핵심 발견 반영:
KAMJE 플랫폼은 <meta name="citation_reference" ...> 태그(Highwire 스타일)로
참고문헌을 이미 title/author/journal/volume/issue/pages/year 필드로 구조화해
제공한다. 자유텍스트(<ul class="reference">)를 정규식으로 쪼개는 것보다
이 meta 태그를 우선 신뢰 소스로 사용하고, DOI만 <ul class="reference"> 쪽의
링크에서 순서를 맞춰 보강한다.
"""
import re

from bs4 import BeautifulSoup, Tag

from crawler.parsers.issue_parser import _parse_article_data, _parse_int

_CORRESPONDING_RE = re.compile(r"Corresponding author:\s*(.*)", re.IGNORECASE)
_DEPARTMENT_RE = re.compile(r"^Department of ([^,]+),\s*(.*)$", re.IGNORECASE)


def _meta_content(soup: BeautifulSoup, name: str) -> str | None:
    tag = soup.find("meta", attrs={"name": name})
    return tag.get("content") if tag else None


def _meta_all(soup: BeautifulSoup, name: str) -> list[str]:
    return [t.get("content", "") for t in soup.find_all("meta", attrs={"name": name})]


def _parse_authors(writer_dd: Tag) -> list[dict]:
    authors: list[dict] = []
    current: dict | None = None
    order = 0
    for tag in writer_dd.find_all(["a", "sup"]):
        href = tag.get("href", "")
        if tag.name == "a" and "search_result.php" in href:
            if current:
                authors.append(current)
            order += 1
            current = {
                "order": order,
                "name": tag.get_text(strip=True),
                "orcid": None,
                "affil_index": None,
            }
        elif tag.name == "sup" and current is not None and current["affil_index"] is None:
            current["affil_index"] = tag.get_text(strip=True)
        elif tag.name == "a" and "orcid.org" in href and current is not None:
            current["orcid"] = href.strip()
    if current:
        authors.append(current)
    return authors


def _parse_authors_from_meta(soup: BeautifulSoup) -> list[dict]:
    # 구형 페이지 템플릿(2016년, vol.15 초반 확인): dd.writer에 저자명이
    # <a href=search_result.php>로 링크되지 않고 평문으로만 들어있어
    # _parse_authors가 0명을 반환한다. citation_author meta 태그(순서 보존)를
    # 폴백으로 쓴다 — 소속 인덱스(<sup>) 연결은 이 포맷에서 지원되지 않는다.
    authors = []
    for order, content in enumerate(_meta_all(soup, "citation_author"), start=1):
        name = content.strip()
        if not name:
            continue
        authors.append({"order": order, "name": name, "orcid": None, "affil_index": None})
    return authors


def _parse_affiliations(soup: BeautifulSoup) -> dict[str, str]:
    # 저자가 1명이거나 전원이 같은 소속 하나뿐인 논문은 사이트가 <sup> 번호를
    # 아예 안 붙인다(실측 확인: 전체 247편 중 132편, 53%가 이 형태!). 이 경우
    # 빈 문자열("")을 "번호 없는 단일 공용 소속" 키로 써서 보존한다 — 원래
    # 코드는 idx가 falsy면 통째로 버려서 과반 논문의 소속이 누락되고 있었다.
    affil_map: dict[str, str] = {}
    unindexed: list[str] = []
    for p in soup.find_all("p", class_="ai_aff"):
        sup = p.find("sup")
        idx = sup.get_text(strip=True) if sup else ""
        if sup:
            sup.extract()
        text = p.get_text(strip=True)
        if idx:
            affil_map[idx] = text
        elif text:
            unindexed.append(text)
    if len(unindexed) == 1:
        affil_map[""] = unindexed[0]
    return affil_map


def _parse_corresponding_name(soup: BeautifulSoup) -> str | None:
    dd = soup.find(lambda t: t.name == "dd" and "Corresponding author" in t.get_text())
    if not dd:
        return None
    m = _CORRESPONDING_RE.search(dd.get_text(" ", strip=True))
    if not m:
        return None
    rest = m.group(1).strip()
    # "NAME Department of ..." 형태이므로 첫 콤마/'Department' 이전까지를 이름으로 취급
    dept_split = re.split(r"\s+Department of|\s+Tel:|\s+E-mail:", rest)
    return dept_split[0].strip() if dept_split else rest


def _parse_keywords(soup: BeautifulSoup) -> list[str]:
    li = soup.select_one("div.abstractBrief li.metadata-entry_k")
    if not li:
        return []
    return [a.get_text(strip=True) for a in li.find_all("a")]


def _parse_abstract(soup: BeautifulSoup) -> str | None:
    # 구조화된 초록(Objectives/Methods/Results/Conclusions)은 <li>마다
    # <b>레이블</b><dd>본문</dd> 쌍으로 나뉘어 있으므로 전부 순회해 합친다.
    # 단순 초록(Case Report 등)은 <li><dd>본문</dd></li> 하나뿐이라도 동일하게 동작한다.
    container = soup.select_one("div.abstractBrief")
    if container is None:
        return None

    ul = container.select_one("ul")
    if ul is not None:
        parts = []
        for li in ul.find_all("li", recursive=False):
            if "metadata-entry_k" in (li.get("class") or []):
                continue
            dd = li.find("dd")
            if dd is None:
                continue
            text = dd.get_text(" ", strip=True)
            label = li.find("b")
            parts.append(f"{label.get_text(strip=True)}: {text}" if label else text)
        if parts:
            return "\n".join(parts)

    # 구형 페이지 템플릿(2016년, vol.15 초반 확인): 초록이 <ul><li><dd>가 아니라
    # <ul>(키워드만) 밖의 <p> 태그에 별도로 들어있다.
    p = container.find("p")
    if p is not None:
        text = p.get_text(" ", strip=True)
        return text or None

    return None


def _parse_funding_text(soup: BeautifulSoup) -> str | None:
    for h4 in soup.find_all("h4"):
        if re.search(r"ACKNOWLEDG|FUNDING", h4.get_text(strip=True), re.IGNORECASE):
            parts = []
            sib = h4.find_next_sibling()
            while sib is not None and sib.name != "h4":
                if sib.name == "dd":
                    text = sib.get_text(" ", strip=True)
                    if text:
                        parts.append(text)
                sib = sib.find_next_sibling()
            return " ".join(parts) or None
    return None


def _parse_reference_meta(content: str) -> dict:
    fields: dict[str, str] = {}
    authors: list[str] = []
    for piece in content.split(";"):
        piece = piece.strip()
        if not piece or "=" not in piece:
            continue
        key, _, value = piece.partition("=")
        key, value = key.strip(), value.strip()
        if key == "citation_author":
            authors.append(value)
        elif value:
            fields[key] = value

    cited_year = None
    date_val = fields.get("citation_date")
    if date_val:
        m = re.match(r"(\d{4})", date_val)
        if m:
            cited_year = int(m.group(1))

    return {
        "cited_title": fields.get("citation_title"),
        "cited_authors": "; ".join(authors) or None,
        "cited_journal": fields.get("citation_journal_title"),
        "cited_volume": fields.get("citation_volume"),
        "cited_issue": fields.get("citation_issue"),
        "cited_pages": fields.get("citation_pages"),
        "cited_year": cited_year,
    }


def _normalize_for_match(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def _guess_year(text: str) -> int | None:
    # "[cited 2023 ...]" 같은 접속일자가 실제 출판연도보다 먼저 매칭되지 않도록 잘라낸다
    head = re.split(r"\[cited", text, flags=re.IGNORECASE)[0]
    m = re.search(r"(19|20)\d{2}", head)
    return int(m.group(0)) if m else None


def _parse_references(soup: BeautifulSoup) -> list[dict]:
    """<meta citation_reference>와 <ul class="reference"> 목록을 제목 문자열로 정렬한다.

    두 목록은 순서는 같지만 개수가 다를 수 있다 — KAMJE 플랫폼은 저널 논문이 아닌
    참고문헌(웹사이트·소프트웨어 등 citation_journal_title이 없는 항목)에는
    citation_reference meta 태그를 생성하지 않는다. 이를 단순히 index로 zip하면
    누락 지점 이후 모든 DOI가 한 칸씩 밀려 엉뚱한 문헌에 붙는 문제가 있었다
    (plan §7 QA에서 실측 발견, paper_id=910 등). 제목 부분 문자열 매칭으로
    각 meta 항목이 대응하는 <li>를 찾아 DOI를 연결하고, meta가 없는 <li>는
    최소 정보(원문 텍스트·DOI·연도 추정치)로 보존한다.
    """
    li_items = []
    for order, li in enumerate(soup.select("ul.reference li"), start=1):
        span = li.find("span")
        text = span.get_text(" ", strip=True) if span else li.get_text(" ", strip=True)
        doi_a = li.find("a", href=re.compile(r"^https?://doi\.org/"))
        li_items.append({
            "order": order,
            "text": text,
            "norm_text": _normalize_for_match(text),
            "doi": doi_a["href"] if doi_a else None,
            "matched": False,
        })

    references = []
    for content in _meta_all(soup, "citation_reference"):
        ref = _parse_reference_meta(content)
        snippet = _normalize_for_match((ref.get("cited_title") or "")[:40])
        match = None
        if snippet:
            for li in li_items:
                if not li["matched"] and snippet in li["norm_text"]:
                    match = li
                    break
        if match:
            match["matched"] = True
            ref["ref_order"] = match["order"]
            ref["cited_doi"] = match["doi"]
        else:
            ref["ref_order"] = None
            ref["cited_doi"] = None
        references.append(ref)

    for li in li_items:
        if li["matched"]:
            continue
        references.append({
            "ref_order": li["order"],
            "cited_title": None,
            "cited_authors": None,
            "cited_journal": None,
            "cited_volume": None,
            "cited_issue": None,
            "cited_pages": None,
            "cited_year": _guess_year(li["text"]),
            "cited_doi": li["doi"],
            "cited_raw_text": li["text"],
        })

    references.sort(key=lambda r: (r["ref_order"] is None, r["ref_order"]))
    return references


def parse_article_page(html: str, paper_id: int) -> dict:
    soup = BeautifulSoup(html, "lxml")

    category_span = soup.select_one("span.category")
    category = category_span.get_text(strip=True) if category_span else None

    title_span = soup.select_one("span.tit")
    title = title_span.get_text(strip=True) if title_span else _meta_content(soup, "citation_title")
    title_ko_span = soup.select_one("span.tit_ko")
    title_ko = title_ko_span.get_text(strip=True) if title_ko_span else None

    doi = _meta_content(soup, "citation_doi")
    volume = _parse_int(_meta_content(soup, "citation_volume"))
    issue = _parse_int(_meta_content(soup, "citation_issue"))
    firstpage = _meta_content(soup, "citation_firstpage")
    lastpage = _meta_content(soup, "citation_lastpage")

    pub_date_raw = _meta_content(soup, "citation_publication_date")
    pub_year = pub_month = None
    if pub_date_raw:
        parts = pub_date_raw.split("/")
        if parts and parts[0].isdigit():
            candidate = int(parts[0])
            if 1990 <= candidate <= 2035:
                pub_year = candidate
        if len(parts) > 1 and parts[1].isdigit():
            pub_month = int(parts[1])

    if pub_year is None and volume is not None:
        # 초기(2016년, vol.15) 논문 일부는 citation_publication_date meta가
        # 원본 사이트에서부터 비어있거나(""), 유닉스 타임스탬프 문자열(예:
        # "1465916401")이 그대로 들어가 있어 위 파싱이 실패한다(plan §7 QA
        # 방식으로 실측 확인). RVS는 volume=연도-2001로 1:1 대응하므로
        # (vol15=2016, vol20=2021, vol24=2025 확인됨) 이를 폴백으로 쓴다.
        pub_year = volume + 2001

    abstract = _parse_abstract(soup)
    keywords = _parse_keywords(soup)
    funding_text_raw = _parse_funding_text(soup)

    writer_dds = soup.find_all("dd", class_="writer")
    authors = _parse_authors(writer_dds[-1]) if writer_dds else []
    if not authors:
        authors = _parse_authors_from_meta(soup)
    affil_map = _parse_affiliations(soup)
    corresponding_name = _parse_corresponding_name(soup)

    for author in authors:
        # 저자 1명이 <sup>로 여러 소속(예: "1,2")을 가리킬 수 있으므로, 세미콜론으로
        # 뭉쳐서 하나의 문자열로 만들지 않고 <p class="ai_aff"> 항목 단위로 원자적으로
        # 보존한다 — 기관 정규화(§QA 후속 논의)가 소속 하나하나에 대해 이뤄져야 하기 때문.
        affiliations = []
        indices = author["affil_index"].split(",") if author["affil_index"] else [""]
        for idx in indices:
            idx = idx.strip()
            text = affil_map.get(idx)
            if not text and not idx and len(affil_map) == 1:
                # 저자의 <sup>가 비어 있고 소속도 하나뿐이면, 그 소속 자체의 인덱스
                # 표기(숫자/문자/부재)와 무관하게 유일한 소속을 적용한다(실측 확인:
                # 일부 페이지는 <sup>a</sup> 같은 문자 인덱스를 쓰기도 함).
                text = next(iter(affil_map.values()))
            if not text:
                continue
            m = _DEPARTMENT_RE.match(text.strip())
            affiliations.append({
                "raw_text": text,
                "department_raw": m.group(1).strip() if m else None,
            })
        author["affiliations"] = affiliations
        author["is_corresponding"] = bool(
            corresponding_name and corresponding_name.lower() == author["name"].lower()
        )

    counts = {"view_count": None, "download_count": None, "erv_citation_count_raw": None}
    data_ul = soup.find("ul", class_="articleData")
    if data_ul is not None:
        counts.update(_parse_article_data(data_ul))

    references = _parse_references(soup)

    return {
        "paper_id": paper_id,
        "doi": doi,
        "title": title,
        "title_ko": title_ko,
        "category": category,
        "abstract": abstract,
        "volume": volume,
        "issue": issue,
        "pub_year": pub_year,
        "pub_month": pub_month,
        "pub_date_raw": pub_date_raw,
        "firstpage": firstpage,
        "lastpage": lastpage,
        "view_count": counts["view_count"],
        "download_count": counts["download_count"],
        "erv_citation_count_raw": counts["erv_citation_count_raw"],
        "authors": authors,
        "keywords": keywords,
        "funding_text_raw": funding_text_raw,
        "references": references,
    }
