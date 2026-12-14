# EAAI (Export Agent AI)

**공공데이터와 규칙 기반 점수를 결합한 중소기업 해외시장 진출 의사결정 지원 서비스**

🏆 제14회 산업통상부 공공데이터 활용 아이디어 공모전 우수상 (한국무역보험공사 사장상) · [수상 자료](docs/awards/)

수출 전담 인력이 부족한 기업이 후보 국가의 위험도, 시장성, 인증과 진출 전략을 비교할 수 있도록 기획·설계·개발한 개인 프로젝트입니다. AI 코딩 도구를 활용했습니다.

**[웹 데모](https://eaai-one.vercel.app/)** · K-SURE 실데이터 + AI MOCK(LLM 미호출). 무료 서버라 한동안 접속이 없으면 잠들어, 깨어난 뒤 첫 분석은 K-SURE 데이터를 받는 몇 초가 더 걸립니다.

## 실행 화면

<p align="center">
  <img src="docs/screenshots/analysis-result-ksure-real-desktop.png" width="70%" alt="K-SURE 실데이터 및 AI mock 템플릿 데스크톱 분석 결과">
  <img src="docs/screenshots/analysis-result-ksure-real-mobile.png" width="22%" alt="동일 분석의 모바일 화면">
</p>

*실제 K-SURE 위험지수 + AI MOCK(결정적 템플릿, LLM 미호출). 시장·규제 데이터는 예시입니다.*

<details>
<summary>UAE 섬유 업종 미일치 표시와 예시 데이터 모드 화면</summary>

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
| 회귀 검증 | pytest 133개 통과 · 빌드 성공 | 로컬; 420개 점수 조합 변화 0건 |
| 운영 배포 | 브라우저 분석·PDF·모바일 확인 | Vercel + Railway, 2026-12-15 |

전체 수신 건수가 총건수와 일치할 때만 캐시를 교체하고, 부분 응답과 실패 시 마지막 정상 캐시를 유지합니다. 데이터 출처와 대체 사유를 화면에 표시합니다. [검증 근거](docs/verification.md)

> KOTRA·EXIM은 미연동이며 시장·규제·환율은 예시값입니다. 실제 K-SURE와 운영 배포는 확인했지만 유료 LLM은 운영에서 끄고(mock) 검증하지 않았습니다. 추천 결과는 실제 시장 분석이 아닌 분석 구조 시연입니다.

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
