# 품목별 데이터와 추천 점수

`POST /api/analyze-export`의 선택 필드 `hs_code`에는 앞자리 0을 포함한 HS 6자리 또는 HSK 10자리 문자열을 넣습니다. 직접 입력한 값이 우선입니다. 없으면 김치(2005991000), 라면(190230), 립스틱(330410) 및 해당 영문 예시만 자동 제안합니다. 품목군이 넓을 수 있어 실제 신고 코드는 별도로 확인해야 합니다. 외부 무역 API로 제품명·회사명·소재지를 보내지 않습니다.

| 자료 | 점수 반영 방식 |
|---|---|
| [UN Comtrade](https://comtrade.un.org/en/api-docs) | 시장 규모 20%. 직전 4개 연도 중 모든 후보국의 HS 6자리 전 세계 수입액이 있는 최신 연도를 선택합니다. 미국 달러 수입액의 상용로그에 10을 곱해 0~100점으로 제한합니다. |
| [관세청 품목별 국가별 수출입실적](https://www.data.go.kr/data/15100475/openapi.do) | 성장성 20%. 최근 두 개의 완료 연도에 월별 수출액이 모두 있고 전년도 합계가 양수일 때 한국의 수출 증감률을 계산합니다. 70점에 증감률 수치를 더하고 40~100점으로 제한합니다. 수출 추세와 현지 시장 전체의 성장률은 다를 수 있습니다. |
| K-SURE | 위험 20%. 국가·업종별 연결 여부와 예시 대체 사유는 `provenance.country_risk_sources`에 기록합니다. |
| KOTRA 수출유망추천정보 | HS 6자리 일치 건 중 수출 규모별 원점수를 표시합니다. 경험 단계에 임의로 대응시키지 않습니다. |
| KOTRA 상품DB | 최근 10건 중 HS 앞 6자리가 일치하고 KOTRA 원문 링크가 확인된 자료만 표시합니다. 전수 검색에는 한계가 있습니다. |

무역 지표의 정수 변환식은 EAAI의 자체 가정입니다. 예측 정확도를 검증한 모형은 아닙니다. 채점에 필요한 자료가 부족하면 해당 지표만 전 후보국에 동일한 방식으로 예시값을 적용합니다. 수출 적합성·경쟁 여건에는 예시 자료가 포함되며 인증과 환율도 예시입니다.

`provenance.trade`에 조회 시각, 캐시 여부, 사용 기간, 국가별 원자료와 대체 전후 값, 자료 지문을 기록합니다. 산식 버전은 `trade-v1`입니다. 기존 최종 점수 가중치와 반올림 규칙은 v3 그대로입니다. KOTRA의 두 자료는 참고용으로만 표시합니다.

외부 요청은 서버에서 병렬로 실행합니다. 동일 요청을 합치고 성공 6시간, 실패·빈 값 2분 동안 프로세스별로 캐시합니다. 무역 자료는 최대 7초 기다린 후 도착한 지표로 분석을 계속합니다. 새 통계는 캐시 만료 후 다음 분석에서 조회합니다. K-SURE는 별도 캐시 정책을 적용합니다.

---

# 이전 배포 버전과 수상 당시의 비교 기록

아래 내용은 품목별 무역 통계 연동 전 코드에 대한 기록입니다.

이 문서는 당시 코드(`main`, PR #2 병합 커밋 `5ec4c89` 이후) 기준으로 EAAI 가 **실제로 호출하는 공공데이터**와
**코드 안의 예시(데모) 값**을 가르고, 수상 포스터의 설명과 현재 구현을 항목별로 대조한다.
수상 증빙 원본(`docs/awards/`)은 열람만 했고 수정하지 않았다.

## 1. 실제로 호출하는 외부 데이터: K-SURE 하나

| 항목 | 내용 | 근거 |
|---|---|---|
| 데이터셋 | 한국무역보험공사_국가별 업종별 위험지수 (공공데이터포털 오픈API, 데이터 ID 15132755) | [포털 페이지](https://www.data.go.kr/data/15132755/openapi.do) |
| 제공기관 / 담당부서 | 한국무역보험공사 / AI디지털총괄실 | 같은 페이지 |
| 호출 주소 | `https://apis.data.go.kr/B552696/ksight/riskindex` (오퍼레이션 `riskindex`) | `services/adapters/ksure_adapter.py:13`, 포털 명세 |
| 요청 변수 | `serviceKey`, `pageNo`, `numOfRows`(필수). 코드는 `_type=json` 을 함께 보내고, `numOfRows` 는 1회차 1000, 이후 `totalCount`+여유로 정한다(아래) | `ksure_adapter._request_page_once`, `_scan_pages` |
| 응답 필드(포털 명세) | `riskIdx`(정수, 리스크인덱스), `ctryCd`, `ctryNm`, `biztypCd`, `biztypNm`, `totalCount` 등. **기준일(기준년월) 필드는 명세에 없다** | 포털 명세 |
| 코드가 쓰는 필드 | `ctryNm`·`ctryCd`(국가 매칭, 실제 응답에서 확인한 이름·코드만), `biztypNm`·`biztypCd`(업종 매칭: 이름 → KSIC 코드 → 부분 일치 → 국가 대표값), `riskIdx`(점수), `totalCount`(완전 조회 판정) | `ksure_adapter.COUNTRY_MAP`, `_select_item_for_industry`, `_scan_pages` |
| 이용허락범위 | "이용허락범위 제한 없음" (공공누리 유형 표기 없음), 비용 무료 | 포털 페이지(2026-12-14 조회) |
| 출처 표시 의무 | 포털 정책상 출처표시 조건은 공공누리 유형(제1~4유형)에 따라 붙는다. 이 데이터셋에는 유형 표기가 없어 명시된 출처표시 의무는 확인되지 않았다. 앱은 응답·화면에 데이터셋 이름을 계속 표시한다 | [포털 이용허락 정책](https://www.data.go.kr/ugs/selectPortalPolicyView.do) |
| 트래픽 | 개발계정 5,000 (포털 표기에 단위 없음, 포털 관례상 일일 호출 수), 운영계정은 활용사례 등록 시 신청하면 증가 가능 | 포털 페이지 |
| 심의 | 개발단계 자동승인 / 운영단계 심의승인 신청 가능 | 포털 페이지 |
| 갱신 주기 | 포털 상단 "실시간", 설명문 "일 단위로 업데이트" (두 표기가 다르다) | 포털 페이지 |

같은 기관의 파일데이터 "국가별 업종별 위험지수(RISK INDEX)"(데이터 ID 15143291, CSV, `기준년월` 열 포함)도
있지만 이 저장소는 사용하지 않는다.

한 번의 전체 조회는 `numOfRows`·`totalCount` 로 데이터셋 전체를 받는다. 처음에는 1000행을 요청하고, `totalCount` 가 더 크면
`totalCount`+여유(10%, 최소 100행)로 한 번 더 요청한다. 한 번 완전히 받은 뒤에는 직전 총건수+여유로 1회에 받는다.
받은 건수가 `totalCount` 와 같을 때만 캐시에 넣는다(부분 응답이면 기존 캐시 유지). 2026-12-15 실제 데이터는 1,994행,
서로 다른 국가 161개였고 요청 2회(1000 → 2193)로 모두 받았다 [실제 API, verification.md 10절].
조회 결과는 30분 동안 캐시하고(최대 24시간 stale 재사용), 실패하면 60초 동안 다시 묻지 않는다. 그래서 개발계정
5,000건 한도에서 정상 운영 시 호출량은 대략 "30분마다 1회(처음·총건수가 여유보다 많이 늘었을 때 2회)", 하루 약 48~96회다
**[추정 — 코드 설정값 기준 계산]**.

## 2. 응답 항목별 출처와 대체 조건

| 응답 항목 | 실데이터 경로 | 예시 데이터 경로 | 예시로 바뀌는 조건 (`fallback_reason`) |
|---|---|---|---|
| `country_scores[].risk_index`, `risk_score` (최종 점수의 20%) | K-SURE `riskIdx` → RI1 100 · RI2 85 · RI3 65 · RI4 40 · RI5 20 (`services/score_engine.py:9`, `:76`) | 예시 위험 표의 `overall_risk` 를 위험등급으로 근사 (`score_engine.py:18`, `public_data_service.py:261`) | 서버가 mock 모드(`public_data_mode_mock`), 키 없음(`no_api_key`), 매핑 4개국 밖(`country_not_mapped`), 데이터셋에 그 국가 없음(`country_not_in_dataset`), 콜드 조회 실패(`cold_fetch_failed`), 실패 후 쿨다운(`upstream_cooldown`), 다른 조회 진행 중(`refresh_in_progress`) |
| `risk_summary[].overall_risk` | `riskIdx` 1~2 Low, 3~4 Medium, 5 High (`public_data_service.py:581`) | 예시 위험 표 | 위와 같음 |
| `risk_summary[]` 환율·결제·물류·규제 위험 | 없음 | 실데이터 국가도 `Medium` 기본값, 그 외 예시 표 | **항상 예시** |
| 시장규모·성장성·경쟁도·수출 적합도 (최종 점수의 75%) | 없음 (KOTRA 어댑터 자리표시자) | `_get_mock_country_market_data` 고정 표 (`public_data_service.py:129`) | **항상 예시** (`adapter_not_implemented`) |
| 필수 인증·규제 메모 | 없음 | `_get_mock_single_regulation_data` (`public_data_service.py:330`) | **항상 예시** |
| 환율 | 없음 (EXIM 어댑터 자리표시자) | `_get_mock_exchange_data` (`public_data_service.py:425`) | **항상 예시** |
| 요약·전략·로드맵 문장 | `AI_MODE=real` + 키: OpenRouter LLM(근거 검사 후) | 결정적 템플릿 | `AI_MODE=mock`(기본), 키 없음, 호출 실패·형식 오류 |

K-SURE 매핑 국가는 미국·베트남·아랍에미리트·일본 4개다(`ksure_adapter.COUNTRY_MAP`). 실제 응답의 표기는 `미국`·`베트남`·`일본`, 아랍에미리트는 `아랍에미리트 연합`(코드 `AE`)이다. 독일이나 사용자가 고른 다른
국가는 실데이터 모드에서도 예시 위험값을 쓴다. 한 응답 안에 실데이터 국가와 예시 국가가 섞일 수 있고,
`country_scores[].data_source`, `provenance.country_risk_sources[]` 가 국가별로 구분한다.

### 화면에서 바뀌는 곳

| 화면 위치 | 실데이터일 때 | 예시 데이터일 때 | 기준 |
|---|---|---|---|
| 상단 배지, 히어로 "Data sources" 줄, 첫 화면 "Public Data Sources" | `K-SURE LIVE`/`CACHED`, K-SURE 활성 | `K-SURE DEMO DATA`, K-SURE 비활성 | `/api/ready` 의 `ksure.state` |
| 같은 자리의 KOTRA·EXIM | 항상 "KOTRA 미연동"·"EXIM 미연동"(비활성) | 같음 | 고정(어댑터가 자리표시자) |
| 결과 상단 안내문 | 없음 | 대체 사유에 맞는 문장(예: "K-SURE API 응답이 불안정해 위험지수는 데모 데이터로 계산했습니다") | 추천 국가의 `fallback_reason` |
| 시장·인증 안내문 | 항상 "시장규모·성장성·경쟁도·인증 요건은 예시(데모) 값입니다(KOTRA·EXIM 미연동)" | 같음 | 고정 |
| 데이터 출처 패널의 KOTRA·EXIM 카드 | 항상 "미연동 · Demo data" | 같음 | 고정 |
| 분석 전 배너 | "K-SURE 위험지수 API: 키·real 모드에서만 실데이터 · KOTRA / EXIM 미연동(예시 데이터)", 배지 "K-SURE 키 필요"·"KOTRA · EXIM 미연동" | 같음 | 고정 (4단계에서 "K-SURE 실데이터 연동 지원"·"K-SURE Ready" 를 바꿈) |
| 국가별 리스크 카드 배지 | `K-SURE LIVE`/`CACHED` | `DEMO DATA` | 국가별 `provenance.country_risk_sources` |
| 점수 근거 문장·PDF | "K-SURE 위험등급 RIx" | "데모 위험등급 RIx" | 국가별 `data_source` |
| PDF 공공데이터 표 | 마지막 줄 "Market · Certification: 예시(데모) 값 · KOTRA·EXIM 미연동" | 같음 | 고정 |

화면 확인은 Playwright 로 했다([verification.md 6절](./verification.md#6-화면-확인-합성)).

## 3. KOTRA·EXIM 어댑터는 자리표시자다

`services/adapters/kotra_adapter.py`(함수 5개)와 `services/adapters/exim_adapter.py`(함수 1개)는 모두 빈 리스트나
빈 딕셔너리만 돌려준다. `public_data_service` 는 빈 값을 받으면 예시 표로 대체한다. 실데이터 정규화 함수
`_normalize_market_data_from_real_sources` 도 예시 표를 그대로 돌려준다(`public_data_service.py:482`).
이 두 파일의 내용은 최초 커밋(`707a169`, 2026-07-22)부터 현재까지 한 번도 바뀌지 않았다(git blob 동일).

## 4. 수상 포스터와 현재 구현 대조

포스터: `docs/awards/제품서비스개발_우수상_EAAI.pdf` (1쪽, "제14회 산업통상부 공공데이터 활용 아이디어 공모전 /
제품 및 서비스 개발 부문 우수상 / 한국무역보험공사 사장상"). PDF 메타데이터의 생성일은 2026-08-26 이다.

| 포스터의 설명 | 현재 코드 | 판정 |
|---|---|---|
| 입력: 기업 규모·산업 분야·제품명·수출 경험·목표 국가 | `AnalyzeExportRequest` 에 같은 5개 + 지역(`schemas.py`) | 일치 |
| 5개 에이전트(Company→Market→Risk→Regulation→Strategy) 순차 분석 | 5개 에이전트 + Score Engine + Reviewer Agent(`agents/`) | 일치 (Reviewer 는 포스터에 없음) |
| 공공데이터: (KOTRA) 해외시장뉴스 | `kotra_adapter.fetch_market_news` 는 `[]` 반환 | **불일치 — 미연동** |
| 공공데이터: (KOTRA) 국가정보 | `kotra_adapter.fetch_country_info` 는 `[]` 반환 | **불일치 — 미연동** |
| 공공데이터: (K-SURE) 국가별 업종별 위험지수 OpenAPI | `ksure_adapter` 가 `riskindex` 호출 | 일치 (실데이터 모드 + 키 + 4개국 조건). 연동 코드는 제출본부터 있음. 제출 당시 실제 응답 기록은 저장소에 없음. 2026-12-15 실제 API 로 전체 1,994행·4개국 매핑을 확인했고(verification.md 10절), 운영 배포에서도 같은 결과를 확인(11절). 장애 응답은 모의 서버로만 시험 |
| 타 기관 데이터: OpenAI GPT API | OpenAI Python SDK 로 OpenRouter 를 호출, 기본 모델 `openai/gpt-4o-mini`, 기본값 `AI_MODE=mock` | 부분 일치 (OpenRouter 경유, 기본 꺼짐) |
| 자체 Multi-Agent 분석 엔진 | `agents/`, `services/score_engine.py` | 일치 |
| Market Agent: 목표 시장의 시장성과 성장성 분석 | 산식은 있으나 입력은 고정 예시 표 | 부분 일치 (데이터는 예시) |
| Regulation Agent: 국가별 규제와 인증 요건 검토 | 고정 예시 표 | 부분 일치 (데이터는 예시) |
| Risk Agent / 핵심 기능: K-SURE 위험지수를 정량 반영 | 위험등급 → 위험 점수 변환, 가중치 20% | 일치 |
| 핵심 기능: 시장성·성장성·기업 적합도 3축 종합 평가 | 실제 산식은 6개 지표(시장규모 20·성장성 20·수출 적합도 25·경쟁도 10·위험 20·기업 준비도 5) | 부분 일치 (3축을 포함한 6지표) |
| Strategy Agent: 종합 평가로 최적 수출 국가 추천 | 점수 1위 = 추천 국가, LLM 은 문장만 작성 | 일치 |

### 제출 시점에 KOTRA 연동이 있었는가 (git 이력 근거)

- 태그 `v1.0.0` 은 커밋 `c332604`("Finalize EAAI for competition submission", 2026-07-23)를 가리킨다.
  이 커밋의 `kotra_adapter.py`·`exim_adapter.py` 는 최초 커밋과 같은 빈 함수다.
- 같은 시점 코드와 문서가 KOTRA 를 "준비된 구조"로 적고 있다: 전략 결과의 가정 문구 "KOTRA와 EXIM 정보는 현재 mock
  데이터 범위입니다"(`9179110` 부터), 화면 배지 "KOTRA Expandable", "KOTRA / EXIM 확장 구조 준비 완료"(`707a169` 부터),
  제출 당시 README "추후 KOTRA, K-SURE, 환율 API를 붙일 수 있도록", `docs/demo_scenario.md` "KOTRA, K-SURE,
  한국수출입은행 어댑터 구조까지 준비했습니다".
- 따라서 **이 저장소의 이력 안에서는 KOTRA 연동이 구현된 적이 없고, 제출 시점부터 확장 예정으로 표시돼 있었다.**
  최초 커밋 이전의 작업(다른 저장소나 로컬)에 연동이 있었는지는 **확인 불가**다.
- 포스터의 데이터 목록은 공모전(아이디어 공모전) 제출 기획 내용을 담은 것으로 보인다 **[추정]**.
