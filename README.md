# vertigo2026 — RVS 10년 서지 분석 (보류/아카이브)

Research in Vestibular Science(RVS) 최근 10년(vol.15 no.3 – vol.25 no.2, 247편)을 대상으로 한
비블리오메트릭 분석 프로젝트. 2026 대한평형의학회 포스터 발표를 위한 사전 공부 목적으로 시작했으나,
추가 논문화 계획이 없고 담당 업무도 아니라는 판단에 따라 **2026-08-11 기준 보류**되었다.
데이터 수집·4대 Pillar 분석·시각화까지는 완료된 상태이며, 향후 다른 서지분석/메타분석 작업에서
재사용할 수 있도록 이 상태 그대로 아카이빙한다.

배경과 진행 경위는 [paper_extractor/poster_project_proposal.md](paper_extractor/poster_project_proposal.md),
분석 과정의 세부 로그는 [paper_extractor/crawling_pipeline_plan.md](paper_extractor/crawling_pipeline_plan.md)
참고.

## 디렉토리 구조

```
vertigo2026/
  paper_extractor/
    crawler/            # e-rvs.org 크롤링 + 정규화 사전
      normalize/         # keyword/institution/department 등 정규화 사전
      parsers/, storage/, enrichment/
    analysis/            # Phase 2: 4대 Pillar + 영향력 분석 + 키워드 taxonomy
      data.py            # DB 로더 + 분기(period) 집계 헬퍼
      viz.py             # 차트 스타일 공용 유틸
      pillar1_loe.py ~ pillar4_citation_age.py
      impact_analysis.py, synthesis.py
      keyword_dictionary.py, mesh_mapping.py, keyword_landscape.py,
      keyword_taxonomy_stats.py, keyword_sankey.py
      output/            # 생성된 차트(PNG)·수치 근거(txt/csv/md) — 읽는 순서는 output/README.md 참고
    data/rvs.db           # 수집된 서지 데이터(SQLite)
  README.md               # (이 파일)
```

## 결과물 읽는 순서

`paper_extractor/analysis/output/README.md`에 전체 산출물(차트·통계·문서)의 폴더 구조와 권장 읽기 순서가
정리되어 있다.

## 재사용 가능 모듈 (다음 서지분석/메타분석 작업용)

아래는 RVS 고유 데이터에 종속되지 않고, 다른 저널/데이터셋에도 그대로 또는 약간의 수정으로
가져다 쓸 수 있는 범용 모듈이다.

| 모듈 | 재사용 포인트 |
|---|---|
| [`analysis/viz.py`](paper_extractor/analysis/viz.py) | `save_fig`/`output_path`/`style_axes` + 색상 상수. 도메인 무관하게 어떤 matplotlib 분석에도 바로 적용 가능한 범용 차트 유틸리티. |
| [`crawler/normalize/`](paper_extractor/crawler/normalize/) | `_fold()`(accent/apostrophe-불문 텍스트 정규화) + 키워드/기관명 정규화 사전 패턴. 다른 저널의 키워드·기관명 정규화에도 그대로 이식 가능. |
| [`analysis/mesh_mapping.py`](paper_extractor/analysis/mesh_mapping.py) | PubMed MeSH E-utils 조회 + 캐싱. 의학 키워드를 다루는 어떤 서지분석에도 재사용 가능. |
| [`analysis/keyword_taxonomy_stats.py`](paper_extractor/analysis/keyword_taxonomy_stats.py) | ARI/NMI, Louvain/Leiden 다중시드 안정성 검증 함수. 두 개 이상의 분류체계를 비교해야 하는 어떤 상황에도 적용 가능. |
| [`analysis/keyword_landscape.py`](paper_extractor/analysis/keyword_landscape.py) | 키워드 동시출현 네트워크 구축 + 커뮤니티 탐지(Leiden) 파이프라인. 다른 저널 키워드 네트워크 분석의 골격으로 재사용 가능. |
| [`analysis/data.py`](paper_extractor/analysis/data.py) | `add_period()` — 연도가 아닌 분기(호) 단위로 집계하는 패턴. 반년치만 있는 첫/마지막 해 문제를 구조적으로 해소하는 접근으로, 다음 서지분석에서도 출발점으로 쓸 만함. |

`pillar1_loe.py` ~ `pillar4_citation_age.py`, `impact_analysis.py`는 RVS 고유의 버킷 정의(전통/신흥
질환 등)가 하드코딩되어 있어 직접 재사용보다는 "이런 식으로 짰다"는 참고 템플릿에 가깝다.
