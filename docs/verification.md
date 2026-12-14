# 검증 방법과 결과

모든 수치에는 구분을 붙인다. **[실측]** 이 컴퓨터에서 직접 실행한 결과, **[합성]** 로컬 모의 서버·가짜 응답·
주입한 지연으로 얻은 결과, **[미검증]** 확인하지 못한 항목(이유를 적음).

측정 환경: Apple M2(8코어, 16GB), macOS 26.6.2, Python 3.11.18 가상환경(`requirements.txt` 고정 버전), Node 26 / npm 11.
같은 컴퓨터에서 다른 작업이 함께 돌았다(CPU 공유). 1단계(2026-12-13) 측정은 load average 를 기록하지 않았고,
2단계(2026-12-14) 재측정부터 실행 시작 시점의 load average 를 남겼다.
원래 코드는 `f583a2f` 를 `git archive` 로 풀어 같은 스크립트·같은 설정으로 측정했다.

## 1. 자동 테스트

```bash
python -m pytest -q          # 외부 네트워크 호출 없음. 모의 서버는 127.0.0.1:8160~8189 사용
cd frontend && npm run build # tsc -b + vite build
```

| 구분 | 원래 커밋 `f583a2f` | 1단계 끝 `ecf3f50` | 2단계 끝 `e8b77ed` | 3단계 끝 | 4단계(공개 준비) |
|---|---|---|---|---|---|
| pytest | 50 passed | 89 passed (3회 반복 모두 통과) [실측] | 99 passed [실측] | 102 passed [실측] | 102 passed, 16.40s [실측] |
| `npm run build` | 성공 | 성공 [실측] | 성공 [실측] | 성공 [실측] | 성공 [실측] |

2단계 시작 전(`ecf3f50`, 2026-12-14 00:30)에 같은 명령으로 다시 돌려 89 passed·빌드 성공을 확인한 뒤 작업했다.
4단계(2026-12-14 22:11, load average 2.43 → 3.40): 문구 정정 후 pytest 102 passed(테스트 추가·수정 없음), 빌드 성공,
`scripts/production_smoke_test.py`(로컬 uvicorn, mock 모드, 외부 호출 없음) 10/10, `scripts/score_grid_snapshot.py` 원래 커밋 대비 420개 입력 중 점수·추천 변화 0건.

추가된 테스트 파일

| 파일 | 고정하는 성질 |
|---|---|
| `tests/test_ksure_resilience.py` | 401·한도초과·XML 오류는 1회 호출 후 쿨다운, 429 는 Retry-After 준수, 5xx 는 재시도 후 스캔 중단, 무응답은 콜드 예산 안에서 종료, 장애 중 분석 요청은 200 + 외부 호출 1회, 쿨다운 후 복구, stale 구간에서 반복 요청해도 백그라운드 갱신 1회 |
| `tests/test_log_redaction.py` | DEBUG 레벨에서도 serviceKey·OpenRouter 키·프롬프트 속 기업 입력값이 로그에 없음(모의 K-SURE, 모의 OpenAI 호환 서버) |
| `tests/test_data_provenance.py` | mock/실데이터 국가별 라벨과 대체 사유, 예시 데이터의 `last_updated` 가 비어 있음, 입력 해시·데이터셋 지문. 3단계: KOTRA·EXIM 의 `data_sources` 설명과 `agent_trace` 가 "미연동/not connected"로 적힘 |
| `tests/test_reproducibility.py` | 점수 = 유리수 참조 구현(2만 건), x.5 경계 사례, 골든 점수, 20회 반복 동일, 해시 시드가 다른 두 프로세스의 420개 결과 바이트 동일 |
| `tests/test_ai_grounding.py` | 지어낸 수치·후보 밖 국가·추천 국가 누락·인증 누락 검출과 필드 단위 복원, '인도 조건' 오탐 없음, 결정적 문장 420개 오탐 0건, 가짜 OpenRouter 응답으로 파이프라인 끝까지 |
| `tests/test_eval_ai_consistency.py` | 일관성 평가 스크립트의 집계 로직, `.env` 를 읽되 공공데이터는 mock 으로 고정(2단계) |
| `tests/test_forwarded_ips.py` (2단계) | 프록시 신뢰 설정에 따른 IP별 요청 제한: 미신뢰 시 사용자들이 한 칸으로 묶임, 신뢰 시 사용자별, `*` 는 위조로 회피 가능, 프록시만 신뢰하면 위조 무시 |
| `tests/test_verify_ksure_key.py` (2·3단계) | 실키 확인 스크립트: `--dry-run`·`--yes` 없음은 호출 0회, 정상이면 2회 이내·4개국 확인·파이프라인 live, 401 이면 1회 후 auth, 출력·결과 파일에 키 없음. 3단계: `--max-calls 3` 은 호출 전에 거부, 결과 파일에는 상태 코드·건수·필드 존재 여부만(응답 행의 값 없음) |
| `tests/test_score_engine.py` 추가 1개 (2단계) | `riskIdx` 정수(포털 명세)와 `"RI2"` 문자열을 위험 수준 표시에서도 같은 등급으로 읽음 |

## 2. 외부 API 장애 시나리오 — `scripts/bench_resilience.py` [합성]

### 조건 (재현용)

```bash
python scripts/bench_resilience.py --profile fast --json after_fast.json
mkdir -p /tmp/eaai-baseline && git archive f583a2f | tar -x -C /tmp/eaai-baseline
python scripts/bench_resilience.py --profile fast --repo-root /tmp/eaai-baseline --json before_fast.json
python scripts/bench_resilience.py --profile default --scenarios hang,http500 --json after_default.json
```

| 항목 | 값 |
|---|---|
| 호출 방식 | FastAPI `TestClient` 로 프로세스 안에서 `/api/analyze-export` 호출. 모의 K-SURE 는 127.0.0.1(기본 포트 8151)의 실제 HTTP 서버 |
| 입력 | `{"region":"Jeonbuk","industry":"food","product":"kimchi","company_size":"small","export_experience":"none","target_country":"United States"}` |
| 공통 환경변수 | `PUBLIC_DATA_MODE=real`, `KSURE_API_KEY=<합성 문자열>`, `AI_MODE=mock`, `ENABLE_STARTUP_WARMUP=false`, `ENABLE_CACHE_PERSISTENCE=false`, `LOG_LEVEL=ERROR`, `RATE_LIMIT_PER_MINUTE=100000` |
| 축소 프로필 `fast` | connect 1초, read 1초, 재시도 2회, 콜드 예산 3초, 백그라운드 예산 5초, 요청 타임아웃 8초, 쿨다운 2초. 모의 서버 무응답 4초, 복구 대기 2.5초 |
| 기본 프로필 `default` | 저장소 기본값: connect 5초, read 12초, 재시도 2회, 콜드 예산 15초, 백그라운드 예산 60초, 요청 타임아웃 60초, 쿨다운 60초. 모의 서버 무응답 40초, 복구 대기 31초 |
| 모의 데이터 | 40개국 × 25업종 = 1,000행(합성), 100행/페이지 10페이지, 필수 4개국은 3·5·6·8페이지 |
| 흉내 낸 실패 | `hang` 응답 없이 대기(read timeout 유발) / `http500` HTTP 500 / `http429` HTTP 429 + `Retry-After: 7` / `http401` HTTP 401 + `SERVICE_KEY_IS_NOT_REGISTERED_ERROR` 본문 / `quota` HTTP 200 + resultCode 22 / `malformed` HTTP 200 + XML 오류 본문 / `partial` 정상 형식이지만 4개국 없음 / `empty` 0건 |
| 시나리오당 요청 | 캐시·요청 제한 초기화 → 첫 요청 1회 → 호출이 1초간 멈출 때까지 대기(최대 60초) → 두 번째 요청 1회 → 모의 서버를 정상으로 돌리고 복구 대기 → 복구 확인 2회 |
| 반복 | 실행마다 시나리오당 1회. `fast` 는 1단계 1회 + 2단계 2회, `default` 의 hang·http500 은 1단계 1회 + 2단계 1회 |
| 요약 원자료 | [benchmarks/resilience_runs.json](./benchmarks/resilience_runs.json) (실행 시각·load average·결과, 경로 정보 제거) |

### 1단계 결과 — 축소 타임아웃 프로필 (`--profile fast`, 2026-12-13)

| 시나리오 | 원래: 첫 요청 | 원래: 외부 호출(응답 시점/정착 후) | 원래: 두 번째 요청 | 현재: 첫 요청 | 현재: 외부 호출 | 현재: 두 번째 요청 |
|---|---|---|---|---|---|---|
| 정상 | 200, 0.04s, live | 8 / 8 | 0.01s, +0 | 200, 0.02s, live | 8 | 0.01s, +0 |
| 무응답(hang) | **503, 8.00s** | 5 / 12 | 503, 8.00s, +12 | 200, 2.52s, mock | 2 | 0.00s, +0 |
| HTTP 500 | **503, 8.00s** | 16 / 24 | 503, 8.00s, +24 | 200, 1.51s, mock | 3 | 0.00s, +0 |
| HTTP 429 | **503, 8.00s** | 16 / 24 | 503, 8.01s, +24 | 200, 0.00s, mock | 1 | 0.00s, +0 |
| HTTP 401 | **503, 8.00s** | 16 / 24 | 503, 8.01s, +24 | 200, 0.00s, mock | 1 | 0.00s, +0 |
| 한도초과(resultCode 22) | 200, 0.05s, mock | **40** / 40 | +40 | 200, 0.00s, mock | 1 | +0 |
| XML 오류 본문 | 200, 0.05s, mock | **40** / 40 | +40 | 200, 0.01s, mock | 1 | +0 |
| 필수 국가 없는 데이터 | 200, 0.06s, mock | 40 / 40 | +40 | 200, 0.02s, mock | 10 | +0 |
| 빈 데이터 | 200, 0.01s, mock | 4 / 4 | +4 | 200, 0.01s, mock | 1 | +0 |

- "정착 후"는 백그라운드·타임아웃 뒤에도 계속 돌던 스레드가 멈출 때까지 기다린 뒤의 누적 호출 수다.
  원래 코드는 요청이 503 으로 끝난 뒤에도 스레드풀 안에서 조회가 계속됐다.
- 복구: 모의 서버를 정상으로 되돌리고 2.5초 뒤 요청하면 두 코드 모두 live 로 돌아왔다. 단 현재 코드의 429 시나리오는
  `Retry-After: 7` 을 지키느라 2.5초 시점에는 아직 mock 이다(의도된 동작).

### 1단계 결과 — 저장소 기본값 (`--profile default`, 2026-12-13)

| 시나리오 | 원래 | 현재 |
|---|---|---|
| 무응답 | 첫 요청 **503, 60.01s**, 외부 호출 5(정착 후 12), 두 번째 요청도 503 60.01s | 첫 요청 200, 15.01s(mock 표시), 외부 호출 2, 두 번째 요청 0.00s·호출 0 |
| HTTP 500 | 첫 요청 **503, 60.00s**, 외부 호출 119(정착 후 120), 두 번째 요청도 503 60.00s +120 | 첫 요청 200, 1.53s, 외부 호출 3 |

실제 uvicorn 프로세스(포트 8159)로도 같은 흐름을 확인했다 [합성]: 401 장애 중 분석 요청 200·5ms(외부 호출 1회 후 쿨다운),
쿨다운 종료 후 무응답 장애에서 첫 요청 200·15.0초, 두 번째 요청 3ms·추가 호출 0. 이때 `LOG_LEVEL=DEBUG` 로그
2,100여 줄에서 합성 키 문자열(원문·URL 인코딩 모두)은 0회 나왔다. (2단계 대조: 이 실행의 원자료는 일부만 남아
수치를 다시 대조하지 못했다. 키 마스킹 자체는 `tests/test_log_redaction.py` 가 매 실행 고정한다.)

### 2단계 재측정 (2026-12-14) — 1단계 수치 재현 확인

같은 스크립트·같은 프로필을 현재 코드(`ecf3f50`)와 원래 코드(`f583a2f`)에 번갈아 다시 돌렸다. 두 번 실행했고
첫 번째는 다른 작업과 겹쳐 load average 가 높았다.

| 실행 | 시작 시 load average (1/5/15분) |
|---|---|
| 2a: 현재 → 원래, `fast` | 19.08 / 8.60 / 6.27 → 21.34 / 11.33 / 7.46 |
| 2b: 현재 → 원래, `fast` | 2.17 / 2.63 / 2.74 → 3.02 / 2.80 / 2.79 |
| 2b: 현재 → 원래, `default`(hang, http500) | 3.97 / 3.64 / 3.17 → 4.11 / 3.75 / 3.25 |

| 시나리오 (`fast`) | 원래 첫 요청 (1단계 / 2a / 2b) | 원래 외부 호출 정착 후 | 현재 첫 요청 (1단계 / 2a / 2b) | 현재 외부 호출 |
|---|---|---|---|---|
| 정상 | 200 0.04 / 0.03 / 0.02s | 8 / 8 / 8 | 200 0.02 / 0.28 / 0.02s | 8 / 8 / 8 |
| 무응답 | 503 8.00 / 8.00 / 8.00s | 12 / 12 / 12 | 200 2.52 / 2.52 / 2.51s | 2 / 2 / 2 |
| HTTP 500 | 503 8.00 / 8.00 / 8.00s | 24 / 24 / 24 | 200 1.51 / 1.52 / 1.52s | 3 / 3 / 3 |
| HTTP 429 | 503 8.00 / 8.00 / 8.00s | 24 / 24 / 24 | 200 0.00 / 0.01 / 0.00s | 1 / 1 / 1 |
| HTTP 401 | 503 8.00 / 8.01 / 8.00s | 24 / 24 / 24 | 200 0.00 / 0.01 / 0.04s | 1 / 1 / 1 |
| 한도초과 | 200 0.05 / 0.05 / 0.05s | 40 / 40 / 40 | 200 0.00 / 0.02 / 0.01s | 1 / 1 / 1 |
| XML 오류 | 200 0.05 / 0.04 / 0.03s | 40 / 40 / 40 | 200 0.01 / 0.04 / 0.00s | 1 / 1 / 1 |
| 국가 없음 | 200 0.06 / 0.05 / 0.04s | 40 / 40 / 40 | 200 0.02 / 0.01 / 0.01s | 10 / 10 / 10 |
| 빈 데이터 | 200 0.01 / 0.01 / 0.01s | 4 / 4 / 4 | 200 0.01 / 0.03 / 0.01s | 1 / 1 / 1 |

- 상태 코드·외부 호출 수·두 번째 요청의 추가 호출(현재 코드 모두 0)·복구 결과는 세 번 모두 같았다.
  응답시간은 설정한 타임아웃이 지배해 load average 가 높아도 거의 같았다(예외: 2a 정상 시나리오 첫 요청 0.28초).
- `default` 프로필: 현재 코드는 1단계와 같았다(무응답 200 15.02초·호출 2, 500 200 1.53초·호출 3, 두 번째 요청 추가 호출 0).
  원래 코드의 500 도 같았다(503 60.00초, 호출 119, 정착 후 120, 두 번째 요청 503 60.00초 +120).
  **원래 코드의 무응답 시나리오만 달랐다**: 첫 요청은 같은 503 60초·호출 5였지만 정착 후 호출이 12 → 10, 두 번째 요청이
  "503 60.01초 +12" → "200 0.01초(mock) +2" 였다. 원래 코드는 503 뒤에도 스레드풀 조회가 계속 돌기 때문에 두 번째 요청
  시점의 상태가 실행마다 달라지는 것으로 보인다 **[추정]**. 개선 효과 비교에는 첫 요청 수치만 쓴다.

## 3. 캐시 적용 전후 — `scripts/bench_cache.py` [합성]

페이지당 150ms 지연을 주입한 모의 서버, 같은 입력으로 20회 연속 요청. "캐시 없음"은 요청마다 캐시를 비운 경우다
(한 요청 안에서 후보 4개국이 데이터셋을 공유하는 것은 두 경우 모두 같다).

- 명령: `python scripts/bench_cache.py --requests 20 --latency-ms 150 [--repo-root <원래 커밋 폴더>] --json <파일>`
- 조건: TestClient(프로세스 안 호출), 모의 서버 기본 포트 8153, 2절의 공통 환경변수 + `KSURE_COLD_TOTAL_TIMEOUT_SECONDS=30`,
  `ANALYZE_TIMEOUT_SECONDS=120`(150ms × 8페이지가 콜드 예산에 걸리지 않게). 측정 전 워밍업 요청 1회는 집계에서 뺐다.
  각 조건 1회 실행(2026-12-13 23:30 무렵, load average 기록 없음). 정상 응답 1회 = 8페이지(4개국이 8페이지까지 흩어져 있음).
- 요약 원자료: [benchmarks/cache_runs.json](./benchmarks/cache_runs.json)

| 조건 | 외부 호출 합계 | 요청당 | 첫 요청 | 중앙값 | p95 |
|---|---|---|---|---|---|
| 캐시 없음 (현재 코드) | 160 | 8.0 | 1,248.8ms | 1,248.3ms | 1,259.1ms |
| 캐시 적용 (현재 코드) | 8 | 0.4 | 1,249.3ms | 2.6ms | 3.3ms |
| 캐시 없음 (원래 코드) | 160 | 8.0 | 1,247.4ms | 1,262.0ms | 1,270.1ms |
| 캐시 적용 (원래 코드) | 8 | 0.4 | 1,265.6ms | 1.9ms | 5.0ms |

캐시는 원래부터 있던 기능이고, 이번 변경으로 정상 경로의 캐시 효과는 달라지지 않았다(차이는 측정 오차 수준).
실제 K-SURE 응답시간은 측정하지 않았다 [미검증 — 키 없음].

## 4. 점수 재현성 [실측]

| 확인 | 결과 |
|---|---|
| 420개 입력 조합(제품 5 × 규모 3 × 경험 4 × 관심국 7), 원래 코드 vs 현재 | 점수·추천 국가 변화 0건 (`scripts/score_grid_snapshot.py --compare`) |
| 같은 조합, `PYTHONHASHSEED=1` vs `999` 별도 프로세스 | 출력 파일 바이트 동일 |
| 산식 v1 의 부동소수점 반올림 감사 (무작위 50만 건, seed 0) | 참값 x.5: 25,221건(5.04%), v1 ≠ 정확한 half-even: 2,571건(0.51%), v1 ≠ half-up: 10,764건(2.15%) — `scripts/rounding_audit.py` [합성 입력] |

## 5. AI 결과 일관성·근거 검증

| 범위 | 방법 | 결과 |
|---|---|---|
| (a) LLM 을 거치지 않는 부분(추천 국가·점수·인증 목록) | 위 4절 | 결정적임을 확인 [실측] |
| (b) LLM 출력 검증 장치 | 가짜 OpenRouter 응답으로 형식 오류·지어낸 수치·후보 밖 국가·Reviewer 수정안 시험 | 위반 필드만 복원, 추천 국가 불변 [합성] |
| (c) 실제 모델 반복 호출 일관성 | `scripts/eval_ai_consistency.py --runs 5 --yes` | 실행하지 않음 [미검증 — OpenRouter 키 없음, 과금 발생] |

(c) 실행 절차: `.env` 에 `AI_MODE=real`, `OPENAI_API_KEY` 를 넣고(커밋 금지) 위 명령을 실행하면 입력 3개 × 5회,
최대 30회 호출로 추천 국가 종류 수, LLM 성공률, 근거 검사 통과율·위반 유형, 요약 문장 쌍별 유사도, 요약 속 숫자
일치율을 JSON 으로 남긴다. 키 없이 `--dry-run` 으로 배관만 확인할 수 있다(이 저장소에서 실행 확인 [실측]).
스크립트는 `.env` 를 읽고, `.env` 에 `PUBLIC_DATA_MODE=real` 이 있어도 공공데이터는 mock 으로 고정해 K-SURE 를 호출하지 않는다.

### 실행 전 예상 비용 (`--runs 5`, 30회 호출) [추정]

| 항목 | 값 | 근거 |
|---|---|---|
| 호출 수 | Strategy 15 + Reviewer 15 = 30 | 입력 3 × 5회 × 2 에이전트 (Strategy 가 실패하면 Reviewer 는 호출하지 않으므로 상한) |
| 입력 토큰 / 호출 | Strategy 2,692~2,893, Reviewer 3,155~3,357 | 실제 코드로 시스템 프롬프트·사용자 JSON·strict JSON Schema 를 조립해 `o200k_base` 토크나이저로 셈 + 메시지 오버헤드 9 |
| 출력 토큰 / 호출 | 보통: 결정적 문장 크기(약 690), 최악: 상한 1,800 (`OPENAI_MAX_OUTPUT_TOKENS`) | 최악에는 Reviewer 입력도 Strategy 출력만큼 늘어남(+약 1,110) |
| 단가 (`openai/gpt-4o-mini`, OpenRouter) | 입력 $0.15 / 100만 토큰, 출력 $0.60 / 100만 토큰 | OpenRouter 공개 모델 목록 API, 2026-12-14 조회 |
| 환율 | 1 USD = 1,325.31 원 | open.er-api.com, 2026-12-14 00:02 UTC 기준 |
| **보통** | 입력 약 90,300 + 출력 약 20,700 토큰 → **약 $0.026 (약 34원)** | |
| **최악** | 입력 약 107,000 + 출력 54,000 토큰 → **약 $0.048 (약 64원)**, 토큰 추정 오차 20% 를 더해도 약 $0.058 (약 77원) | |

OpenRouter 의 크레딧 충전 수수료·최소 충전 금액, 공급자별 가격 차이는 포함하지 않았다 [미검증]. 실제 호출은 하지 않았다.

## 6. 화면 확인 [합성]

Playwright(Chromium, `playwright-core` 1.65.2, 저장소 밖 임시 폴더에 설치)로 실제 uvicorn 백엔드와 Vite 개발 서버를 띄워
"김치 수출" 기본 입력으로 분석을 실행하고, 화면 텍스트와 스크린샷을 확인했다(2026-12-14, 1440×900). 외부 호출 없음.

| 경우 | 백엔드 설정 | 상단 배지 | 국가별 리스크 카드 | 대체 사유 안내 | 소요시간(ms)·"8,040" 표시 |
|---|---|---|---|---|---|
| A | 키 없음, `PUBLIC_DATA_MODE=mock` | K-SURE DEMO DATA | 모두 DEMO DATA | 있음 | 없음 |
| A2 | 키 없음, `PUBLIC_DATA_MODE=real` | K-SURE DEMO DATA | 모두 DEMO DATA | 있음(키 없음) | 없음 |
| B-ok | 합성 키 + 모의 K-SURE 정상 | K-SURE LIVE | 4개국 K-SURE LIVE | 없음 | 없음 |
| B-401 | 합성 키 + 모의 K-SURE 401 | K-SURE DEMO DATA | 모두 DEMO DATA | "K-SURE API 응답이 불안정해 위험지수는 데모 데이터로 계산했습니다" | 없음 |

네 경우 모두 "시장규모·성장성·경쟁도·인증 요건은 KOTRA·EXIM 연동 전까지 예시(데모) 값" 안내(2단계 당시 문구, 3단계에서 "미연동"으로 바꿈)가 보였고 브라우저 콘솔 오류는 없었다.
B-ok 의 모의 서버 호출은 8회(기동 웜업 1회 조회), B-401 은 1회 후 쿨다운이었다.
처음 확인에서 실제 상태와 무관한 표시가 남아 있어 고쳤다([decisions.md D8](./decisions.md#d8-화면의-남은-고정-연결됨-표시를-실제-상태에-맞춤-2단계)):
리스크 카드의 고정 `K-SURE API` 배지, 헤더 "Connected with K-SURE", 첫 화면 "Connected Public Data",
PDF 의 "MOCK 상태의 K-SURE 공공데이터가 최종 점수에 실제 반영되었습니다", 예시 위험값의 "K-SURE 위험등급" 문구.
수정 후 같은 네 경우를 다시 확인한 결과가 위 표다.

**3단계(KOTRA·EXIM 문구)**: 같은 방식으로 A(키 없음, mock)·B-ok(합성 키 + 모의 K-SURE 정상) 두 경우를 수정 전후로 찍었다
(1440×900 과 375×812, 2026-12-14, load average 8~17 — 다른 작업과 동시 실행). [decisions.md D9](./decisions.md#d9-kotraexim-을-화면에서-미연동으로-적음-3단계)

| 확인 | 수정 전 | 수정 후 |
|---|---|---|
| 히어로 줄 | `CONNECTED WITH` K-SURE · KOTRA · EXIM · PUBLIC DATA | `DATA SOURCES` K-SURE · KOTRA 미연동 · EXIM 미연동 · PUBLIC DATA |
| 오른쪽 위 배지 | K-SURE · KOTRA · EXIM | K-SURE · KOTRA 미연동 · EXIM 미연동 (375px 에서 두 줄, 글자 끊김 없음) |
| 첫 화면 출처 줄 | Connected Public Data | Public Data Sources |
| 분석 전 배너 | KOTRA / EXIM 확장 구조 준비 완료 · KOTRA Expandable | KOTRA / EXIM 미연동(예시 데이터) · KOTRA · EXIM 미연동 |
| 데이터 출처 패널 KOTRA·EXIM | Demo data | 미연동 · Demo data |
| PDF 공공데이터 표 | K-SURE 항목만 | 마지막 줄 "Market · Certification: 예시(데모) 값 · KOTRA·EXIM 미연동" |
| K-SURE 상태 표시 | A: DEMO DATA / B-ok: LIVE | 같음 |
| 화면 문자열 "Connected with"·"Connected Public Data"·"Expandable"·"확장 구조 준비 완료" | 각 1회 | 0회 |
| 브라우저 콘솔 오류 | 0 | 0 |

## 7. 프록시 뒤 IP별 요청 제한 [합성]

uvicorn 을 127.0.0.1 에 띄우고(`RATE_LIMIT_PER_MINUTE=3`, mock 모드) `X-Forwarded-For` 를 바꿔 가며 분석 요청을 보냈다.
여기서는 127.0.0.1 이 "프록시"다.

| `FORWARDED_ALLOW_IPS` | 보낸 요청 | 결과 |
|---|---|---|
| `10.255.255.1` (프록시를 신뢰하지 않음 = Render 에서 기본값을 쓸 때와 같은 상황) | 사용자 4명이 1회씩 | 200, 200, 200, **429** |
| `127.0.0.1` (프록시 신뢰) | 사용자 4명이 1회씩 | 200 × 4 |
| `*` | 한 사용자가 왼쪽 값을 바꿔 5회 | 200 × 5 (제한 회피) |
| `127.0.0.1` | 같은 위조 요청 5회 | 200, 200, 200, **429, 429** |

같은 성질을 `tests/test_forwarded_ips.py`(uvicorn `ProxyHeadersMiddleware` + TestClient)가 고정한다.
배포 설정은 바꾸지 않았다(Render 프록시 주소 범위 미확인).

## 8. 실제 K-SURE 키를 넣었을 때의 최소 호출 확인 절차 (`scripts/verify_ksure_key.py`)

**실제 K-SURE API 응답으로는 아직 검증하지 않았다 [미검증].** 이 작업 중에는 키가 없었고, 실제 호출은 저장소 소유자가
나중에 직접 하기로 했다. 아래 절차와 해석은 공식 명세와 로컬 모의 서버(`tests/test_verify_ksure_key.py`)를 기준으로 쓴 것이다.

### 8-1. 이용 조건 (공공데이터포털, 2026-12-14 키 없이 열람)

[한국무역보험공사_국가별 업종별 위험지수, 데이터 ID 15132755](https://www.data.go.kr/data/15132755/openapi.do):
이용허락범위 "이용허락범위 제한 없음"(공공누리 유형 표기 없음), 비용 무료, 개발단계 자동승인, 트래픽 개발계정 5,000
(포털 표기에 단위 없음, 포털 관례상 일일 호출 수). 자세한 항목은 [data_sources.md 1절](./data_sources.md#1-실제로-호출하는-외부-데이터-k-sure-하나).
이 확인의 최대 2회는 한도에 비해 무시할 수준이다.

### 8-2. 절차

```bash
# 0) 공공데이터포털에서 위 데이터셋을 활용신청하고 일반 인증키를 받는다(개발계정, 자동승인).
# 1) 키는 저장소 루트 .env 에만 넣는다(.gitignore 1행, git 추적 제외). 쉘 기록에 남기지 않으려면 편집기로 넣는다.
cp .env.example .env          # 이미 있으면 생략
#    .env 의 KSURE_API_KEY= 뒤에 키를 붙여 넣는다
git status --short            # .env 가 목록에 나오지 않아야 한다
# 2) 호출 0회: 키가 읽히는지(key_present, 값은 출력하지 않음)와 호출 계획 확인 + 합성 데이터로 오프라인 경로 시험
python scripts/verify_ksure_key.py --dry-run
# 3) 실제 호출(최대 2회). --yes 가 없으면 예상 호출 수만 출력하고 끝난다
python scripts/verify_ksure_key.py --yes --json ksure_check.json
```

| 단계 | 외부 호출 | 확인하는 것 |
|---|---|---|
| 1회차 | 1 | 운영 코드와 같은 요청(`_request_page_once`, 1페이지 100행)으로 키 유효성·응답 형식·실패 분류 |
| 2회차 | 0~1 | 1회차가 성공했고 1페이지에 매핑 4개국이 다 없을 때만 `numOfRows=전체 건수`(상한 3,000)로 한 번 더 받아 4개국 존재 확인 |
| 파이프라인 | 0 | 받은 행을 fresh 캐시에 넣고 실제 분석 파이프라인을 돌려 국가별 `data_source` 가 K-SURE 인지 확인 |

- 호출 수 상한은 `requests.get` 을 감싸 강제한다. `--max-calls` 는 1 또는 2만 받는다(3 이상은 인자 단계에서 거부, 호출 0회).
- 결과 파일과 화면 출력에는 HTTP 상태 코드, resultCode, 실패 분류, 건수(전체·수신·매핑 국가 수), 필드 존재 여부(필수 필드
  `ctryNm`·`biztypNm`·`riskIdx`, 날짜로 보이는 필드의 **이름**)만 남는다. 응답 행의 값(국가명·업종명·등급)은 남기지 않는다.
- 키는 출력·로그·결과 파일에 쓰지 않는다. 예외 메시지(요청 URL 에 키가 들어갈 수 있음)는 예외 종류 이름만 남기고,
  출력 직전에 키 원문·URL 인코딩형을 다시 지운다.
- 종료 코드: `0` 행을 받음 / `1` 호출했지만 행을 못 받음 / `2` 호출하지 않음(키 없음 또는 `--yes` 없음).

### 8-3. 결과 해석

| 경우 | 결과에서 보이는 것 | 뜻과 다음 할 일 |
|---|---|---|
| 성공 | 종료 코드 0, `calls[0].http_status` 200, `result_code` "00", `rows_received` > 0, `required_fields_present` true, `mapped_countries_found` "4/4", `offline_pipeline.countries_with_ksure_risk` ≥ 1, `upstream_calls_made` 1~2 | 키·형식·파이프라인이 실제 응답으로 동작한다. 이때 비로소 README 의 "실제 K-SURE 응답으로 검증하지 않음"을 바꿀 수 있다 |
| 키 오류 | 종료 코드 1, 호출 1회. `failure_kind` 가 `auth`(HTTP 401/403 또는 resultCode 20·30·31·32·33) | 키가 틀렸거나 아직 활성화되지 않았거나 이 데이터셋에 활용신청이 안 됐다. 포털 마이페이지에서 신청 상태를 확인한다. 포털이 Encoding/Decoding 두 형태의 키를 보여 주면, 이 코드는 키를 URL 인코딩해 보내므로 Decoding 키를 넣는다 [추정 — 실제 응답으로 확인 안 함] |
| 한도 초과 | 종료 코드 1, 호출 1회. `failure_kind` 가 `rate_limited`(HTTP 429, `retry_after` 초) 또는 `quota`(resultCode 22) | 개발계정 트래픽 한도를 넘었다. 다시 실행하지 말고 다음 날(또는 `retry_after` 뒤)에 한 번만 다시 한다 |
| 오류 원인이 본문에만 있음 | 종료 코드 1, 호출 1회. `failure_kind` 가 `malformed`(JSON 이 아님) | 포털은 키 오류·한도 초과를 HTTP 200 + XML 본문으로 돌려주기도 한다. 스크립트는 본문을 남기지 않으므로 키 오류인지 한도 초과인지 구분하지 못한다. 포털 마이페이지의 키 상태·사용량을 먼저 확인한다 |
| 데이터 형식 불일치 | ① `result_code` "00" 인데 `rows_received` 0 → 응답의 `items` 구조가 코드(`_extract_items`)와 다르다. ② `required_fields_present` false → 필드 이름이 명세와 다르다. ③ `mapped_countries_found` 가 4/4 미만 → 국가명 표기(`ctryNm`)가 매핑표(`ksure_adapter.py:17`)와 다르거나 그 국가가 없다. ④ 행은 받았는데 `countries_with_ksure_risk` 0 → `riskIdx` 값 형식을 점수 엔진이 읽지 못한다 | 코드를 고쳐야 하는 경우다. 해당 응답 한 건을 포털의 "미리보기"로 사람이 확인한 뒤 고친다. 다시 호출하기 전에 남은 횟수(최대 2회)를 확인한다 |
| 서버 장애 | 종료 코드 1, `failure_kind` 가 `timeout`·`connection`·`http_5xx`·`upstream_error` | 포털 쪽 문제일 가능성이 크다. 시간을 두고 한 번만 다시 한다 |

- 2회차에서 받은 행 수가 전체 건수보다 적으면 포털이 한 번에 줄 수 있는 행 수에 상한이 있다는 뜻이다. 이때 운영 코드의
  "100행 × 최대 10페이지" 범위 밖에 매핑 국가가 있는지 함께 판단해야 한다.
- 실키로 앱을 띄울 때는 `.env` 에 `PUBLIC_DATA_MODE=real` 도 넣는다(스크립트는 이 값을 스스로 real 로 고정하지만 앱은 `.env` 를 따른다).

## 9. 병합 전 최종 확인 (2026-12-15) [실측]

README 정정 PR #1(`portfolio/readme-review`, `9311e12`)을 merge 커밋으로 이 브랜치에 합친 뒤 다시 확인했다. 실제 K-SURE·유료 LLM 호출은 0회다.

| 확인 | 결과 |
|---|---|
| `python -m pytest -q` (키 환경변수 제거, 외부 네트워크 호출 없음) | 102 passed, 1 warning (기존 starlette/anyio DeprecationWarning), 16.1초 |
| `cd frontend && npm run build` (`tsc -b && vite build`) | 성공, 1.64초 |
| `python scripts/verify_ksure_key.py --dry-run` | `key_present: false`(키 미설정), 계획 호출 최대 2회, 합성 행으로 돌린 오프라인 파이프라인 정상, `upstream_calls_made: 0` |
| 분석 결과 화면 캡처 (`docs/screenshots/analysis-result-*.png`) | 로컬 uvicorn(`AI_MODE=mock`, `PUBLIC_DATA_MODE=mock`, 웜업 끔) + `vite preview`, Playwright Chromium 1440×900·390×844. 분석 응답 200, 추천 Vietnam 75점, K-SURE `mock`. 캡처 중 브라우저의 외부 요청 0건 |
| 375×812 분석 전 배너 | "K-SURE 키 필요"·"KOTRA · EXIM 미연동" 배지가 한 줄에 들어가고 가로 넘침 0px (4단계의 [미검증] 항목 해소) |

실제 K-SURE 확인은 저장소 소유자가 8-2 절차로 `.env` 에 키를 넣은 뒤, 별도 승인을 거쳐 `--yes`(최대 2회)로 실행한다.
