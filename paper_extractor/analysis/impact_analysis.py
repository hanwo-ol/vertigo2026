"""영향력 분석 — View/Download/CrossRef Citation.

dataviz 스킬 규칙(all-pairs 형태인 버블차트는 카테고리 3개까지만 CVD 검증
통과)에 따라 표본이 충분한 3개 그룹(Original Article/Case Report/Review
[Review+Review Article 통합])만 버블로 보여준다. 나머지 카테고리(Video,
Essay, Letter 등)는 각 1~3편뿐이라 평균 자체가 통계적으로 무의미하다.
"""
import matplotlib.pyplot as plt
import pandas as pd

from analysis.data import load_dataframes
from analysis.pillar2_keywords import BUCKETS, BUCKET_COLORS, paper_bucket_membership
from analysis.viz import CATEGORICAL, INK_SECONDARY, save_fig, style_axes

CATEGORY_GROUPS = {
    "Original Article": "Original Article",
    "Case Report": "Case Report",
    "Review": "Review",
    "Review Article": "Review",
}


def _bubble_chart(df: pd.DataFrame, group_col: str, color_map: dict, title: str, name: str) -> None:
    agg = df.groupby(group_col).agg(
        view=("view_count", "mean"),
        download=("download_count", "mean"),
        citation=("crossref_citation_count", "mean"),
        n=("paper_id", "count"),
    ).reset_index()

    fig, ax = plt.subplots(figsize=(9, 7))
    for _, row in agg.iterrows():
        color = color_map.get(row[group_col], CATEGORICAL[0])
        ax.scatter(row["view"], row["citation"], s=row["download"] * 8, color=color, alpha=0.75,
                   edgecolors="#fcfcfb", linewidths=2)
        ax.annotate(f"{row[group_col]}\n(n={row['n']})", (row["view"], row["citation"]),
                    textcoords="offset points", xytext=(0, 18), ha="center", fontsize=10, color="#0b0b0b")
    style_axes(ax)
    ax.set_xlabel("평균 View 수", color=INK_SECONDARY)
    ax.set_ylabel("평균 CrossRef 피인용 수", color=INK_SECONDARY)
    ax.set_title(title, color="#0b0b0b", fontsize=13, loc="left")
    ax.margins(x=0.25, y=0.3)
    save_fig(fig, name, subdir="impact")


def chart_impact_by_category(papers: pd.DataFrame) -> None:
    df = papers.copy()
    df["group"] = df["category"].map(CATEGORY_GROUPS)
    df = df.dropna(subset=["group"])
    colors = {"Original Article": CATEGORICAL[0], "Case Report": CATEGORICAL[1], "Review": CATEGORICAL[2]}
    _bubble_chart(df, "group", colors, "영향력 분석 — 논문 유형별 (원 크기 = 평균 Download 수)", "impact_by_category")


def chart_impact_by_theme(papers: pd.DataFrame, keywords: pd.DataFrame, paper_keywords: pd.DataFrame) -> None:
    membership = paper_bucket_membership(papers, keywords, paper_keywords)
    long_rows = []
    for bucket in BUCKETS:
        hit = membership[membership[bucket]]
        for _, row in papers[papers["paper_id"].isin(hit["paper_id"])].iterrows():
            long_rows.append({"group": bucket, "paper_id": row["paper_id"], "view_count": row["view_count"],
                               "download_count": row["download_count"], "crossref_citation_count": row["crossref_citation_count"]})
    df = pd.DataFrame(long_rows)
    if df.empty:
        return
    _bubble_chart(df, "group", BUCKET_COLORS, "영향력 분석 — 주제 테마별 (원 크기 = 평균 Download 수)", "impact_by_theme")


def summarize(papers: pd.DataFrame) -> str:
    df = papers.copy()
    df["group"] = df["category"].map(CATEGORY_GROUPS)
    df = df.dropna(subset=["group"])
    lines = ["=== 영향력 분석 요약 (View/Download/Citation, 논문 유형별) ==="]
    agg = df.groupby("group").agg(
        n=("paper_id", "count"), view=("view_count", "mean"),
        download=("download_count", "mean"), citation=("crossref_citation_count", "mean"),
    )
    agg["view_to_citation_per_1000"] = agg["citation"] / agg["view"] * 1000
    lines.append(agg.round(2).to_string())
    return "\n".join(lines)


if __name__ == "__main__":
    from pathlib import Path

    data = load_dataframes()
    chart_impact_by_category(data["papers"])
    chart_impact_by_theme(data["papers"], data["keywords"], data["paper_keywords"])
    summary = summarize(data["papers"])
    print(summary)
    Path("analysis/output/impact/impact_stats.txt").write_text(summary, encoding="utf-8")
