"""Pillar 1 — 증거수준(LOE) 진화.

분류 규칙 근거(실측, 2026-08-10): Review/Review Article 카테고리 64편 중
"systematic review"/"meta-analysis" 키워드가 명시된 것은 1편뿐이었다 —
즉 RVS의 "Review" 카테고리는 대부분 체계적 문헌고찰이 아니라 서술적
(narrative) 리뷰다. 이를 그대로 Tier 1(체계적 문헌고찰·메타분석과 동급)로
묶으면 실제로는 없는 근거 수준을 있는 것처럼 왜곡하게 되므로, 서술적
리뷰는 원저 연구의 LOE 티어(Tier 1~3, 순서형/ordinal)와 분리된
"Review(서술적)" 범주로 별도 추적한다.

Tier는 순서(ordinal) 변수이므로 dataviz 스킬의 규칙대로 임의의 카테고리형
색이 아니라 파란색 단일 색상 램프(연함→진함)로 인코딩한다.
"""
import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from analysis.data import add_period, load_dataframes
from analysis.viz import BASELINE, INK_SECONDARY, SEQUENTIAL_BLUE, save_fig, style_axes

EXCLUDED_CATEGORIES = {"Essay", "Corrigendum", "Retraction"}
REVIEW_CATEGORIES = {"Review", "Review Article"}

_SYSTEMATIC_RE = re.compile(r"systematic review|meta-analysis", re.IGNORECASE)
_RANDOMIZED_RE = re.compile(r"randomi[sz]ed", re.IGNORECASE)
_TIER2_DESIGN_RE = re.compile(r"prospective|retrospective|cohort|cross-sectional", re.IGNORECASE)

TIER_ORDER = ["Tier 3", "Tier 2", "Tier 1"]  # 쌓는 순서: 아래(옅음)→위(짙음)
TIER_COLORS = {
    "Tier 3": SEQUENTIAL_BLUE[200],
    "Tier 2": SEQUENTIAL_BLUE[400],
    "Tier 1": SEQUENTIAL_BLUE[650],
}


def classify_loe(category: str | None, abstract: str | None) -> str | None:
    if category in EXCLUDED_CATEGORIES:
        return None
    abstract = abstract or ""
    if category in REVIEW_CATEGORIES:
        return "Tier 1" if _SYSTEMATIC_RE.search(abstract) else "Review (narrative)"
    if category == "Original Article":
        if _RANDOMIZED_RE.search(abstract):
            return "Tier 1"
        return "Tier 2"  # 명시적 설계 키워드가 없어도 원저 연구는 기본 Tier 2
    # Case Report, Video, Video Report, Letter to the editor, Brief Communication
    return "Tier 3"


def build(papers: pd.DataFrame) -> pd.DataFrame:
    df = papers.copy()
    df["loe"] = [classify_loe(c, a) for c, a in zip(df["category"], df["abstract"])]
    return df


def chart_loe_trend(df: pd.DataFrame) -> None:
    # 분기당 표본이 5~9편뿐이라 원자료 비중은 매우 들쭉날쭉하다(실측 확인).
    # 4분기(=1년) 이동평균으로 스무딩해 추세를 읽을 수 있게 한다 — 분기 정렬
    # 원칙(연도 재구간화 금지)은 그대로 유지한 채 창(window)만 굴린다.
    core = add_period(df[df["loe"].isin(TIER_ORDER)])
    counts = core.groupby(["period", "period_label", "loe"]).size().unstack(fill_value=0)
    counts = counts.reindex(columns=TIER_ORDER, fill_value=0).sort_index()
    shares = counts.div(counts.sum(axis=1), axis=0) * 100
    smoothed = shares.rolling(window=4, min_periods=1, center=True).mean()
    n_total = counts.sum(axis=1)  # 분기당 논문 수(=비중의 분모) — 스무딩하지 않은 실수치

    # 위: 비중(스무딩) 스택 영역 / 아래: 분기당 표본수(N) 막대 — 같은 x축을 공유해
    # "이 비중이 몇 편을 근거로 하는가"를 바로 옆에서 확인할 수 있게 한다.
    fig, (ax, ax_n) = plt.subplots(2, 1, figsize=(12, 6.5), height_ratios=[3, 1], sharex=True)
    ax.stackplot(
        range(len(smoothed)),
        [smoothed[t] for t in TIER_ORDER],
        colors=[TIER_COLORS[t] for t in TIER_ORDER],
        labels=TIER_ORDER,
        edgecolor="none",
    )
    style_axes(ax)
    ax.set_xlim(0, len(shares) - 1)
    ax.set_ylim(0, 100)
    ax.set_ylabel("비중 (%)", color=INK_SECONDARY)
    ax.set_title("Pillar 1. 증거수준(LOE) 분포 추이 — 분기별", color="#0b0b0b", fontsize=13, loc="left")
    ax.tick_params(labelbottom=False)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, labelcolor=INK_SECONDARY)

    ax_n.bar(range(len(n_total)), n_total.values, color=BASELINE, width=0.7)
    style_axes(ax_n)
    ax_n.set_ylabel("N (편)", color=INK_SECONDARY, fontsize=9)
    tick_idx = list(range(0, len(shares), 4))  # 연 1회(4분기 간격)만 라벨
    ax_n.set_xticks(tick_idx)
    ax_n.set_xticklabels([shares.index[i][1] for i in tick_idx], rotation=45, ha="right")
    fig.subplots_adjust(hspace=0.08)
    save_fig(fig, "pillar1_loe_trend", subdir="pillar1")


def chart_review_share(df: pd.DataFrame) -> None:
    d = add_period(df)
    total = d.groupby(["period", "period_label"]).size()
    review = d[d["loe"] == "Review (narrative)"].groupby(["period", "period_label"]).size()
    review = review.reindex(total.index, fill_value=0).sort_index()
    share = (review / total * 100).sort_index()

    # 위: 비중(%) 선 / 아래: 분기당 (Review 편수 / 전체 편수) 막대 — 예를 들어
    # "100%"인 분기가 사실 1편 중 1편이라 표본이 없다시피 하다는 걸 바로 보여준다.
    fig, (ax, ax_n) = plt.subplots(2, 1, figsize=(12, 5), height_ratios=[2.5, 1], sharex=True)
    ax.plot(range(len(share)), share.values, color=SEQUENTIAL_BLUE[450], linewidth=2, marker="o", markersize=5)
    style_axes(ax)
    ax.set_xlim(0, len(share) - 1)
    ax.set_ylabel("Review 비중 (%)", color=INK_SECONDARY)
    ax.set_title("서술적 리뷰(Review/Review Article) 비중 추이 — 분기별", color="#0b0b0b", fontsize=12, loc="left")
    ax.tick_params(labelbottom=False)

    ax_n.bar(range(len(total)), total.values, color=BASELINE, width=0.7, label="전체 N")
    ax_n.bar(range(len(review)), review.values, color=SEQUENTIAL_BLUE[450], width=0.7, label="Review N")
    style_axes(ax_n)
    ax_n.set_ylabel("N (편)", color=INK_SECONDARY, fontsize=9)
    ax_n.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=8, labelcolor=INK_SECONDARY)
    tick_idx = list(range(0, len(share), 4))
    ax_n.set_xticks(tick_idx)
    ax_n.set_xticklabels([share.index[i][1] for i in tick_idx], rotation=45, ha="right")
    fig.subplots_adjust(hspace=0.08)
    save_fig(fig, "pillar1_review_share", subdir="pillar1")


def summarize(df: pd.DataFrame) -> str:
    counts = df["loe"].value_counts(dropna=False)
    lines = ["=== Pillar 1 분류 결과 ===", counts.to_string()]

    core = add_period(df[df["loe"].isin(TIER_ORDER)])
    midpoint = core["period"].median()
    early = core[core["period"] <= midpoint]
    late = core[core["period"] > midpoint]
    for label, part in [("전반", early), ("후반", late)]:
        share = (part["loe"].value_counts(normalize=True) * 100).reindex(TIER_ORDER, fill_value=0)
        lines.append(f"\n{label} 구간 Tier 비중(%): " + ", ".join(f"{t}={v:.1f}" for t, v in share.items()))

    return "\n".join(lines)


if __name__ == "__main__":
    data = load_dataframes()
    df = build(data["papers"])
    chart_loe_trend(df)
    chart_review_share(df)
    summary = summarize(df)
    print(summary)
    Path("analysis/output/pillar1/pillar1_stats.txt").write_text(summary, encoding="utf-8")
