# EAAI

**중소기업이 수출 품목과 기업 조건에 맞춰 후보국의 시장 규모, 성장성, 거래 위험을 비교하는 서비스**

[웹 데모](https://eaai-one.vercel.app/) · [데이터 출처](docs/data_sources.md) · [점수 검증](docs/report_checks.md) · [설계 결정](docs/decisions.md) · [수상 자료](docs/awards/)

[로컬에서 실행하기](#로컬-실행) · [점수 계산 방식 살펴보기](#점수-계산과-데이터-갱신)

같은 식품 기업이라도 김치를 수출할 때와 라면을 수출할 때 살펴볼 시장은 다릅니다. EAAI(Export Agent AI)는 수출 전담 인력이 부족한 기업이 품목별 무역 통계와 업종별 위험등급을 한곳에서 비교하고, 추천 순위가 달라진 이유를 확인할 수 있도록 만든 개인 프로젝트입니다. 기획·디자인·개발을 맡았고 AI 코딩 도구를 활용했습니다.

**제14회 산업통상부 공공데이터 활용 아이디어 공모전 우수상** · 한국무역보험공사 사장상

## 실행 화면

### 수출 품목과 기업 조건 입력

[![전북 소재 식품 소기업의 김치 수출 조건과 자동 추천 HSK 코드](docs/screenshots/trade-home.jpg)](docs/screenshots/trade-home.jpg)

**예시 불러오기**에서 김치·라면·립스틱을 선택할 수 있습니다. 직접 입력한 HS 6자리 또는 HSK 10자리 코드가 자동 추천보다 우선합니다. 예시 코드는 품목군 비교에 사용하며 실제 신고 전에는 품목 분류를 별도로 확인해야 합니다.

### 추천 국가와 점수 근거

[웹 데모](https://eaai-one.vercel.app/)에서 기본 예시인 **김치**로 **수출 시장 분석하기**를 누르면 추천 국가와 순위가 표시됩니다. **분석 요약 → 점수 차이**에서 1위와 2위의 격차를 항목별로 확인할 수 있습니다.

[![김치 수출 예시에서 아랍에미리트가 76점, 일본과 미국이 각각 69점으로 표시된 분석 요약](docs/screenshots/trade-result.jpg)](docs/screenshots/trade-result.jpg)

### 품목을 바꾸면 달라지는 점수

수출 경험이 없는 전북 소재 식품 소기업이 미국을 목표로 한다고 가정하고 **수출 품목**만 김치에서 라면으로 바꿨습니다. 2026년 12월 21일 [공개 데모 검증](docs/report_checks.md)에서 두 품목 모두 아랍에미리트가 1위였습니다. 베트남은 시장 규모가 66점에서 76점으로, 성장성이 40점에서 95점으로 올라 최종 점수가 13점 높아졌습니다.

| 후보국 | 김치 · HSK 2005991000 | 라면 · HS 190230 |
| --- | ---: | ---: |
| 아랍에미리트 | 76점 | 77점 |
| 일본 | 69점 | 70점 |
| 미국 | 69점 | 73점 |
| 독일 | 69점 | 65점 |
| 베트남 | 57점 | 70점 |

**국가 비교 → 무역 통계**에서 품목군 수입액과 한국 수출액, 수출액의 전년 대비 증감률을 확인합니다. 아래 표의 **점수 변화**는 한 품목에서 예시값을 실제 통계로 바꿨을 때 생긴 차이입니다.

[![김치 품목군의 2023년 수입액과 2025년 한국 수출액, 전년 대비 증감률 및 점수 변화](docs/screenshots/trade-stats.jpg)](docs/screenshots/trade-stats.jpg)

### 모바일에서 후보국 비교하기

| 분석 요약 | 국가 비교 | 위험·인증 |
| :---: | :---: | :---: |
| [![추천 시장과 국가별 수출 적합도](docs/screenshots/mobile-summary.jpg)](docs/screenshots/mobile-summary.jpg) | [![아랍에미리트의 시장 규모, 성장성, 경쟁 여건 등 여섯 항목](docs/screenshots/mobile-compare.jpg)](docs/screenshots/mobile-compare.jpg) | [![아랍에미리트의 K-SURE 위험등급 RI2와 세부 위험 예시](docs/screenshots/mobile-risk.jpg)](docs/screenshots/mobile-risk.jpg) |

**후보국**을 바꾸면 해당 국가의 점수와 위험 근거를 이어서 볼 수 있습니다. **PDF 저장**을 누르면 분석 요약, 품목별 무역 통계, 진출 계획을 A4 3쪽으로 내려받습니다. 텍스트를 검색하거나 복사하려면 분석 후 Chrome의 인쇄 메뉴에서 **PDF로 저장**을 선택하세요.

## 핵심 기능

- **분석 요약**에서 기본 5개국과 사용자가 추가한 목표국을 함께 채점합니다. 목표국이 상위 3개국에 들지 않아도 보고서에 포함합니다.
- **국가 비교**에서 여섯 가지 점수와 무역 통계를 비교하고 KOTRA 수출 규모별 추천정보와 세계은행 지표를 조회합니다.
- **위험·인증**에서 한국무역보험공사(K-SURE) 위험지수가 해당 업종과 일치하는지, 국가 대표값이나 예시값이 쓰였는지 확인합니다.
- **진출 전략**에서 시장 진입 방식, 유통 채널, 가격 전략과 단계별 준비 사항을 확인합니다.

## 시스템 아키텍처

```mermaid
flowchart TD
  A["React · 수출 조건 입력"] --> B["FastAPI · 기업 분석과 후보국 선정"]
  B --> C["기업 준비도 · 수출 적합성 · 경쟁 여건"]
  B --> D["UN Comtrade · 관세청"]
  B --> E["K-SURE"]
  C --> F["점수 계산과 순위 결정"]
  D -->|품목별 시장 규모와 성장성| F
  E -->|국가별 위험 점수| F
  F --> G["진출 전략 작성과 검토"]
  G --> H["분석 화면 · PDF 보고서"]
  I["KOTRA 참고 자료"] -->|화면 전용| H
```

**기술 스택** · Python 3.11 · FastAPI · Pydantic · React · TypeScript · Vite · Tailwind CSS · jsPDF · pytest

프런트엔드는 Vercel, 백엔드는 Railway에 배포했습니다. [점수 엔진](services/score_engine.py)이 순위를 결정한 뒤 전략을 작성합니다. 공개 데모는 정해진 문장 템플릿을 사용합니다. 별도 환경에서는 OpenRouter로 전략 작성과 검토에 LLM을 사용할 수 있습니다.

## 점수 계산과 데이터 갱신

| 평가 항목 | 가중치 | 비교 기준 |
| --- | ---: | --- |
| 수출 적합성 | 25% | 기업 규모, 수출 단계, 목표국과 예시 시장 여건 |
| 시장 규모 | 20% | UN Comtrade에서 후보국 모두의 수입액을 확인할 수 있는 최신 공통 연도 |
| 성장성 | 20% | 관세청의 직전 2개 연도 한국 수출액을 비교한 증감률 |
| 위험 점수 | 20% | K-SURE 위험등급 RI1~RI5를 100·85·65·40·20점으로 환산 |
| 경쟁 여건 | 10% | 100에서 예시 경쟁 강도를 뺀 값 |
| 기업 준비도 | 5% | 기업 조건으로 계산해 모든 후보국에 공통 적용 |

최종 점수를 반올림한 뒤 동점이면 수출 적합성, 성장성 순으로 비교합니다. KOTRA 수출유망추천정보·상품DB와 세계은행 통계는 비교 자료로만 제공합니다.

- **무역 통계**는 품목 코드로 조회합니다. 정상 응답은 6시간, 실패하거나 비어 있는 응답은 2분 동안 캐시합니다. 비교할 자료가 부족하면 해당 지표에 한해 모든 후보국에 예시값을 적용합니다.
- **위험지수**는 한 번의 분석에서 같은 시점의 자료를 사용합니다. 기본 5개국 중 미국·일본·베트남·아랍에미리트는 K-SURE 연동 대상이며 독일은 예시 등급을 사용합니다.

> 이 점수는 후보국을 검토하기 위한 자체 기준입니다. 수출 실적을 예측하는 모형으로 검증하지 않았습니다. 인증 요건과 환율 등 세부 위험 정보는 예시이므로 실제 거래 전에 확인해야 합니다.

## 위험지수 코드 위치

[K-SURE 어댑터](services/adapters/ksure_adapter.py)가 페이지 조회, 재시도, 캐시 갱신을 담당합니다. [응답 해석](services/adapters/ksure/response.py)은 두 가지 응답 형식에서 결과 코드와 행 수, 항목을 읽습니다. [국가·업종 매칭](services/adapters/ksure/matching.py)은 전달받은 행만 사용하므로 API 키 없이 검증할 수 있습니다. 입력한 업종을 먼저 해석하고, 매칭할 수 없을 때만 품목명으로 추정합니다. 예를 들어 기계 업종의 식품 포장기계는 기계로 분류합니다. [회귀 테스트](tests/test_ksure_matching.py)에서 한글·영문 입력을 확인합니다. 위험지수 행은 업종명, 코드, 부분 일치 순서로 대조하고 업종이 맞지 않으면 국가 대표값으로 구분합니다. [점수 계산](services/score_engine.py)은 이 결과를 다른 지표와 결합합니다.

## 로컬 실행

Python 3.11과 Node.js 24, npm을 사용합니다. 아래 명령은 macOS·Linux 기준이며 API 키 없이 예시 데이터로 실행할 수 있습니다.

```bash
git clone https://github.com/zohijin-k/EAAI.git
cd EAAI
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
PUBLIC_DATA_MODE=mock AI_MODE=mock ENABLE_STARTUP_WARMUP=false python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

다른 터미널에서 저장소 루트로 이동한 뒤 프런트엔드를 실행합니다.

```bash
cd frontend
npm ci
npm run dev
```

브라우저에서 [로컬 웹 화면](http://127.0.0.1:5173/)을 엽니다. 실제 통계를 조회하려면 [환경변수 예시](.env.example)를 참고해 저장소 루트의 `.env`에 기관별 인증키를 설정하고, 위 서버 실행 명령에서 `PUBLIC_DATA_MODE=real`로 바꿉니다. 인증키는 백엔드에서만 관리합니다.

## 검증 결과

2026년 12월 23일 백엔드 테스트 215개와 프런트엔드 빌드, 보고서 검사를 통과했습니다.

| 확인 항목 | 결과 | 검증 조건 |
| --- | --- | --- |
| 품목별 점수 | 5개국 모두 시장 규모·성장성 점수 변경 | 2026년 12월 21일 운영 환경에서 김치와 라면 비교 |
| 점수 재현 | 후보 2,160개의 점수와 정렬 대조 통과 | 모의 입력 420건, 산식 v3 |
| K-SURE 장애 대응 | 분석 한 건당 외부 호출 119회 → 3회 | 로컬 모의 서버에서 HTTP 500 재현 |
| 가격 전략 검토 | 근거 없는 비율이 포함된 문장 25건 교체 | 로컬 Qwen3 4B의 저장 응답 30건 재검사 |

저장소 루트에서 Python 가상환경을 활성화하고 프런트엔드 의존성을 설치한 뒤 실행합니다.

```bash
python -m pytest -q
npm --prefix frontend run build
(cd frontend && node tests/report.mjs && node tests/trade.mjs)
python scripts/score_grid_snapshot.py --reports | node frontend/tests/report-grid.mjs
```

## 상세 문서

- [품목 코드와 공공데이터 조회 기준](docs/data_sources.md) · [설계 결정](docs/decisions.md)
- [운영 사례와 점수 재현, AI 문장 검증](docs/report_checks.md) · [장애 대응과 성능 측정](docs/verification.md)
- [프로젝트 배경과 기여 범위](docs/PROJECT_DETAILS.md) · [외부 구성요소와 데이터 이용 조건](THIRD_PARTY_NOTICES.md)
