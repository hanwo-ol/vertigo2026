"""mesh_mapping.py가 캐시해 둔 PubMed MeSH 매칭 결과를 정리해 문서로 만든다.

세 가지를 확인한다:
  1. 매칭률 — 476개 중 몇 개가 진짜 MeSH descriptor/entry term과 일치했는가.
  2. 동의어 군집 — 서로 다른 저자 키워드가 같은 MeSH canonical name으로
     모이는 경우(§keyword_dictionary_review에서 지적된 neuritis/neuronitis
     계열 문제를 국제 표준 온톨로지가 독립적으로 확인해 주는지).
  3. 상위 트리 분포 — C(질환)/E(진단·치료기법)/A(해부) 등 MeSH 최상위
     카테고리별 분포, 그리고 Y(한정어/Qualifier) 매칭은 별도로 뗀다 — Y는
     "질환명"이 아니라 "치료/진단/역학" 같은 한정어 어휘라 내용 카테고리와
     섞으면 왜곡된다.
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

from analysis.keyword_dictionary import build_dictionary
from analysis.mesh_mapping import CACHE_PATH, MESH_TOP_LEVEL

OUTPUT_DIR = Path(__file__).resolve().parent / "output" / "keyword_taxonomy"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_cache() -> dict:
    return json.loads(CACHE_PATH.read_text(encoding="utf-8"))


def synonym_clusters(cache: dict) -> dict[str, list[str]]:
    by_canonical: dict[str, list[str]] = defaultdict(list)
    for kw, v in cache.items():
        if v.get("matched"):
            by_canonical[v["canonical_name"]].append(kw)
    return {k: v for k, v in by_canonical.items() if len(v) > 1}


def branch_distribution(cache: dict) -> tuple[Counter, Counter]:
    """(내용 카테고리 분포, Y 한정어 매칭 목록)."""
    content_branches = Counter()
    qualifier_hits = Counter()
    for kw, v in cache.items():
        if not v.get("matched"):
            continue
        trees = v.get("treenums") or []
        branches = {t[0] for t in trees}
        if branches == {"Y"}:
            qualifier_hits[v["canonical_name"]] += 1
        else:
            for b in branches - {"Y"}:
                content_branches[b] += 1
    return content_branches, qualifier_hits


def generate_markdown() -> str:
    cache = load_cache()
    matched = {k: v for k, v in cache.items() if v.get("matched")}
    total = len(cache)
    n_matched = len(matched)

    clusters = synonym_clusters(cache)
    content_branches, qualifier_hits = branch_distribution(cache)

    manual_entries = {kw: cat for kw, _, cat in build_dictionary()}

    lines = []
    lines.append("# 키워드 사전 — MeSH(국제 표준 온톨로지) 대조")
    lines.append("")
    lines.append(
        f"476개 고유 키워드를 PubMed MeSH(Medical Subject Headings)에 대조했다. "
        f"`term[MeSH Terms]`로 필드를 강제해 진짜 MeSH descriptor/entry term과 정확히 일치하는 "
        f"경우만 확정 매칭으로 인정했고, 그 결과 **{n_matched}/{total}개({n_matched/total*100:.1f}%)**가 매칭됐다."
    )
    lines.append("")
    lines.append(
        "**주의**: 매칭은 표기가 일치한다는 뜻이지 문맥적 의미가 일치한다는 보장은 아니다. 예를 들어 "
        "\"Head\"는 이 저널에서는 저정보 파편(§keyword_dictionary.md의 \"일반어\" 카테고리)이지만, "
        "MeSH에는 해부학 용어 \"Head\"가 실제로 존재해 매칭됐다 — 아래 통계는 이 한계를 안고 읽어야 한다."
    )
    lines.append("")

    lines.append("## 1. MeSH가 확인해 준 동의어/이형태 군집")
    lines.append("")
    lines.append(
        f"서로 다른 저자 키워드 {sum(len(v) for v in clusters.values())}개가 같은 MeSH 표준 용어 "
        f"{len(clusters)}개로 모였다. 우리가 수작업 정규화 단계(`keyword_dict.py`)에서 이미 병합한 것도 "
        "있지만, 임상적으로 모호하다고 판단해 남겨둔 것들 중 일부를 MeSH가 독립적으로 같은 개념이라고 "
        "확인해 준다."
    )
    lines.append("")
    interesting = sorted(clusters.items(), key=lambda x: -len(x[1]))
    for canon, kws in interesting:
        flag = ""
        if canon == "Vertigo" and "Dizziness" in kws:
            flag = " — ⚠️ MeSH는 \"Dizziness\"를 \"Vertigo\"의 하위 용어로 보지만, 이 저널은 두 개념을 " \
                   "명확히 구분해 쓴다(Vertigo 52회·Dizziness 37회 각각 최다빈출) — MeSH를 기계적으로 " \
                   "따르면 안 되는 대표 사례."
        lines.append(f"- **{canon}**: {', '.join(kws)}{flag}")
    lines.append("")

    lines.append("## 2. MeSH 한정어(Qualifier, Y분류)로만 매칭된 키워드")
    lines.append("")
    lines.append(
        "다음은 질환명·해부·기법 같은 내용 카테고리가 아니라, MeSH의 한정어(Y분류 — /diagnosis, "
        "/therapy, /epidemiology 같은 하위 표목 어휘) 개념으로만 매칭됐다. 흥미롭게도 이 목록은 "
        "`keyword_dictionary.md`에서 수작업으로 \"일반어(저정보)\" 또는 \"연구방법론\"으로 분류했던 "
        "항목들과 상당 부분 겹친다 — 독립적인 방법(국제 표준 온톨로지)이 같은 결론에 도달한 셈이다."
    )
    lines.append("")
    for canon, n in qualifier_hits.most_common():
        canon_clean = " ".join(canon.split())
        matching_kws = [kw for kw, v in matched.items() if v["canonical_name"] == canon]
        manual_cats = {manual_entries.get(kw, "?") for kw in matching_kws}
        lines.append(f"- {canon_clean} ← {', '.join(matching_kws)} (수작업 분류: {', '.join(manual_cats)})")
    lines.append("")

    lines.append("## 3. MeSH 최상위 카테고리 분포 (한정어 제외)")
    lines.append("")
    lines.append("| MeSH 최상위 | 의미 | 키워드 수 |")
    lines.append("|---|---|---|")
    for branch, n in content_branches.most_common():
        lines.append(f"| {branch} | {MESH_TOP_LEVEL.get(branch, '?')} | {n} |")
    lines.append("")
    lines.append(
        "C(질환)가 압도적 1위인 것은 예상대로다. 다만 한 키워드가 여러 트리 번호(=여러 상위 카테고리)에 "
        "동시에 속하는 경우가 있어(예: \"Acoustic neuroma\"는 C04·C09·C10 세 곳에 모두 속함) 위 합계는 "
        "고유 키워드 수(335)보다 크다 — MeSH 자체가 순수 계층구조가 아니라 다중 부모를 허용하는 다축 "
        "분류 체계이기 때문이다."
    )
    lines.append("")

    lines.append("## 4. 결론 — 수작업 분류와 비교했을 때")
    lines.append("")
    lines.append(
        "MeSH 앵커링은 두 가지를 명확히 보여줬다. 첫째, neuritis/neuronitis 계열처럼 표기만 다르고 "
        "실질적으로 같은 개념인 경우를 국제 표준이 독립적으로 확인해 줘서 수작업 병합의 신뢰도를 "
        "높여준다. 둘째, 다만 온톨로지를 기계적으로 따르면 안 되는 경우도 있다 — Vertigo/Dizziness처럼 "
        "MeSH의 계층이 이 분야의 최신 임상 관행과 어긋나는 지점은 사람이 판단해야 한다. 결국 MeSH는 "
        "\"참고 축\"으로 쓰되, 최종 판단은 도메인 지식과 병행해야 한다는 것이 이번 대조의 결론이다."
    )

    return "\n".join(lines)


if __name__ == "__main__":
    md = generate_markdown()
    (OUTPUT_DIR / "keyword_dictionary_mesh.md").write_text(md, encoding="utf-8")
    print(f"wrote {len(md)} chars")
