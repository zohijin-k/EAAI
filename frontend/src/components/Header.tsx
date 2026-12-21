import { useRef } from "react";
import { Icon } from "./Icon";
import { ksureDataLabel } from "../utils/sourceLabels";
import type { BackendHealthResponse } from "../types/export";

type Props = {
  ksureState: string | null;
  aiMode: string | null;
  health: BackendHealthResponse | null;
  connected: boolean;
  checking: boolean;
  presentation: boolean;
  toggle: () => void;
  home: () => void;
};

export function Header({
  ksureState,
  aiMode,
  health,
  connected,
  checking,
  presentation,
  toggle,
  home,
}: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  return (
    <header className="mast no-print">
      <div className="wrap">
        <button className="brand" onClick={home} aria-label="EAAI 분석 입력으로 이동">
          <svg viewBox="0 0 38 36" width="36" height="34" aria-hidden="true">
            <path fill="#0a9285" d="M1 11 37 1 26 34 18 20 29 8 14 17Z" />
            <path fill="#132d4b" d="m14 20 5 8-7 5zM1 20l9 2-1 3z" />
          </svg>
          EAAI<span>Export Agent AI</span>
        </button>
        <nav aria-label="분석 도구">
          <button onClick={() => dialog.current?.showModal()}>
            <Icon name="data" />
            데이터 안내
          </button>
          <button className="mode" aria-pressed={presentation} onClick={toggle}>
            <Icon name="monitor" />
            발표 모드
            <i />
          </button>
        </nav>
        <dialog
          aria-labelledby="sources-title"
          ref={dialog}
          onClick={(e) => {
            if (e.currentTarget === e.target) dialog.current?.close();
          }}
        >
          <div className="block-pad">
            <div className="between">
              <h2 id="sources-title">데이터 안내</h2>
              <button aria-label="닫기" onClick={() => dialog.current?.close()}>
                <Icon name="close" size={22} />
              </button>
            </div>
            <dl className="text-list">
              <div>
                <dt>국가별 위험등급</dt>
                <dd>
                  {ksureState ? ksureDataLabel(ksureState) : "상태 미확인"} · 한국무역보험공사 자료가 없는
                  경우 예시 등급을 적용합니다. 실제 사용한 출처는 분석 결과에서 국가별로 확인하세요.
                </dd>
              </div>
              <div>
                <dt>시장 정보와 인증</dt>
                <dd>
                  시장 규모·성장성·경쟁도·수출 적합성은 예시 값이며 점수 가중치의 75%를 차지합니다.
                  인증·규제와 환율도 예시입니다.
                </dd>
              </div>
              <div>
                <dt>수입 통계</dt>
                <dd>세계은행 WDI의 상품 수입액과 식품 비중은 비교용 통계로, 점수 계산에서 제외합니다.</dd>
              </div>
              <div>
                <dt>전략 작성</dt>
                <dd>
                  {aiMode === "real"
                    ? "언어 모델을 사용하도록 설정되어 있습니다."
                    : aiMode === "mock"
                      ? "미리 작성한 템플릿을 사용합니다."
                      : "분석 후 보고서에서 작성 방식을 확인하세요."}
                </dd>
              </div>
              <div>
                <dt>분석 서버</dt>
                <dd>
                  {checking
                    ? "연결 확인 중"
                    : health
                      ? "연결됨 · " + health.service + " " + health.version
                      : connected
                        ? "연결됨"
                        : "서버 응답을 확인하지 못했습니다."}
                </dd>
              </div>
            </dl>
          </div>
        </dialog>
      </div>
    </header>
  );
}
