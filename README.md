# EAAI (Export Agent AI)

🏆 제14회 산업통상부 공공데이터 활용 공모전 우수상 (한국무역보험공사 사장상)

중소기업의 해외시장 진출 후보국과 전략 수립을 돕는 의사결정 지원 플랫폼입니다. 개인 프로젝트로 기획·설계·개발했으며 AI 코딩 도구를 활용했습니다.

## 분석 흐름

기업 정보 입력 → Company → Market → Risk → Regulation → Score Engine → Strategy → Reviewer → 결과

규칙으로 계산한 국가별 점수와 AI 생성 전략을 분리하고, 별도 Reviewer 단계가 전략과 필수 인증·로드맵의 정합성을 재검토합니다. 외부 데이터나 AI 호출이 실패하면 예시 데이터와 규칙 기반 대체 결과를 사용하며, 결과의 근거와 상태를 구분합니다.

## 공공데이터 연동 범위

| 데이터 | 구현 상태 |
| --- | --- |
| 한국무역보험공사(K-SURE) 국가별 업종별 위험지수 OpenAPI | 위험지수 조회·업종 매핑·캐시 및 예시 대체 구현. 실제 API 재검증 예정 |
| KOTRA 해외시장뉴스·국가정보 | **미연동** — 확장용 어댑터, 시장·규제 데이터 예시 사용 |
| 한국수출입은행(EXIM) | **미연동** — 확장용 어댑터, 예시 사용 |

실제 데이터를 사용하려면 발급받은 키와 적절한 이용 목적이 필요합니다. KOTRA·EXIM을 실시간 연동한 서비스로 소개하지 않습니다. 운영 웹 데모는 백엔드 재검증 후 공개할 예정입니다.

## 기술 구성

- Frontend: React, TypeScript, Vite, jsPDF
- Backend: FastAPI, Python, Pydantic
- AI: OpenRouter 연동, strict JSON 응답 및 규칙 기반 대체
- 데이터: K-SURE API, 캐시, 데이터 상태 표시
- 검증: pytest, 프런트엔드 빌드

## 로컬 실행 (외부 API 호출 없음)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
AI_MODE=mock PUBLIC_DATA_MODE=mock ENABLE_STARTUP_WARMUP=false uvicorn main:app --host 127.0.0.1 --port 8001
```

별도 터미널에서 프런트엔드를 실행합니다.

```bash
cd frontend
npm ci
npm run dev
```

테스트는 `AI_MODE=mock PUBLIC_DATA_MODE=mock ENABLE_STARTUP_WARMUP=false python -m pytest`로 실행합니다. 설정은 [`.env.example`](.env.example)에서 확인하며, 실제 키는 커밋하지 않습니다.

## 검증 범위

모의 데이터 기반 분석과 실제 외부 API 호출은 구분합니다. 포스터의 KOTRA 활용 설명은 구현된 연동 범위와 일치하지 않으며, 최신 연동 상태는 위 표를 기준으로 합니다. 실제 데이터 및 유료 LLM을 다시 호출한 검증과 운영 배포는 이 문서 정정의 범위가 아닙니다.

## Awards

수상 증빙: [docs/awards/](./docs/awards/)
