"""키워드 사전을 분류 방식별로 CSV 3종으로 내보낸다 — 수작업/MeSH/Leiden.

각 CSV는 476개 키워드 전체를 담되, 그 방식이 커버하지 못하는 키워드는
빈 칸으로 남긴다(예: Leiden은 등장 2회 미만 키워드를 다루지 않음, MeSH는
`term[MeSH Terms]` 확정 매칭에 실패한 키워드가 있음) — 억지로 채우지 않고
빈 칸 자체가 "이 방식은 이 키워드를 답하지 못한다"는 정보다. 엑셀에서 한글이
깨지지 않도록 utf-8-sig로 쓴다.
"""
import csv
import json
from pathlib import Path

from analysis.data import load_dataframes
from analysis.keyword_dictionary import build_dictionary
from analysis.keyword_landscape import build_landscape_graph, detect_communities
from analysis.mesh_mapping import CACHE_PATH, MESH_TOP_LEVEL

OUTPUT_DIR = Path(__file__).resolve().parent / "output" / "keyword_taxonomy"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def _write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def export_manual(entries: list[tuple[str, int, str]]) -> None:
    rows = [[kw, cnt, cat] for kw, cnt, cat in sorted(entries, key=lambda x: (-x[1], x[0]))]
    _write_csv(OUTPUT_DIR / "keyword_dictionary_manual.csv", ["keyword", "count", "category"], rows)


def export_mesh(entries: list[tuple[str, int, str]]) -> None:
    mesh_cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    rows = []
    for kw, cnt, _ in sorted(entries, key=lambda x: (-x[1], x[0])):
        v = mesh_cache.get(kw, {})
        matched = bool(v.get("matched"))
        canonical = v.get("canonical_name", "") if matched else ""
        meshui = v.get("meshui", "") if matched else ""
        trees = v.get("treenums") or []
        branches = sorted({t[0] for t in trees})
        branch_labels = ";".join(f"{b}({MESH_TOP_LEVEL.get(b, '?')})" for b in branches)
        is_qualifier_only = matched and branches and set(branches) == {"Y"}
        rows.append([kw, cnt, matched, canonical, meshui, branch_labels, is_qualifier_only])
    _write_csv(
        OUTPUT_DIR / "keyword_dictionary_mesh.csv",
        ["keyword", "count", "mesh_matched", "mesh_canonical_name", "mesh_ui", "mesh_tree_branches", "is_qualifier_only"],
        rows,
    )


def export_leiden(entries: list[tuple[str, int, str]]) -> None:
    data = load_dataframes()
    g, pk = build_landscape_graph(data["papers"], data["keywords"], data["paper_keywords"])
    communities, node_to_comm = detect_communities(g)
    rows = []
    for kw, cnt, _ in sorted(entries, key=lambda x: (-x[1], x[0])):
        in_network = kw in node_to_comm
        comm = node_to_comm.get(kw, "")
        comm_size = len(communities[comm]) if in_network else ""
        rows.append([kw, cnt, in_network, comm, comm_size])
    _write_csv(
        OUTPUT_DIR / "keyword_dictionary_leiden.csv",
        ["keyword", "count", "in_network", "leiden_community", "community_size"],
        rows,
    )


if __name__ == "__main__":
    entries = build_dictionary()
    export_manual(entries)
    export_mesh(entries)
    export_leiden(entries)
    print(f"wrote 3 CSVs for {len(entries)} keywords to {OUTPUT_DIR}")
