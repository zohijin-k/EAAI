# Export Agent AI

> 🏆 **제14회 산업통상부 공공데이터 활용 공모전 우수상 (Excellence Award)**
>
> 공공데이터를 "정보"에서 "의사결정"으로 바꾸는 AI 수출 의사결정 지원 서비스
> 🔗 Live: https://eaai-one.vercel.app

산업통상부 공공데이터 활용 공모전용 `Export Agent AI`입니다. K-SURE 실데이터와 OpenAI SDK 기반 OpenRouter Strategy/Reviewer Agent를 사용하며, 외부 서비스 장애 시 안전한 mock fallback을 제공합니다.

## STEP 3 완료 내용

- Mock Agent 고도화 완료
- 국가별 `Export Suitability Score`를 계산하는 `Score Engine` 추가
- 분석 과정을 설명하는 `Agent Trace` 추가
- 기존 API 엔드포인트 `POST /api/analyze-export` 유지
- 추후 KOTRA, K-SURE, 환율 API를 붙일 수 있도록 `public_data_service.py` 분리 유지

## 실행 방법

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

서버 실행 후 아래 주소에서 Swagger를 확인할 수 있습니다.

- `http://127.0.0.1:8000/docs`

## API

- `GET /health`
- `POST /api/analyze-export`

## Swagger 테스트 방법

1. 서버 실행
2. 브라우저에서 `http://127.0.0.1:8000/docs` 접속
3. `POST /api/analyze-export` 펼치기
4. `Try it out` 클릭
5. 아래 예시 JSON 입력 후 `Execute`

## 예시 JSON 요청

```json
{
  "region": "Jeonbuk",
  "industry": "food",
  "product": "kimchi",
  "company_size": "small",
  "export_experience": "none",
  "target_country": "United States"
}
```

## 응답 특징

- 추천 국가 1개와 후보 국가 3개 비교
- 국가별 점수와 우선순위(`priority`)
- 인증/규제 요건
- 리스크 요약
- 실행 전략 및 5단계 로드맵
- `executive_summary`
- `agent_trace`

## STEP 5 완료 내용

- Frontend-Backend 연동 안정화
- FastAPI CORS 허용 Origin 제한 적용
- `GET /health` 응답 확장
- 분석 API 기본 예외 처리 및 표준 에러 메시지 추가
- 프론트 API URL 환경변수 분리
- 프론트 초기 렌더링 시 Backend 연결 상태 표시

## STEP 6 완료 내용

- `AI_MODE=mock` 기본값으로 AI 연동 준비 구조 추가
- 루트 `.env.example` 추가
- `openai_service.py`에 mock/real 모드 전환 함수 추가
- 프롬프트 템플릿을 `prompts/strategy_prompt.py`로 분리
- Strategy Agent가 AI 요약 생성 구조를 사용하도록 정리
- Agent Trace에 AI 모드 정보 추가

## STEP 7 완료 내용

- `PUBLIC_DATA_MODE=mock` 기반 공공데이터 서비스 계층 추가
- KOTRA / K-SURE / EXIM 어댑터 구조 설계
- `services/public_data_service.py`를 mock-to-real 전환 가능한 형태로 리팩터링
- 내부 정규화 타입(`NormalizedMarketData`, `NormalizedRiskData`, `NormalizedRegulationData`, `NormalizedExchangeData`) 추가
- Market / Risk / Regulation Agent가 신규 public data service 인터페이스 사용
- Agent Trace에 공공데이터 모드 및 어댑터 준비 상태 추가

## STEP 8 완료 내용

- 발표용 Hero Section 강화
- 입력 폼을 CTA 중심 카드 레이아웃으로 개선
- 추천 국가 영역을 크게 강조하고 점수 하이라이트 추가
- 국가 비교 카드에 progress bar와 Best Fit 표시 추가
- Risk Summary를 badge + 표 형태로 개선
- Required Certifications를 발표용 설명과 함께 정리
- Strategy / Roadmap / Agent Trace를 데모 친화적으로 재구성
- Demo Mode 배너와 Empty State 개선

## STEP 9 완료 내용

- 발표/시연용 Demo Scenario 문서 작성
- 60초 발표 멘트, 90초 발표 멘트, 클릭 순서, 예상 질문/답변 정리
- 심사위원 설득 포인트와 발표 리스크 보완 멘트 정리
- 문서 위치: [docs/demo_scenario.md](/Users/zohijin/Desktop/EAAI/docs/demo_scenario.md:1)

## STEP 8.5 프론트 고도화 내용

- Hero에 `K-SURE 실데이터 연동 완료` 배지와 공공데이터 기반 리포트 메시지 추가
- Demo Mode 배너를 mock + real adapter 구조 중심으로 개선
- 추천국가 TOP3 랭킹 카드 추가
- K-SURE 연결 여부를 리스크 섹션과 Workflow에서 시각적으로 표시
- Agent Trace 외에 단계형 Agent Workflow 시각화 추가
- 결과 영역을 `AI Export Strategy Report` 형태의 SaaS 리포트로 재정리
- 기업 입력값 요약 카드, 로딩 단계 표시, 발표용 Empty State 강화

## STEP 9.5 최종 발표 UI 고도화 내용

- Hero 우측에 반투명 World Map과 추천국가 마커 추가
- `LIVE K-SURE Risk Index API Connected` 배지 및 Public Data Badge 추가
- 분석 중 전체 화면 Overlay와 단계형 Workflow Progress 추가
- `AI EXPORT REPORT` 스타일의 보고서 헤더 추가
- 추천국가를 Report Hero 형태로 대형 강조
- TOP3 국가 비교 카드에 국기, 점수, Priority, Progress Bar 추가
- Risk Summary에 Gauge형 시각 요소 추가
- Certification 영역을 Checklist UI로 변경
- Roadmap 타임라인 아이콘 개선
- Agent Trace를 발표 친화적 Workflow Card로 강화

## STEP 10 발표용 고도화 내용

발표 전 데이터 흐름과 점수 계산의 정합성을 확보하기 위한 고도화 단계입니다.

### 1. 추천 국가 정합성

- `recommended_country`를 target_country나 후보 순서가 아닌, 최종 계산된 `export_suitability_score` 최고 국가로 확정
- 정렬 기준: `export_suitability_score` → `export_fit` → `growth_potential` 내림차순
- `country_scores` 배열도 동일 기준으로 정렬해 반환
- Strategy Agent가 `max()`로 추천 국가를 재확정해 전략/로드맵/executive_summary와 항상 일치

### 2. K-SURE 위험지수의 Score Engine 반영

- K-SURE `riskIdx`를 `risk_score`로 변환: RI1→100, RI2→85, RI3→65, RI4→40, RI5→20
- 최종 점수 가중치: 시장규모 20% · 성장성 20% · 수출적합도 25% · 경쟁도 10% · 위험지수 20% · 기업 준비도 5%
- 경쟁도는 높을수록 불리 → `competition_score = 100 - competition_intensity`
- K-SURE 실데이터가 없을 때만 mock 위험등급을 근사 사용
- `score_reason`에 시장규모·성장성·기업 적합도·K-SURE 위험등급·최종 점수를 함께 기술

### 3. 업종 매칭

- 제품/산업 텍스트를 K-SURE 업종(biztypNm/biztypCd)으로 매핑
  - food/식품/kimchi → 식료품 제조업(10)
  - cosmetics/화장품 → 화학물질 및 화학제품 제조업(20)
  - textile/섬유 → 섬유제품 제조업(13)
  - machinery/기계 → 기타 기계 및 장비 제조업(29)
  - electronics/전자 → 전자부품·컴퓨터·영상·음향 및 통신장비 제조업(26)
- 국가 데이터가 여러 개면: 업종명 정확 매칭 → 업종 코드 매칭 → 부분 문자열 매칭 → 최빈 위험지수 대표값 순으로 선택

### 4. K-SURE 호출 중복 제거 및 캐싱

- `fetch_risk_index_dataset()`가 전체 데이터를 한 번만 조회 후 인메모리 TTL 캐시(기본 30분)에 저장
- 동일 요청 내 후보 국가별 반복 호출 없이 캐시된 데이터셋을 필터링해 재사용
- 디버그 로그: `K-SURE cache hit` / `K-SURE cache miss`
- 서버 재시작 시 캐시 소멸 허용

### 5. 데이터 출처 메타데이터

- 응답에 선택적 `data_sources: List[DataSourceStatus]` 추가 (name/status/mode/description/last_updated/industry_matched/risk_grade)
- 프론트 TypeScript 타입(`DataSourceStatus`)도 함께 추가, 기존 프론트가 미사용해도 오류 없음
- Public Data Status 영역이 `data_sources`가 있으면 이를 우선 렌더링

### 6. agent_trace 개선

- 성공: `K-SURE Risk Index API connected`, `K-SURE industry matched: 식료품 제조업`, `Score Engine applied K-SURE risk index: RI2`, `Recommended country selected by final score: Vietnam (81)`
- fallback: `K-SURE Risk Index fallback to mock data`, `Score Engine applied fallback risk score (RI3)`

### 7. 테스트 방법

```bash
source venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m pytest
```

- `tests/test_score_engine.py`: 위험지수 변환(RI1>RI5), 경쟁도 역산, 점수 내림차순 정렬
- `tests/test_analyze_export.py`: 최고 점수 국가=추천 국가, 전략/로드맵의 추천 국가 일치, K-SURE 실패 시 mock fallback

## STEP 11 발표용 고도화 내용

발표 당일 K-SURE API가 일시적으로 흔들려도 실제 데이터를 안정적으로 활용하고,
심사위원이 "실데이터가 점수에 반영됐다"는 사실을 한눈에 이해하도록 개선한 단계입니다.

### 1. 최근 성공 데이터 캐시 (live / cached / mock)

- 30분 TTL 캐시(`_dataset_cache`)와 별개로 **최근 성공 데이터 캐시**(`_successful_dataset_cache`, 최대 24시간)를 추가
- API 성공 시 두 캐시를 함께 갱신
- **실시간 조회 실패 시** mock으로 즉시 전환하지 않고, 최근 성공 데이터가 있으면 재사용
- 최근 성공 데이터도 없을 때만 mock fallback
- 데이터 상태 3단계:
  - `live`: 현재 API 실시간(또는 30분 TTL 내) 성공
  - `cached`: 최근 성공 데이터(최대 24h) 사용
  - `mock`: 실데이터 없음 → 데모 데이터
- agent_trace: `K-SURE Risk Index API connected` / `K-SURE Risk Index served from recent cache` / `K-SURE Risk Index fallback to mock data`
- 로그: `K-SURE cache hit` / `K-SURE cache miss` / `K-SURE recent-success cache used`

### 2. 데이터 출처 메타데이터 강화

- `DataSourceStatus`에 선택 필드 추가: `data_status`, `fetched_at`, `cache_age_seconds`, `dataset_name`
- K-SURE는 live/cached/mock 상태와 마지막 조회 시각·캐시 경과 시간·매칭 업종을 함께 제공
- 모두 Optional이라 기존 프론트가 새 필드 없이도 동작

### 3. K-SURE 점수 근거 응답 강화

- `CountryScore`에 선택 필드 추가: `risk_index`, `risk_score`, `matched_industry`, `data_source`
- `score_reason`을 간결한 근거형으로 변경
  - 예: `시장규모 82, 성장성 88, 기업 적합도 85, K-SURE 식료품 제조업 위험등급 RI2(위험점수 85)를 반영해 최종 75점을 산출했습니다.`

### 4. 프론트 추천국가 Hero 개선

- RecommendedCountryHero에 K-SURE 근거 스트립 추가: Risk Index(RI2), Risk Score(85/100), Matched Industry(식료품 제조업)
- Data Status 배지: `LIVE DATA`(green) / `RECENT CACHE`(amber) / `DEMO DATA`(gray)

### 5. Public Data Status 카드 개선

- K-SURE: Dataset명, Status(Live/Cached/Mock), Last fetched, Cache age, Matched industry 표시
- KOTRA / EXIM: `Adapter Ready · Not connected yet`로 "연동 완료"와 명확히 구분

### 6. 발표용 Demo Preset

- ExportForm에 `🥬 김치 수출 데모 불러오기`(값만 채움, 자동 실행 없음)와 `⚡ 데모 분석 시작`(채운 뒤 분석) 버튼 추가
- 기존 `AI 수출 전략 분석하기` 버튼도 그대로 유지

### 7. Presentation Mode

- URL 쿼리 `?presentation=true` 또는 상단 `발표 모드` 버튼으로 토글
- 발표 모드에서는 Backend 상세 정보/Demo Guide 축소·숨김, 텍스트 약간 확대, K-SURE LIVE/CACHED 상태 강조, 결과 중심 레이아웃
- 일반 기능은 그대로 동작

### 8. API 실패 안내

- 최근 성공 캐시 사용 시: 실패 메시지 없이 작은 amber 배너로 "최근 성공 데이터 사용" 안내
- mock fallback 시: 작은 회색 배너로 "현재 K-SURE 실시간 연결이 불안정하여 데모 데이터를 사용했습니다" 안내 (결과는 정상 제공)

### 9. 중복 API 호출 방지

- 한 번의 analyze-export 요청에서 K-SURE dataset fetch 최대 1회
- 후보국가별 재호출 금지, 캐시 hit 시 외부 호출 0회 (테스트로 검증)

### 10. 발표 당일 권장 실행 순서

1. 백엔드 실행: `python3 -m uvicorn main:app --reload --port 8001`
2. K-SURE API 1회 정상 조회 (분석 1회 실행) → 최근 성공 캐시 생성
3. 최근 성공 캐시 생성 확인 (agent_trace / Public Data Status)
4. 프론트 발표 모드 실행: `http://127.0.0.1:5173/?presentation=true`
5. `🥬 김치 수출 데모 불러오기`로 preset 로드
6. `⚡ 데모 분석 시작` 또는 분석 버튼으로 실행

### 테스트

```bash
source venv/bin/activate
python3 -m pytest
```

- `tests/test_ksure_cache.py`: live/cached/mock 전환, 단일 fetch, 캐시 hit 시 외부 호출 0회
- `tests/test_score_engine.py`: CountryScore의 risk_index/risk_score/matched_industry 반영
- `tests/test_analyze_export.py`: data_status 존재, Demo preset 타입 검증, 기존 응답 스키마 필드 유지

## STEP 13 발표용 고도화 내용 (Executive PDF Report)

Dummy였던 Download PDF 버튼을 실제 다운로드 가능한 컨설팅 보고서 수준 PDF 생성으로 교체했습니다.

- **라이브러리**: `jspdf` + `html2canvas` (동적 import로 코드 스플리팅 — Download 클릭 시에만 로드)
- **방식**: 대시보드 UI를 캡쳐하지 않고, 인쇄 친화적인 **전용 PDF 레이아웃**(`src/pdf/PdfReportDocument.tsx`)을 off-screen에 렌더링해 A4 다중 페이지로 변환. 한글은 브라우저 시스템 폰트로 렌더링되어 정상 출력됩니다.
- **파일명**: `Export_Report_{Country}_{YYYYMMDD}.pdf` (예: `Export_Report_Vietnam_20260722.pdf`)
- **구성**: Cover → Executive Summary(Key Metrics) → Why {Country}?(5) → Country Ranking(표) → Public Data(K-SURE) → Strategy → Roadmap(표) → Footer(EAAI · Version · Public Data Contest 2026)
- **UX**: 버튼 Spinner(`Generating...`), 완료/실패 Toast(`PDF 생성 실패`)
- 화이트 배경 · 남색 포인트 · 표 기반의 인쇄 친화 디자인

## STEP 14 — 배포/운영 안정화 (Production Readiness)

심사위원이 웜업/개발자 개입 없이 배포본에 직접 접속해도 안정적으로 동작하도록 강화했습니다.

### 헬스/레디니스
- `GET /api/health` — 프로세스 생존 확인. 외부 호출 없이 즉시 응답. (`/health` 별칭 유지)
- `GET /api/ready` — K-SURE 30~60초 스캔을 **트리거하지 않고** 캐시 상태(live/cached/mock/warming/unavailable), cache_age, 마지막 성공/에러를 반환.

### 기동 웜업 (비블로킹)
- FastAPI `lifespan`에서 백그라운드로 공공데이터 캐시를 예열 → 심사위원 첫 요청이 30~60초 대기하지 않음.
- `ENABLE_STARTUP_WARMUP=true`(기본). 실패해도 기동은 죽지 않음.
- 웜업 진행 중에도 서비스는 응답 가능(그 사이 요청은 mock/stale로 즉시 반환).

### 3-티어 캐시 + Stale-While-Revalidate
1. fresh(LIVE, 기본 30분) → 즉시 반환
2. fresh 만료 + 이전 성공 데이터 존재 → **stale(CACHED) 즉시 반환 + 백그라운드 갱신** (판단 요청은 대기하지 않음)
3. 캐시 전무(콜드) → single-flight bounded 조회, 진행 중이면 즉시 mock 폴백
- 갱신 실패 시 이전 성공 데이터를 유지(mock으로 덮어쓰지 않음).
- **부분 응답(필수 국가 누락)은 LIVE로 승격하지 않음** → `/ready`와 분석 결과의 데이터 상태가 항상 일치.

### 동시성/스탬피드 방지
- `threading.Lock` 기반 **single-flight**: 캐시 만료 시 외부 갱신은 1회만 실행, 나머지 요청은 캐시 재사용.
- 분석 동시 실행 수 제한(`ANALYZE_MAX_CONCURRENCY`), 요청 레벨 타임아웃(`ANALYZE_TIMEOUT_SECONDS`).
- 외부 호출은 스레드풀에서 실행되어 이벤트 루프를 막지 않음.

### 외부 API 타임아웃/재시도
- connect/read 타임아웃, 제한된 재시도, 총 시간 예산(백그라운드 60s / 콜드 15s), 필요한 국가를 찾으면 조기 종료. 무한 스캔 없음.

### Rate limit / 보안 로깅
- per-IP 슬라이딩 윈도우(`RATE_LIMIT_PER_MINUTE`, 기본 30) → 초과 시 429 친화 메시지. `/api/health`는 제한하지 않음.
- 모든 응답에 `X-Request-ID`. 로그에 **serviceKey(비밀키)·스택트레이스·원문 예외 미노출**(URL의 serviceKey는 마스킹).

### CORS
- `ALLOWED_ORIGINS`(콤마 구분) 환경변수. 미설정 시 로컬 개발 오리진만 허용. credentials와 함께 `*` 금지.

### 배포 명령 (프로덕션, `--reload` 사용 안 함)
```bash
python -m uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1
```
- **워커는 1개 권장**: 인메모리 캐시/single-flight/rate-limit은 워커별로 동작합니다. 다중 워커가 필요하면 공유 캐시(예: Redis)가 필요합니다.
- 로컬 개발: `--reload`(watcher+worker 2프로세스, worker에서만 lifespan/웜업 실행).

### 배포 파일
- `Dockerfile`, `Procfile`, `render.yaml`, `.dockerignore`, 루트 `.env.example`, `frontend/.env.example`.
- 프론트엔드는 `VITE_API_BASE_URL`로 배포 API를 가리켜야 합니다(빌드에 localhost 하드코딩 없음).

### 캐시 영속화 (선택, 기본 OFF)
- `ENABLE_CACHE_PERSISTENCE=true` + `KSURE_CACHE_FILE` → 성공 데이터를 JSON으로 원자적 저장/로드(로드 데이터는 stale로 표시). 손상 파일은 기동을 막지 않음.
- **주의**: Render/Railway 무료 티어 등은 재배포 시 파일시스템이 초기화되므로 영속화가 제한적입니다. 기본은 OFF이며, 웜업으로 매 기동 시 캐시를 재생성하는 것을 권장합니다.

### 스모크/부하 테스트
```bash
python scripts/production_smoke_test.py --base-url http://127.0.0.1:8001
```

### 배포 환경변수 요약
| 변수 | 기본 | 설명 |
|---|---|---|
| `PUBLIC_DATA_MODE` | mock | `real`이면 K-SURE 실데이터 |
| `KSURE_API_KEY` | — | (secret) 공공데이터포털 키 |
| `ENABLE_STARTUP_WARMUP` | true | 기동 시 캐시 예열 |
| `ALLOWED_ORIGINS` | (dev) | 배포 프론트 오리진(콤마 구분) |
| `ANALYZE_TIMEOUT_SECONDS` | 30 | 분석 요청 타임아웃 |
| `ANALYZE_MAX_CONCURRENCY` | 4 | 동시 분석 수 |
| `RATE_LIMIT_PER_MINUTE` | 100 | per-IP 분당 요청 |
| `KSURE_CACHE_TTL_SECONDS` | 1800 | fresh(LIVE) 캐시 |
| `KSURE_TOTAL_TIMEOUT_SECONDS` | 60 | 백그라운드 조회 예산 |
| `KSURE_COLD_TOTAL_TIMEOUT_SECONDS` | 15 | 콜드 조회 예산 |
| `ENABLE_CACHE_PERSISTENCE` | false | JSON 캐시 영속화 |

## OpenRouter Strategy + Reviewer 설정

루트 `.env.example` 파일:

```bash
# OpenRouter API Key (sk-or-v1-...)
OPENAI_API_KEY=
AI_MODE=mock
OPENAI_MODEL=openai/gpt-4o-mini
OPENAI_TIMEOUT_SECONDS=30
OPENAI_MAX_OUTPUT_TOKENS=1800
ENABLE_REVIEWER_AGENT=true
PUBLIC_DATA_MODE=mock
KOTRA_API_KEY=
KSURE_API_KEY=
EXIM_API_KEY=
```

- `AI_MODE=mock`: OpenRouter를 호출하지 않고 결정론적 Strategy와 규칙 기반 Reviewer를 사용합니다.
- `AI_MODE=real` + `OPENAI_API_KEY`: OpenAI SDK가 `https://openrouter.ai/api/v1`을 통해 Strategy와 Reviewer JSON 호출을 각각 한 번 수행합니다.
- real 모드에서 키가 없거나 timeout, SDK 예외, JSON 파싱 오류가 발생하면 분석 요청은 실패하지 않고 mock 결과로 fallback합니다. 이유는 로그, `ai_metadata`, `review`에 기록됩니다.
- `ENABLE_REVIEWER_AGENT=false`이면 Reviewer를 건너뛰고 Strategy 결과를 그대로 사용합니다.
- API 키는 Git에 커밋하지 말고 Railway Secret으로만 설정합니다.
- `.env` 파일은 커밋하지 마세요.

## 실행 방법

### Backend

```bash
source venv/bin/activate
cp .env.example .env
pip install -r requirements.txt
python3 -m uvicorn main:app --reload --port 8001
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## 접속 주소

- Frontend: `http://127.0.0.1:5173`
- Backend Docs: `http://127.0.0.1:8001/docs`
- Health Check: `http://127.0.0.1:8001/health`

## 테스트 순서

1. Backend 실행
2. Frontend 실행
3. 브라우저에서 `http://127.0.0.1:5173` 접속
4. 좌측 상단 `Backend Connected` 상태 확인
5. 아래 예시 입력값으로 분석 실행
6. Swagger에서도 `POST /api/analyze-export` 테스트 가능

## 테스트 입력값

```json
{
  "region": "Jeonbuk",
  "industry": "food",
  "product": "kimchi",
  "company_size": "small",
  "export_experience": "none",
  "target_country": "United States"
}
```

## OpenRouter 호출 구조

- `services/openai_service.py`
  - `get_ai_mode()`
  - `get_ai_status()`
  - `run_ai_json_task()`
  - OpenAI SDK 유지, `base_url=https://openrouter.ai/api/v1`
- `prompts/strategy_prompt.py`
  - Strategy JSON 계약과 근거 제한
- `agents/reviewer_agent.py`, `prompts/reviewer_prompt.py`
  - Strategy의 정합성·위험 모순·인증 누락·환각·실행 가능성 검토
- 흐름: Company → Market → Risk → Regulation → Strategy → Reviewer → API 응답

## Railway 배포 변수

```bash
AI_MODE=real
OPENAI_API_KEY=<OpenRouter secret>
OPENAI_MODEL=openai/gpt-4o-mini
OPENAI_TIMEOUT_SECONDS=30
OPENAI_MAX_OUTPUT_TOKENS=1800
ANALYZE_TIMEOUT_SECONDS=60
ENABLE_REVIEWER_AGENT=true
```

기존 Railway에 `AI_MODE=real`이 설정되어 있다면 배포 전환 시에는
`OPENAI_API_KEY`를 OpenRouter 키로 교체하고 `OPENAI_MODEL`을
`openai/gpt-4o-mini`로 변경하는 것만으로 동작합니다. 별도의
`OPENROUTER_API_KEY`나 base URL 환경변수는 필요하지 않습니다.

배포 후 `GET /api/ready`에서 `ai.state=configured`, `ai.provider=openrouter`,
`ai.model`, `ai.reviewer_enabled=true`를 확인하세요. readiness는 비용과 지연을 피하기
위해 OpenRouter 네트워크 호출을 수행하지 않습니다. 실제 분석 후
`ai_metadata.source=openrouter`와 `review.source=openrouter`, Agent Trace의
Reviewer verdict를 확인하면 됩니다.

## 공공데이터 어댑터 구조

- `services/adapters/kotra_adapter.py`
  - `fetch_country_info()`
  - `fetch_market_news()`
  - `fetch_product_db()`
  - `fetch_import_regulations()`
  - `fetch_certifications()`
- `services/adapters/ksure_adapter.py`
  - `fetch_country_risk()`
  - `fetch_credit_rating()`
  - `fetch_buyer_risk()`
- `services/adapters/exim_adapter.py`
  - `fetch_exchange_rate()`
- `services/public_data_service.py`
  - `get_public_data_mode()`
  - `get_country_market_data()`
  - `get_regulation_data()`
  - `get_country_risk_data()`
  - `get_exchange_data()`

현재 기본 모드는 `mock`이며, 실제 API 키 없이도 서버가 실행됩니다.
향후 real mode에서는 KOTRA 해외시장정보, K-SURE 국가리스크, 한국수출입은행 환율 API 응답을 이 계층에서 정규화해 에이전트에 공급할 수 있습니다.

## 발표용 데모 포인트

- 첫 화면에서 서비스 가치가 바로 드러나는 Hero 메시지
- 추천 국가를 가장 크게 강조해 1분 내 이해 가능한 리포트 구조
- 점수 비교, 리스크, 인증/규제, 로드맵, Agent Trace를 한 화면에서 설명 가능
- Demo Mode 배너를 통해 현재 MVP와 향후 실데이터 확장 가능성을 동시에 전달
