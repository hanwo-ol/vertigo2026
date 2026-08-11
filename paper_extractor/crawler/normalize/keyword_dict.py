"""plan §2 정규화 사전: 키워드 동의어 통합 (Pillar 2 / §5-2 동시출현 분석 입력).

10개년(2016 H2–2026 H1, 247편) 전수 수집 후 실제 등장한 494종 키워드
전수 검토(2026-08-11)를 바탕으로 사전을 구성했다. 다섯 종류의 문제를
구분해서 다룬다:
  1. 표기 변형(대소문자·하이픈·단복수·발음기호/아포스트로피) — 자동으로
     안전하게 병합 가능. 발음기호·아포스트로피는 유니코드 변형이 너무
     다양해(Menière/Meniere, ʼ/’/') 개별 나열 대신 _fold()로 접거서 비교한다.
  2. 원저널 데이터 자체의 오탈자(예: "PLabyrinth", "Vestibualr disease") —
     해당 논문 제목·문맥으로 원래 의미를 확인한 뒤 교정 매핑.
  3. 진짜 동의어/약어(BPPV 등) — 실제 데이터에는 약어 표기가 발견되지 않았지만
     향후 수집 확장 시를 대비해 시드로 유지.
  4. **원본 사이트 자체의 메타데이터 오류**: paper_id=894의 키워드 목록 첫
     항목이 실제로는 "Keywords"라는 라벨 텍스트다(직접 원문 HTML 확인,
     크롤러 버그 아님 — <a term=Keywords>Keywords</a>가 실제로 사이트에
     그렇게 박혀 있다). 집계용 사전이므로 JUNK_KEYWORDS로 걸러낸다(DB의
     keyword_raw 원본 값 자체는 그대로 보존 — 원문 그대로 남겨두는 게
     맞고, 집계 시에만 제외한다).
  5. **일반어 단독 키워드**: "Age", "Position", "Risk", "Factors",
     "Criteria", "Head", "Injury", "Behavior", "Compensation", "Sleep",
     "Diagnosis" 등은 원문 HTML을 직접 대조한 결과 크롤러가 쪼갠 게 아니라
     원저널 사이트가 실제로 그렇게 개별 키워드로 등록해 둔 것이다(예:
     paper_id=827은 "Head"와 "Injury"가 각각 독립된 <a> 태그). 억지로
     합치거나 버리지 않고 있는 그대로 두되, 사전 문서에서는 "일반어"
     카테고리로 따로 분류해 정보량이 낮다는 걸 명시한다.

임상적으로 모호한 경우(예: "Migraine" vs "Migraine disorders", "Vestibular
neuritis" vs "Vestibular neuronitis")는 함부로 병합하지 않고 그대로 둔다 —
서로 다른 개념일 수 있어 자동 판단이 위험하다고 판단.
"""
import re
import unicodedata

KEYWORD_MAP: dict[str, str] = {
    # 표기 변형 — 발음기호·아포스트로피는 _fold()가 접어주므로 여기엔 접힌
    # 형태(악센트 제거·아포스트로피 통일) 기준으로 등록한다.
    "meniere disease": "Meniere disease",
    "meniere's disease": "Meniere disease",
    "vestibular disease": "Vestibular diseases",
    "vestibular diseases": "Vestibular diseases",
    "vestibular disorder": "Vestibular diseases",
    "vestibualr disease": "Vestibular diseases",  # 원저널 오탈자
    "vestibulo-ocular reflex": "Vestibulo-ocular reflex",
    "vestibuloocular reflex": "Vestibulo-ocular reflex",
    "vestibular ocular reflex": "Vestibulo-ocular reflex",
    "reflex vestibulo-ocular": "Vestibulo-ocular reflex",
    "postural balance": "Postural balance",
    "posture balance": "Postural balance",
    "brain stem": "Brainstem",
    "brainstem": "Brainstem",
    "vestibular function test": "Vestibular function tests",
    "vestibular function tests": "Vestibular function tests",
    "postural orthostatic tachycardia syndrome": "Postural orthostatic tachycardia syndrome",
    "postural tachycardia syndrome": "Postural orthostatic tachycardia syndrome",
    "ramsay hunt syndrome": "Ramsay Hunt syndrome",
    "ramsay-hunt syndrome": "Ramsay Hunt syndrome",
    "caloric test": "Caloric tests",
    "caloric tests": "Caloric tests",
    "semicircular canal": "Semicircular canals",
    "semicircular canals": "Semicircular canals",
    "vestibular evoked myogenic potential": "Vestibular evoked myogenic potentials",
    "vestibular evoked myogenic potentials": "Vestibular evoked myogenic potentials",
    "vestibular-evoked myogenic potential": "Vestibular evoked myogenic potentials",
    "mobile application": "Mobile applications",
    "mobile applications": "Mobile applications",
    "traumatic brain injury": "Traumatic brain injury",
    "traumatic brain injuries": "Traumatic brain injury",
    "vestibular nucleus": "Vestibular nuclei",
    "vestibular nuclei": "Vestibular nuclei",
    "nystagmus, pathological": "Nystagmus, Pathologic",
    "nystagmus, pathologic": "Nystagmus, Pathologic",
    "pursuit smooth": "Smooth pursuit",
    "smooth pursuit": "Smooth pursuit",
    "hemiseesaw nystagmus": "Hemi-seesaw nystagmus",
    "hemi-seesaw nystagmus": "Hemi-seesaw nystagmus",
    "wernicke's encephalopathy": "Wernicke encephalopathy",
    "wernicke encephalopathy": "Wernicke encephalopathy",

    # 원저널 데이터 오탈자 교정 (해당 논문 문맥으로 확인, plan §7 QA 방식)
    # paper_id=969 "sudden sensorineural hearing loss" 논문에 "Sudden hearing loss"와
    # "Sudden"이 중복 등록되어 있어 후자를 전자로 흡수
    "sudden": "Sudden hearing loss",
    "sudden hearing loss": "Sudden hearing loss",
    "hearing loss, sudden": "Sudden hearing loss",
    # paper_id=1003 제목이 "...in pneumolabyrinth..."인데 키워드만 "PLabyrinth"로 오기
    "plabyrinth": "Pneumolabyrinth",

    # 약어 시드 (실제 데이터엔 미발견, 향후 수집 대비)
    "bppv": "Benign paroxysmal positional vertigo",
    "benign paroxysmal positional vertigo": "Benign paroxysmal positional vertigo",
    "pppd": "Persistent postural-perceptual dizziness",
    "persistent postural-perceptual dizziness": "Persistent postural-perceptual dizziness",
    "vestibular migraine": "Vestibular migraine",
    "vestibular neuritis": "Vestibular neuritis",
    "artificial intelligence": "Artificial intelligence",
    "ai": "Artificial intelligence",
    "machine learning": "Machine learning",
    "deep learning": "Deep learning",
    "virtual reality": "Virtual reality",
    "vr": "Virtual reality",
}

# 원저널 사이트 자체의 메타데이터 오류(§ 파일 docstring 4번) — 집계용
# 사전에서만 제외하고 DB의 keyword_raw 원본은 그대로 보존한다.
JUNK_KEYWORDS = {"keywords"}


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _fold(text: str) -> str:
    """발음기호(Menière→Meniere)와 아포스트로피 변형(ʼ’'→')을 표준형으로 접는다."""
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_only = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"[ʼ’`]", "'", ascii_only)


def normalize_keyword(keyword_raw: str | None) -> str | None:
    if not keyword_raw:
        return None
    cleaned = _clean(keyword_raw)
    folded_lower = _fold(cleaned).lower()
    return KEYWORD_MAP.get(folded_lower, cleaned)


def is_junk_keyword(keyword_normalized: str | None) -> bool:
    if not keyword_normalized:
        return False
    return _fold(keyword_normalized).lower() in JUNK_KEYWORDS
