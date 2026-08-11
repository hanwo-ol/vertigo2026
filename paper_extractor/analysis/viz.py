"""dataviz 스킬의 검증된 기본 팔레트(references/palette.md)를 정적 matplotlib
포스터 차트에 맞게 적용한 공용 헬퍼. 포스터는 인쇄물이라 라이트 모드/hover
레이어는 쓰지 않고, 색상·마크 스펙만 가져온다.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import networkx as nx

# 한글 라벨/제목이 많아 시스템 한글 폰트를 지정한다(Windows 기본 탑재).
# 없는 환경에서도 최소한 마이너스 부호는 깨지지 않도록 unicode_minus는 유지.
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

OUTPUT_DIR = Path(__file__).resolve().parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


def output_path(subdir: str, filename: str) -> Path:
    """analysis/output/<subdir>/<filename> 경로를 만들고(없으면 생성) 반환한다.

    Pillar/영향력/키워드 사전 산출물이 output/ 바로 아래 한 폴더에 뒤섞여
    있던 걸 주제별 하위 폴더로 정리하면서 도입했다 — 새 산출물을 추가할 때도
    이 헬퍼로 서브폴더를 지정하면 output/ 최상위가 다시 어지러워지지 않는다.
    """
    d = OUTPUT_DIR / subdir
    d.mkdir(parents=True, exist_ok=True)
    return d / filename

# 카테고리형(명목) 8슬롯 — CVD 검증 완료된 고정 순서, 절대 임의로 섞지 않는다.
CATEGORICAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]

# 순차(ordinal) 블루 램프 — LOE Tier처럼 "순서가 곧 의미"인 경우에 사용
SEQUENTIAL_BLUE = {
    100: "#cde2fb", 150: "#b7d3f6", 200: "#9ec5f4", 250: "#86b6ef",
    300: "#6da7ec", 350: "#5598e7", 400: "#3987e5", 450: "#2a78d6",
    500: "#256abf", 550: "#1c5cab", 600: "#184f95", 650: "#104281", 700: "#0d366b",
}

# 차트 크롬 (라이트 모드 고정 — 인쇄물)
SURFACE = "#fcfcfb"
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRIDLINE = "#e1e0d9"
BASELINE = "#c3c2b7"


def style_axes(ax) -> None:
    ax.set_facecolor(SURFACE)
    ax.figure.set_facecolor(SURFACE)
    ax.grid(axis="y", color=GRIDLINE, linewidth=1, linestyle="-", zorder=0)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(BASELINE)
    ax.tick_params(colors=INK_MUTED, labelsize=9)
    ax.yaxis.set_major_locator(mticker.MaxNLocator(nbins=6))
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_color(INK_SECONDARY)


def save_fig(fig, name: str, dpi: int = 200, subdir: str | None = None) -> Path:
    path = output_path(subdir, f"{name}.png") if subdir else OUTPUT_DIR / f"{name}.png"
    fig.savefig(path, dpi=dpi, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    return path


def layout_by_component(g: "nx.Graph", k_scale: float = 1.6, seed: int = 7) -> dict:
    """컴포넌트별로 독립적으로 spring_layout을 돌린 뒤 나란히 이어 붙인다.

    떨어진 컴포넌트를 한 번에 spring_layout하면 전체 좌표가 하나의 박스로
    재정규화되면서, 조밀한 서브그래프의 내부 간격이 눌려 라벨이 겹친다
    (컴포넌트 간 거리가 벌어질수록 그 안의 상대 간격은 더 눌리는 구조).
    컴포넌트마다 별도로 레이아웃해 각자 좌표 박스를 온전히 쓰게 한 뒤,
    겹치지 않도록 가로로 이어 붙인다. (Pillar 3 전공과 네트워크에서 처음
    발견된 문제 — analysis.keyword_landscape 등 다른 네트워크 차트에서도
    재사용한다.)
    """
    pos: dict = {}
    comps = sorted(nx.connected_components(g), key=len, reverse=True)
    cursor_x = 0.0
    gap = 1.0
    for comp in comps:
        sub = g.subgraph(comp)
        n = sub.number_of_nodes()
        if n == 1:
            sub_pos = {next(iter(comp)): (0.0, 0.0)}
        else:
            k = k_scale / n ** 0.5
            sub_pos = nx.spring_layout(sub, seed=seed, k=k, iterations=500, weight=None)
        xs = [x for x, _ in sub_pos.values()]
        width = max(xs) - min(xs) if len(xs) > 1 else 0.0
        shift = cursor_x - min(xs)
        for node, (x, y) in sub_pos.items():
            pos[node] = (x + shift, y)
        cursor_x += width + gap
    return pos
