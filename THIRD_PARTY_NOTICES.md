# 제3자 구성요소와 데이터 이용 조건

이 문서는 저장소가 사용하는 외부 라이브러리와 데이터의 이용 조건을 **확인된 사실만** 정리한다(2026-12-14 확인).
저장소 자체 코드의 라이선스는 아직 정하지 않았다(LICENSE 파일 없음).

## 외부 데이터

| 데이터 | 제공 | 이용 조건 | 이 저장소에서의 사용 |
|---|---|---|---|
| 한국무역보험공사_국가별 업종별 위험지수 (공공데이터포털 오픈API, ID 15132755) | 한국무역보험공사 | 포털 표기 "이용허락범위 제한 없음", 무료. 공공누리 유형 표기 없음 | 실행 중 API 로 조회만 한다. 조회 결과를 저장소에 넣지 않는다(테스트·벤치는 합성 데이터) |

출처: https://www.data.go.kr/data/15132755/openapi.do

2026년 12월 21일 기준으로 품목별 무역 통계에는 UN Comtrade와 관세청 자료를 사용한다. KOTRA 수출유망추천정보와 상품DB는 비교 화면에서 참고용으로 조회한다. 한국수출입은행은 연동하지 않았다. [품목별 조회 기준](docs/data_sources.md)과 [세계은행 지표의 출처 및 가공 방법](docs/report_checks.md)을 참고한다.

## 백엔드 Python 패키지 (`requirements.txt`, 설치된 패키지 메타데이터 기준)

| 패키지 | 버전 | 라이선스 |
|---|---|---|
| fastapi | 0.116.1 | MIT |
| starlette (fastapi 의존) | 0.47.3 | BSD-3-Clause |
| uvicorn | 0.35.0 | BSD-3-Clause |
| pydantic | 2.11.7 | MIT |
| python-dotenv | 1.0.1 | BSD-3-Clause |
| requests | 2.32.3 | Apache-2.0 |
| openai | 1.109.1 | Apache-2.0 |
| httpx (테스트) | 0.28.1 | BSD-3-Clause |
| pytest (테스트) | 8.3.4 | MIT |

## 프런트엔드 npm 패키지 (`frontend/package.json`, `node_modules/*/package.json` 기준)

| 패키지 | 버전 | 라이선스 | 비고 |
|---|---|---|---|
| react, react-dom | 18.3.1 | MIT | |
| framer-motion | 12.41.0 | MIT | |
| jspdf | 4.2.1 | MIT | PDF 보고서 |
| html2canvas | 1.4.1 | MIT | PDF 보고서 |
| dompurify (jspdf 의존, 빌드 번들에 포함) | 3.4.12 | MPL-2.0 OR Apache-2.0 | |
| canvg, core-js, fflate, @babel/runtime (jspdf 의존) | — | MIT | |
| vite, @vitejs/plugin-react, tailwindcss, postcss, autoprefixer | — | MIT | 개발 도구 |
| typescript | 5.9.3 | Apache-2.0 | 개발 도구 |

## 글꼴·아이콘·그림

- 글꼴: CSS 에 `"Inter", "Pretendard", system-ui …` 이름만 지정하고 글꼴 파일을 포함하거나 내려받지 않는다.
  사용자의 컴퓨터에 설치된 글꼴이 쓰인다.
- 아이콘: 이모지 문자(국기 등)를 쓰며 이미지 파일은 없다. 표시 모양은 사용자 운영체제의 이모지 글꼴을 따른다.
- 지도 모양: `frontend/src/components/Header.tsx`, `WorldMap.tsx` 의 SVG 경로는 코드에 직접 그린 단순한 도형이다.
- `artifacts/*.png`: 이 앱의 화면 캡처(2026-07, 제출 커밋 `c332604`).
- `docs/awards/제품서비스개발_우수상_EAAI.pdf`: 수상 포스터. 주최·주관 기관 로고와 명칭이 들어 있다. 로고의 권리는 각 기관에
  있으며, 이 파일은 수상 사실의 증빙으로만 둔다.

### Natural Earth
The globe in TradeGlobe uses a scanline representation of Natural Earth
1:110m Land (ne_110m_land), public domain. https://www.naturalearthdata.com/
