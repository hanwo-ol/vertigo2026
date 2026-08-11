"""키워드 지형도 — 방향 A: PubMed MeSH(Medical Subject Headings) 앵커링.

사람이 만든 10개 카테고리 대신, 국제 표준 온톨로지에 키워드를 매핑해 그
트리 번호(예: C09.218....)로 상위-하위 관계를 얻는다. NCBI E-utils(esearch/
esummary, db=mesh)를 키 없이 무료로 쓴다(초당 3회 제한 — 호출 사이 0.4초씩
쉰다).

**매칭 신뢰도**: `esearch`의 automatic term mapping은 MeSH 용어가 아니어도
텍스트 유사도로 느슨하게 매칭될 수 있어(오탐 위험), `term[MeSH Terms]`로
필드를 강제해 "진짜 MeSH descriptor/entry term과 일치하는 경우만" 확정
매칭으로 인정한다. 이렇게 해도 의미가 아니라 표기가 일치하는 경우는 걸러지지
않는다 — 예: "Head"는 이 논문 문맥에서는 저정보 파편(§keyword_dictionary.py
참고)이지만 MeSH에는 해부학 용어 "Head"(A01)가 실제로 존재해 매칭된다.
자동 매칭은 표기 일치를 보장할 뿐 문맥적 의미 일치까지 보장하지 않는다는
한계를 그대로 안고 간다.
"""
import json
import time
from pathlib import Path

import requests

from analysis.data import DEFAULT_DB_PATH
from crawler.normalize.keyword_dict import is_junk_keyword

CACHE_PATH = Path(__file__).resolve().parent / "output" / "keyword_taxonomy" / "mesh_cache.json"
CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
ESUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
SLEEP_SEC = 0.4

MESH_TOP_LEVEL = {
    "A": "해부학(Anatomy)", "B": "생물(Organisms)", "C": "질환(Diseases)",
    "D": "화학물질·약물(Chemicals and Drugs)", "E": "분석·진단·치료 기법(Techniques and Equipment)",
    "F": "정신의학·심리학(Psychiatry and Psychology)", "G": "생물학적 현상(Phenomena and Processes)",
    "H": "학문분야(Disciplines and Occupations)", "I": "인문사회(Anthropology, Education, Sociology)",
    "J": "기술·산업(Technology and Food and Beverages)", "K": "인문학(Humanities)",
    "L": "정보과학(Information Science)", "M": "인구집단(Named Groups)", "N": "보건의료(Health Care)",
    "V": "출판유형 등(Publication Characteristics)", "Z": "지리(Geographic Locations)",
}


def _load_cache() -> dict:
    if CACHE_PATH.exists():
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    return {}


def _save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")


def _get_all_keywords(db_path=DEFAULT_DB_PATH) -> list[str]:
    import sqlite3
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("SELECT DISTINCT keyword_normalized FROM keywords")
    rows = [r[0] for r in cur.fetchall()]
    con.close()
    return sorted(kw for kw in rows if kw and not is_junk_keyword(kw))


def query_mesh(term: str) -> dict:
    """term[MeSH Terms]로 필드를 강제해, 진짜 MeSH 용어와 일치할 때만 매칭으로 인정한다."""
    r = requests.get(ESEARCH_URL, params={"db": "mesh", "term": f"{term}[MeSH Terms]", "retmode": "json"},
                      timeout=20)
    r.raise_for_status()
    idlist = r.json().get("esearchresult", {}).get("idlist", [])
    if not idlist:
        return {"matched": False}
    time.sleep(SLEEP_SEC)

    uid = idlist[0]
    rec = _fetch_esummary(uid)
    treenums = [link.get("treenum") for link in rec.get("ds_idxlinks", []) if link.get("treenum")]
    mesh_terms = rec.get("ds_meshterms", [])
    return {
        "matched": True,
        "uid": uid,
        "canonical_name": mesh_terms[0] if mesh_terms else None,
        "meshui": rec.get("ds_meshui"),
        "treenums": treenums,
        "year_introduced": rec.get("ds_yearintroduced"),
    }


def _fetch_esummary(uid: str) -> dict:
    r = requests.get(ESUMMARY_URL, params={"db": "mesh", "id": uid, "retmode": "json"}, timeout=20)
    r.raise_for_status()
    return r.json().get("result", {}).get(uid, {})


def backfill_year_introduced() -> dict:
    """이미 매칭된 항목의 uid를 재사용해 esummary만 다시 불러 ds_yearintroduced를
    채운다 — esearch(용어 매칭)는 다시 안 해도 되므로 절반만 호출한다."""
    cache = _load_cache()
    todo = [(kw, v) for kw, v in cache.items() if v.get("matched") and "year_introduced" not in v]
    for i, (kw, v) in enumerate(todo, 1):
        try:
            rec = _fetch_esummary(v["uid"])
            v["year_introduced"] = rec.get("ds_yearintroduced")
        except requests.RequestException as e:
            v["year_introduced"] = None
            v["year_introduced_error"] = str(e)
        time.sleep(SLEEP_SEC)
        if i % 25 == 0:
            _save_cache(cache)
            print(f"{i}/{len(todo)} backfilled", flush=True)
    _save_cache(cache)
    return cache


def fetch_all(force: bool = False) -> dict:
    keywords = _get_all_keywords()
    cache = {} if force else _load_cache()
    total = len(keywords)
    for i, kw in enumerate(keywords, 1):
        if kw in cache:
            continue
        try:
            result = query_mesh(kw)
        except requests.RequestException as e:
            result = {"matched": False, "error": str(e)}
        cache[kw] = result
        time.sleep(SLEEP_SEC)
        if i % 25 == 0:
            _save_cache(cache)
            print(f"{i}/{total} done", flush=True)
    _save_cache(cache)
    return cache


if __name__ == "__main__":
    cache = fetch_all()
    matched = sum(1 for v in cache.values() if v.get("matched"))
    print(f"총 {len(cache)}개 중 {matched}개 MeSH 확정 매칭 ({matched/len(cache)*100:.1f}%)")
