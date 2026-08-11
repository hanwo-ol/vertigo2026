"""3단 Sankey — 수작업 카테고리 → MeSH 최상위 브랜치 → Leiden 커뮤니티.

세 분류 체계가 모두 라벨을 갖는 키워드(96개, `keyword_taxonomy_stats.py`의
"Leiden vs MeSH" 교집합과 동일)만 흐름에 포함한다. 하나의 그림으로
`keyword_taxonomy_comparison.md`의 "전통 3대 질환이 여러 커뮤니티로
흩어진다" 같은 서술을 교차하는 리본 패턴으로 직접 보여준다.
"""
import json
from collections import Counter
from pathlib import Path

import plotly.graph_objects as go

from analysis.data import load_dataframes
from analysis.keyword_dictionary import build_dictionary
from analysis.keyword_landscape import build_landscape_graph, detect_communities
from analysis.mesh_mapping import CACHE_PATH, MESH_TOP_LEVEL
from analysis.keyword_taxonomy_stats import _mesh_primary_branch
from analysis.viz import CATEGORICAL

OUTPUT_DIR = Path(__file__).resolve().parent / "output" / "keyword_taxonomy"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TIER_COLORS = [CATEGORICAL[0], CATEGORICAL[2], CATEGORICAL[4]]  # 수작업 / MeSH / Leiden


def build_flows() -> tuple[dict, list[tuple[str, str, int]], list[tuple[str, str, int]]]:
    data = load_dataframes()
    manual = {kw: cat for kw, _, cat in build_dictionary()}
    g, pk = build_landscape_graph(data["papers"], data["keywords"], data["paper_keywords"])
    communities, node_to_comm = detect_communities(g)
    comm_label = {i: f"커뮤니티 #{i}" for i in range(len(communities))}

    mesh_cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    mesh_branch_raw = {kw: _mesh_primary_branch(v) for kw, v in mesh_cache.items()}
    mesh_branch = {kw: b for kw, b in mesh_branch_raw.items() if b is not None}

    common = sorted(set(manual) & set(node_to_comm) & set(mesh_branch))

    flow_a = Counter()  # 수작업 -> MeSH
    flow_b = Counter()  # MeSH -> Leiden
    for kw in common:
        m_cat = manual[kw]
        mesh_label = f"MeSH {mesh_branch[kw]} ({MESH_TOP_LEVEL.get(mesh_branch[kw], '?')})"
        comm = comm_label[node_to_comm[kw]]
        flow_a[(m_cat, mesh_label)] += 1
        flow_b[(mesh_label, comm)] += 1

    return {"common": common, "manual": manual, "mesh_branch": mesh_branch, "comm_label": comm_label,
            "node_to_comm": node_to_comm}, \
        [(a, b, n) for (a, b), n in flow_a.items()], \
        [(a, b, n) for (a, b), n in flow_b.items()]


def chart_sankey() -> None:
    meta, flow_a, flow_b = build_flows()

    tier1 = sorted({a for a, _, _ in flow_a})
    tier2 = sorted({b for _, b, _ in flow_a} | {a for a, _, _ in flow_b})
    tier3 = sorted({b for _, b, _ in flow_b}, key=lambda x: int(x.split("#")[1]))

    labels = tier1 + tier2 + tier3
    index = {label: i for i, label in enumerate(labels)}
    node_colors = (
        [TIER_COLORS[0]] * len(tier1) + [TIER_COLORS[1]] * len(tier2) + [TIER_COLORS[2]] * len(tier3)
    )

    def rgba(hex_color: str, alpha: float) -> str:
        h = hex_color.lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return f"rgba({r},{g},{b},{alpha})"

    link_source, link_target, link_value, link_color = [], [], [], []
    for a, b, n in flow_a + flow_b:
        link_source.append(index[a])
        link_target.append(index[b])
        link_value.append(n)
        link_color.append(rgba(node_colors[index[a]], 0.35))

    fig = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(
            label=labels,
            color=node_colors,
            pad=14,
            thickness=16,
            line=dict(color="#fcfcfb", width=0.5),
        ),
        link=dict(source=link_source, target=link_target, value=link_value, color=link_color),
    ))
    fig.update_layout(
        title=dict(
            text="키워드 분류 3단 흐름 — 수작업 카테고리 → MeSH 최상위 브랜치 → Leiden 커뮤니티"
                 f" (세 체계 모두에 라벨이 있는 {len(meta['common'])}개 키워드)",
            font=dict(size=15, color="#0b0b0b"),
        ),
        font=dict(family="Malgun Gothic", size=11, color="#0b0b0b"),
        paper_bgcolor="#fcfcfb",
        plot_bgcolor="#fcfcfb",
        width=1400,
        height=900,
        margin=dict(l=20, r=20, t=60, b=20),
    )

    fig.write_image(str(OUTPUT_DIR / "keyword_taxonomy_sankey.png"), scale=2)
    fig.write_html(str(OUTPUT_DIR / "keyword_taxonomy_sankey.html"), include_plotlyjs="cdn")


if __name__ == "__main__":
    chart_sankey()
    print("wrote keyword_taxonomy_sankey.png / .html")
