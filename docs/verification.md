# 검증 방법과 결과

모든 수치에는 구분을 붙인다. **[실측]** 이 컴퓨터에서 직접 실행한 결과, **[합성]** 로컬 모의 서버·가짜 응답·
주입한 지연으로 얻은 결과, **[실제 API]** 실제 K-SURE 엔드포인트에 실키로 보낸 요청의 결과(10절에만 있음),
**[미검증]** 확인하지 못한 항목(이유를 적음).

측정 환경: Apple M2(8코어, 16GB), macOS 26.6.2, Python 3.11.18 가상환경(`requirements.txt` 고정 버전), Node 26 / npm 11.
같은 컴퓨터에서 다른 작업이 함께 돌았다(CPU 공유). 1단계(2026-12-13) 측정은 load average 를 기록하지 않았고,
2단계(2026-12-14) 재측정부터 실행 시작 시점의 load average 를 남겼다.
원래 코드는 `f583a2f` 를 `git archive` 로 풀어 같은 스크립트·같은 설정으로 측정했다.

## 1. 자동 테스트

```bash
python -m pytest -q          # 외부 네트워크 호출 없음. 모의 서버는 127.0.0.1:8160~8189 사용
cd frontend && npm run build # tsc -b + vite build
```

| 구분 | 원래 커밋 `f583a2f` | 1단계 끝 `ecf3f50` | 2단계 끝 `e8b77ed` | 3단계 끝 | 4단계(공개 준비) | K-SURE 전체 조회 수정(10절) |
|---|---|---|---|---|---|---|
| pytest | 50 passed | 89 passed (3회 반복 모두 통과) [실측] | 99 passed [실측] | 102 passed [실측] | 102 passed, 16.40s [실측] | 132 passed, 27.3s [실측] |
| `npm run build` | 성공 | 성공 [실측] | 성공 [실측] | 성공 [실측] | 성공 [실측] | 성공 [실측] |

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
| `tests/test_verify_ksure_key.py` (2·3단계, 10절에서 다시 씀) | 실키 확인 스크립트: `--dry-run`·`--yes` 없음은 호출 0회, 1,994행이면 운영 전체 조회 경로로 2회·완료·4개국×5업종 판정, 401·500·한도초과는 재시도 없이 1회, 2회차 무응답·행 수 제한에서도 2회를 넘지 않음, `--max-calls 3` 거부, 국가 표기가 다르면 매핑하지 않고 이름·코드 후보만 표시, 출력·결과 파일에 키·위험지수 값 없음 |
| `tests/test_ksure_full_scan.py` (10절) | `numOfRows`·`totalCount` 전체 조회(1,994행 2회, 재조회 1회), 총건수 증가·감소·조회 중 변경, 서버 행 수 제한, 부분 응답·타임아웃에서 기존 정상 캐시 유지, 국가명 불일치·확인된 코드 매칭·UAE 실제 표기, 업종 코드 일치·누락 시 "국가 대표 위험지수" 표시, 키 유출 없음, 디스크 캐시 건수 검증 |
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
| 모의 데이터 | 40개국 × 25업종 = 1,000행(합성), 필수 4개국은 10·18·22·30번째 국가. 1·2단계 코드는 100행/페이지 10페이지(필수 4개국은 3·5·6·8페이지), 10절 수정 후는 1요청(`numOfRows=1000`) |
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

### 10절 수정 후 재측정 (2026-12-15 00:49, `--profile fast`, load average 1.96) [합성]

전체 조회 방식(10절)으로 바꾼 뒤 같은 명령을 한 번 다시 돌렸다. 모의 데이터(1,000행)는 첫 요청(`numOfRows=1000`)에 다 들어온다.

| 시나리오 | 첫 요청 | 외부 호출(정착 후) | 두 번째 요청 | 복구 |
|---|---|---|---|---|
| 정상 | 200, 0.01s, live | **1** (이전 8) | 0.01s, +0 | live |
| 무응답 | 200, 2.52s, mock | 2 | 0.01s, +0 | live |
| HTTP 500 | 200, 1.53s, mock | 3 | 0.01s, +0 | live |
| HTTP 429 | 200, 0.01s, mock | 1 | 0.01s, +0 | mock (Retry-After 7초, 의도된 동작) |
| HTTP 401 / 한도초과 / XML 오류 / 빈 데이터 | 200, 0.00~0.01s, mock | 1 | +0 | live |
| 필수 국가 없는 데이터 | 200, 0.01s, mock | **1** (이전 10) | 0.01s, +0 | live |

정상·필수 국가 없음의 호출 수가 줄어든 것은 100행 페이지 대신 한 번에 전체를 받기 때문이다. 장애 시나리오의 호출 수·응답 시간은 그대로다.
위 1·2단계 표의 '현재'는 10절 수정 전 코드다.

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

10절 수정 후 재측정(2026-12-15 00:49, 같은 명령, 현재 코드만) [합성]: 정상 응답 1회가 8페이지 → 1요청이 되어
캐시 없음은 외부 호출 20(요청당 1.0)·중앙값 172.7ms, 캐시 적용은 외부 호출 1(요청당 0.05)·첫 요청 174.3ms·중앙값 3.2ms·p95 7.3ms.
실제 K-SURE 응답시간은 이 표로 측정하지 않았다. 10절의 실제 호출 2회는 각각 0.70초·0.68초(1,000행·1,994행)였다 [실제 API, 표본 2개].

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

실제 응답으로 확인한 결과는 [10절](#10-실제-k-sure-api-확인-2026-12-15-실제-api)에 있다. 이 절은 절차와 해석이다.
스크립트 자체의 동작(호출 수 상한, 재시도 0회, 출력 항목)은 로컬 모의 서버(`tests/test_verify_ksure_key.py`)로 고정했다.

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
# 2) 호출 0회: 키가 읽히는지(key_present, 값은 출력하지 않음)와 호출 계획 + 합성 1,994행으로 오프라인 경로 시험
python scripts/verify_ksure_key.py --dry-run
# 3) 실제 호출(최대 2회, 재시도 포함). --yes 가 없으면 예상 호출 수만 출력하고 끝난다
python scripts/verify_ksure_key.py --yes --json /저장소_밖/ksure_check.json
```

스크립트는 운영 갱신 함수(`ksure_adapter._do_live_fetch_core` → `_scan_pages`)를 그대로 돌린다.

| 단계 | 외부 호출 | 확인하는 것 |
|---|---|---|
| 1회차 | 1 | `numOfRows=KSURE_PAGE_SIZE`(기본 1000). 키 유효성·응답 형식·`totalCount`·실패 분류 |
| 2회차 | 0~1 | 1회차 건수 < `totalCount` 일 때만 `numOfRows=totalCount+여유`(10%, 최소 100행)로 전체를 한 번에 |
| 판정 | 0 | 받은 건수 == `totalCount` 이면 완료·캐시 반영. 매핑 4개국 존재·매칭 방식, 국가별 5개 업종 매칭 방식 |
| 파이프라인 | 0 | 캐시가 반영됐을 때만 실제 분석 파이프라인을 돌려 국가별 `risk_data_status`·`industry_match_type`·대체 사유 확인 |

- 호출 수 상한은 세 겹이다: `KSURE_MAX_RETRIES=0`(자동 재시도 없음), `KSURE_MAX_PAGES=--max-calls`(운영 스캔이 스스로 멈춤),
  `requests.get` 을 감싼 카운터(상한을 넘는 호출은 네트워크에 나가기 전에 막고 `blocked_extra_calls` 로 센다).
  조회가 끝나면 카운터 상한을 쓴 횟수로 낮춘 뒤 파이프라인을 돌린다. `--max-calls` 는 1 또는 2만 받는다(3 이상은 인자 단계에서 거부).
- 서버가 요청보다 적은 행만 주면(행 수 제한) 운영 코드는 그 크기로 나눠 받는데, 필요한 요청 수가 상한을 넘으면 보내지 않고
  `incomplete_reason: request_limit` 으로 끝낸다. 미완료 조회는 캐시를 바꾸지 않는다.
- 결과에 남는 것: 호출별 HTTP 상태·resultCode·요청 `numOfRows`·받은 행 수·`totalCount`·걸린 시간, 완료 여부, 국가·업종 매칭 판정.
  데이터에 없는 매핑 국가가 있으면 이름·코드가 비슷한 국가의 `ctryNm`/`ctryCd` **후보**를, 업종이 이름으로 안 맞는 국가가 있으면
  그 국가의 업종명·업종코드 목록을 덧붙인다. 후보는 사람이 보고 확정한다(자동으로 매핑하지 않는다).
  위험지수(`riskIdx`) 값과 응답 원본은 남기지 않는다.
- 키는 출력·로그·결과 파일에 쓰지 않는다. 예외 메시지(요청 URL 에 키가 들어갈 수 있음)는 예외 종류 이름만 남기고,
  출력 직전에 키 원문·URL 인코딩형을 다시 지운다. 결과 파일은 저장소 밖에 둔다.
- 종료 코드: `0` 전체 조회 완료 + 캐시 반영 / `1` 호출했지만 완료하지 못함 / `2` 호출하지 않음(키 없음 또는 `--yes` 없음).

### 8-3. 결과 해석

성공 판정 코드: 코드(`_is_success_response`)는 `resultCode` 가 정수 `0`, 문자열 `"0"`, `"00"` 이면 성공으로 본다.
공공데이터포털 공통 명세의 정상 코드는 `"00"` 이지만, **2026-12-15 실제 K-SURE 응답은 `"0"`** 이었다(10절).
이전 판의 이 문서는 성공 코드를 `"00"` 으로만 적었는데 사실과 달라 고쳤다. 모의 서버는 기본 `"00"`, 실제와 같은 `"0"` 도 시험한다.

| 경우 | 결과에서 보이는 것 | 뜻과 다음 할 일 |
|---|---|---|
| 성공 | 종료 코드 0, `calls[].http_status` 200, `result_code` `"0"`(또는 `"00"`), `scan.complete` true, `scan.rows_received` == `scan.total_count`, `required_fields_present` true, `upstream_calls_made` 1~2 | 키·형식·전체 조회가 실제 응답으로 동작한다. 이어서 `coverage` 로 국가·업종 매칭을 본다 |
| 국가 누락 | `mapped_countries_found` 4/4 미만, 해당 국가 `found` false, `candidates_in_dataset` | 후보의 `ctryNm`/`ctryCd` 를 확인해 맞으면 `COUNTRY_MAP`(`ksure_adapter.py`)에 그 값만 넣는다. 후보가 없으면 그 국가는 예시 데이터로 대체된다(`fallback_reason: country_not_in_dataset`) |
| 업종 일부 불일치 | `coverage.<국가>.industries` 값이 `code`·`partial`·`representative`, `industries_in_dataset` | `code` 는 KSIC 업종 코드가 같은 경우(업종명 표기만 다름)다. `representative` 는 업종 행이 없어 국가 대표값을 쓴 경우로, 화면·PDF·설명에 "업종 미일치 · 국가 대표 위험지수"로 표시된다 |
| 부분 응답 | 종료 코드 1, `scan.complete` false, `incomplete_reason` 이 `count_mismatch`·`short_page`·`total_changed`·`request_limit`·`budget_exhausted` | 기존 캐시를 유지하고 쿨다운에 들어간다. `request_limit` 이면 서버의 행 수 제한이 있다는 뜻이므로 `KSURE_MAX_PAGES`·`KSURE_PAGE_SIZE` 를 검토한다 |
| 키 오류 | 종료 코드 1, 호출 1회. `last_failure_kind` 가 `auth`(HTTP 401/403 또는 resultCode 20·30·31·32·33) | 키가 틀렸거나 아직 활성화되지 않았거나 이 데이터셋에 활용신청이 안 됐다. 포털 마이페이지에서 신청 상태를 확인한다 |
| 한도 초과 | 종료 코드 1, 호출 1회. `last_failure_kind` 가 `rate_limited`(HTTP 429) 또는 `quota`(resultCode 22) | 개발계정 트래픽 한도를 넘었다. 다음 날(또는 Retry-After 뒤)에 한 번만 다시 한다 |
| 오류 원인이 본문에만 있음 | 종료 코드 1, 호출 1회. `last_failure_kind` 가 `malformed`(JSON 이 아님) | 포털은 키 오류·한도 초과를 HTTP 200 + XML 본문으로 돌려주기도 한다. 포털 마이페이지의 키 상태·사용량을 먼저 확인한다 |
| 서버 장애 | 종료 코드 1, `last_failure_kind` 가 `timeout`·`connection`·`http_5xx`·`upstream_error` | 스크립트는 재시도하지 않는다. 시간을 두고 한 번만 다시 한다 |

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

실제 K-SURE 확인은 저장소 소유자가 8-2 절차로 `.env` 에 키를 넣은 뒤, 별도 승인을 거쳐 `--yes`(최대 2회)로 실행한다 → 결과는 10절.

## 10. 실제 K-SURE API 확인 (2026-12-15) [실제 API]

이 절의 **[실제 API]** 는 공공데이터포털 실제 엔드포인트(`apis.data.go.kr/B552696/ksight/riskindex`)에 저장소 소유자의
인증키로 보낸 요청의 결과다. 세 번 승인받아 각각 최대 2회씩, 모두 6회 호출했다. 다른 실제 호출(앱 실행·웜업·재시도)은 없었다.
결과 파일은 저장소 밖(작업용 임시 폴더)에만 두었고 커밋하지 않았다. 남긴 것은 상태·건수·매칭 판정·국가/업종 **이름과 코드**뿐이고,
위험지수 값과 응답 원본은 남기지 않았다. 세 결과 파일과 화면 출력·로그에서 키 문자열은 0건이었다(파일 내용 검색).
예외: 10-7 의 분석 화면 캡처에는 앱이 계산한 국가별 위험등급(RI1~RI5) 몇 개가 화면에 보인다.

### 10-1. 1차 확인 (00:18 KST, 이전 판 스크립트, 호출 2회) — 문제 발견

| 호출 | 요청 | HTTP | resultCode | 받은 행 / totalCount |
|---|---|---|---|---|
| 1 | `pageNo=1&numOfRows=100` (당시 운영 코드와 같은 요청) | 200 | `"0"` | 100 / 1,994 |
| 2 | `pageNo=1&numOfRows=1994` | 200 | `"0"` | 1,994 / 1,994 |

- 필수 필드(`ctryNm`·`biztypNm`·`riskIdx`) 있음, 날짜로 보이는 필드 없음.
- 매핑 국가 3/4. 이 판의 스크립트는 국가 이름을 남기지 않아 **어느 국가가 없는지는 확인하지 못했다**(그래서 추측으로 정하지 않았다).
- 받은 행으로 돌린 파이프라인: K-SURE `live` 3개국, 예시 데이터 1개국(`country_not_in_dataset`).
- 발견한 문제
  1. 당시 운영 코드는 100행 × 최대 10페이지 = 1,000행까지만 읽었다. 전체는 1,994행이라 1,001행 이후의 국가·업종을 놓칠 수 있었다.
  2. 매핑 국가를 찾으면 스캔을 멈춰서, 같은 국가의 다른 업종 행이 뒤에 있으면 업종 매칭이 빠질 수 있었다.
  3. 일부 페이지만 받아도 캐시에 넣어 live 로 표시할 수 있었다(부분 응답 판정 없음).
  4. 이 문서는 성공 코드를 `"00"` 으로 적었지만 실제 응답은 `"0"` 이었다(코드는 `0`·`"0"`·`"00"` 을 모두 성공으로 받아 동작에는 문제 없었음).

### 10-2. 수정 내용 (`services/adapters/ksure_adapter.py`)

- 전체 조회: 첫 요청 `numOfRows=KSURE_PAGE_SIZE`(1000). `totalCount` 가 더 크면 `numOfRows=totalCount+여유`(10%, 최소 100행)로
  한 번 더 받는다. 한 번 완전 조회한 뒤에는 첫 요청부터 직전 `totalCount+여유` 를 요청해 1회로 끝난다. 상한 `KSURE_MAX_ROWS_PER_REQUEST`(5000).
- 서버가 요청보다 적게 주면(행 수 제한) 그 크기로 나눠 받되, 필요한 요청 수가 `KSURE_MAX_PAGES`(이제 '갱신 1회의 최대 요청 수')를
  넘으면 보내지 않는다. 페이지마다 `totalCount` 가 바뀌었는지 확인한다.
- 완료 판정은 '받은 건수 == `totalCount`'. 미완료(부분 응답·중간 실패·타임아웃·총건수 변경)는 캐시를 바꾸지 않고 기존 정상 캐시를 유지하며
  쿨다운에 들어간다. 디스크 캐시도 건수가 맞아야 읽는다. `/api/ready` 에 `rows_cached`·`cache_total_count`·`last_scan`(받은 건수·
  totalCount·완료 여부·요청 수·미완료 사유)을 추가했다.
- 국가를 찾았다고 스캔을 멈추지 않는다.
- 업종 표시: 업종명 일치는 업종명, KSIC 코드 일치는 "업종명 (업종 코드 일치)", 국가 대표값은 "업종 미일치 · 국가 대표 위험지수"로
  설명 문장·`matched_industry`·근거(`provenance.country_risk_sources[].industry_match_type`)에 표시한다.
- 기존 타임아웃·재시도(timeout·연결·5xx 만)·쿨다운 정책은 그대로다.

### 10-3. 모의 서버 확인 [합성]

실제 호출 전에 로컬 모의 서버(`scripts/mock_ksure_server.py`, 합성 데이터)로 고정했다. `tests/test_ksure_full_scan.py` (22개),
`tests/test_verify_ksure_key.py` (14개), 기존 테스트 갱신.

| 시나리오 | 확인한 것 |
|---|---|
| 1,994행 전체 조회 | 콜드 요청 2회(`numOfRows` 1000 → 2193), 완료, 1,000행 뒤에 둔 국가까지 live. 캐시 만료 뒤 재조회 1회(2193) |
| 총건수 증가·감소 | 1,994행을 받은 뒤 다음 갱신에서 총건수가 2,100행(여유 안)이면 1회, 2,500행(여유 초과)이면 2회(2193 → 2750)로 완료, 1,500행으로 줄면 1회로 완료. 조회 중 총건수가 바뀌면 미완료(`total_changed`), 기존 캐시 유지 |
| 서버 행 수 제한 | 한 번에 500행만 주는 서버: 1000 요청에 500행이 오면 500행씩 3회 더 받아 완료. 100행만 주는 서버 + 요청 상한 10: 20회가 필요하므로 1회 뒤 더 보내지 않고 `request_limit` |
| 부분 응답 | 1,500/1,994행만 오면 캐시에 넣지 않음. 기존 정상 캐시가 있으면 그대로 두고 `cached` 로 응답 |
| 타임아웃 | 2회차 무응답: 기존 캐시 유지. 캐시 없을 때 콜드 예산 안에서 예시 데이터로 응답 |
| 국가명 불일치 | 표기가 다르면 그 국가만 `country_not_in_dataset`, 나머지 3개국 live. 확인된 코드가 있으면 코드로 매칭 |
| 국가별 업종 누락 | 미국 식료품 행을 빼면 국가 대표값 사용, 설명 문장에 "업종 미일치 · 국가 대표 위험지수"(업종명을 쓰지 않음) |
| 성공 코드 | 모의 서버 `"00"`, 실제와 같은 `"0"` 모두 성공 |
| 키 유출 | 로그(DEBUG)·응답·`/api/ready`·캐시 상태·표준 출력/오류·결과 파일에 키 없음 |
| 확인 스크립트 | 호출 상한 2회(재시도 0회): 401·500·한도초과는 1회, 2회차 무응답은 2회에서 멈춤, `--max-calls 3` 거부 |

화면 확인 [합성]: 로컬 모의 K-SURE(합성 1,994행, 베트남의 식료품 업종 행을 뺌)를 띄우고 앱을 `PUBLIC_DATA_MODE=real` 로 그 주소에
붙여 캡처했다. 추천 국가 설명이 "K-SURE 위험등급 RI3(업종 미일치 · 국가 대표 위험지수, 위험점수 65)"로 나오고, 업종명을 쓰지 않았다.
합성 데이터인데 "K-SURE LIVE" 배지가 보여 오해를 살 수 있어, 같은 표시를 실데이터로 찍은 10-7 화면으로 바꾸고 이 이미지는 뺐다.

### 10-4. 2차 확인 (00:46 KST, 수정 후 스크립트, 호출 2회) — 운영 조회 경로 그대로

`KSURE_READ_TIMEOUT_SECONDS=30`, `KSURE_TOTAL_TIMEOUT_SECONDS=90` 으로 늘려 실행했다(느린 응답 하나로 승인된 호출을 잃지 않도록).
실제로 걸린 시간은 운영 기본값(read 12초, 콜드 예산 15초) 안이었다.

| 호출 | 요청 `numOfRows` | HTTP | resultCode | 받은 행 / totalCount | 걸린 시간 |
|---|---|---|---|---|---|
| 1 | 1000 | 200 | `"0"` | 1,000 / 1,994 | 0.70초 |
| 2 | 2193 | 200 | `"0"` | 1,994 / 1,994 | 0.68초 |

- 조회 완료(`complete: true`, 1,994 == 1,994), 캐시 반영 1,994행, 추가 호출 시도 0회(`blocked_extra_calls: 0`). 서로 다른 국가명 161개.

| 분석 국가 | 데이터에 있음 | 매칭 | 행 수 | 식료품(10) | 화학(20) | 섬유(13) | 기계(29) | 전자(26) |
|---|---|---|---|---|---|---|---|---|
| United States | 예 | 이름 `미국` | 53 | 업종명 | 코드 | 코드 | 업종명 | 코드 |
| Vietnam | 예 | 이름 `베트남` | 35 | 업종명 | 코드 | 코드 | 업종명 | 코드 |
| Japan | 예 | 이름 `일본` | 43 | 업종명 | 코드 | 코드 | 업종명 | 코드 |
| United Arab Emirates | **아니오** (`아랍에미리트` 로 찾음) | — | 0 | — | — | — | — | — |

- 코드 일치 3개 업종은 실제 업종명에 주석·구두점이 붙어 이름이 달랐다: `화학물질 및 화학제품 제조업; 의약품 제외`(20),
  `섬유제품 제조업; 의복제외`(13), `전자부품, 컴퓨터, 영상, 음향 및 통신장비 제조업`(26). KSIC 코드가 같으므로 같은 업종으로 보고
  "(업종 코드 일치)"로 표시한다. 국가 대표값으로 대체된 업종은 없었다.
- UAE 후보(스크립트가 이름·코드로 찾은 것): `ctryNm` **`아랍에미리트 연합`**(띄어쓰기 포함), `ctryCd` **`AE`** 1건.
  UAE 가 빠진 이유는 표기 차이였다(`아랍에미리트` ≠ `아랍에미리트 연합`).
- 받은 데이터로 돌린 파이프라인(외부 호출 0회): 미국·베트남·일본 `live`(업종 매칭 `exact_name`, 입력 업종 식료품), UAE 예시 데이터(`country_not_in_dataset`).

### 10-5. 2차 확인 뒤 바꾼 것과 남은 것

- `COUNTRY_MAP` 의 UAE 를 실제 응답에서 확인한 값으로 바꿨다: 이름 `아랍에미리트 연합`, 코드 `AE`. 비슷한 표기를 추측해 넣지 않았고
  (`아랍에미리트` 단독 표기는 이제 매칭하지 않음), 이 값을 고정하는 테스트를 추가했다.
- 이 시점에는 UAE 매핑 수정 뒤의 실제 호출을 하지 않았다. 추가 승인(2회)을 받아 10-7 에서 확인했다.
- 매핑 밖 국가(독일 등)는 지금처럼 예시 데이터로 대체되고 사유가 표시된다.

### 10-6. 수정 후 최종 확인 (2026-12-15 00:55, load average 2.79) [실측]

실제 K-SURE 호출 0회, 유료 LLM 호출 0회(키 환경변수를 비우고 실행).

| 확인 | 결과 |
|---|---|
| `python -m pytest -q` | 131 passed, 1 warning (기존 starlette/anyio DeprecationWarning), 27.1초 |
| `cd frontend && npm run build` | 성공, 1.69초 |
| `scripts/score_grid_snapshot.py --compare` (원래 커밋 `f583a2f` 대비, mock) | 420개 입력 중 점수 변화 0, 추천 변화 0 |
| `scripts/production_smoke_test.py` (로컬 uvicorn, mock) | 10/10 |
| `scripts/verify_ksure_key.py --dry-run` | 키 있음(값 출력 없음), 외부 호출 0회, 합성 1,994행으로 4개국 발견·파이프라인 live 4 |
| 분석 결과 화면 재캡처 (`docs/screenshots/analysis-result-*.png`) | 9절과 같은 방법(mock, 키 비움). 추천 Vietnam 75점, K-SURE DEMO, 외부 요청 0건. (10-7 에서 화면 문구를 바꾼 뒤 다시 찍었다) |

### 10-7. 3차 확인 (01:05 KST, UAE 매핑 수정 후, 호출 2회) — 4개국 × 5업종, 캐시 보호, 실데이터 화면

`python scripts/verify_ksure_key.py --yes --json <저장소 밖> --serve-port 8001` (read 30초·전체 90초로 늘려 실행).

| 호출 | 요청 `numOfRows` | HTTP | resultCode | 받은 행 / totalCount | 걸린 시간 |
|---|---|---|---|---|---|
| 1 | 1000 | 200 | `"0"` | 1,000 / 1,994 | 0.66초 |
| 2 | 2193 | 200 | `"0"` | 1,994 / 1,994 | 0.76초 |

- 조회 완료(`complete: true`), 캐시 1,994행, 조회·파이프라인 중 막힌 추가 호출 0회. `/api/ready` 값(`ready_after_scan`):
  `state: live`, `rows_cached: 1994`, `cache_total_count: 1994`, `last_scan.complete: true`, `requests: 2`.
- 매핑 국가 **4/4**. UAE 는 이름 `아랍에미리트 연합` 으로 찾았다(33행).

| 분석 국가 | 매칭 | 행 수 | 식료품(10) | 화학(20) | 섬유(13) | 기계(29) | 전자(26) |
|---|---|---|---|---|---|---|---|
| United States | 이름 | 53 | 업종명 | 코드 | 코드 | 업종명 | 코드 |
| Vietnam | 이름 | 35 | 업종명 | 코드 | 코드 | 업종명 | 코드 |
| United Arab Emirates | 이름 | 33 | 업종명 | 코드 | **국가 대표값** | 업종명 | 코드 |
| Japan | 이름 | 43 | 업종명 | 코드 | 코드 | 업종명 | 코드 |

- 20칸 중 19칸이 실제 업종 행과 맞았다(업종명 8, KSIC 코드 11). UAE 에는 섬유제품 제조업(13) 행이 없었다(UAE 업종 목록에 13 없음).
  이 경우 국가 대표 위험지수를 쓰고 "업종 미일치 · 국가 대표 위험지수"로 표시한다.
- 받은 데이터로 돌린 파이프라인(입력 식료품): 4개국 모두 `live`, 업종 매칭 `exact_name`, 대체 사유 없음.

**캐시 보호 (실데이터, 외부 호출 0회)** — 받은 1,994행 캐시를 둔 채 갱신을 두 번 더 시도했다.

| 시도 | 방법 | 결과 |
|---|---|---|
| 부분 응답 | 페이지 조회 함수를 바꿔 받은 행의 3/4(1,495행)만, `totalCount` 1,994 그대로 돌려줌(네트워크 없음) | 갱신 거부(`count_mismatch`), 캐시 객체 그대로, `state: live`, `rows_cached: 1994` |
| 조회 실패 | 운영 경로 그대로 시도, 호출 카운터가 네트워크에 나가기 전에 차단 | 갱신 거부, 캐시 그대로, `state: live`, `rows_cached: 1994`. 이 확인 중 실제 호출 0회(차단 1회) |

시도 뒤 `/api/ready` 는 `rows_cached: 1994` 를 유지하면서 `last_scan.complete: false`·`last_error` 로 마지막 시도가 실패했음을 보여 준다.

**API 키 노출** — 결과 파일·표준 출력·표준 오류(로그 포함) 세 파일에서 키 문자열 0건(파일 내용 검색). 로그에는 건수·실패 분류만 남았다.

**실데이터 분석 화면** — 확인이 끝난 뒤 같은 프로세스가 받은 데이터를 메모리에만 둔 채 로컬 앱을 띄웠다(호출 카운터 상한 = 이미 쓴 2회,
캐시 파일 저장 끔). `vite preview` 로 Playwright Chromium 1440×900·390×844 캡처. 캡처 중 K-SURE 추가 호출 시도 0회(로그 없음),
브라우저 외부 요청 0건. LLM 은 부르지 않았다(`AI_MODE=mock`, 응답 `provenance.ai_generated_fields` 빈 목록).

- 이번에 화면 문구를 상태에 맞게 바꿨다: 예전에는 `AI_MODE=mock` 이어도 "AI Generated", "Generated by Multi-Agent AI" 로 적혀 LLM 문장처럼
  읽혔고, 왼쪽 안내 배지는 상태와 무관하게 "K-SURE 키 필요"였다. 지금은 "AI MOCK · 템플릿" 배지와 "AI 문장: 결정적 템플릿(AI_MODE=mock,
  LLM 미호출)"(LLM 이 쓴 필드가 있을 때만 "LLM 생성"), 안내 배지는 `/api/ready` 상태에 따라 "K-SURE 실데이터"/"K-SURE 예시 데이터"와 "AI mock 템플릿".
- 입력 food·kimchi·United States: 추천 United Arab Emirates 76점, 설명 "K-SURE 식료품 제조업 위험등급 RI2(위험점수 85)". 같은 입력의
  예시 데이터 결과(Vietnam 75점)와 다른 것은 위험등급이 실데이터로 바뀌었기 때문이다(시장 지표는 둘 다 예시 값).
- 입력 textile·fabric·United Arab Emirates: 추천 UAE 76점, 설명 "K-SURE 위험등급 RI2(업종 미일치 · 국가 대표 위험지수, 위험점수 85)".
  다른 국가는 "섬유제품 제조업; 의복제외 (업종 코드 일치)".
- 375×812 안내 배너 가로 넘침 0px(실데이터·예시 데이터 모두).

<img src="./screenshots/analysis-result-ksure-real-desktop.png" width="640" alt="K-SURE 실데이터와 AI mock 템플릿 분석 결과. UAE 76점, K-SURE LIVE·AI MOCK 템플릿 배지">
<img src="./screenshots/analysis-result-ksure-real-textile-desktop.png" width="640" alt="K-SURE 실데이터, textile 입력. UAE 설명에 업종 미일치 · 국가 대표 위험지수">

실제 API 로 확인하지 못한 것: 실제 서버의 장애 응답(401·429·5xx·타임아웃)과 서버 쪽 행 수 제한, 조회 중 총건수 변경. 일부러 만들 수 없어 10-3 의 모의 서버로만 확인했다.

### 10-8. 병합 전 최종 확인 (2026-12-15 01:07, load average 2.21) [실측]

실제 K-SURE 호출 0회(10-7 의 2회 이후), 유료 LLM 호출 0회.

| 확인 | 결과 |
|---|---|
| `python -m pytest -q` | 132 passed, 1 warning (기존 starlette/anyio DeprecationWarning), 27.3초. 10-7 의 캐시 보호·`--serve-port` 시험 포함 |
| `cd frontend && npm run build` | 성공, 1.75초 |
| `scripts/score_grid_snapshot.py --compare` (원래 커밋 `f583a2f` 대비, mock) | 420개 입력 중 점수 변화 0, 추천 변화 0 |
| `scripts/verify_ksure_key.py --dry-run` | 외부 호출 0회 |
| 예시 데이터 화면 재캡처 (`analysis-result-desktop.png`·`-mobile.png`) | 바뀐 문구로 다시 찍음(mock, 키 비움). 추천 Vietnam 75점, "K-SURE 예시 데이터"·"AI MOCK · 템플릿", 외부 요청 0건 |


## 11. 운영 배포 확인 (2026-12-15) [실측]

프런트 `https://eaai-one.vercel.app/`(Vercel Production, main `5ec4c89`), 백엔드 `web-production-94499.up.railway.app`(Railway, 같은 커밋, 저장소 `Dockerfile` 로 빌드, Python 3.11, `$PORT`=8080 바인딩). 이 절의 모든 확인은 실제 배포 환경에서 브라우저(headless Chromium)와 HTTP 요청으로 했다.

### 11-1. 404 원인과 복구

- 원인: Railway 체험 기간이 끝나 결제 상태가 `INACTIVE` 가 되면서 배포 14건이 모두 `REMOVED` 됐다. 도메인만 남고 처리할 앱이 없어 `404 Application not found` 를 돌려줬다. 2026-08-10 이후 main 푸시도 배포되지 않았다.
- 복구: 워크스페이스를 Railway **Free 플랜**(월 $0, 월 $5 사용량 포함, 유휴 시 잠듦)으로 바꾸고, 기존 서비스에 main 최신 커밋을 배포했다. 헬스체크 경로를 `/api/health` 로 지정했다. 같은 저장소에 연결된 빈 중복 프로젝트(환경변수 없음)는 삭제했다.
- 운영 설정 변경: `AI_MODE` real → **mock**, LLM 키(`OPENAI_API_KEY`) 삭제, `KSURE_FAILURE_COOLDOWN_SECONDS` 60 → **600**. `PUBLIC_DATA_MODE=real`, `ALLOWED_ORIGINS=https://eaai-one.vercel.app` 은 그대로.

### 11-2. 결과

| 확인 | 결과 |
|---|---|
| `/api/health` · `/api/ready` | 200 · `ready`, `public_data_mode=real`, `ai_mode=mock`, K-SURE `live`, 1,994/1,994행, `complete=true`, 2회 요청 |
| 프런트↔백엔드 연결 | 브라우저에서 `Connected`, health·ready·analyze 모두 200(CORS 통과), 콘솔 오류 0건 |
| 기업 정보 → 분석 결과 | "데모 분석 시작"(김치·전북·소기업) 클릭부터 결과까지 약 1.5초. 추천 United Arab Emirates 76점, United States 74, Vietnam 70 |
| 국가별 위험도 | 4개국 모두 `live`. 업종 일치 방식: 김치는 4개국 `code`, 섬유·UAE 는 `representative`("업종 미일치 · 국가 대표 위험지수") |
| PDF 다운로드 | 데스크톱·모바일 모두 `%PDF-` 파일 저장(당시 약 36.7MB, 11-5 에서 0.8MB 로 줄임) |
| 모바일(390px)·데스크톱(1440px) | 가로 넘침 0px. 점수 원·지표 숫자는 올라가는 애니메이션 뒤 본문 값(76·73·81)과 일치 |
| 출처 표시 | "K-SURE LIVE"·"K-SURE 실데이터", "AI MOCK · 템플릿", "AI 문장: 결정적 템플릿(AI_MODE=mock, LLM 미호출)", "KOTRA·EXIM 미연동" |
| 대체 데이터 | 재시작 직후(가동 1초, 웜업 중) 분석 요청은 4개국 모두 `mock`, 사유 `refresh_in_progress` 로 응답. 웜업이 끝난 뒤에는 다시 `live` |
| 외부 호출량 | 운영 K-SURE 실제 호출 6회(프로세스 기동 3번 × 2회). 분석 요청은 캐시를 써서 추가 호출 0회. 유료 LLM 호출 0회(mock, 키 없음) |

### 11-3. 이번에 고친 것

운영 로그에서 요청마다 `--- Logging error ---` 트레이스백이 찍혔다(로컬에서도 재현). `services/log_safety.py` 의 레코드 팩토리가 키가 없는 레코드의 `args` 까지 비워, `args` 5개를 꺼내 쓰는 uvicorn 접근 로그 포매터가 깨졌다. 키가 있는 레코드만 가리고 인자 개수를 유지하도록 고쳤고, 회귀 테스트(`test_uvicorn_access_log_keeps_args_for_its_formatter`)를 추가했다. 응답에는 영향이 없었다.

### 11-4. 운영에서 확인하지 못한 것

- 실제 K-SURE 장애(401·429·5xx·타임아웃) 때의 대체 표시. 일부러 일으킬 수 없어 모의 서버 시험(10-3, `tests/test_ksure_resilience.py`)으로만 확인했다.
- data.go.kr 에서 이 API 키의 일일 호출 한도. 계정에서 확인하지 않았다.
- 유료 LLM 모드(운영에서 끔).
- 실제 휴대폰 기기와 Safari. 모바일은 Chromium 390px 에뮬레이션이다.

### 11-5. PDF 용량 (2026-12-15) [실측, 로컬 mock]

- 원인: `frontend/src/pdf/generatePdf.ts` 가 html2canvas 2배 해상도 캡처를 jsPDF 에 넣을 때 압축하지 않아, 이미지 7개가 원시 RGB(예: 1520×2148×3 = 9.79MB)로 들어갔다.
- 수정: `new jsPDF({ compress: true })` 와 `addImage(..., "FAST")` 로 이미지 스트림을 Flate(무손실) 압축한다. 해상도·레이아웃은 그대로다.
- 결과(같은 데모 입력, headless Chromium): 36.27MB → **0.79MB**, 생성 시간 1.8초 → 2.1초. `SLOW` 단계는 0.67MB 였지만 3.2초라 쓰지 않았다.
- 화질: 수정 전후 PDF 5쪽을 `pdftoppm -r 100` 으로 렌더링해 비교한 결과 모든 쪽이 바이트 단위로 같다.

### 11-6. 깨어난 직후 첫 분석이 예시 데이터로 나오던 문제 (2026-12-15)

- 증상(운영 실측, 11-2): 재시작 직후 웜업(약 5초) 도중 들어온 분석은 4개국 모두 `mock`·`refresh_in_progress`. 무료 플랜은 유휴 시 잠들었다 깨므로 방문자의 첫 분석이 자주 이 경우에 걸린다.
- 원인: `ksure_adapter.get_dataset()` 의 콜드 경로가 다른 갱신이 락을 쥐고 있으면 기다리지 않고 바로 폴백했다(심사 시연 중 30~60초 블로킹을 피하려던 설계).
- 수정: 진행 중인 갱신을 `KSURE_COLD_WAIT_SECONDS`(기본 10초) 동안 기다렸다가 그 결과를 쓴다. 상한은 요청마다가 아니라 **갱신이 락을 잡은 시각부터** 재므로, 분석 1건이 4개국을 차례로 묻거나 요청이 몰려도 전체 대기는 한 번의 상한을 넘지 않는다. 기다린 끝에 캐시가 없으면 같은 요청에서 외부 조회를 다시 하지 않고 `cold_fetch_failed` 로 폴백한다. 외부 호출 수는 그대로다.
- 테스트 [합성, 모의 서버]: 웜업 진행 중 요청이 `live` 로 응답하고 외부 호출 1회(`test_cold_request_waits_for_inflight_warmup`, 수정 전 코드에서 실패), 상한 1초·응답 3초일 때 4회 연속 요청의 총 대기가 2초 미만(`test_cold_wait_is_bounded_per_refresh_not_per_call`), 0 이면 예전처럼 즉시 폴백.

- 운영 확인 [실측]: 병합 후 새 프로세스 가동 3초(웜업 중)에 보낸 첫 분석이 4개국 모두 `live`, 1.43초. 12분 유휴로 서버가 잠든 뒤 브라우저로 첫 방문 분석: 연결 4.3초, 분석 4.65초, 4개국 모두 `live`(방문 뒤 가동 5초 = 방문이 서버를 깨움).
- 같은 확인에서 결과는 실데이터인데 상단 배너가 "K-SURE 예시 데이터"로 남는 문제를 찾았다. 배너(`DemoModeBanner.tsx`)가 `/api/ready` 의 `warming` 을 예시 데이터로 표시했고, 상단 상태는 4초 주기 폴링이라 늦게 바뀌었다. 배너가 공통 문구(`ksureDataLabel`: warming → "K-SURE 준비 중")를 쓰게 하고, 분석 결과가 오면 준비 상태를 한 번 다시 읽게 했다. 로컬 재현(모의 K-SURE 6초 지연, real 모드) [합성]: 수정 전 열자마자 "준비 중·예시 데이터", 결과 뒤에도 그대로 → 수정 후 "준비 중·준비 중", 결과 직후 "K-SURE 실데이터".


## 2026-12-21 · v2 추천 점수와 화면 표시 대조

v2 기록은 커밋 `55ff8d9` 기준이다. 저장소 루트에서 다음 명령으로 현재 산식을 확인한다. Python 환경과 프런트엔드 의존성이 필요하다.

```sh
python scripts/score_grid_snapshot.py --reports | node frontend/tests/report-grid.mjs
```

5개 업종에 기업 규모 3종, 수출 경험 4단계, 목표 국가 조건 7종을 조합했다. 위험등급과 시장 지표는 모두 예시다.
서버가 반환한 항목별 값에 v2 가중치와 반올림 규칙을 별도로 적용했다. 420건의 국가별 점수 1,353개가 일치했고,
화면에서 계산한 1·2위의 반올림 전 차이와 최종 점수 차이도 모두 일치했다.

최종 점수가 같은 경우는 209건이었다. 이 중 3건은 반올림 전 점수가 더 낮은 나라가 1위였다.
예를 들어 수출 경험이 없는 전북 소기업이 김치 수출 목표국으로 아랍에미리트를 선택하면
아랍에미리트 74.65점과 베트남 75.00점이 모두 75점으로 표시된다. 이때 수출 적합성은 각각 94점과 85점이어서
아랍에미리트가 앞선다. 목표국을 지정하면 해당 국가의 수출 적합성에 최대 10점이 더해진다.
이 검사는 계산과 설명의 일치 여부를 확인한다. 실제 수출 실적에 대한 예측력은 평가하지 않았다.

### 요청 제한이 풀리는 시점

`python scripts/bench_resilience.py --profile fast`로 정상 응답과 8개 장애 상황을 모의 실행했다.
각 시나리오에서 첫 분석은 HTTP 200을 반환했고, 이어진 두 번째 분석의 추가 외부 호출은 0회였다.
HTTP 429에서는 모의 서버가 지정한 7초 동안 예시 자료를 사용했다.
`tests/test_ksure_resilience.py`에서 어댑터 시계만 제어해 6.999초까지 재호출이 없고, 7초에 정상 조회를 한 번 수행한 뒤 캐시를 사용하는지 확인했다.

## 2026-12-21 · v3에서 후보 누락과 적합성 상한 검증

모의 입력 420건에 동일한 지역과 업종별 품목을 사용했다. K-SURE 등급도 예시값으로 고정했다.
v2는 위험도와 경쟁 강도를 계산하기 전에 시장 규모·성장성·수출 적합성 합계와 목표국 여부로
4개국만 골랐다. v2에서 `agents/market_agent.py`의 `return candidate_countries[:4]`만
`return candidate_countries`로 바꿔 비교하면 358건에서 상위 세 나라의 구성이 바뀐다.
이 실험에서는 1위가 바뀌지 않았다. 별도 합성 시험에서는 예비 5위인 일본에 RI1, 나머지 매핑국에 RI5를
적용해 일본이 1위가 되는지와 데이터 조회가 1회인지 확인했다.

v2의 중급·고급 기업에서는 유통 성숙도의 절반과 4분의 1이 함께 더해졌다. 이 조건의 210건 모두에서
기본 5개국의 수출 적합성이 일괄 100점이었다. v3에서는 기본 45점과 기업 규모 최대 15점을 유지하고,
남는 40점을 시장 여건에 배정했다. 수출 무경험·초급은 진입 용이성과 소기업 적합성을 더하고,
중급·고급은 유통 성숙도에 0.4를 곱해 소수점 이하를 버린다. 준비도 60점 미만의 진입 장벽 감점,
식품과 목표국 가산점, 100점 상한은 유지한다. 이 배점은 시연용 설계이며 수출 실적으로 학습한 값은 아니다.

| 측정 항목 | v2 | v3 |
|---|---:|---:|
| 베트남 / 일본 / 아랍에미리트 1위 횟수 | 417 / 1 / 2 | 215 / 199 / 6 |
| 중급·고급에서 기본 5개국 적합성이 모두 100점인 입력 | 210 | 0 |
| 반올림 후 1·2위 동점 | 209 | 25 |
| 동점 처리로 반올림 전 점수가 더 낮은 나라가 1위 | 3 | 7 |

최종 1위는 202건, 상위 3개국 구성은 264건에서 달라졌다. 목표국을 비워 둔 60건에서는
베트남과 일본이 각각 30번 추천됐다. 업종별 실적 자료가 없으므로 국가별 예측 정확도를 뜻하지 않는다.
종전의 정수 점수 우선 규칙을 유지해 동점이면 수출 적합성, 성장성으로 비교한다.
반올림 전 점수가 더 낮은 후보가 먼저 나올 수 있는 한계도 남아 있다.

### 재현 방법

```sh
work=$(mktemp -d)
git archive 55ff8d9 | tar -x -C "$work"
python scripts/score_grid_snapshot.py --repo-root "$work" --out "$work/v2.json"
python scripts/score_grid_snapshot.py --out "$work/v3.json"
python scripts/score_grid_snapshot.py --compare "$work/v2.json" "$work/v3.json"
python scripts/score_grid_snapshot.py --reports | node frontend/tests/report-grid.mjs
```

마지막 검사는 420개 입력의 전체 후보 2,160개와 보고서의 1,406개 국가 점수를 대조한다.
가중합과 반올림, 순위, 목표국 포함 여부, 화면의 점수 차이를 확인한다.
v2에서 저장한 AI 응답 30건은 원래 추천국·점수·인증과 대체 문장의 지문을 검증한 후 재평가한다.
v3 입력으로 다시 생성한 응답과 구별하며, 새 체크포인트에는 산식 버전을 기록한다.
