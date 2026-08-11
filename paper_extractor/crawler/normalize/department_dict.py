"""plan §2 정규화 사전: 전공과(department) 통일 — Pillar 3(§5-1) 선행 작업.

실제 수집된 department_raw 전수 검토 결과(2026-08-10, 247편 최종, 10개년
확장 및 소속 파싱 버그 수정 후 재검증):
  1. "Otolaryngology"/"Otorhinolaryngology"(이비인후과)의 동의어·풀네임·오탈자
     변형이 다수 있었다("Otorhinolayngology" 오탈자 포함) — 어원 차이·"-Head
     and/& Neck Surgery" 접미어·오탈자를 모두 흡수해 하나로 정규화한다.
  2. "Neurology and Biomedical Research Institute"/"...and Brain Research
     Institute" 같은 항목은 실제로는 "신경과"인데, 소속 원문에서
     "Department of X and Y," 패턴을 department_raw 추출 정규식이 통째로
     잡아버린 것이다(institution_dict.py의 부설연구소 문제와 동일한 원인) —
     부설기관 접미어를 제거하면 순수 전공과만 남는다.
"""
import re

_TRAILING_INSTITUTE_RE = re.compile(r"\s+and\s+[^,]*\bInstitute\b.*$", re.IGNORECASE)

# "Otolaryngology"/"Otorhinolaryngology" 계열(오탈자·"-Head and/& Neck Surgery"
# 접미어 포함)을 폭넓게 잡아내는 정규식 기반 매칭 — 향후 미확인 변형에도 견고하다.
_ENT_RE = re.compile(r"oto(?:rhino)?la?r?yn?golog", re.IGNORECASE)

DEPARTMENT_ALIASES: dict[str, str] = {}


def normalize_department(department_raw: str | None) -> str | None:
    if not department_raw:
        return None
    text = re.sub(r"\s+", " ", department_raw).strip()
    text = text.replace("&", "and")
    text = _TRAILING_INSTITUTE_RE.sub("", text).strip()
    if _ENT_RE.search(text):
        return "Otorhinolaryngology"
    return DEPARTMENT_ALIASES.get(text.lower(), text)
