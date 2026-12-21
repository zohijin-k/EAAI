# EAAI (Export Agent AI)

**공공데이터와 규칙 기반 점수를 결합한 중소기업 해외시장 진출 의사결정 지원 서비스**

🏆 제14회 산업통상부 공공데이터 활용 아이디어 공모전 우수상 (한국무역보험공사 사장상) · [수상 자료](docs/awards/)

수출 전담 인력이 부족한 기업이 후보 국가의 위험도, 시장성, 인증과 진출 전략을 비교할 수 있도록 기획·설계·개발한 개인 프로젝트입니다. AI 코딩 도구를 활용했습니다.

**[웹 데모](https://eaai-one.vercel.app/)** · K-SURE 실데이터 + AI MOCK(LLM 미호출). 무료 서버라 한동안 접속이 없으면 잠들어, 깨어난 뒤 첫 분석은 K-SURE 데이터를 받는 몇 초가 더 걸립니다.

## 실행 화면

기업 정보를 입력하면 추천 시장을 제시하고 1위와 2위의 점수 차이를 항목별로 보여 줍니다. 후보국을 선택하면 평가 항목과 위험등급 출처를 확인할 수 있습니다. 진출 전략과 분석 근거는 별도 탭에서 볼 수 있습니다.

![EAAI 기업 정보 입력과 주요국 수입 동향](docs/screenshots/workspace-desktop.jpg)

<p align="center">
  <img src="docs/screenshots/report-desktop.jpg" width="74%" alt="추천국과 2위의 점수 차이, 진출 전략 요약">
  <img src="docs/screenshots/report-mobile.jpg" width="19%" alt="모바일 분석 요약">
</p>

[모바일 입력 화면](docs/screenshots/workspace-mobile.jpg) · [국가 비교 화면](docs/screenshots/compare-desktop.jpg)

위 화면은 로컬에서 김치 수출 예시로 실행했습니다. 위험등급은 예시이며 전략은 템플릿으로 작성했습니다. 지도 아래의 세계은행 수입 통계는 추천 점수에 반영하지 않습니다.

<details>
<summary>이전 화면과 K-SURE 실제 연동 기록</summary>

<p align="center">
  <img src="docs/screenshots/analysis-result-ksure-real-desktop.png" width="70%" alt="K-SURE 실데이터 및 AI mock 템플릿 데스크톱 분석 결과">
  <img src="docs/screenshots/analysis-result-ksure-real-mobile.png" width="22%" alt="동일 분석의 모바일 화면">
</p>

*실제 K-SURE 위험지수 + AI MOCK(결정적 템플릿, LLM 미호출). 채점에 쓰는 시장·규제 데이터는 예시입니다.*

**UAE 섬유 업종 미일치 표시와 예시 데이터 모드 화면**

![UAE 섬유 — 업종 미일치 시 국가 대표 위험지수 표시](docs/screenshots/analysis-result-ksure-real-textile-desktop.png)

<p align="center">
  <img src="docs/screenshots/analysis-result-desktop.png" width="70%" alt="키 없이 실행한 예시 데이터 분석">
  <img src="docs/screenshots/analysis-result-mobile.png" width="22%" alt="예시 데이터 모바일 결과">
</p>

</details>

## 핵심 기능

- 기업 정보에 맞는 국가별 수출 적합도·근거·진출 전략 및 단계별 로드맵 제공
- K-SURE 위험지수의 국가·업종 매핑, 실데이터·캐시·예시 데이터 구분
- 점수는 코드로 결정하고 전략 문장은 선택적으로 LLM을 사용하며 Reviewer로 검토
- 분석 결과 및 PDF 보고서 제공

## 시스템 아키텍처

```mermaid
flowchart LR
  A["React · Vite"] --> B["FastAPI 분석 API"]
  B --> C["기업·시장·위험·규제 분석"]
  C --> D["결정적 Score Engine"]
  D --> E["Strategy → Reviewer"]
  E --> F["분석 결과 · PDF"]
  G["K-SURE OpenAPI"] --> H["전체 조회 · 캐시 · 장애 대응"] --> C
```

**기술:** Python · FastAPI · Pydantic · React · TypeScript · Vite · OpenRouter · pytest

## 기술적 성과와 검증

| 내용 | 결과 | 조건 |
|---|---|---|
| K-SURE 전체 조회 | 1,994/1,994행 · 2회 요청 | 실제 API, 2026-12-15 |
| 국가·업종 매칭 | 4개국 확인 · 19/20 업종 일치 | UAE 섬유는 국가 대표값 표시 |
| 외부 API 장애 대응 | 119회 → 3회 | 모의 HTTP 500, 동일 조건 |
| 회귀 검증 | pytest 185개 통과 · 프런트 빌드 및 보고서 검사 통과 | 2026-12-21 로컬 · 모의 420건의 점수와 추천국 변화 0건 |
| 운영 배포 | 브라우저 분석·PDF·모바일 확인 | Vercel + Railway, 2026-12-15 |

전체 수신 건수가 총건수와 일치할 때만 캐시를 교체하고, 부분 응답과 실패 시 마지막 정상 캐시를 유지합니다. 데이터 출처와 대체 사유를 화면에 표시합니다. [검증 근거](docs/verification.md)

> KOTRA·EXIM은 미연동이며 채점에 쓰는 시장·규제·환율은 예시값입니다. 실제 K-SURE와 운영 배포는 확인했지만 유료 LLM은 운영에서 끄고(mock) 검증하지 않았습니다. 추천 결과는 실제 시장 분석이 아닌 분석 구조 시연입니다.

## 실행

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
AI_MODE=mock PUBLIC_DATA_MODE=mock ENABLE_STARTUP_WARMUP=false python -m uvicorn main:app --host 127.0.0.1 --port 8001
# 별도 터미널
cd frontend && npm ci && npm run dev
```

테스트: `python -m pytest -q` · 프런트엔드: `cd frontend && npm run build`

## 상세 문서

- [프로젝트 상세, 수상 당시 화면 및 기여 범위](docs/PROJECT_DETAILS.md)
- [아키텍처](docs/architecture.md) · [데이터 출처 및 수상 자료 대조](docs/data_sources.md)
- [검증 및 벤치마크](docs/verification.md) · [설계 결정](docs/decisions.md)

## 같은 조건으로 추천 결과 대조하기

후보 국가를 비교할 때 첫 조회에서 받은 K-SURE 행과 시각, 상태, 지문을 요청 안에서 함께 사용합니다. 도중에 새 자료가 도착해도 다음 분석부터 반영합니다. 외부 조회가 성공해도 1~5의 정수 등급으로 확인되지 않으면 예시 값으로 채점하고 `invalid_risk_index`를 남깁니다. 점수표의 예시 등급은 공공데이터에서 관측한 값으로 기록하지 않습니다.

[회귀 검사](tests/test_data_provenance.py)는 합성 RI2 자료를 읽은 직후 RI5로 갱신하는 상황을 재현합니다. 첫 요청은 고정 RI2와 추천국 및 점수가 같아야 하고 두 번째 요청은 RI5만 사용해야 합니다. 점수를 비교할 때는 입력 지문, 산식 버전, 예시 데이터 버전, 업종·국가 매핑 버전, 위험 자료 지문과 국가별 대체 사유를 함께 확인합니다. 예시 값이나 매핑을 바꿀 때는 [버전](services/provenance.py)도 갱신합니다.

[가상 식품 기업의 예제](frontend/tests/mixed.json)는 베트남의 업종 일치, 미국의 국가 대표값, 나머지 두 나라의 예시 값을 섞은 합성 자료입니다. 미국은 상위 3개 밖의 선택 국가입니다. `cd frontend && node tests/report.mjs`로 같은 응답에서 화면 순위표와 PDF용 문서를 렌더링해 출처와 지문을 확인합니다.

## 같은 점수인데 왜 이 나라가 먼저 나올까?

| 1·2위 차이 · 합성 사례 | 국가별 수입액 · 실제 통계 |
|---|---|
| ![예시 김치 수출 점수 비교](docs/screenshots/score-gap.png) | ![WDI 상품 수입액 비교](docs/screenshots/merchandise.png) |

점수는 서버에서 기업별로 한 번 계산한 준비도와 국가별 지표를 합산합니다. 화면과 PDF에는 서버가 사용한 준비도를 표시하고, 1위와 2위의 점수 차이를 항목별로 분해합니다. 예시에서 베트남의 시장 규모와 성장성은 각각 1.80점과 1.40점 유리하지만 경쟁 여건은 0.60점 불리합니다. 수출 적합성까지 더하면 반올림 전 차이는 2.85점입니다. 기업 준비도는 공통이라 차이가 없습니다.

모의 입력 420건 중 209건은 반올림 후 상위 두 나라가 동점이었습니다. 이때 수출 적합성, 성장성 순으로 비교합니다. 모든 위험등급도 예시로 둔 이 실험에서는 베트남이 417회, 아랍에미리트가 2회, 일본이 1회 추천됐습니다. 지역과 품목을 제한한 실험이며, 실제 시장에서 베트남이 유리하다는 근거로 쓸 수 없습니다. `python scripts/score_grid_snapshot.py --out /tmp/grid.json`으로 확인할 수 있습니다.

## 5개국의 상품 수입액과 전년 대비 변화

[세계은행 WDI · WTO 상품 수입액](https://data.worldbank.org/indicator/TM.VAL.MRCH.CD.WT)을 모든 업종의 분석 화면과 PDF에 표시합니다. [2024·2025년 자료](frontend/src/data/merchandise.json)는 명목 미국 달러 기준입니다. 전년 대비 변화율은 반올림 전 원자료에서 계산합니다. 환율과 가격 변동도 포함하므로 개별 품목의 수요나 성장성 점수를 대체하지 않습니다. 기초 자료가 없는 국가는 ‘자료 없음’으로 표시합니다.

`python scripts/refresh_merchandise.py`는 세계은행 API에서 5개국의 두 해 자료를 가져옵니다. 출처, 연도, 중복, 결측, 양수 여부를 검사해 10개 값이 모두 확인될 때만 기존 자료를 교체합니다. WTO 및 World Bank WDI 자료를 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 조건으로 발췌해 단위를 억 달러로 환산했습니다.

### 식품 수출 사례에서 확인할 수 있는 추가 지표

식품 업종이나 김치 등 식품 품목을 입력하면 국가 비교 탭과 PDF 순위표 아래에 각국의 **상품 수입액 중 식품 비중**을 표시합니다. [세계은행 WDI 원자료](https://data.worldbank.org/indicator/TM.VAL.FOOD.ZS.UN)에서 베트남, 미국, 일본, 독일, 아랍에미리트 5개국의 수치가 모두 있는 2023년을 선택했습니다. 2024년 자료에서는 베트남과 아랍에미리트 값이 비어 있었습니다. 개별 상품의 수요를 나타내지 않으므로 점수와 LLM 입력에서 제외했습니다.

[표시 데이터](frontend/src/data/food-imports.json)는 World Bank WDI, UN Comtrade, WITS 자료의 5개국 발췌본입니다. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)에 따라 출처를 표시하고, 화면에서는 소수 둘째 자리까지 반올림합니다. 저장소 루트에서 `python scripts/refresh_food_imports.py`로 다시 가져올 수 있습니다. 누락·중복·범위 오류가 있으면 기존 파일을 유지합니다. 갱신 후에는 변경된 수치와 기준 연도를 검토합니다.

## 가격 전략에서 근거 없는 비율을 놓친 이유

단계 번호와 국가 점수를 허용하는 기존 검사에서 ‘경쟁사보다 5% 저렴하게’도 통과했습니다. 원인은 숫자만 비교해 5와 5%를 구분하지 못한 데 있었습니다. [검사 코드](services/ai_grounding.py)는 이제 비율을 따로 추출해 입력에 같은 비율이 있어야 허용합니다. 잘못된 항목만 템플릿으로 바꿉니다.

**2026년 12월 21일 로컬 실험** · Qwen3 4B에 5개 업종별 6개 가상 기업 조건을 넣었습니다. 전체 보고서와 별도로 요약·가격 전략·인증 조치 세 항목만 생성했습니다. 업종마다 품목은 하나로 고정하고 기업 규모, 수출 경험, 관심 국가를 바꿨습니다. 30건 모두 예시 산식에서 베트남을 추천했습니다.

| 같은 응답 30건을 다시 검사한 결과 | 수정 전 | 수정 후 |
|---|---:|---:|
| 입력에 없는 비율이 포함된 가격 문장 중 탐지 | 0/25 | 25/25 |
| 비율이 없는 가격 문장 중 교체 | 0/5 | 0/5 |
| 후보 밖 국가 또는 필수 인증 누락으로 탐지 | 0건 | 0건 |

입력에 할인율이 없는데도 5% 또는 10%가 나온 25개 응답에서 가격 문장만 교체했습니다. 보정 후 같은 규칙을 다시 적용하면 위반은 0건입니다. 같은 비율을 다른 맥락에 쓰는 오류나 정성적 주장은 검증하지 못합니다. 예를 들어 4번 응답은 제공된 근거 없이 전자제품의 법적 요구사항을 충족하기 쉽다고 서술했습니다. 이 표본은 문제를 발견하고 수정한 회귀 검사에 쓰였고, 독립 평가자나 다른 모델로 일반화 성능을 측정하지 않았습니다.

[합성 입력과 원문, 기존 검사 결과](artifacts/strategy-fields-30.json) · [재검사 코드](scripts/eval_strategy_fields.py) · [변경 범위 테스트](tests/test_strategy_fields.py)

- 입력 8,322토큰, 출력 8,410토큰, Ollama가 보고한 응답 시간 중앙값 12.03초, 유료 API 호출 0회입니다. 각 조건을 한 번 실행했습니다.
- 저장한 응답만 다시 평가하려면 `python scripts/eval_strategy_fields.py --replay artifacts/strategy-fields-30.json`을 실행합니다. Ollama가 필요하지 않습니다.
- 새로 생성하려면 Ollama에 qwen3:4b를 준비하고 `python scripts/eval_strategy_fields.py /tmp/eaai-new.json`을 실행합니다. 미완료 파일을 지정하면 남은 조건부터 이어서 실행합니다.

## 전체 전략 보고서 3건의 별도 실험

[실행 결과](artifacts/local-strategy-20261221.json) · [평가 코드](scripts/eval_local_strategy.py)

2026년 12월 21일 Qwen3 4B로 식품·화장품·기계 합성 사례를 한 번씩 실행했습니다. Strategy 프롬프트와 JSON 스키마를 사용하고 Reviewer는 껐습니다. 점수와 추천국은 세 번 모두 템플릿 실행과 같았습니다. 첫 응답 세 건 모두 보정이 필요했습니다.

| 입력 | 근거 없는 숫자 | 인증 누락 | 보정한 필드 | 입력 / 출력 토큰 |
|---|---:|---:|---:|---:|
| 식품 | 3 | 1 | 4 | 3,056 / 1,104 |
| 화장품 | 1 | 0 | 1 | 2,608 / 1,180 |
| 기계 | 0 | 1 | 1 | 2,548 / 1,126 |

보정 후 같은 규칙으로 재검사했을 때 남은 위반은 0건입니다. 독립적인 사실 검증이나 반복 실행의 일관성 평가까지 수행한 결과는 아닙니다. Ollama가 보고한 입력 8,212토큰과 출력 3,410토큰을 사용했습니다. 외부 유료 호출과 API 청구액은 0이며 로컬 전력·장비 비용은 측정하지 않았습니다. 유료 모델의 품질이나 가격으로 환산하지 않았습니다.

Ollama에서 qwen3:4b를 설치한 환경이라면 `python scripts/eval_local_strategy.py /tmp/local-strategy.json`으로 재실행합니다. 운영 서비스의 모델 설정과 저장된 원본 결과는 변경하지 않습니다.
