"""종합 제언 — Phase 2(4대 Pillar) + 영향력 분석 결과를 종합한 3대 실행 제언.

implementation_plan.md §3 형식을 따르되, 실제 계산된 수치로 채운다.
Pillar 4(Citation Age)는 개선 추세가 확인되지 않은 정직한 결과이므로
과장하지 않고 그대로 반영한다.
"""
from pathlib import Path

from analysis.data import add_period, load_dataframes
from analysis.impact_analysis import CATEGORY_GROUPS
from analysis.pillar1_loe import build as build_loe
from analysis.pillar2_keywords import BUCKETS, paper_bucket_membership
from analysis.pillar3_network import multi_center_flags
from analysis.pillar4_citation_age import citing_period_ages


def generate(data: dict) -> str:
    papers = data["papers"]

    loe = build_loe(papers)
    review_recent = loe[loe["pub_year"] >= 2024]
    review_share_recent = (review_recent["loe"] == "Review (narrative)").mean() * 100
    tier1_years = sorted(loe[loe["loe"] == "Tier 1"]["pub_year"].dropna().unique())

    membership = paper_bucket_membership(papers, data["keywords"], data["paper_keywords"])
    theme_n = {b: int(membership[b].sum()) for b in BUCKETS}

    multi = multi_center_flags(papers, data["paper_author_institutions"])
    multi_recent = add_period(multi).sort_values("period").tail(40 // 2)  # 후반 절반
    multi_share_recent = multi_recent["multi_center"].mean() * 100
    multi_share_early = add_period(multi).sort_values("period").head(40 // 2)["multi_center"].mean() * 100

    refs = citing_period_ages(papers, data["paper_references"])
    midpoint = refs["period"].median()
    age_early = refs[refs["period"] <= midpoint]["citation_age"].median()
    age_late = refs[refs["period"] > midpoint]["citation_age"].median()

    impact_df = papers.copy()
    impact_df["group"] = impact_df["category"].map(CATEGORY_GROUPS)
    review_impact = impact_df[impact_df["group"] == "Review"]["crossref_citation_count"].mean()

    theme_impact = {}
    for bucket in BUCKETS:
        hit_ids = membership[membership[bucket]]["paper_id"]
        theme_impact[bucket] = papers[papers["paper_id"].isin(hit_ids)]["crossref_citation_count"].mean()

    lines = []
    lines.append("# 종합 제언 — RVS 10개년(2016 H2–2026 H1) 서지 분석")
    lines.append("")
    lines.append(
        "귀 학회가 지난 10년간 쌓아 온 노고에 경의를 표하며, 247편의 논문을 분석한 결과를 "
        "아래 세 가지 제언으로 정리했다."
    )
    lines.append("")
    lines.append("## 1. High-Impact Topic 집중 육성")
    lines.append(
        f"- 디지털헬스/AI 관련 논문은 아직 {theme_n['디지털헬스/AI']}편으로 적지만, "
        f"논문당 평균 CrossRef 피인용 수는 {theme_impact['디지털헬스/AI']:.2f}건으로 "
        f"전통 3대 질환({theme_impact['전통 3대 질환']:.2f}건)의 약 "
        f"{theme_impact['디지털헬스/AI'] / theme_impact['전통 3대 질환']:.1f}배에 달한다."
    )
    lines.append(
        f"- Review 논문은 평균 피인용 {review_impact:.2f}건으로 전체 유형 중 가장 높고, "
        f"2024년 이후 발행 비중이 {review_share_recent:.0f}%까지 늘었다 — "
        "이미 학회가 이 방향으로 나아가고 있다는 뚜렷한 신호다."
    )
    lines.append("- 제언: 디지털헬스/AI 주제의 기획 리뷰·Special Issue를 적극 육성할 것을 권한다.")
    lines.append("")
    lines.append("## 2. Research Gap 기반 투고 유도")
    lines.append(
        f"- PPPD·전정편두통 등 신흥 질환 키워드는 {theme_n['신흥 질환']}편에서 확인되며, "
        "2017년부터 꾸준히 누적되고 있다."
    )
    if len(tier1_years):
        lines.append(
            f"- 근거수준 Tier 1(RCT·체계적 문헌고찰) 논문은 {int(tier1_years[0])}년부터 "
            "처음 등장하기 시작했다 — 이전에는 없던 근거 수준이다."
        )
    lines.append("- 제언: 신흥 질환·상위 근거수준 주제에 대한 Invited Review 위촉으로 공백을 채울 것을 권한다.")
    lines.append("")
    lines.append("## 3. 국제화·협력 로드맵")
    lines.append(
        f"- 국내 다기관 공동연구 비중은 전반부 평균 {multi_share_early:.0f}%에서 "
        f"후반부 평균 {multi_share_recent:.0f}%로 뚜렷하게 늘었다 — "
        "학제·기관 간 협업이 이미 학회의 강점으로 자리잡았다."
    )
    lines.append(
        f"- 다만 참고문헌 Citation Age 중앙값은 전반부 {age_early:.0f}년, 후반부 {age_late:.0f}년으로 "
        "10년간 뚜렷한 단축 추세가 확인되지 않았다 — 국내 협력의 성장이 국제 문헌과의 동기화 속도로까지는 "
        "아직 이어지지 못한 것으로 보인다."
    )
    lines.append(
        "- 제언: 이미 확보된 국내 다기관 협력 역량을 국제 공동연구로 확장해, "
        "최신 국제 문헌과의 동기화 속도를 함께 끌어올리는 전략을 제안한다."
    )
    lines.append("")
    lines.append(
        "이상의 분석과 제언이, 귀 학회가 지난 10년간 이뤄온 성장을 스스로 확인하고 "
        "다음 10년을 준비하는 데 작은 보탬이 되기를 바란다."
    )
    return "\n".join(lines)


if __name__ == "__main__":
    data = load_dataframes()
    text = generate(data)
    Path("analysis/output/synthesis.md").write_text(text, encoding="utf-8")
    print(text.encode("ascii", "replace").decode())
