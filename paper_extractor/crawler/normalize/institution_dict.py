"""plan §2 정규화 사전: 기관명 통일 (§QA 후속 논의에서 확정된 기준 적용).

정규화 기준 (사용자 확정, 2026-08-10):
  1. 같은 대학 산하의 "Hospital"과 "College/School of Medicine"이 한 소속 문자열에
     같이 나열되면 대학 단위 1개 기관으로 통합한다.
     예: "Chungnam National University Hospital, Chungnam National University
         College of Medicine" → "Chungnam National University"
  2. 같은 대학의 서로 다른 캠퍼스/분원 병원(예: Pusan National University Hospital
     [부산 본원] vs Pusan National University Yangsan Hospital [양산캠퍼스])은
     물리적으로 다른 기관이므로 분리 유지한다.
     예: "Pusan National University Yangsan Hospital" → "Pusan National University Yangsan"

설계: 소속 원문 하나(<p class="ai_aff"> 한 항목)에서 "부모 기관" 하나를 뽑아내는
것을 목표로 한다. Department/Center/Institute/Program 같은 하위 조직 단위는
같은 소속 안에 대학·병원급 기관이 함께 있으면 잡음으로 버리고, 그런 상위 기관이
전혀 없을 때만(예: 독립 클리닉, 독립 연구소) 그 자체를 기관으로 인정한다 —
그렇지 않으면 "Research Institute of Medical Science" 같은 대학 산하 부설
연구소가 대학 자체와 별개의 네트워크 노드로 잡혀 Pillar 3 분석을 왜곡한다.

실제 수집된 149종 소속 원문(2026-08-10, vol.20-24)을 전수 검토해 규칙을
구성했다. 국제 공동연구 중 한 소속 문자열에 서로 무관한 기관 여러 개가
콤마로 나열되는 극히 드문 경우(예: 스페인/호주 다기관 공동 프로그램)는
첫 번째로 발견되는 대학/병원급 기관만 채택하고 나머지는 버린다 — 완벽한
개체명 인식이 아니라 실측 데이터 기준 실용적 규칙이므로, plan §7 QA 방식대로
샘플 대조가 필요하다.
"""
import re

_DEPT_PREFIX_RE = re.compile(r"^(Department|Division) of [^,]+,\s*(.*)$", re.IGNORECASE)

# "X University"(한국식, University가 뒤에 옴) 또는 "University of X"(서구식,
# University 뒤에 소속 고유명이 옴)를 모두 인식한다. "University of X Y Z" 형태는
# 세그먼트 끝까지 통째로 잡은 뒤(예: "Hue University of Medicine and Pharmacy"가
# 잘리지 않도록), 뒤에 붙는 "Hospital"/"College of Medicine" 같은 조직 유형
# 접미어는 별도로 _strip_org_type_suffix가 제거한다.
_UNIVERSITY_RE = re.compile(
    r"^(.*?\bUniversity\b(?:\s+of\s+.+)?)", re.IGNORECASE
)
_GENERIC_UNIVERSITY_RE = re.compile(r"^(the\s+)?university$", re.IGNORECASE)

_HOSPITAL_CLINIC_RE = re.compile(r"\b(Hospital|Clinic|Medical Center|Medical Centre)\b", re.IGNORECASE)
_OTHER_ORG_RE = re.compile(
    r"\b(Institute|Center|Centre|Program|Programme|School|Faculty|Trust|Foundation|Laboratory)\b",
    re.IGNORECASE,
)

_ORG_TYPE_SUFFIX_RE = re.compile(
    r"\s+(Hospital|Medical Center|Medical Centre|College of Medicine|School of Medicine|"
    r"Medical School)\s*$",
    re.IGNORECASE,
)

# 같은 대학 산하 여러 캠퍼스/분원 병원을 구분하는 한정어(기준 2). 이 단어가
# 소속 문자열에 등장하면 대학명 뒤에 붙여 별개 기관으로 유지한다.
_CAMPUS_QUALIFIERS = [
    "Yangsan", "Bundang", "Wonju", "Dongsan", "Ansan", "Anam",
    "Chilgok", "Changwon", "Gangdong", "Yongin", "Bucheon", "Nowon",
]

# 대학명이 병원 브랜드명에 직접 드러나지 않는 잘 알려진 브랜드 병원.
# raw 소속 문자열에 아래 키(대소문자 무시, 부분일치)가 있으면 최우선으로 치환한다.
KNOWN_BRAND_HOSPITALS: dict[str, str] = {
    "gangnam severance hospital": "Yonsei University Gangnam Severance",
    "yongin severance hospital": "Yonsei University Yongin Severance",
    "severance hospital": "Yonsei University Severance",
    "asan medical center": "University of Ulsan Asan",
    "samsung medical center": "Sungkyunkwan University Samsung",
    "samsung seoul hospital": "Sungkyunkwan University Samsung",
    # "Nowon Eulji Medical Center"/"Nowon Eulji University Medical Center" 등 표기가
    # 논문마다 달라 규칙 기반 조합(_extract_single)이 매번 다른 결과를 냈다
    # (실측: "Eulji University Nowon Eulji", "Nowon Eulji University" 등 중복 생성).
    "nowon eulji": "Eulji University Nowon",
}

# 2000년대 로마자 표기법 개정 전/후 표기가 혼용되는 대학명(10년치 수집 중
# 실측 확인: "Chonbuk"/"Jeonbuk"이 같은 대학을 가리키는데 다른 논문에서
# 다르게 표기됨) 및 단순 철자 변형. 부분일치로 치환 후 나머지 규칙을 적용한다.
SPELLING_ALIASES: dict[str, str] = {
    "chonbuk national university": "Jeonbuk National University",
    "gacheon university": "Gachon University",
    "kyunghee university": "Kyung Hee University",
    "daegu catholic university": "Catholic University of Daegu",
    "catholic university of korea st. vincent": "The Catholic University of Korea St. Vincent's",
}

# 소속 원문에 기관을 특정할 만한 단서가 전혀 없는 경우(원문 자체가 소속기관명
# 없이 "부서, 도시, 국가"만 표기됨 — plan §7 QA 방식으로 실측 확인, 예:
# paper_id=758) — 억지로 도시명을 기관명처럼 반환하지 않도록 제외한다.
NO_INSTITUTION_RAW: set[str] = {
    "Department of Otolaryngology-Head and Neck Surgery, Daejeon, Korea",
}

# 자동 규칙으로 걸러지지 않는 개별 소속 원문에 대한 예외 처리(정확히 일치할 때만
# 적용). 같은 "Hallym University College of Medicine, Chuncheon"이지만 실제로는
# 서로 다른 부속병원(춘천 본원/동탄/안양)을 가리키는 경우가 대표적이다.
RAW_TEXT_OVERRIDES: dict[str, str] = {
    "Department of Otolaryngology-Head and Neck Surgery, Hallym University Dongtan Sacred Heart Hospital, Hallym University College of Medicine, Hwaseong, Korea":
        "Hallym University Dongtan",
    "Department of Otorhinolaryngology-Head and Neck Surgery, Hallym University Sacred Heart Hospital, Hallym University College of Medicine, Anyang, Korea":
        "Hallym University Anyang",
    "Department of Neurology, Nowon Eulji Medical Center, Eulji University School of Medicine, Seoul, Korea":
        "Eulji University Nowon",
    "Department of Neurology, NYU Langone Health, New York, NY, USA":
        "NYU Langone Health",
}


def _strip_dept_prefix(text: str) -> str:
    m = _DEPT_PREFIX_RE.match(text)
    return m.group(2) if m else text


def _strip_org_type_suffix(segment: str) -> str:
    return _ORG_TYPE_SUFFIX_RE.sub("", segment).strip()


def _fix_leading_article(name: str) -> str:
    if name.lower().startswith("the "):
        return "The " + name[4:]
    return name


def _university_match(segment: str) -> str | None:
    m = _UNIVERSITY_RE.match(segment)
    if not m:
        return None
    candidate = _strip_org_type_suffix(m.group(1).strip())
    if _GENERIC_UNIVERSITY_RE.match(candidate):
        return None  # "University"/"the University" 단독은 식별력이 없어 버린다
    return candidate


def _append_campus_qualifier(base: str, full_text: str) -> str:
    if any(q.lower() in base.lower() for q in _CAMPUS_QUALIFIERS):
        return base
    for qualifier in _CAMPUS_QUALIFIERS:
        if re.search(rf"\b{qualifier}\b", full_text, re.IGNORECASE):
            return f"{base} {qualifier}"
    return base


def _apply_spelling_aliases(text: str) -> str:
    for key, canonical in SPELLING_ALIASES.items():
        if key in text.lower():
            idx = text.lower().index(key)
            text = text[:idx] + canonical + text[idx + len(key):]
    return text


def _extract_single(affiliation_raw: str) -> str:
    text = re.sub(r"\s+", " ", affiliation_raw).strip()

    if text in RAW_TEXT_OVERRIDES:
        return RAW_TEXT_OVERRIDES[text]

    text = _apply_spelling_aliases(text)

    for key, canonical in KNOWN_BRAND_HOSPITALS.items():
        if key in text.lower():
            return canonical

    body = _strip_dept_prefix(text)
    segments = [s.strip() for s in body.split(",") if s.strip()]

    university_candidates = [c for c in (_university_match(s) for s in segments) if c]
    hospital_candidates = [s for s in segments if _HOSPITAL_CLINIC_RE.search(s) and not _university_match(s)]
    other_candidates = [
        s for s in segments
        if _OTHER_ORG_RE.search(s) and not _university_match(s) and s not in hospital_candidates
    ]

    if university_candidates:
        base = university_candidates[0]
        # 대학명과 별개로 식별력 있는 병원 브랜드가 같이 쓰였으면 붙인다
        # (예: "Incheon St. Mary's Hospital" + "the Catholic University of Korea").
        for hosp in hospital_candidates:
            cleaned = _strip_org_type_suffix(hosp)
            if cleaned and cleaned.lower() not in base.lower():
                base = f"{base} {cleaned}"
                break
        return _append_campus_qualifier(base, text)

    if hospital_candidates:
        # 관례상 뒤쪽(마지막) 세그먼트가 상위 기관인 경우가 많다(구체→일반 순서)
        chosen = hospital_candidates[-1]
        return _strip_org_type_suffix(chosen) or chosen

    if other_candidates:
        return other_candidates[-1]

    return body if segments else text


def extract_institutions(affiliation_raw: str | None) -> list[str]:
    """소속 원문 하나(<p class="ai_aff"> 한 항목)에서 정규화된 기관명을 뽑는다.

    대부분 1개짜리 리스트를 반환한다(부모 기관 하나로 수렴시키는 것이 설계
    의도). 입력이 비어 있으면 빈 리스트를 반환한다.
    """
    if not affiliation_raw:
        return []
    text = re.sub(r"\s+", " ", affiliation_raw).strip()
    if text in NO_INSTITUTION_RAW:
        return []
    result = _fix_leading_article(_extract_single(affiliation_raw))
    return [result] if result else []


def normalize_institution(affiliation_raw: str | None) -> str | None:
    """단일 대표값이 필요한 하위호환 헬퍼."""
    names = extract_institutions(affiliation_raw)
    return names[0] if names else None
