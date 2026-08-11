# 키워드 사전 제작 방법론

`keyword_dictionary.md`(고유 키워드 476종)를 어떻게 만들었는지 간략히 정리한다.

## 1. 데이터 출처

247편(2016 H2–2026 H1) 각 논문 상세 페이지의 저자 키워드 목록(`<li class="metadata-entry_k">` 안의 `<a>` 태그 각각이 키워드 하나)을 그대로 수집한 것이 원본이다. 총 508개 키워드 레코드가 수집됐고, 표기 정규화 후 고유 키워드는 476종으로 정리됐다.

## 2. 표기 정규화 (`crawler/normalize/keyword_dict.py`)

같은 개념이 다르게 표기된 경우를 병합했다. 실제 476종 전수를 검토해 다음 세 유형을 확인했다.

- **대소문자·단복수·하이픈**: 예) "Caloric test" / "Caloric tests" → "Caloric tests", "Semicircular canal" / "Semicircular canals" → "Semicircular canals"
- **발음기호·아포스트로피 변형**: "Menière disease", "Méniéreʼs disease", "Meniere's disease" 등 유니코드 변형이 다양해 개별 나열 대신 발음기호를 제거하고 아포스트로피를 표준형으로 접는 `_fold()` 함수로 일괄 처리했다. 이 통합으로 "Meniere disease"가 15편 → 19편으로 늘었다(이전에는 변형 표기 4편이 별도 항목으로 흩어져 있었다).
- **원저널 자체 오탈자**: 예) "PLabyrinth" → "Pneumolabyrinth"(해당 논문 제목으로 원래 의미 확인 후 교정)

**병합 원칙**: 임상적으로 모호한 경우(예: "Vestibular neuritis" vs "Vestibular neuronitis", "Migraine" vs "Migraine disorders")는 서로 다른 개념일 수 있어 자동 병합하지 않고 그대로 두었다.

## 3. 데이터 자체의 예외 두 가지

사전을 만들면서 원저널 사이트(e-rvs.org) 원문 HTML을 직접 대조해 확인한 두 가지 예외가 있다.

1. **사이트 메타데이터 오류**: paper_id=894의 키워드 목록 첫 항목이 "Keywords"라는 라벨 텍스트 자체다. 크롤러 버그가 아니라 원본 사이트에 `<a term=Keywords>Keywords</a>`가 실제로 그렇게 박혀 있음을 확인했다. 집계 시에만 제외하고(`is_junk_keyword()`), DB의 원본 값은 그대로 보존했다.
2. **일반어 단독 키워드**: "Age", "Position", "Risk", "Factors", "Criteria", "Head", "Injury", "Behavior", "Compensation", "Sleep", "Diagnosis", "Orthostatic" 등 12종은 크롤러가 긴 구절을 잘못 쪼갠 게 아니라, 원저널 사이트가 실제로 그렇게 개별 키워드로 등록해 둔 것이다(예: paper_id=827은 "Head"와 "Injury"가 각각 독립된 `<a>` 태그). 억지로 합치거나 버리지 않고 "일반어(저정보)" 카테고리로 분리해 표시했다.

## 4. 카테고리 분류

476종 전체를 한 개씩 수작업 검토하지는 않았다. 대신:

1. 빈도 상위 구간과 임상적으로 익숙한 용어들을 직접 확인해 카테고리별 명시적 용어집합(질환명·증상·검사기법·해부생리·치료·디지털헬스·역학/인구집단·연구방법론·기초연구·일반어)을 구성하고,
2. 그 집합에 없는 나머지는 접미사·패턴 정규식(예: "-syndrome"/"-itis"는 질환명, "nystagmus"/"vertigo"는 증상)으로 보조 분류했으며,
3. 그래도 걸리지 않는 항목은 "기타"로 남겨 억지로 분류하지 않았다.

결과를 검토해 처음에 "기타"로 남았던 31종 중 24종은 재확인 후 적절한 카테고리로 재배치했고(예: "Orthostatic hypotension"→질환명, "Suppression"→검사기법), 끝까지 애매한 7종(예: "Laboratories", "Lasers")만 "기타"로 남겼다.

**한계**: 이 분류는 규칙 기반 자동 분류이며 476종 전체를 임상적으로 정밀 검증한 것은 아니다. 포스터 등 외부 발표 자료에 특정 카테고리 수치를 인용할 때는 해당 카테고리 목록을 한 번 더 훑어보길 권한다.
