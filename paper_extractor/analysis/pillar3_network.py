"""Pillar 3 — 다학제 협력 네트워크 (§5-1 공동저자·기관 네트워크).

다기관 판정은 institution_dict.py(§QA 후속 논의에서 확정: 같은 대학의
병원+의대는 대학 단위로 통합, 캠퍼스/분원은 분리 유지)로 정규화된
institution_id 기준이다 — 저자 소속을 원문 그대로 셌다면 "같은 대학
병원+의대"가 다기관 협력으로 오카운트됐을 것이다.
"""
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

from analysis.data import add_period, load_dataframes
from analysis.viz import BASELINE, CATEGORICAL, INK_SECONDARY, layout_by_component, save_fig, style_axes


def multi_center_flags(papers: pd.DataFrame, paper_author_institutions: pd.DataFrame) -> pd.DataFrame:
    inst_count = paper_author_institutions.groupby("paper_id")["institution_id"].nunique()
    df = papers.copy()
    df["institution_count"] = df["paper_id"].map(inst_count).fillna(0).astype(int)
    df["multi_center"] = df["institution_count"] >= 2
    return df


def chart_multi_center_trend(df: pd.DataFrame) -> None:
    d = add_period(df)
    total = d.groupby(["period", "period_label"]).size()
    multi = d[d["multi_center"]].groupby(["period", "period_label"]).size()
    multi = multi.reindex(total.index, fill_value=0).sort_index()
    share = (multi / total * 100).sort_index()
    smoothed = share.rolling(window=4, min_periods=1, center=True).mean()

    fig, (ax, ax_n) = plt.subplots(2, 1, figsize=(12, 5.5), height_ratios=[2.5, 1], sharex=True)
    ax.plot(range(len(share)), share.values, color=CATEGORICAL[0], linewidth=1, alpha=0.35)
    ax.plot(range(len(smoothed)), smoothed.values, color=CATEGORICAL[0], linewidth=2)
    style_axes(ax)
    ax.set_xlim(0, len(share) - 1)
    ax.set_ylim(0, 100)
    ax.set_ylabel("다기관 공동연구 비중 (%)", color=INK_SECONDARY)
    ax.set_title("Pillar 3. 다기관 공동연구 비중 추이 — 분기별(굵은 선: 4분기 이동평균)",
                 color="#0b0b0b", fontsize=13, loc="left")
    ax.tick_params(labelbottom=False)

    ax_n.bar(range(len(total)), total.values, color=BASELINE, width=0.7, label="전체 N")
    ax_n.bar(range(len(multi)), multi.values, color=CATEGORICAL[0], width=0.7, label="다기관 N")
    style_axes(ax_n)
    ax_n.set_ylabel("N (편)", color=INK_SECONDARY, fontsize=9)
    ax_n.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=8, labelcolor=INK_SECONDARY)
    tick_idx = list(range(0, len(share), 4))
    ax_n.set_xticks(tick_idx)
    ax_n.set_xticklabels([share.index[i][1] for i in tick_idx], rotation=45, ha="right")
    fig.subplots_adjust(hspace=0.08)
    save_fig(fig, "pillar3_multi_center_trend", subdir="pillar3")


def _department_graph(paper_ids: set, paper_author_institutions: pd.DataFrame) -> nx.Graph:
    rows = paper_author_institutions[
        paper_author_institutions["paper_id"].isin(paper_ids)
        & paper_author_institutions["department_normalized"].notna()
    ]
    g = nx.Graph()
    for paper_id, group in rows.groupby("paper_id"):
        depts = sorted(set(group["department_normalized"]))
        for d in depts:
            g.add_node(d, size=g.nodes[d]["size"] + 1 if d in g.nodes else 1)
        for i in range(len(depts)):
            for j in range(i + 1, len(depts)):
                a, b = depts[i], depts[j]
                if g.has_edge(a, b):
                    g[a][b]["weight"] += 1
                else:
                    g.add_edge(a, b, weight=1)
    return g


def chart_department_networks(papers: pd.DataFrame, paper_author_institutions: pd.DataFrame) -> None:
    ordered = add_period(papers).sort_values("period")
    mid = len(ordered) // 2
    early_ids = set(ordered.iloc[:mid]["paper_id"])
    late_ids = set(ordered.iloc[mid:]["paper_id"])
    early_label = f"전반 ({ordered.iloc[0]['period_label']}–{ordered.iloc[mid - 1]['period_label']}, {len(early_ids)}편)"
    late_label = f"후반 ({ordered.iloc[mid]['period_label']}–{ordered.iloc[-1]['period_label']}, {len(late_ids)}편)"

    fig, axes = plt.subplots(1, 2, figsize=(22, 11))
    for ax, ids, label in [(axes[0], early_ids, early_label), (axes[1], late_ids, late_label)]:
        g = _department_graph(ids, paper_author_institutions)
        isolated = list(nx.isolates(g))
        g.remove_nodes_from(isolated)  # 공저 관계가 전혀 없는 전공과는 협업 네트워크의 대상이 아니다
        pos = layout_by_component(g) if g.number_of_nodes() else {}
        if isolated:
            ax.text(0.5, -0.05, f"(공저 관계 없음: {', '.join(isolated)})", transform=ax.transAxes,
                    fontsize=7, color="#898781", ha="center", va="top", wrap=True)
        # 허브(예: 74회 출현)와 리프(1회)의 크기 격차가 커서 선형 스케일이면 허브가
        # 화면을 지배해 주변 리프 라벨이 뭉친다 — sqrt로 격차를 압축한다.
        sizes = [(g.nodes[n]["size"] ** 0.5) * 130 for n in g.nodes]
        weights = [g[u][v]["weight"] for u, v in g.edges]
        nx.draw_networkx_edges(g, pos, ax=ax, width=[w * 1.5 for w in weights], edge_color="#c3c2b7", alpha=0.6)
        nx.draw_networkx_nodes(g, pos, ax=ax, node_size=sizes, node_color=CATEGORICAL[6], alpha=0.85)
        # 컴포넌트마다 레이아웃 스케일이 달라질 수 있어, 고정 오프셋 대신 실제
        # 좌표 범위에 비례한 오프셋을 써서 라벨이 노드에서 어긋나지 않게 한다.
        if pos:
            ys = [y for _, y in pos.values()]
            y_offset = (max(ys) - min(ys) + 1e-6) * 0.045
        else:
            y_offset = 0
        label_pos = {n: (x, y + y_offset) for n, (x, y) in pos.items()}
        texts = nx.draw_networkx_labels(g, label_pos, ax=ax, font_size=9, font_family="Malgun Gothic",
                                         font_color="#0b0b0b")
        # 노드가 좌표 범위 가장자리에 있으면 라벨이 축 경계에서 잘리므로
        # margins로 여유를 준 뒤 클리핑 자체를 끈다.
        ax.margins(0.18)
        for t in texts.values():
            t.set_clip_on(False)
        ax.set_title(label, fontsize=12, color="#0b0b0b")
        ax.set_facecolor("#fcfcfb")
        ax.axis("off")
    fig.suptitle("Pillar 3. 전공과 간 공저 네트워크 — 전반 vs 후반", fontsize=13, color="#0b0b0b")
    save_fig(fig, "pillar3_department_network", subdir="pillar3")


def summarize(df: pd.DataFrame, paper_author_institutions: pd.DataFrame, institutions: pd.DataFrame) -> str:
    lines = ["=== Pillar 3 요약 ==="]
    lines.append(f"다기관 공동연구: {int(df['multi_center'].sum())}편 / {len(df)}편 ({df['multi_center'].mean() * 100:.1f}%)")

    cross_dept_papers = 0
    for _, group in paper_author_institutions.groupby("paper_id"):
        depts = set(group["department_normalized"].dropna())
        if len(depts) >= 2:
            cross_dept_papers += 1
    lines.append(f"2개 이상 전공과 공저: {cross_dept_papers}편 / {len(df)}편")

    top_inst = df.merge(
        paper_author_institutions[["paper_id", "institution_id"]], on="paper_id"
    )["institution_id"].value_counts().head(5)
    id_to_name = institutions.set_index("institution_id")["name_canonical"]
    named = {id_to_name.get(k, k): v for k, v in top_inst.to_dict().items()}
    lines.append("\n기관 참여 논문 수 상위 5: " + str(named))
    return "\n".join(lines)


if __name__ == "__main__":
    from pathlib import Path

    data = load_dataframes()
    df = multi_center_flags(data["papers"], data["paper_author_institutions"])
    chart_multi_center_trend(df)
    chart_department_networks(data["papers"], data["paper_author_institutions"])
    summary = summarize(df, data["paper_author_institutions"], data["institutions"])
    print(summary)
    Path("analysis/output/pillar3/pillar3_stats.txt").write_text(summary, encoding="utf-8")
