# analysis/output/ 구조

| 폴더/파일 | 내용 | 생성 스크립트 |
|---|---|---|
| `synthesis.md` | 종합 제언(3대 실행 제언) — 전체를 종합하는 최종 문서 | `analysis/synthesis.py` |
| `pillar1/` | 증거수준(LOE) 진화 | `analysis/pillar1_loe.py` |
| `pillar2/` | 연구주제 진화(전통/신흥/디지털헬스 키워드 버킷) | `analysis/pillar2_keywords.py` |
| `pillar3/` | 다학제 협력 네트워크 | `analysis/pillar3_network.py` |
| `pillar4/` | 국제 트렌드 동기화(Citation Age) | `analysis/pillar4_citation_age.py` |
| `impact/` | View/Download/Citation 영향력 분석 | `analysis/impact_analysis.py` |
| `keyword_taxonomy/` | 키워드 사전 + 3원 분류 대조(수작업/Leiden/MeSH) | `keyword_dictionary.py`, `keyword_landscape.py`, `keyword_sankey.py`, `keyword_taxonomy_stats.py`, `mesh_mapping.py`, `mesh_summary.py` |

`keyword_taxonomy/`에서 먼저 읽을 문서 순서: `keyword_dictionary.md`(사전 자체) → `keyword_dictionary_methodology.md`(어떻게 만들었나) → `keyword_dictionary_mesh.md`(MeSH 대조) → `bucket_boundary_rationale.md`(전통/신흥 버킷 경계를 질환 명명 연도로 재검증) → `keyword_taxonomy_comparison.md`(수작업/Leiden/MeSH 종합 비교, 결론) → `pillar2_three_axis_comparison.md`(Pillar 2 핵심 서사를 3축으로 재검증).

`keyword_taxonomy/`의 `keyword_dictionary_manual.csv` / `_mesh.csv` / `_leiden.csv`는 같은 476개 키워드를 분류 방식별로 각각 표 형태로 담은 것이다(`keyword_dictionary_csv.py`) — 그 방식이 커버 못 하는 키워드는 빈 칸으로 남겨뒀다(예: Leiden은 등장 2회 미만 키워드를 다루지 않는다).

각 스크립트는 `python -m analysis.<모듈명>`으로 다시 실행하면 해당 폴더의 산출물을 재생성한다.
