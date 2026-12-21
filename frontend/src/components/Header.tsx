import { Pages } from "./Pages";
import { useRef } from "react";
import { TradeGlobe } from "./TradeGlobe";
import { Icon } from "./Icon";
import type { ReadinessResponse } from "../types/export";

const sections = ["분석 조건", "분석 요약", "국가 비교", "위험·인증", "진출 전략"] as const;
export type Section = (typeof sections)[number];

export function Header({
  section,
  navigate,
  available,
  ready,
  offline,
  presentation,
  toggle,
}: {
  section: Section;
  navigate: (section: Section) => void;
  available: boolean;
  ready: ReadinessResponse | null;
  offline: boolean;
  presentation: boolean;
  toggle: () => void;
}) {
  const guide = useRef<HTMLDialogElement>(null);
  const real = ready?.public_data_mode === "real";
  const status = offline
    ? "서버 연결 실패"
    : !ready
      ? "연결 확인 중"
      : real
        ? "공공데이터 조회 모드"
        : "예시 데이터 모드";
  return (
    <>
      <header className="mast">
        <button
          type="button"
          onClick={() => navigate("분석 조건")}
          className="brand"
          aria-label="EAAI 처음으로"
        >
          <svg aria-hidden width="36" height="36" viewBox="0 0 36 36" fill="none">
            <path d="M1 28 14 6h7L8 28Z" fill="#22b5a3" />
            <path d="M11 28 24 6h7L18 28Z" fill="#151515" />
            <path d="M21 28 28 16l7 12Z" fill="#151515" />
          </svg>
          EAAI
        </button>
        {section !== "분석 조건" && (
          <nav className="menu" aria-label="분석 메뉴">
            {sections.map((item) => (
              <button
                key={item}
                type="button"
                aria-current={section === item ? "page" : undefined}
                onClick={() => navigate(item)}
              >
                {item}
              </button>
            ))}
          </nav>
        )}
        <div className="tools">
          {section === "분석 조건" && available && (
            <button className="resume" type="button" onClick={() => navigate("분석 요약")}>
              이전 결과
            </button>
          )}
          <button type="button" aria-label="분석 가이드" onClick={() => guide.current?.showModal()}>
            <Icon name="guide" />
            <span>분석 가이드</span>
          </button>
          <button type="button" role="switch" aria-checked={presentation} onClick={toggle}>
            발표 모드
            <span className="switch" />
          </button>
        </div>
      </header>
      {section === "분석 조건" && (
        <div className="intro">
          <TradeGlobe />
          <div className="headline">
            <div className="eyebrow">
              <span />
              Export Agent AI
            </div>
            <h1>수출 시장 분석</h1>
            <p>
              품목별 수입액과 수출 증감률, <br className="small-only" />
              국가별 위험지수를 비교합니다.
            </p>
          </div>
        </div>
      )}
      <dialog ref={guide} className="guide" aria-labelledby="guide-title">
        <button type="button" aria-label="닫기" onClick={() => guide.current?.close()}>
          <Icon name="close" size={22} />
        </button>
        <h2 id="guide-title">분석 가이드</h2>
        <p>
          {status}
          {ready && " · " + (ready.ai_mode === "real" ? "AI 작성 설정" : "기본 문안 사용")}
        </p>
        <Pages>
          <h3>수출 조건</h3>
          <p>
            김치, 라면, 립스틱은 품목 코드를 자동으로 제안합니다. 다른 제품은 HS 6자리 또는 한국 HSK
            10자리를 입력해 주세요. 목표 국가는 비워도 됩니다. 기본 후보는 미국, 일본, 독일, 베트남,
            아랍에미리트입니다.
          </p>
          <h3>추천 점수</h3>
          <p>
            시장 규모 20%, 성장성 20%, 수출 적합성 25%, 경쟁 여건 10%, 위험 점수 20%, 기업 준비도 5%를
            합산합니다. 목표 국가에는 수출 적합성 10점을 더하며 상한은 100점입니다.
          </p>
          <h3>자료와 한계</h3>
          <p>
            UN Comtrade의 품목군 수입액과 관세청의 한국 수출액 증감률은 공통 기준을 충족한 지표만
            반영합니다. K-SURE 위험지수의 출처는 국가별로 표시합니다. 자료가 부족한 지표와 경쟁·인증
            정보는 예시입니다. KOTRA 자료와 세계은행 통계는 참고용입니다.
          </p>
          <p>발표 모드에서는 보고서의 기술 설명을 줄입니다. 보고서는 PDF로 저장할 수 있습니다.</p>
        </Pages>
      </dialog>
    </>
  );
}
