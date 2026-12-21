# 아키텍처와 데이터 흐름

이 문서는 현재 코드 기준(`main`, PR #2 병합 커밋 `5ec4c89` 이후)으로 EAAI 백엔드가 요청 하나를 어떻게 처리하는지,
그리고 응답 안의 값 중 무엇이 실제 공공데이터이고 무엇이 예시(데모) 값인지를 설명한다.

## 1. 구성 요소

```
frontend/ (React + TypeScript + Vite + Tailwind)
   │  POST /api/analyze-export, GET /api/health, GET /api/ready
   ▼
main.py (FastAPI)
   ├─ 미들웨어: X-Request-ID, 요청 로그(경로·상태·소요시간만), 예외 → 500 JSON
   ├─ per-IP 분당 요청 제한(429), 동시 분석 수 제한(Semaphore), 요청 타임아웃(503)
   └─ _run_pipeline()  ── 스레드풀에서 동기 실행
        Company Agent → Market Agent → Risk Agent → Regulation Agent
          → Score Engine → Strategy Agent(LLM 선택) → Reviewer Agent(LLM 선택)
          → provenance 생성 → AnalyzeExportResponse
```

| 모듈 | 역할 | 결정적? |
|---|---|---|
| `agents/company_agent.py` | 기업 규모·수출 경험·식품 여부로 준비도 점수(35~100) 산정 | 예 |
| `agents/market_agent.py` + `services/public_data_service.py` | 후보 국가와 시장 지표. **항상 예시값**(KOTRA 어댑터가 자리표시자) | 예 |
| `agents/risk_agent.py` + `services/adapters/ksure_adapter.py` | K-SURE 국가별 업종별 위험지수(RI1~RI5). 실패·미지원 국가는 예시값 | 예(같은 데이터셋이면) |
| `agents/regulation_agent.py` | 필수 인증·규제 메모. **항상 예시값** | 예 |
| `services/score_engine.py` | 6개 지표 가중 합산(정수 연산, half-even) → 상위 3개국 + 사용자가 고른 국가 | 예 |
| `agents/strategy_agent.py` | 추천 국가 확정(점수 1위) + 전략 문장. `AI_MODE=real` 이면 OpenRouter | 국가는 예, 문장은 LLM 이면 아니오 |
| `agents/reviewer_agent.py` | 전략 검토. mock/실패 시 규칙 기반 | 문장은 LLM 이면 아니오 |
| `services/ai_grounding.py` | LLM 문장의 근거 검사, 위반 필드만 결정적 문장으로 복원 | 예 |
| `services/provenance.py` | 응답의 출처·재현 정보 | — |
| `services/log_safety.py` | 로그의 키 마스킹, 외부 라이브러리 DEBUG 로그 차단 | — |

## 2. 실제 데이터와 예시 데이터

데이터셋 정보(공공데이터포털 명세·이용 조건)와 수상 포스터와의 대조는 [data_sources.md](./data_sources.md)에 따로 정리했다.

| 응답 항목 | 출처 | 비고 |
|---|---|---|
| `country_scores[].risk_index`, `risk_score` | K-SURE `riskindex` API (`PUBLIC_DATA_MODE=real` + 키) | 국가마다 live/cached/mock 이 다를 수 있다 |
| `country_scores[].market_size`, `growth_potential`, `competition_intensity`, `export_fit` | `public_data_service._get_mock_country_market_data` 의 고정 표 | 항상 예시값 |
| `required_certifications`, `regulation_notes` | `_get_mock_single_regulation_data` 고정 표 | 항상 예시값 |
| `risk_summary[].exchange_risk` 등 세부 위험 | mock 이면 고정 표, K-SURE 연결 시에는 `overall_risk` 만 RI 에서 유도하고 나머지는 기본값 `Medium` | 예시값 |
| `executive_summary`, `strategy`, `roadmap` | `AI_MODE=mock`: 결정적 템플릿 / `real`: LLM(근거 검사 후) | `provenance.ai_generated_fields` |

K-SURE 매핑 국가는 미국·베트남·아랍에미리트·일본 4개다(`ksure_adapter.COUNTRY_MAP`, 실제 응답에서 확인한 이름·코드만). 독일 등 다른 국가는
실데이터 모드에서도 `fallback_reason=country_not_mapped` 로 예시 위험값을 쓴다. 따라서 한 응답의 순위표에
실데이터 위험지수 국가와 예시 위험값 국가가 섞일 수 있고, `country_scores[].data_source` 와
`provenance.country_risk_sources` 가 국가별로 이를 구분한다.

### `fallback_reason` 값

| 값 | 뜻 |
|---|---|
| `public_data_mode_mock` | 서버가 `PUBLIC_DATA_MODE=mock` 으로 실행 중 |
| `no_api_key` | 실데이터 모드지만 `KSURE_API_KEY` 없음 |
| `country_not_mapped` | K-SURE 국가명 매핑 대상이 아닌 국가 |
| `country_not_in_dataset` | 받은 데이터셋에 그 국가 행이 없음 |
| `cold_fetch_failed` | 캐시가 비어 있는 상태에서 이번 조회가 실패 |
| `upstream_cooldown` | 직전 조회 실패 후 쿨다운 중이라 외부 호출을 생략 |
| `refresh_in_progress` | 다른 요청/웜업이 조회 중이라 기다리지 않고 대체 |
| `adapter_not_implemented` | KOTRA/EXIM — 어댑터가 빈 값을 돌려주는 자리표시자 |

## 3. K-SURE 조회와 캐시 상태

```
get_dataset()
 ├─ fresh 캐시(기본 30분) 유효 ───────────────► live, 외부 호출 0
 ├─ 키 없음 ─────────────────────────────────► (stale 있으면 cached) 없으면 mock(no_api_key)
 ├─ 실패 쿨다운 중 ──────────────────────────► stale 있으면 cached, 없으면 mock(upstream_cooldown)
 ├─ stale(최근 성공, 최대 24시간) 있음 ───────► cached 즉시 반환 + 백그라운드 갱신 1개(single-flight)
 └─ 캐시 없음(cold)
      ├─ 다른 갱신 진행 중 ─────────────────► mock(refresh_in_progress), 기다리지 않음
      └─ 리더 요청이 직접 조회(콜드 예산 기본 15초)
           ├─ 성공: 받은 건수 == totalCount, 필수 국가 1개 이상 ─► live, 캐시·지문(SHA-256) 저장
           ├─ 부분 응답(건수 불일치·중간 실패·총건수 변경) ─► 캐시 그대로(기존 정상 캐시 유지) + 쿨다운
           └─ 실패: 쿨다운 시작(기본 60초, 429 의 Retry-After 가 길면 그 값) ─► mock(cold_fetch_failed)

_scan_pages(): numOfRows=1000 → totalCount+여유로 1~2회에 전체 수신. 서버가 행 수를 제한하면 그 크기로 나누되
               KSURE_MAX_PAGES(요청 수 상한)를 넘으면 보내지 않음. 국가를 찾아도 멈추지 않음, 실패하면 중단
_fetch_ksure_page(): timeout/연결 오류/5xx 만 재시도(기본 2회), 401·403·429·resultCode 22·XML 응답은 즉시 포기,
                     스캔 마감 시각 안에서만 재시도하고 read timeout 도 남은 시간으로 줄인다
```

상태는 `/api/ready` 의 `ksure` 블록(`state`, `cache_age_seconds`, `last_success_at`, `last_error`,
`last_failure_kind`, `cooldown_remaining_seconds`, `rows_cached`, `cache_total_count`, `last_scan`)과 분석 응답의 `data_sources[0]`(`data_status`, `fetched_at`,
`cache_age_seconds`, `is_stale`, `fallback_reason`)로 확인한다. 시각은 타임존 오프셋이 붙은 ISO-8601 이다.

캐시는 프로세스 메모리에 있다. 그래서 워커 1개를 전제로 하고(`Dockerfile`, `Procfile`, `render.yaml` 모두
`--workers 1`), 재시작하면 사라진다. `ENABLE_CACHE_PERSISTENCE=true` 면 성공한 데이터셋을 JSON 파일로 남기고
기동 시 stale 로 읽는다(기본 꺼짐).

## 4. LLM 경로와 검증 장치

```
ai_context(입력 근거) ─► run_ai_json_task()
                          ├─ AI_MODE=mock ──────────────► 결정적 템플릿 (외부 호출 없음)
                          ├─ 키 없음/예외/타임아웃 ────────► 결정적 템플릿 + fallback_reason
                          └─ OpenRouter (strict JSON Schema, temperature 0.2, SDK 재시도 0)
                                  │
                normalize_ai_strategy()   형식 검증: 타입이 틀린 필드는 결정적 값으로
                                  │
                enforce_grounding()       내용 검증: 근거 없는 숫자 / 후보 밖 국가 /
                                  │                  추천 국가 누락 / 필수 인증 누락 → 해당 필드만 복원
                Reviewer (같은 두 단계를 수정안에도 적용)
```

추천 국가는 LLM 이 정하지 않는다. `strategy_agent.generate_strategy` 가 점수 1위를 고르고, LLM 은 그 국가에 대한
문장만 쓴다. 근거 검사 결과는 `ai_metadata.grounding`, `review.grounding`, `provenance.ai_fields_replaced_by_grounding`
에 남는다.

## 5. provenance (응답의 출처·재현 정보)

```json
"provenance": {
  "generated_at": "…",
  "input_sha256": "…",
  "score_engine_version": "3",
  "score_weights": {"market_size": 0.2, "growth_potential": 0.2, "export_fit": 0.25,
                    "competition_score": 0.1, "risk_score": 0.2, "company_readiness": 0.05},
  "public_data_mode": "real", "ai_mode": "mock",
  "ksure_dataset_sha256": "…",
  "country_risk_sources": [{"country": "Vietnam", "risk_data_status": "live", "risk_index": "RI2",
                            "fetched_at": "…", "fallback_reason": null}],
  "example_data_fields": ["country_scores[].market_size", "…"],
  "deterministic_fields": ["recommended_country", "country_scores", "required_certifications"],
  "ai_generated_fields": [], "ai_fields_replaced_by_grounding": []
}
```

`input_sha256` + `score_engine_version` + `ksure_dataset_sha256` 가 같으면 `country_scores` 와
`recommended_country` 는 같아야 한다. 이 성질은 `tests/test_reproducibility.py` 가 고정한다.


### 전체 채점과 보고서 범위

v3의 `provenance.candidate_ranking`은 최종 순위대로 모든 후보를 담는다. 국가명으로
`country_risk_sources`를 연결하면 채점에 사용한 등급이 실측인지 예시인지 확인할 수 있다.
`fit_components`에서 기본점, 기업 규모, 시장 여건, 진입 장벽, 식품 가산점, 목표국 가산점,
100점 초과분 조정을 합하면 `export_fit`이다. 점수 재현에는 산식과 함께 예시 데이터·매핑 버전도 확인한다.

`country_scores`와 `risk_summary`에는 상위 3개국과 순위 밖 목표국만 같은 순서로 담는다.
전략 생성과 검토에도 이 나라들의 자료만 전달한다. 채점 내역 전체는 모델에 보내지 않는다.
