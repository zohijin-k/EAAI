> README 간결화 이전의 전체 실행 화면·기술 설명·측정 조건·기여 기록을 보존한 상세 문서입니다. 실행 명령은 저장소 루트 기준입니다. 현재 상태와 최신 검증 요약은 [README](../README.md)를 참고하세요.

# EAAI (Export Agent AI)

🏆 제14회 산업통상부 공공데이터 활용 공모전 우수상 (한국무역보험공사 사장상)

중소기업이 기업 정보(규모·산업·제품·수출 경험·관심 국가)를 입력하면, 후보 국가별 수출 적합도를 계산해
추천 국가와 진입 전략·로드맵을 보여 주는 수출 의사결정 지원 서비스입니다.
한국무역보험공사(K-SURE) **국가별 업종별 위험지수** OpenAPI 를 점수에 반영하도록 구현했고, 전략 문장은 선택적으로
LLM(OpenRouter)이 작성합니다. 개인 프로젝트로 기획·설계·개발했으며 AI 코딩 도구를 활용했습니다.

| 구분 | 현재 상태 |
|---|---|
| K-SURE 위험지수 API 연동 코드 | **있음.** 공모전 제출본(`v1.0.0`)부터 실제 엔드포인트를 호출하는 코드가 있었고, 2026-12 고도화에서 장애 대응·캐시를 보강했습니다 |
| 제출 당시 실제 API 호출 결과 | **확인 불가.** 저장소에 실제 응답 기록이 없고, 제출 당시 화면 캡처 두 장은 모두 K-SURE 예시(DEMO/MOCK) 상태입니다 |
| 고도화 이후 실제 K-SURE API 확인 | **함 (2026-12-15, 세 차례 실제 호출 모두 6회)** [실제 API]. 마지막 확인에서 전체 1,994행을 2회 호출로 모두 받았고(`totalCount` 와 일치), 매핑 4개국을 모두 찾았습니다. 4개국 × 5개 업종 20칸 중 19칸이 업종명 또는 KSIC 업종 코드로 맞았고, UAE 섬유(13)는 실제 데이터에 행이 없어 "업종 미일치 · 국가 대표 위험지수"로 표시합니다. 부분 응답·조회 실패가 받은 캐시를 덮어쓰지 않는 것도 실제 데이터로 확인했습니다. 자세한 내용은 [docs/verification.md 10절](verification.md#10-실제-k-sure-api-확인-2026-12-15-실제-api) |
| 실제 LLM(유료) 호출 검증 | **하지 않음** [미검증]. 기본값은 `AI_MODE=mock`(결정적 템플릿)이고, 화면에 "AI MOCK · 템플릿"·"LLM 미호출"로 표시합니다 |
| KOTRA·한국수출입은행(EXIM) | **미연동.** 어댑터는 빈 값을 돌려주는 자리표시자이고, 시장·인증·환율 값은 코드 안의 예시 데이터입니다 |
| 운영 웹 데모 | **공개** ([eaai-one.vercel.app](https://eaai-one.vercel.app/), 2026-12-15 운영 확인) [실측]. Vercel 프런트 + Railway 무료 플랜 백엔드, `PUBLIC_DATA_MODE=real`·`AI_MODE=mock`(LLM 키 미설정). 무료 플랜이라 유휴 시 잠들고, 깨어날 때마다 K-SURE 를 2회 호출해 다시 받습니다. 그 몇 초 동안 들어온 분석은 받아 오기가 끝날 때까지(최대 10초) 기다렸다가 실데이터로 응답합니다(11-6). [docs/verification.md 11절](verification.md#11-운영-배포-확인-2026-12-15-실측) |

KOTRA·EXIM 을 실시간 연동한 서비스로 소개하지 않습니다. 실제 데이터를 쓰려면 발급받은 키와 이용 목적에 맞는 활용 신청이 필요합니다.

수상 증빙: [docs/awards/](awards/)

<img src="../artifacts/sprint-final-mobile-ksure.png" width="260" alt="공모전 제출 당시 모바일 화면"> <img src="../artifacts/sprint-final-mobile-reviewer.png" width="260" alt="Reviewer Agent 결과 화면">

<sub>공모전 제출 당시(2026-07) 화면(원본 그대로). 이후 데이터 상태 안내 문구는 실제 대체 사유를 보여 주도록 바뀌었고, 화면의 에이전트 소요시간(ms)·"총 8,040ms"는 측정값이 아닌 고정값이어서 지금은 표시하지 않습니다. 당시 화면의 "K-SURE READY"·"KOTRA EXPANDABLE"·"공공데이터 연동 완료" 표시와 현재 화면의 차이는 [수상 당시 자료와 현재 서비스의 차이](#수상-당시-자료와-현재-서비스의-차이)에 있습니다.</sub>

### 현재 분석 결과 화면 — K-SURE 실데이터 + AI mock

<img src="screenshots/analysis-result-ksure-real-desktop.png" width="640" alt="K-SURE 실데이터와 AI mock 템플릿으로 실행한 분석 결과. 추천 국가 United Arab Emirates 76점, K-SURE LIVE 배지와 AI MOCK 템플릿 배지, 설명에 K-SURE 식료품 제조업 위험등급 RI2"> <img src="screenshots/analysis-result-ksure-real-mobile.png" width="200" alt="같은 분석 결과의 모바일 화면">

<sub>2026-12-15 01:05, `scripts/verify_ksure_key.py --yes --serve-port 8001` 로 실제 K-SURE 를 2회 호출해 받은 1,994행을 메모리에만 두고 로컬 앱을 띄워 캡처했습니다(캡처 중 K-SURE 추가 호출 0회, 브라우저 외부 요청 0건). 입력은 Jeonbuk·food·kimchi·소기업·수출 경험 없음·United States입니다. **위험등급(RI1~RI5)만 K-SURE 실데이터**(한국무역보험공사_국가별 업종별 위험지수, 공공데이터포털)이고, 시장규모·성장성 등은 KOTRA·EXIM 미연동이라 예시 값, 설명·전략 문장은 LLM 을 부르지 않은 결정적 템플릿(`AI_MODE=mock`)입니다. 화면의 "K-SURE LIVE"와 "AI MOCK · 템플릿" 배지가 이를 구분합니다.</sub>

<details><summary>업종 행이 없을 때(실데이터, UAE 섬유)와 키 없이 실행한 예시 데이터 화면</summary>

<img src="screenshots/analysis-result-ksure-real-textile-desktop.png" width="640" alt="K-SURE 실데이터, 입력 textile·fabric·UAE. 설명에 K-SURE 위험등급 RI2(업종 미일치 · 국가 대표 위험지수, 위험점수 85)">

<sub>같은 실행에서 입력을 textile·fabric·United Arab Emirates 로 바꾼 화면입니다. 실제 데이터에 UAE 섬유 업종 행이 없어 국가 대표 위험지수를 쓰고, 업종명 대신 "업종 미일치 · 국가 대표 위험지수"로 적습니다.</sub>

<img src="screenshots/analysis-result-desktop.png" width="640" alt="키 없이 예시 데이터로 실행한 분석 결과. 추천 국가 Vietnam 75점, K-SURE DEMO 배지, AI MOCK 템플릿 배지"> <img src="screenshots/analysis-result-mobile.png" width="200" alt="같은 분석 결과의 모바일 화면">

<sub>`AI_MODE=mock`, `PUBLIC_DATA_MODE=mock`(키 없음)으로 실행한 화면입니다. 위험등급도 예시 값(K-SURE DEMO)입니다. 캡처 중 외부 요청 0건.</sub>

</details>

---

## 무엇이 실제 데이터이고 무엇이 예시인가

실제로 호출하는 외부 데이터는 공공데이터포털의 **한국무역보험공사_국가별 업종별 위험지수** 오픈API
(`https://apis.data.go.kr/B552696/ksight/riskindex`, 이용허락범위 제한 없음) 하나입니다.
수상 당시 포스터는 KOTRA 해외시장뉴스·국가정보 활용을 소개했지만, **현재 저장소 구현에는 KOTRA 연동이 없고
KOTRA·EXIM 어댑터는 빈 값을 돌려주는 자리표시자**입니다. git 이력상 제출 커밋(`v1.0.0`)에서도 같은 상태였습니다.
화면·PDF 보고서에서도 KOTRA·EXIM 은 "미연동"으로 표시합니다.

| 응답 항목 | 실데이터 경로 | 예시 데이터 경로 | 예시로 바뀌는 조건 |
|---|---|---|---|
| 위험등급(`riskIdx` RI1~RI5) → 위험 점수(최종 점수의 20%) | K-SURE API, 미국·베트남·UAE·일본 4개국만 매핑 | 예시 위험 표의 수준을 등급으로 근사 | `PUBLIC_DATA_MODE=mock`(기본값), 키 없음, 매핑 밖 국가, 데이터셋에 국가 없음, 조회 실패·쿨다운, 다른 요청이 첫 조회 중 |
| 시장규모·성장성·경쟁도·수출 적합도(최종 점수의 75%) | 없음 | 코드 안 고정 표 | **항상 예시** (KOTRA 자리표시자) |
| 필수 인증·규제 메모 | 없음 | 코드 안 고정 표 | **항상 예시** |
| 환율·결제·물류·규제 세부 위험 | 없음 | 고정 표 또는 기본값 | **항상 예시** (EXIM 자리표시자) |
| 요약·전략·로드맵 문장 | `AI_MODE=real` + 키: LLM(근거 검사 후) | 결정적 템플릿 | `AI_MODE=mock`(기본값), 키 없음, 호출 실패 |

응답의 `data_sources`, `country_scores[].data_source`, `provenance.country_risk_sources` 가 국가별로
`live`(30분 이내 조회) / `cached`(최근 성공 데이터, 최대 24시간) / `mock`(예시값)과 대체 사유(`fallback_reason`)를
알려 줍니다. 화면 상단 배지와 국가별 리스크 카드도 이 상태를 따르고, 예시 데이터를 쓰면 결과 상단에 그 사유를 보여 줍니다.
데이터셋 정보·이용 조건·포스터와 구현의 항목별 대조: [docs/data_sources.md](data_sources.md)

> 사용자 수·운영 실적은 이 저장소에서 확인되는 근거가 없어 적지 않았습니다.

## 동작 방식

```
입력 ─► Company Agent ─► Market Agent ─► Risk Agent(K-SURE) ─► Regulation Agent
     ─► Score Engine(결정적) ─► Strategy Agent(LLM 선택) ─► Reviewer Agent(LLM 선택) ─► 응답 + provenance
```

- **추천 국가는 LLM 이 정하지 않습니다.** Score Engine 점수 1위가 추천 국가이고 LLM 은 그 국가에 대한 문장만 씁니다.
- **점수 산식** (`services/score_engine.py`, 산식 버전 2): 시장규모 20% · 성장성 20% · 수출 적합도 25% ·
  경쟁도(100−강도) 10% · 위험 점수 20% · 기업 준비도 5%. 위험 점수는 RI1→100, RI2→85, RI3→65, RI4→40, RI5→20.
  정수 연산 후 half-even 반올림이라 다른 언어로 재구현해도 같은 값이 나옵니다.
- **K-SURE 조회** (`services/adapters/ksure_adapter.py`): 30분 TTL 캐시 + 24시간 stale 캐시(stale-while-revalidate),
  single-flight, connect/read 타임아웃, 실패 분류(timeout·5xx 만 재시도), 실패 후 쿨다운(429 는 Retry-After 준수).
- **LLM 검증** (`services/ai_grounding.py`): strict JSON Schema → 형식 검증 → 근거 검사(입력에 없는 숫자, 후보 밖
  국가, 추천 국가 누락, 필수 인증 누락) → 위반 필드만 결정적 문장으로 복원. 키가 없거나 호출이 실패해도 분석은 200 으로 끝납니다.
- **운영 보호**: 요청 ID, per-IP 분당 제한(429), 동시 분석 수 제한, 요청 타임아웃(503), CORS 화이트리스트,
  로그의 키 마스킹(`services/log_safety.py`). 프록시 뒤에 배포할 때는 uvicorn 의 `FORWARDED_ALLOW_IPS` 를 프록시 주소로
  지정해야 IP별 제한이 사용자별로 동작합니다(`*` 는 위조된 `X-Forwarded-For` 로 제한을 피할 수 있어 쓰지 않습니다,
  [docs/decisions.md D6](decisions.md#d6-바꾸지-않은-것)).

자세한 흐름: [docs/architecture.md](architecture.md) · 의사결정: [docs/decisions.md](decisions.md) ·
검증 결과: [docs/verification.md](verification.md)

## 핵심 기술 포인트

"제출본"은 공모전 제출 코드(`v1.0.0` ~ `f583a2f`)에 이미 있던 것, "고도화"는 2026-12 에 더한 것입니다(구분은 [작업 이력과 기여 구분](#작업-이력과-기여-구분)).

| 주제 | 제출본 | 고도화 | 확인 방법 |
|---|---|---|---|
| 금융·무역 데이터 처리 | K-SURE 위험등급(`riskIdx` RI1~RI5) → 위험 점수, 제품·산업 입력 → K-SURE 업종(`biztypNm`), 국가명 매핑 | 정수 연산 + half-even 반올림(산식 v2, 420개 입력 조합 결과 변화 0건), `riskIdx` 정수·문자열 표기를 같은 규칙으로 읽기 | `tests/test_reproducibility.py`, `tests/test_score_engine.py` [실측] |
| 외부 API 장애 대응 | connect/read 타임아웃, 재시도, 조회 시간 예산 | 실패 분류(timeout·연결·5xx 만 재시도, 401·429·한도초과·형식 오류는 즉시 중단), 실패 후 쿨다운(429 는 Retry-After 준수), 재시도 안에서도 시간 예산 준수. 장애 중에도 분석은 200 으로 끝나고 예시 데이터임을 표시 | `tests/test_ksure_resilience.py`, `scripts/bench_resilience.py` [합성] |
| 불필요한 요청 감소 | single-flight(동시에 하나만 조회), 후보 국가들이 데이터셋 조회를 공유, 캐시 적중 시 외부 호출 0회 | 실패한 뒤 같은 API 를 반복해서 부르지 않음(장애 중 두 번째 요청 추가 호출 0회) | 모의 장애에서 HTTP 500 시 첫 요청 외부 호출 119회 → 3회 (아래 결과표) [합성] |
| 데이터 출처·분석 근거 검증 | K-SURE `live`/`cached`/`mock` 상태 표시 | 국가별 대체 사유(`fallback_reason`), 입력 해시·데이터셋 지문(`services/provenance.py`), 상태를 따르는 화면 표시, LLM 문장의 근거 검사(입력에 없는 숫자·후보 밖 국가·추천 국가 누락 → 위반 필드만 결정적 문장으로 복원, `services/ai_grounding.py`) | `tests/test_data_provenance.py`, `tests/test_ai_grounding.py` [합성] |
| JSON 스키마·오류 처리 | LLM 응답 strict JSON Schema(Structured Outputs), 형식 검증과 필드 단위 대체, Pydantic 요청·응답 스키마(`schemas.py`) | K-SURE 응답의 resultCode·XML 오류 본문·빈 데이터·필수 국가 누락을 실패 종류로 구분. `numOfRows`·`totalCount` 로 전체를 1~2회에 받고, 받은 건수가 `totalCount` 와 다르면(부분 응답) 기존 정상 캐시를 유지 | `tests/test_openai_agents.py`, `tests/test_ksure_resilience.py`, `tests/test_ksure_full_scan.py` [합성], 실제 1,994행 조회 [실제 API] |
| 캐싱·호출 제한 관리 | 30분 TTL + 최대 24시간 stale 캐시(stale-while-revalidate), per-IP 분당 제한(429), 동시 분석 수 제한, 요청 타임아웃(503) | 캐시 효과 측정, 프록시 뒤 IP별 제한 조건(`FORWARDED_ALLOW_IPS`) 고정. 개발계정 트래픽 5,000 대비 정상 운영 조회량은 하루 약 48~96회로 추정 | `tests/test_ksure_cache.py`, `tests/test_forwarded_ips.py`, `scripts/bench_cache.py` [합성], 조회량은 설정값 계산 [추정] |

## 기술 스택

- 백엔드: Python 3.11, FastAPI, Pydantic v2, requests, OpenAI Python SDK(OpenRouter 엔드포인트), pytest
- 프런트엔드: React 18, TypeScript, Vite, Tailwind CSS, framer-motion, jsPDF + html2canvas(PDF 보고서)
- 배포 설정: `Dockerfile`, `Procfile`, `render.yaml` (단일 워커 전제)

## 실행

```bash
# 백엔드 (키 없이 실행 가능: 기본값 PUBLIC_DATA_MODE=mock, AI_MODE=mock)
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # 키는 .env 에만 넣고 커밋하지 않습니다
python -m uvicorn main:app --port 8001

# .env 값과 관계없이 외부 API 호출 없이 띄우려면
AI_MODE=mock PUBLIC_DATA_MODE=mock ENABLE_STARTUP_WARMUP=false python -m uvicorn main:app --host 127.0.0.1 --port 8001

# 프런트엔드 (별도 터미널)
cd frontend && npm ci && cp .env.example .env && npm run dev   # http://127.0.0.1:5173
```

| 주소 | 용도 |
|---|---|
| `GET /api/health` | 생존 확인 (외부 호출 없음) |
| `GET /api/ready` | K-SURE 캐시 상태·마지막 성공/오류·쿨다운, AI 설정 상태 (외부 호출 없음) |
| `POST /api/analyze-export` | 분석 |
| `/docs` | Swagger |

### 실제 K-SURE 키를 쓸 때

키는 저장소 루트의 `.env`(git 추적 제외)에만 넣고, 코드는 환경변수와 `.env` 로만 읽습니다. 로그에는 키가 남지 않게
마스킹합니다(`services/log_safety.py`, `tests/test_log_redaction.py`).

```bash
# .env 에 KSURE_API_KEY=<공공데이터포털 일반 인증키>, 앱을 실데이터로 띄우려면 PUBLIC_DATA_MODE=real 도
python scripts/verify_ksure_key.py --dry-run   # 외부 호출 0회: 키가 읽히는지(값은 출력 안 함)와 호출 계획
python scripts/verify_ksure_key.py --yes --json /저장소_밖/ksure_check.json   # 실제 호출 최대 2회(재시도 포함)
python scripts/verify_ksure_key.py --yes --serve-port 8001   # 위와 같고, 받은 데이터(메모리)로 로컬 앱을 띄움(추가 호출 0회)
```

스크립트는 운영 조회 함수를 그대로 쓰며, 결과 파일에는 상태 코드·건수·조회 완료 여부·국가/업종 매칭 판정만 남습니다(위험지수 값·응답 원본·키 없음). 성공·키 오류·한도 초과·형식 불일치별 해석과 이용 조건(개발계정
트래픽 5,000, 이용허락범위 제한 없음)은 [docs/verification.md 8절](verification.md#8-실제-k-sure-키를-넣었을-때의-최소-호출-확인-절차-scriptsverify_ksure_keypy)에 있습니다.

주요 환경변수는 [.env.example](../.env.example) 에 기본값과 함께 정리되어 있습니다
(`PUBLIC_DATA_MODE`, `KSURE_API_KEY`, `AI_MODE`, `OPENAI_API_KEY`, `KSURE_*_TIMEOUT_SECONDS`,
`KSURE_PAGE_SIZE`·`KSURE_MAX_ROWS_PER_REQUEST`·`KSURE_MAX_PAGES`(전체 조회 요청 크기·상한), `KSURE_FAILURE_COOLDOWN_SECONDS`, `ANALYZE_TIMEOUT_SECONDS`, `RATE_LIMIT_PER_MINUTE`, `ALLOWED_ORIGINS` 등).

## 테스트와 검증

```bash
python -m pytest -q                                   # 백엔드 테스트 (외부 네트워크 호출 없음)
cd frontend && npm run build                          # 타입 검사 + 빌드
python scripts/bench_resilience.py --profile fast     # K-SURE 장애 시나리오 [합성]
python scripts/bench_cache.py                         # 캐시 적용 전후 응답시간·호출 수 [합성]
python scripts/score_grid_snapshot.py --out grid.json # 420개 입력 조합의 결정적 결과
python scripts/eval_ai_consistency.py --dry-run       # 실제 LLM 일관성 평가 (키를 넣으면 실제 실행)
python scripts/verify_ksure_key.py --dry-run          # K-SURE 키 확인 절차 (호출 0회; --yes 를 주면 실제 호출 최대 2회)
```

- 장애·캐시 측정은 `scripts/mock_ksure_server.py`(로컬 모의 K-SURE, 합성 데이터)를 상대로 합니다.
  실제 K-SURE 로는 키·응답 형식·전체 건수·국가/업종 매칭·캐시 보호만 확인했고(호출 6회), 장애·캐시 수치는 실제 K-SURE·OpenRouter 기준으로 측정하지 않았습니다. 측정 조건(주입한 실패·지연, 타임아웃 설정, 요청 수,
  실행 환경)과 요약 원자료는 [docs/verification.md](verification.md)와 [docs/benchmarks/](benchmarks/)에 있습니다.
- 결과 요약(이 저장소에서 실행한 값):

| 항목 | 결과 | 구분 |
|---|---|---|
| 백엔드 테스트 | 50개 통과(원래 커밋) → 132개 통과 | 실측 |
| 캐시: 20회 요청의 외부 호출 / 응답 중앙값 (요청당 150ms 지연 주입, 2026-12-15 현재 코드) | 캐시 없음 20회·173ms → 캐시 1회·3.2ms | 합성 |
| K-SURE 401·한도초과·XML 오류 시 요청 1건당 외부 호출 | 최대 40회 → 1회 | 합성 |
| K-SURE 장애 시 첫 요청 (축소 타임아웃) | 무응답·500·429·401: 8초 후 503 → 무응답 2.5초·500 1.5초·429/401 0.05초 미만에 200(예시 데이터 표시) | 합성 |
| K-SURE 무응답 시 첫 요청 (저장소 기본 설정) | 60초 후 503 → 15초에 200(예시 데이터 표시) | 합성 |
| K-SURE HTTP 500 시 첫 요청의 외부 호출 (저장소 기본 설정) | 119회(60초 후 503) → 3회(1.5초에 200, 예시 데이터 표시) | 합성 |
| 실제 K-SURE API 응답(키 유효성·응답 형식·전체 건수·매칭) | HTTP 200, resultCode `"0"`, 1,994행 중 1,994행 수신(요청 2회, 각 0.7초 안팎), 매핑 4개국 모두 발견, 4개국 × 5업종 중 19칸 일치(1칸은 행 없음 → 국가 대표값 표시), 부분 응답·실패 시 캐시 유지 | 실제 API |
| 실제 LLM 반복 호출 일관성 | 스크립트만 준비 | 미검증(키 없음·유료 호출 미승인) |

"합성" 수치는 로컬 모의 K-SURE 서버가 일부러 실패 응답을 돌려주게 해서 잰 값입니다. **실제 운영 환경에서 얻은 성과가 아닙니다.**
119회 → 3회는 모의 서버가 모든 요청에 HTTP 500 을 돌려주고 저장소 기본 설정(재시도 2회, 요청 타임아웃 60초)으로
분석 요청 1건을 보냈을 때, 응답이 나온 시점까지 모의 서버가 받은 호출 수입니다. 원래 코드(`f583a2f`)는 실패 페이지를 건너뛰며
조회를 반복하다 60초 뒤 503 으로 끝났고, 현재 코드는 1페이지에서 3번(최초 + 재시도 2) 실패한 뒤 쿨다운에 들어가 예시 데이터로 응답합니다.
같은 결과가 2회 실행에서 반복됐습니다(조건·원자료: [docs/verification.md 2절](verification.md#2-외부-api-장애-시나리오--scriptsbench_resiliencepy-합성)).

## 한계

- 시장·규제·환율 데이터는 예시값입니다. 점수 가중치의 75%(시장규모·성장성·수출 적합도·경쟁도)가 예시 시장 표에 기반하므로(적합도는 기업 입력과 예시 표를 함께 씀), 추천 결과는
  실제 시장 분석이 아니라 **산식과 K-SURE 연동 구조를 보여 주는 시연**으로 봐야 합니다.
- K-SURE 매핑 국가는 4개뿐이라 순위표에 실데이터 국가와 예시 위험값 국가가 섞일 수 있습니다(응답에 국가별로 표시).
- 캐시·요청 제한은 프로세스 메모리 기반이라 워커 1개를 전제로 합니다. 분석 이력은 서버에 저장하지 않습니다
  (검토 결과는 [docs/decisions.md](decisions.md#d5-데이터분석-이력-저장-이번에는-구현하지-않음-검토-결과)).
- LLM 근거 검사는 규칙 기반이라 숫자·국가명이 없는 사실 왜곡은 잡지 못합니다.
- 실제 K-SURE 확인은 2026-12-15 의 호출 6회뿐입니다(제출 당시의 실제 호출 기록은 저장소에 없습니다). 실제 API 의
  장애 상황(401·429·타임아웃)은 일부러 만들 수 없어 모의 서버로만 확인했습니다.
  장애·캐시 수치는 모두 로컬 모의 서버 기준입니다.
- 업종은 이름이 같으면 그 이름, KSIC 코드만 같으면 "(업종 코드 일치)", 해당 업종 행이 없으면 "업종 미일치 · 국가 대표 위험지수"로
  표시합니다. 실제 데이터에서 화학·섬유·전자는 이름에 주석이 붙어 코드로 맞았고, UAE 섬유는 행이 없어 국가 대표값을 씁니다.

## Awards

수상 증빙: [docs/awards/](awards/)

### 수상 당시 자료와 현재 서비스의 차이

수상 증빙 포스터(`docs/awards/`), 제출 당시 화면 캡처(`artifacts/`), 이 README 3행의 수상 표기는 원본 그대로 두었습니다
(2026-12 작업에서 파일을 바꾸지 않았습니다). 아래는 당시 자료의 설명과 현재 코드가 다른 점입니다.

| 항목 | 수상 당시 자료 | 현재 서비스 |
|---|---|---|
| 대회명 표기 | 포스터: "제14회 산업통상부 공공데이터 활용 **아이디어** 공모전 / 제품 및 서비스 개발 부문 우수상 / 한국무역보험공사 사장상" | README 3행은 2026-08 원문 그대로이며, 포스터와 달리 "아이디어"와 부문 표기가 빠져 있습니다 |
| KOTRA 해외시장뉴스·국가정보 | 포스터에 활용 공공데이터로 소개. 당시 화면 배지 "KOTRA EXPANDABLE" | **미연동.** 어댑터는 자리표시자이고 제출 커밋(`v1.0.0`)에서도 같았습니다. 시장 지표는 예시 데이터입니다 |
| 한국수출입은행(EXIM) | 당시 화면 "KOTRA / EXIM 확장 구조 준비 완료", 발표 대본 "한국수출입은행 어댑터 구조까지 준비" | **미연동.** 화면·PDF에 "미연동"으로 표시합니다 |
| K-SURE 위험지수 | 포스터 "위험지수 OpenAPI 정량 반영". 당시 화면에 상태와 무관한 "K-SURE READY", "공공데이터 연동 완료 · DONE" 고정 표시(같은 화면의 trace 는 "fallback to mock data") | 연동 코드는 있고, 화면 표시는 실제 상태(`/api/ready`)를 따릅니다. 2026-12-15 실제 API 로 전체 조회(1,994행)와 4개국 연결, 업종 매칭을 확인했습니다 |
| 시장·인증 데이터 | 예시 데이터라는 표시 없음 | 화면·PDF에 "예시(데모) 값"으로 표시 |
| 에이전트 소요시간 | 고정값(총 8,040ms)을 측정값처럼 표시 | 표시하지 않음 |
| 평가 축 | "시장성·성장성·기업 적합도 3축" | 6개 지표 가중 합산(3축 포함) |
| LLM | "OpenAI GPT API" | OpenAI SDK 로 OpenRouter 호출, 기본 꺼짐(`AI_MODE=mock`) |
| Reviewer Agent | 포스터에 없음 | 있음 |

항목별 근거(파일·줄, git 이력)는 [docs/data_sources.md 4절](data_sources.md#4-수상-포스터와-현재-구현-대조)에 있습니다.

## 작업 이력과 기여 구분

| 구분 | 기간·커밋 | 내용 | 작성 |
|---|---|---|---|
| 공모전 제출본(수상작) | 2026-07~08, `707a169` ~ `f583a2f` (제출 태그 `v1.0.0`) | 멀티 에이전트 구조, K-SURE 어댑터와 캐시, 점수 산식, React 화면·PDF 보고서, 수상 자료 | 저장소 소유자(개인 프로젝트, AI 코딩 도구 활용) |
| 신뢰성 고도화 | 2026-12, PR #2 (`8d7e9f5` 부터, 병합 커밋 `5ec4c89`) | 장애 대응(실패 분류·쿨다운·시간 예산), 로그 키 마스킹, 데이터 출처·대체 사유 표시, 정수 산식, LLM 근거 검사, 측정 스크립트, 화면 문구 정정, 문서 | 저장소 소유자가 지시·검토, 코드와 문서는 AI 코딩 도우미(Claude)가 작성 |

커밋 작성자 표기는 두 구간 모두 소유자 계정입니다. 고도화 구간의 장애·캐시 수치는 모의 서버 기준입니다. 실제 K-SURE API 는 2026-12-15 에 6회 호출해 조회·매칭·캐시 보호만 확인했고, 유료 LLM 검증은 포함하지 않습니다.
