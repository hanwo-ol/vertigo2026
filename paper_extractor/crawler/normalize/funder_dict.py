"""plan §2 정규화 사전 + §5-3(연구비-피인용 상관분석) 입력 준비.

ACKNOWLEDGMENTS 절 자유텍스트에서 연구비 지원기관·과제번호를 최대한
추출하되, 이는 어디까지나 폴백(fallback)이다. plan §1 Track C 원칙대로
CrossRef API의 funder.name(Funder Registry 기반)이 확보되면 그 값을
1차 소스로 우선 사용해야 한다.

실제 수집된 26종 펀더명(2026-08-10, vol.20-24) 검토 결과 반영:
  - "Ministry of Science, ICT and Future Planning"(옛 명칭) / "Ministry of
    Science and ICT"(2017년 개편 후 명칭) / "Korea government (MSIP)"(옛 약칭)
    / "Korea government (MSIT)"(현 약칭)는 모두 같은 정부부처를 가리키므로
    하나의 정규화된 이름으로 통합한다.
  - "Ministry of SMEs and Startups"가 KNOWN_FUNDER_PATTERNS에 빠져 있어
    해당 문장 전체가 funder 이름으로 잘못 들어간 사례(paper_id=926)를 확인,
    패턴을 추가해 교정했다.
"""
import re

# 자주 등장하는 연구비 지원기관명 패턴 (자유텍스트에서 우선 탐지)
KNOWN_FUNDER_PATTERNS: list[str] = [
    r"National Research Foundation of Korea",
    r"Korea Health Industry Development Institute",
    r"Ministry of (?:Science|Health|Education|SMEs)[^.(),]*",
    r"Small and Medium Business Administration",
    r"Korea government \(MSIT\)",
    r"Korea government \(MSIP\)",
]

# 정부부처 개편 등으로 명칭이 바뀐 경우를 하나의 정규화된 이름으로 통합.
# key는 소문자·부분일치 기준.
FUNDER_ALIASES: dict[str, str] = {
    "ministry of science, ict and future planning": "Ministry of Science and ICT (Korea)",
    "ministry of science and ict": "Ministry of Science and ICT (Korea)",
    "korea government (msip)": "Ministry of Science and ICT (Korea)",
    "korea government (msit)": "Ministry of Science and ICT (Korea)",
}

FUNDER_TYPE_RULES: list[tuple[str, str]] = [
    (r"national research foundation|ministry of|government|nrf", "국가연구비"),
    (r"foundation", "학술재단"),
    (r"hospital|university|college", "대학내부연구비"),
]

_GRANT_NUMBER_RE = re.compile(r"\(([A-Za-z0-9][A-Za-z0-9\-\.]*\d[A-Za-z0-9\-\.]*)\)")
_FUNDING_SIGNAL_RE = re.compile(r"support|fund|grant|sponsor", re.IGNORECASE)


def normalize_funder(funder_name_raw: str | None) -> str | None:
    if not funder_name_raw:
        return None
    cleaned = re.sub(r"\s+", " ", funder_name_raw).strip()
    lowered = cleaned.lower()
    for key, canonical in FUNDER_ALIASES.items():
        if key in lowered:
            return canonical
    return cleaned


def classify_funder_type(funder_name_raw: str | None) -> str:
    if not funder_name_raw:
        return "기타"
    lowered = funder_name_raw.lower()
    for pattern, funder_type in FUNDER_TYPE_RULES:
        if re.search(pattern, lowered):
            return funder_type
    return "기타"


def extract_funders_from_text(funding_text_raw: str | None) -> list[dict]:
    """ACKNOWLEDGMENTS 자유텍스트에서 (funder_name_raw, grant_number) 후보를 뽑아낸다.

    CrossRef funder 정보가 없는 논문에 대한 폴백 용도. 정확도가 완벽하지
    않으므로 plan §7 QA 단계에서 샘플 대조 검증이 필요하다.
    """
    if not funding_text_raw:
        return []

    grant_numbers = _GRANT_NUMBER_RE.findall(funding_text_raw)

    matched_names = []
    for pattern in KNOWN_FUNDER_PATTERNS:
        m = re.search(pattern, funding_text_raw, re.IGNORECASE)
        if m:
            name = m.group(0).strip()
            # "...Ministry of SMEs and Startups in 2020" 처럼 연도가 딸려와
            # 같은 기관이 별개 funder로 중복 생성되는 것을 방지
            name = re.sub(r"\s+in\s+\d{4}$", "", name, flags=re.IGNORECASE)
            matched_names.append(name)

    if not matched_names:
        if not (grant_numbers or _FUNDING_SIGNAL_RE.search(funding_text_raw)):
            # "저자들이 피험자에게 감사드린다" 류의 일반 사사(謝辭)는 연구비
            # 지원 신호(supported/funded/grant 등)나 과제번호가 전혀 없으므로
            # funders 테이블을 오염시키지 않도록 건너뛴다.
            return []
        # 신호는 있지만 알려진 기관 패턴은 못 찾은 경우, 원문 전체를 하나의
        # funder 버킷으로 보존해 수작업 정규화 대상으로 남긴다.
        matched_names = [funding_text_raw.strip()[:200]]

    if not grant_numbers:
        return [{"funder_name_raw": name, "grant_number": None} for name in matched_names]

    # 이름/과제번호를 신뢰성 있게 1:1로 짝짓기 어려우므로, 첫 번째 이름에
    # 모든 과제번호를 연결하고 나머지 이름은 과제번호 없이 기록한다.
    results = [{"funder_name_raw": matched_names[0], "grant_number": g} for g in grant_numbers]
    for name in matched_names[1:]:
        results.append({"funder_name_raw": name, "grant_number": None})
    return results
