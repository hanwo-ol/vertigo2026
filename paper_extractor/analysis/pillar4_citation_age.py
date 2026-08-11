"""Pillar 4 — 국제 트렌드 동기화 (참고문헌 최신성 / Citation Age).

실측 확인: citation_age는 음수 없음(참고문헌이 인용 논문보다 미래인 경우
없음 — 파싱 정합성 양호), null 229건(4.2%, meta 태그 없는 웹/소프트웨어
인용 등 cited_year 미상), 100년 넘는 것 10건(0.18%, 19세기 고전 문헌의
정당한 인용 — 이상치 아님). 소수의 초고령 인용이 분기당 평균을 왜곡할
수 있어 평균과 중앙값을 함께 본다.
"""
import matplotlib.pyplot as plt
import pandas as pd

from analysis.data import add_period, load_dataframes
from analysis.viz import BASELINE, CATEGORICAL, INK_SECONDARY, save_fig, style_axes


def citing_period_ages(papers: pd.DataFrame, references: pd.DataFrame) -> pd.DataFrame:
    refs = references.dropna(subset=["citation_age"]).merge(
        papers[["paper_id", "pub_year", "issue"]], on="paper_id"
    )
    return add_period(refs)


def chart_citation_age_trend(refs: pd.DataFrame) -> None:
    grouped = refs.groupby(["period", "period_label"])["citation_age"]
    mean_age = grouped.mean().sort_index()
    median_age = grouped.median().sort_index()
    n_refs = grouped.size().sort_index()  # 분기당 참고문헌 수(=이 평균/중앙값의 표본 크기)

    fig, (ax, ax_n) = plt.subplots(2, 1, figsize=(12, 6), height_ratios=[2.5, 1], sharex=True)
    ax.plot(range(len(mean_age)), mean_age.values, color=CATEGORICAL[1], linewidth=1.5,
            linestyle="--", label="평균")
    ax.plot(range(len(median_age)), median_age.values, color=CATEGORICAL[0], linewidth=2,
            label="중앙값")
    style_axes(ax)
    ax.set_xlim(0, len(mean_age) - 1)
    ax.set_ylabel("Citation Age (년)", color=INK_SECONDARY)
    ax.set_title("Pillar 4. 참고문헌 평균/중앙값 Citation Age 추이 — 분기별", color="#0b0b0b", fontsize=13, loc="left")
    ax.tick_params(labelbottom=False)
    ax.legend(loc="upper right", frameon=False, labelcolor=INK_SECONDARY)

    ax_n.bar(range(len(n_refs)), n_refs.values, color=BASELINE, width=0.7)
    style_axes(ax_n)
    ax_n.set_ylabel("참고문헌 N (건)", color=INK_SECONDARY, fontsize=9)
    tick_idx = list(range(0, len(mean_age), 4))
    ax_n.set_xticks(tick_idx)
    ax_n.set_xticklabels([mean_age.index[i][1] for i in tick_idx], rotation=45, ha="right")
    fig.subplots_adjust(hspace=0.08)
    save_fig(fig, "pillar4_citation_age_trend", subdir="pillar4")


def chart_recent_citation_share(refs: pd.DataFrame) -> None:
    refs = refs.copy()
    refs["is_recent"] = refs["citation_age"] <= 3
    total = refs.groupby(["period", "period_label"]).size().sort_index()
    recent = refs.groupby(["period", "period_label"])["is_recent"].sum().sort_index()
    share = (recent / total * 100).sort_index()
    smoothed = share.rolling(window=4, min_periods=1, center=True).mean()

    fig, (ax, ax_n) = plt.subplots(2, 1, figsize=(12, 5.5), height_ratios=[2.5, 1], sharex=True)
    ax.plot(range(len(share)), share.values, color=CATEGORICAL[0], linewidth=1, alpha=0.35)
    ax.plot(range(len(smoothed)), smoothed.values, color=CATEGORICAL[0], linewidth=2)
    style_axes(ax)
    ax.set_xlim(0, len(share) - 1)
    ax.set_ylabel("최근 3년 이내 문헌 비율 (%)", color=INK_SECONDARY)
    ax.set_title("최근 3년 이내 문헌 인용 비율 추이 — 분기별(굵은 선: 4분기 이동평균)",
                 color="#0b0b0b", fontsize=12, loc="left")
    ax.tick_params(labelbottom=False)

    ax_n.bar(range(len(total)), total.values, color=BASELINE, width=0.7, label="전체 참고문헌 N")
    ax_n.bar(range(len(recent)), recent.values, color=CATEGORICAL[0], width=0.7, label="최근 3년 이내 N")
    style_axes(ax_n)
    ax_n.set_ylabel("N (건)", color=INK_SECONDARY, fontsize=9)
    ax_n.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=8, labelcolor=INK_SECONDARY)
    tick_idx = list(range(0, len(share), 4))
    ax_n.set_xticks(tick_idx)
    ax_n.set_xticklabels([share.index[i][1] for i in tick_idx], rotation=45, ha="right")
    fig.subplots_adjust(hspace=0.08)
    save_fig(fig, "pillar4_recent_citation_share", subdir="pillar4")


def summarize(refs: pd.DataFrame) -> str:
    lines = ["=== Pillar 4 요약 ==="]
    lines.append(f"전체 참고문헌(연도 확인 가능): {len(refs)}건")
    lines.append(f"전체 평균 Citation Age: {refs['citation_age'].mean():.1f}년, 중앙값: {refs['citation_age'].median():.1f}년")

    midpoint = refs["period"].median()
    early = refs[refs["period"] <= midpoint]
    late = refs[refs["period"] > midpoint]
    lines.append(f"전반 평균/중앙값: {early['citation_age'].mean():.1f} / {early['citation_age'].median():.1f}년")
    lines.append(f"후반 평균/중앙값: {late['citation_age'].mean():.1f} / {late['citation_age'].median():.1f}년")

    recent_share_early = (early["citation_age"] <= 3).mean() * 100
    recent_share_late = (late["citation_age"] <= 3).mean() * 100
    lines.append(f"최근 3년 이내 문헌 비율: 전반 {recent_share_early:.1f}% -> 후반 {recent_share_late:.1f}%")
    return "\n".join(lines)


if __name__ == "__main__":
    from pathlib import Path

    data = load_dataframes()
    refs = citing_period_ages(data["papers"], data["paper_references"])
    chart_citation_age_trend(refs)
    chart_recent_citation_share(refs)
    summary = summarize(refs)
    print(summary)
    Path("analysis/output/pillar4/pillar4_stats.txt").write_text(summary, encoding="utf-8")
