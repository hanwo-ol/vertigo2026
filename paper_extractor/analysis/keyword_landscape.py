"""키워드 지형도 — 방향 B: 동시출현 네트워크(Leiden 커뮤니티 탐지 + 시간
오버레이) + Zipf 순위-빈도 플롯.

Pillar 2의 수작업 3버킷(전통 3대 질환/신흥 질환/디지털헬스)과 달리, 여기서는
군집을 미리 정하지 않고 데이터 스스로 드러내게 한다(VOSviewer/CiteSpace
방식 bibliometric 표준 기법). 두 접근을 나중에 서로 대조한다.

min_count=2로 문턱을 낮춘다(Pillar 2 co-occurrence 차트의 min_count=3보다
낮음) — 여기서는 특정 시기 비교가 아니라 전체 10년 지형 하나를 보여주는
것이 목적이라 표본이 자연히 더 크고, 희소 키워드가 만드는 작은 컴포넌트도
지형의 일부로 같이 보여줄 가치가 있다.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import networkx as nx
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

from analysis.data import DEFAULT_DB_PATH, load_dataframes
from analysis.pillar2_keywords import BUCKETS
from analysis.viz import BASELINE, CATEGORICAL, INK_SECONDARY, SEQUENTIAL_BLUE, layout_by_component, save_fig, style_axes
from crawler.normalize.keyword_dict import is_junk_keyword

MIN_COUNT = 2

SEQ_BLUE_CMAP = LinearSegmentedColormap.from_list(
    "seq_blue", [SEQUENTIAL_BLUE[k] for k in sorted(SEQUENTIAL_BLUE)]
)


def _keyword_paper_rows(papers: pd.DataFrame, keywords: pd.DataFrame, paper_keywords: pd.DataFrame) -> pd.DataFrame:
    pk = paper_keywords.merge(keywords, on="keyword_id").merge(papers[["paper_id", "pub_year"]], on="paper_id")
    pk = pk[~pk["keyword_normalized"].apply(is_junk_keyword)]
    return pk


def build_landscape_graph(papers: pd.DataFrame, keywords: pd.DataFrame, paper_keywords: pd.DataFrame,
                           min_count: int = MIN_COUNT) -> tuple[nx.Graph, pd.DataFrame]:
    pk = _keyword_paper_rows(papers, keywords, paper_keywords)
    freq = pk["keyword_normalized"].value_counts()
    frequent = set(freq[freq >= min_count].index)
    pk = pk[pk["keyword_normalized"].isin(frequent)]

    g = nx.Graph()
    for kw, cnt in freq[freq >= min_count].items():
        g.add_node(kw, size=int(cnt))
    for _, group in pk.groupby("paper_id"):
        terms = sorted(set(group["keyword_normalized"]))
        for i in range(len(terms)):
            for j in range(i + 1, len(terms)):
                a, b = terms[i], terms[j]
                if g.has_edge(a, b):
                    g[a][b]["weight"] += 1
                else:
                    g.add_edge(a, b, weight=1)
    isolates = list(nx.isolates(g))
    g.remove_nodes_from(isolates)  # 다른 빈출 키워드와 한 번도 같이 안 나온 노드는 "지형"에 낄 자리가 없다
    return g, pk


def avg_year_by_keyword(pk: pd.DataFrame) -> pd.Series:
    """CiteSpace의 'average publication year' 오버레이와 같은 정의: 그 키워드가
    등장한 논문들의 발행연도 평균(첫 등장연도가 아니라 등장 전체의 평균)."""
    return pk.groupby("keyword_normalized")["pub_year"].mean()


def detect_communities(g: nx.Graph, seed: int = 0) -> tuple[list[set], dict]:
    """Leiden(모듈성 최적화)으로 커뮤니티를 찾는다.

    keyword_taxonomy_stats.py에서 Louvain과 30회 다중시드로 비교 검증한 결과,
    Leiden이 더 안정적이었고(파티션 간 평균 ARI 0.637 vs Louvain 0.577) 핵심
    발견("전통 3대 질환"이 여러 군집으로 흩어짐)도 더 뚜렷하게 재현됐다
    (co-clustering 1.7% vs Louvain 7.8%) — 그래서 Louvain 대신 Leiden을
    기본값으로 쓴다.
    """
    import igraph as ig
    import leidenalg as la

    nodes = list(g.nodes)
    index = {n: i for i, n in enumerate(nodes)}
    edges = [(index[u], index[v]) for u, v in g.edges]
    weights = [g[u][v]["weight"] for u, v in g.edges]
    g_ig = ig.Graph(n=len(nodes), edges=edges)
    g_ig.es["weight"] = weights

    part = la.find_partition(g_ig, la.ModularityVertexPartition, weights="weight", seed=seed)
    communities = [{nodes[i] for i in comm} for comm in part]
    communities = sorted(communities, key=len, reverse=True)
    node_to_comm = {n: i for i, comm in enumerate(communities) for n in comm}
    return communities, node_to_comm


def compare_to_manual_buckets(node_to_comm: dict, communities: list[set]) -> str:
    """수작업 3버킷(Pillar 2)이 Leiden이 찾은 군집과 얼마나 겹치는지 확인한다."""
    lines = ["=== 수작업 3버킷 vs Leiden 커뮤니티 대조 ==="]
    for bucket_name, terms in BUCKETS.items():
        present = {t: node_to_comm[t] for t in terms if t in node_to_comm}
        if not present:
            lines.append(f"{bucket_name}: 네트워크(min_count>=2)에 남은 키워드 없음")
            continue
        comm_counts: dict[int, int] = {}
        for c in present.values():
            comm_counts[c] = comm_counts.get(c, 0) + 1
        dominant_comm, dominant_n = max(comm_counts.items(), key=lambda x: x[1])
        lines.append(
            f"{bucket_name}: {present} → 커뮤니티 #{dominant_comm}에 {dominant_n}/{len(present)}개 몰림"
        )
    lines.append("")
    lines.append(f"Leiden이 찾은 전체 커뮤니티 수: {len(communities)}개 (상위 8개 크기: "
                 f"{[len(c) for c in communities[:8]]})")
    return "\n".join(lines)


def _node_sizes(g: nx.Graph) -> list[float]:
    return [g.nodes[n]["size"] * 110 for n in g.nodes]


def chart_community_network(g: nx.Graph, communities: list[set], node_to_comm: dict, pos: dict) -> None:
    fig, ax = plt.subplots(figsize=(20, 14))
    # 카테고리 팔레트는 8슬롯까지만 검증됐으므로, 상위 7개 커뮤니티만 고정
    # 색상을 배정하고 나머지는 회색 "기타"로 묶는다.
    top_n = 7
    comm_color = {i: CATEGORICAL[i] for i in range(min(top_n, len(communities)))}
    node_colors = [comm_color.get(node_to_comm[n], "#c3c2b7") for n in g.nodes]

    weights = [g[u][v]["weight"] for u, v in g.edges]
    nx.draw_networkx_edges(g, pos, ax=ax, width=[w * 1.2 for w in weights], edge_color="#c3c2b7", alpha=0.5)
    nx.draw_networkx_nodes(g, pos, ax=ax, node_size=_node_sizes(g), node_color=node_colors, alpha=0.9,
                            edgecolors="#fcfcfb", linewidths=1)
    # 상위 빈출 노드만 라벨을 달아 과밀을 피한다(전체 라벨은 co-occurrence 차트에서 이미 보여줌).
    label_targets = sorted(g.nodes, key=lambda n: -g.nodes[n]["size"])[:60]
    label_pos = {n: (x, y + 0.03) for n, (x, y) in pos.items()}
    nx.draw_networkx_labels(g, label_pos, labels={n: n for n in label_targets}, ax=ax, font_size=7.5,
                             font_family="Malgun Gothic", font_color="#0b0b0b")

    legend_handles = [
        plt.Line2D([0], [0], marker="o", linestyle="", color=comm_color[i],
                   label=f"커뮤니티 #{i} ({len(communities[i])}개)", markersize=10)
        for i in comm_color
    ]
    n_rest = sum(len(communities[i]) for i in range(len(communities)) if i not in comm_color)
    if n_rest:
        legend_handles.append(
            plt.Line2D([0], [0], marker="o", linestyle="", color="#c3c2b7",
                       label=f"기타 소규모 커뮤니티 ({n_rest}개)", markersize=10)
        )
    ax.legend(handles=legend_handles, loc="upper left", frameon=False, fontsize=9)
    ax.set_title(
        "키워드 동시출현 네트워크 — Leiden 커뮤니티 탐지 (사람이 정한 버킷이 아니라 데이터가 스스로 드러낸 군집, "
        f"등장 {MIN_COUNT}회 이상 키워드만)",
        color="#0b0b0b", fontsize=13, loc="left")
    ax.set_facecolor("#fcfcfb")
    ax.axis("off")
    save_fig(fig, "keyword_landscape_communities", dpi=180, subdir="keyword_taxonomy")


def chart_time_overlay_network(g: nx.Graph, avg_year: pd.Series, pos: dict) -> None:
    fig, ax = plt.subplots(figsize=(20, 14))
    years = [avg_year.get(n, avg_year.mean()) for n in g.nodes]
    vmin, vmax = min(years), max(years)
    norm = Normalize(vmin=vmin, vmax=vmax)
    node_colors = [SEQ_BLUE_CMAP(norm(y)) for y in years]

    weights = [g[u][v]["weight"] for u, v in g.edges]
    nx.draw_networkx_edges(g, pos, ax=ax, width=[w * 1.2 for w in weights], edge_color="#c3c2b7", alpha=0.5)
    nx.draw_networkx_nodes(g, pos, ax=ax, node_size=_node_sizes(g), node_color=node_colors, alpha=0.95,
                            edgecolors="#fcfcfb", linewidths=1)
    label_targets = sorted(g.nodes, key=lambda n: -g.nodes[n]["size"])[:60]
    label_pos = {n: (x, y + 0.03) for n, (x, y) in pos.items()}
    nx.draw_networkx_labels(g, label_pos, labels={n: n for n in label_targets}, ax=ax, font_size=7.5,
                             font_family="Malgun Gothic", font_color="#0b0b0b")

    sm = ScalarMappable(norm=norm, cmap=SEQ_BLUE_CMAP)
    cbar = fig.colorbar(sm, ax=ax, fraction=0.025, pad=0.01)
    # 세로로 회전된 한글 라벨은 matplotlib+Malgun Gothic 조합에서 글자
    # 순서가 뒤집혀 보이는 렌더링 문제가 있어(직접 확인), 회전 라벨 대신
    # 컬러바 위쪽에 가로쓰기 설명 텍스트를 따로 붙인다.
    cbar.ax.tick_params(colors=INK_SECONDARY)
    cbar.ax.text(0.5, 1.045, "평균 출현 연도", transform=cbar.ax.transAxes, ha="center", va="bottom",
                 fontsize=10, color=INK_SECONDARY, fontfamily="Malgun Gothic")
    cbar.ax.text(0.5, 1.02, "(연할수록 오래됨 · 진할수록 최근)", transform=cbar.ax.transAxes, ha="center",
                 va="bottom", fontsize=8, color="#898781", fontfamily="Malgun Gothic")

    ax.set_title(
        f"키워드 동시출현 네트워크 — 시간 오버레이 (CiteSpace 방식, 등장 {MIN_COUNT}회 이상 키워드만, "
        "커뮤니티 차트와 동일 레이아웃)",
        color="#0b0b0b", fontsize=13, loc="left")
    ax.set_facecolor("#fcfcfb")
    ax.axis("off")
    save_fig(fig, "keyword_landscape_time_overlay", dpi=180, subdir="keyword_taxonomy")


def chart_zipf(entries: list[tuple[str, int]]) -> None:
    """순위-빈도 로그-로그 플롯. 대부분 키워드가 1~2회뿐인 게 "우연한 희소성"이
    아니라 학술 키워드 분포의 보편적 통계 패턴(Zipf 법칙과 유사한 멱법칙 꼬리)을
    따른다는 걸 보여준다."""
    freqs = sorted((cnt for _, cnt in entries), reverse=True)
    ranks = np.arange(1, len(freqs) + 1)

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.scatter(ranks, freqs, s=18, color=CATEGORICAL[0], alpha=0.75, edgecolors="none")
    ax.set_xscale("log")
    ax.set_yscale("log")
    style_axes(ax)
    # style_axes()가 MaxNLocator를 걸어두는데, 로그축에는 안 맞아 눈금이
    # 하나만 찍히는 문제가 있어 로그 전용 로케이터로 덮어쓴다.
    ax.yaxis.set_major_locator(mticker.LogLocator(base=10, subs=(1, 2, 3, 5)))
    ax.yaxis.set_major_formatter(mticker.ScalarFormatter())
    ax.yaxis.set_minor_formatter(mticker.NullFormatter())
    ax.xaxis.set_major_locator(mticker.LogLocator(base=10, subs=(1, 2, 5)))
    ax.xaxis.set_major_formatter(mticker.ScalarFormatter())
    ax.grid(axis="both", color="#e1e0d9", linewidth=0.6)
    ax.set_xlabel("순위 (log)", color=INK_SECONDARY)
    ax.set_ylabel("등장 논문 수 (log)", color=INK_SECONDARY)
    ax.set_title("키워드 순위-빈도 분포 (Zipf 플롯) — 476개 키워드", color="#0b0b0b", fontsize=13, loc="left")

    top_labels = sorted(entries, key=lambda x: -x[1])[:5]
    for i, (kw, cnt) in enumerate(top_labels):
        ax.annotate(kw, (i + 1, cnt), textcoords="offset points", xytext=(6, 4), fontsize=8, color="#52514e")

    save_fig(fig, "keyword_zipf_plot", subdir="keyword_taxonomy")


def chart_community_temporal_trend(papers: pd.DataFrame, pk: pd.DataFrame, communities: list[set]) -> None:
    """Leiden 8개 커뮤니티 각각의 분기별 비중 추이.

    수작업/MeSH 축은 둘 다 "전통 3종 vs 신흥 3종"이라는 동일한 이분법으로
    수렴해(같은 6개 질환 키워드 → 같은 논문 집합) 기존 Pillar 2 차트
    (pillar2_traditional_share.png / pillar2_emerging_cumulative.png)가 두
    축 모두를 대표한다 — 별도로 다시 그리지 않는다. Leiden은 애초에
    "전통/신흥" 이분법이 안 먹히는 축(수작업·MeSH 대비 ARI 0.04, 커뮤니티
    평균 출현연도도 2020~2022로 밋밋함)이라, 원래 형태인 8개 커뮤니티별
    비중 추이로 그대로 보여준다. 논문은 여러 커뮤니티에 동시에 속할 수
    있어(키워드마다 다른 커뮤니티) 비중 합이 100%를 넘을 수 있다 — Pillar
    2의 기존 버킷 비중 계산과 같은 방식(배타적 분류가 아님).
    """
    from analysis.data import add_period

    d = add_period(papers)
    total = d.groupby(["period", "period_label"]).size()

    fig, (ax, ax_n) = plt.subplots(2, 1, figsize=(13, 7.5), height_ratios=[2.5, 1], sharex=True)
    n_show = min(8, len(communities))
    for i in range(n_show):
        members = communities[i]
        paper_ids = set(pk[pk["keyword_normalized"].isin(members)]["paper_id"])
        per_period = d[d["paper_id"].isin(paper_ids)].groupby(["period", "period_label"]).size()
        share = (per_period.reindex(total.index, fill_value=0) / total * 100).sort_index()
        smoothed = share.rolling(window=4, min_periods=1, center=True).mean()
        ax.plot(range(len(smoothed)), smoothed.values, color=CATEGORICAL[i], linewidth=2,
                label=f"커뮤니티 #{i} ({len(members)}개 키워드)")
    style_axes(ax)
    ax.set_xlim(0, len(total) - 1)
    ax.set_ylabel("해당 커뮤니티 키워드를 포함한 논문 비중 (%)", color=INK_SECONDARY)
    ax.set_title("Leiden 8개 커뮤니티 — 분기별 비중 추이 (4분기 이동평균, 논문은 여러 커뮤니티에 중복 소속 가능)",
                 color="#0b0b0b", fontsize=12, loc="left")
    ax.tick_params(labelbottom=False)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=9)

    # 8개 선 전부 같은 분모(그 분기의 전체 논문 수)를 쓰므로, N 패널은 하나면 된다.
    ax_n.bar(range(len(total)), total.values, color=BASELINE, width=0.7)
    style_axes(ax_n)
    ax_n.set_ylabel("전체 논문 N (편)", color=INK_SECONDARY, fontsize=9)
    tick_idx = list(range(0, len(total), 4))
    ax_n.set_xticks(tick_idx)
    ax_n.set_xticklabels([total.index[i][1] for i in tick_idx], rotation=45, ha="right")
    fig.subplots_adjust(hspace=0.08)
    save_fig(fig, "keyword_landscape_community_trend", subdir="keyword_taxonomy")


def summarize(g: nx.Graph, communities: list[set], node_to_comm: dict) -> str:
    lines = ["=== 키워드 지형도(방향 B) 요약 ==="]
    lines.append(f"네트워크 노드(등장 {MIN_COUNT}회 이상): {g.number_of_nodes()}개, 엣지: {g.number_of_edges()}개")
    lines.append(f"Leiden 커뮤니티 수: {len(communities)}개")
    for i, comm in enumerate(communities[:8]):
        top_members = sorted(comm, key=lambda n: -g.nodes[n]["size"])[:6]
        lines.append(f"  #{i} ({len(comm)}개): " + ", ".join(top_members))
    lines.append("")
    lines.append(compare_to_manual_buckets(node_to_comm, communities))
    return "\n".join(lines)


if __name__ == "__main__":
    data = load_dataframes()
    g, pk = build_landscape_graph(data["papers"], data["keywords"], data["paper_keywords"])
    avg_year = avg_year_by_keyword(pk)
    communities, node_to_comm = detect_communities(g)
    pos = layout_by_component(g, k_scale=2.2)

    chart_community_network(g, communities, node_to_comm, pos)
    chart_time_overlay_network(g, avg_year, pos)
    chart_community_temporal_trend(data["papers"], pk, communities)

    freq_entries = [(n, g.nodes[n]["size"]) for n in g.nodes]
    # Zipf는 min_count 문턱과 무관하게 476개 전체(등장 1회 포함)를 봐야
    # 꼬리 분포가 온전히 드러난다 — 네트워크용 그래프(min_count>=2)가 아니라
    # 전체 키워드 빈도를 다시 집계한다.
    all_pk = _keyword_paper_rows(data["papers"], data["keywords"], data["paper_keywords"])
    all_freq = all_pk["keyword_normalized"].value_counts()
    chart_zipf(list(all_freq.items()))

    summary = summarize(g, communities, node_to_comm)
    Path("analysis/output/keyword_taxonomy/keyword_landscape_stats.txt").write_text(summary, encoding="utf-8")
