"""Pillar 2 — 연구주제의 진화 (질환 스펙트럼 및 신기술 접목 추이).

실측 근거(2026-08-10, 247편 최종): 신흥질환·디지털헬스 키워드는 개별로는
0~4회에 불과해 분기별 트렌드선이 통계적으로 무의미하다(예: PPPD 2회, AI
1회, ML 0회). 세 가지 테마 버킷으로 묶어 표본을 확보하되, 그래도 희소한
신흥질환·디지털헬스 버킷은 분기별 트렌드 대신 **누적 등장 논문 수**로
보여준다 — 언제 처음 등장해 얼마나 쌓였는지가 희소 데이터에 더 정직하다.
"""
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

from analysis.data import add_period, load_dataframes
from analysis.viz import BASELINE, CATEGORICAL, INK_SECONDARY, save_fig, style_axes

# "전통 vs 신흥"의 경계는 각 질환이 독자 질환·증후군으로 처음 명명된 연도
# 기준이다(문헌 조사로 확인, 임상적 감이 아님) — 전통 3종은 1874~1952년,
# 신흥 쪽은 1989년 이후로 정확히 40년의 공백이 갈린다. 상세 근거·출처는
# analysis/output/keyword_taxonomy/bucket_boundary_rationale.md 참고.
TRADITIONAL = {"Benign paroxysmal positional vertigo", "Meniere disease", "Vestibular neuritis", "Vestibular neuronitis"}
EMERGING = {"Persistent postural-perceptual dizziness", "Vestibular migraine", "Central vertigo", "Bilateral vestibulopathy"}
DIGITAL_HEALTH = {"Artificial intelligence", "Machine learning", "Deep learning", "Virtual reality", "Big data", "Telemedicine", "Mobile applications"}

BUCKETS = {"전통 3대 질환": TRADITIONAL, "신흥 질환": EMERGING, "디지털헬스/AI": DIGITAL_HEALTH}
BUCKET_COLORS = {name: CATEGORICAL[i] for i, name in enumerate(BUCKETS)}


def paper_bucket_membership(papers: pd.DataFrame, keywords: pd.DataFrame, paper_keywords: pd.DataFrame) -> pd.DataFrame:
    pk = paper_keywords.merge(keywords, on="keyword_id")
    df = papers[["paper_id", "pub_year", "issue"]].copy()
    for bucket, terms in BUCKETS.items():
        hit_paper_ids = set(pk[pk["keyword_normalized"].isin(terms)]["paper_id"])
        df[bucket] = df["paper_id"].isin(hit_paper_ids)
    return df


def chart_traditional_share(df: pd.DataFrame) -> None:
    d = add_period(df)
    total = d.groupby(["period", "period_label"]).size()
    hit = d[d["전통 3대 질환"]].groupby(["period", "period_label"]).size()
    hit = hit.reindex(total.index, fill_value=0).sort_index()
    share = (hit / total * 100).sort_index()
    smoothed = share.rolling(window=4, min_periods=1, center=True).mean()

    fig, (ax, ax_n) = plt.subplots(2, 1, figsize=(12, 5.3), height_ratios=[2.5, 1], sharex=True)
    ax.plot(range(len(share)), share.values, color=BUCKET_COLORS["전통 3대 질환"], linewidth=1, alpha=0.35)
    ax.plot(range(len(smoothed)), smoothed.values, color=BUCKET_COLORS["전통 3대 질환"], linewidth=2)
    style_axes(ax)
    ax.set_xlim(0, len(share) - 1)
    ax.set_ylabel("비중 (%)", color=INK_SECONDARY)
    ax.set_title("전통 3대 질환(BPPV·메니에르병·전정신경염) 키워드 비중 — 분기별(굵은 선: 4분기 이동평균)",
                 color="#0b0b0b", fontsize=12, loc="left")
    ax.tick_params(labelbottom=False)

    ax_n.bar(range(len(total)), total.values, color=BASELINE, width=0.7, label="전체 N")
    ax_n.bar(range(len(hit)), hit.values, color=BUCKET_COLORS["전통 3대 질환"], width=0.7, label="전통 3대 질환 N")
    style_axes(ax_n)
    ax_n.set_ylabel("N (편)", color=INK_SECONDARY, fontsize=9)
    ax_n.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=8, labelcolor=INK_SECONDARY)
    tick_idx = list(range(0, len(share), 4))
    ax_n.set_xticks(tick_idx)
    ax_n.set_xticklabels([share.index[i][1] for i in tick_idx], rotation=45, ha="right")
    fig.subplots_adjust(hspace=0.08)
    save_fig(fig, "pillar2_traditional_share", subdir="pillar2")


def chart_emerging_cumulative(df: pd.DataFrame) -> None:
    d = add_period(df).sort_values("period")
    fig, ax = plt.subplots(figsize=(12, 4.2))
    for bucket in ("신흥 질환", "디지털헬스/AI"):
        per_period = d.groupby(["period", "period_label"])[bucket].sum()
        cumulative = per_period.groupby(level=0).sum().sort_index().cumsum()
        ax.step(range(len(cumulative)), cumulative.values, where="post",
                color=BUCKET_COLORS[bucket], linewidth=2, label=bucket)
    style_axes(ax)
    periods = d[["period", "period_label"]].drop_duplicates().sort_values("period")
    ax.set_xlim(0, len(periods) - 1)
    ax.set_ylabel("누적 등장 논문 수", color=INK_SECONDARY)
    ax.set_title("신흥 질환·디지털헬스 키워드 — 누적 등장 논문 수 (분기별)", color="#0b0b0b", fontsize=12, loc="left")
    tick_idx = list(range(0, len(periods), 4))
    ax.set_xticks(tick_idx)
    ax.set_xticklabels([periods.iloc[i]["period_label"] for i in tick_idx], rotation=45, ha="right")
    ax.legend(loc="upper left", frameon=False, labelcolor=INK_SECONDARY)
    save_fig(fig, "pillar2_emerging_cumulative", subdir="pillar2")


def _cooccurrence_graph(paper_ids: set, keywords: pd.DataFrame, paper_keywords: pd.DataFrame, min_count: int = 3) -> nx.Graph:
    pk = paper_keywords[paper_keywords["paper_id"].isin(paper_ids)].merge(keywords, on="keyword_id")
    freq = pk["keyword_normalized"].value_counts()
    frequent = set(freq[freq >= min_count].index)
    pk = pk[pk["keyword_normalized"].isin(frequent)]

    g = nx.Graph()
    for kw, cnt in freq[freq >= min_count].items():
        g.add_node(kw, size=cnt)
    for _, group in pk.groupby("paper_id"):
        terms = sorted(set(group["keyword_normalized"]))
        for i in range(len(terms)):
            for j in range(i + 1, len(terms)):
                a, b = terms[i], terms[j]
                if g.has_edge(a, b):
                    g[a][b]["weight"] += 1
                else:
                    g.add_edge(a, b, weight=1)
    return g


def chart_cooccurrence_networks(papers: pd.DataFrame, keywords: pd.DataFrame, paper_keywords: pd.DataFrame) -> None:
    ordered = add_period(papers).sort_values("period")
    mid = len(ordered) // 2
    early_ids = set(ordered.iloc[:mid]["paper_id"])
    late_ids = set(ordered.iloc[mid:]["paper_id"])
    early_label = f"전반 ({ordered.iloc[0]['period_label']}–{ordered.iloc[mid - 1]['period_label']}, {len(early_ids)}편)"
    late_label = f"후반 ({ordered.iloc[mid]['period_label']}–{ordered.iloc[-1]['period_label']}, {len(late_ids)}편)"

    fig, axes = plt.subplots(1, 2, figsize=(20, 10))
    for ax, ids, label in [(axes[0], early_ids, early_label), (axes[1], late_ids, late_label)]:
        g = _cooccurrence_graph(ids, keywords, paper_keywords)
        k = 2.2 / max(g.number_of_nodes(), 1) ** 0.5 if g.number_of_nodes() else None
        pos = nx.spring_layout(g, seed=42, k=k, iterations=200) if g.number_of_nodes() else {}
        sizes = [g.nodes[n]["size"] * 110 for n in g.nodes]
        weights = [g[u][v]["weight"] for u, v in g.edges]
        nx.draw_networkx_edges(g, pos, ax=ax, width=[w * 1.2 for w in weights], edge_color="#c3c2b7", alpha=0.6)
        nx.draw_networkx_nodes(g, pos, ax=ax, node_size=sizes, node_color=CATEGORICAL[0], alpha=0.85)
        label_pos = {n: (x, y + 0.045) for n, (x, y) in pos.items()}
        nx.draw_networkx_labels(g, label_pos, ax=ax, font_size=8, font_family="Malgun Gothic", font_color="#0b0b0b")
        ax.set_title(label, fontsize=12, color="#0b0b0b")
        ax.set_facecolor("#fcfcfb")
        ax.axis("off")
    fig.suptitle("Pillar 2. 키워드 동시출현 네트워크 — 전반 vs 후반 (등장 3회 이상 키워드만)", fontsize=13, color="#0b0b0b")
    save_fig(fig, "pillar2_cooccurrence_network", subdir="pillar2")


def summarize(df: pd.DataFrame) -> str:
    lines = ["=== Pillar 2 버킷별 등장 논문 수 ==="]
    for bucket in BUCKETS:
        lines.append(f"{bucket}: {int(df[bucket].sum())}편 / {len(df)}편")
    d = add_period(df)
    for bucket in ("신흥 질환", "디지털헬스/AI"):
        first = d[d[bucket]].sort_values("period").head(1)
        if len(first):
            lines.append(f"{bucket} 첫 등장: {first.iloc[0]['period_label']} (paper_id={first.iloc[0]['paper_id']})")
    return "\n".join(lines)


if __name__ == "__main__":
    from pathlib import Path

    data = load_dataframes()
    df = paper_bucket_membership(data["papers"], data["keywords"], data["paper_keywords"])
    chart_traditional_share(df)
    chart_emerging_cumulative(df)
    chart_cooccurrence_networks(data["papers"], data["keywords"], data["paper_keywords"])
    summary = summarize(df)
    print(summary)
    Path("analysis/output/pillar2/pillar2_stats.txt").write_text(summary, encoding="utf-8")
