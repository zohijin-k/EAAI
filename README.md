# EAAI (Export Agent AI)

🏆 제14회 산업통상부 공공데이터 활용 공모전 우수상 (한국무역보험공사 사장상)

중소기업이 기업 정보(규모·산업·제품·수출 경험·관심 국가)를 입력하면, 후보 국가별 수출 적합도를 계산해
추천 국가와 진입 전략·로드맵을 보여 주는 수출 의사결정 지원 서비스입니다.
한국무역보험공사(K-SURE) **국가별 업종별 위험지수** OpenAPI 를 점수에 반영하고, 전략 문장은 선택적으로
LLM(OpenRouter)이 작성합니다. K-SURE 연동 코드는 공식 명세와 로컬 모의 서버로만 시험했고,
**실제 K-SURE API 응답으로는 아직 검증하지 않았습니다** [미검증, 키 없음].

수상 증빙: [docs/awards/](./docs/awards/)

<img src="./artifacts/sprint-final-mobile-ksure.png" width="260" alt="공모전 제출 당시 모바일 화면"> <img src="./artifacts/sprint-final-mobile-reviewer.png" width="260" alt="Reviewer Agent 결과 화면">

<sub>공모전 제출 당시(2026-07) 화면. 이후 데이터 상태 안내 문구는 실제 대체 사유를 보여 주도록 바뀌었고, 화면의 에이전트 소요시간(ms)·"총 8,040ms"는 측정값이 아닌 고정값이어서 지금은 표시하지 않습니다.</sub>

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
데이터셋 정보·이용 조건·포스터와 구현의 항목별 대조: [docs/data_sources.md](./docs/data_sources.md)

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
  [docs/decisions.md D6](./docs/decisions.md#d6-바꾸지-않은-것)).

자세한 흐름: [docs/architecture.md](./docs/architecture.md) · 의사결정: [docs/decisions.md](./docs/decisions.md) ·
검증 결과: [docs/verification.md](./docs/verification.md)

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

# 프런트엔드
cd frontend && npm install && cp .env.example .env && npm run dev   # http://127.0.0.1:5173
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
python scripts/verify_ksure_key.py --yes --json ksure_check.json   # 실제 호출 최대 2회
```

결과 파일에는 상태 코드·건수·필드 존재 여부만 남습니다. 성공·키 오류·한도 초과·형식 불일치별 해석과 이용 조건(개발계정
트래픽 5,000, 이용허락범위 제한 없음)은 [docs/verification.md 8절](./docs/verification.md#8-실제-k-sure-키를-넣었을-때의-최소-호출-확인-절차-scriptsverify_ksure_keypy)에 있습니다.

주요 환경변수는 [.env.example](./.env.example) 에 기본값과 함께 정리되어 있습니다
(`PUBLIC_DATA_MODE`, `KSURE_API_KEY`, `AI_MODE`, `OPENAI_API_KEY`, `KSURE_*_TIMEOUT_SECONDS`,
`KSURE_FAILURE_COOLDOWN_SECONDS`, `ANALYZE_TIMEOUT_SECONDS`, `RATE_LIMIT_PER_MINUTE`, `ALLOWED_ORIGINS` 등).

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
  실제 K-SURE·OpenRouter 기준 수치는 측정하지 않았습니다. 측정 조건(주입한 실패·지연, 타임아웃 설정, 요청 수,
  실행 환경)과 요약 원자료는 [docs/verification.md](./docs/verification.md)와 [docs/benchmarks/](./docs/benchmarks/)에 있습니다.
- 결과 요약(이 저장소에서 실행한 값):

| 항목 | 결과 | 구분 |
|---|---|---|
| 백엔드 테스트 | 50개 통과(원래 커밋) → 102개 통과 | 실측 |
| 캐시: 20회 요청의 외부 호출 / 응답 중앙값 (페이지당 150ms 지연 주입) | 캐시 없음 160회·1.25초 → 캐시 8회·2.6ms | 합성 |
| K-SURE 401·한도초과·XML 오류 시 요청 1건당 외부 호출 | 최대 40회 → 1회 | 합성 |
| K-SURE 장애 시 첫 요청 (축소 타임아웃) | 무응답·500·429·401: 8초 후 503 → 무응답 2.5초·500 1.5초·429/401 0.05초 미만에 200(예시 데이터 표시) | 합성 |
| K-SURE 무응답 시 첫 요청 (저장소 기본 설정) | 60초 후 503 → 15초에 200(예시 데이터 표시) | 합성 |
| 실제 K-SURE API 응답(키 유효성·응답 형식·전체 건수) | 확인 스크립트만 준비 | 미검증(키 없음) |
| 실제 LLM 반복 호출 일관성 | 스크립트만 준비 | 미검증(키 없음·유료 호출 미승인) |

## 한계

- 시장·규제·환율 데이터는 예시값입니다. 점수 가중치의 75%(시장규모·성장성·수출 적합도·경쟁도)가 예시 시장 표에 기반하므로(적합도는 기업 입력과 예시 표를 함께 씀), 추천 결과는
  실제 시장 분석이 아니라 **산식과 K-SURE 연동 구조를 보여 주는 시연**으로 봐야 합니다.
- K-SURE 매핑 국가는 4개뿐이라 순위표에 실데이터 국가와 예시 위험값 국가가 섞일 수 있습니다(응답에 국가별로 표시).
- 캐시·요청 제한은 프로세스 메모리 기반이라 워커 1개를 전제로 합니다. 분석 이력은 서버에 저장하지 않습니다
  (검토 결과는 [docs/decisions.md](./docs/decisions.md#d5-데이터분석-이력-저장-이번에는-구현하지-않음-검토-결과)).
- LLM 근거 검사는 규칙 기반이라 숫자·국가명이 없는 사실 왜곡은 잡지 못합니다.
- 실제 K-SURE API 응답으로 검증하지 않았습니다. 장애·캐시 수치는 모두 로컬 모의 서버 기준입니다.
- 한 번의 조회는 100행씩 최대 10페이지(1,000행)입니다. 실제 데이터셋 전체 건수와 4개국이 그 안에 있는지는
  키가 없어 확인하지 못했습니다(`scripts/verify_ksure_key.py` 로 확인 가능).

## Awards

수상 증빙: [docs/awards/](./docs/awards/)

## 작업 이력에 대해

2026-12 의 검증·고도화 커밋(`portfolio/hardening` 브랜치, `8d7e9f5` 부터)은 저장소 소유자가 지시하고 검토했으며, 코드와 문서는
AI 코딩 도우미(Claude)가 작성했습니다(커밋 작성자 표기는 소유자 계정). 공모전 제출본은 그 이전(2026-07~08)의 커밋입니다.
