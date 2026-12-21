import { ksureDataLabel } from "../utils/sourceLabels";

// ksureState·aiMode: /api/ready 값. 예전 배지는 상태와 무관하게 "K-SURE 키 필요" 로 고정돼 실데이터일 때도 그렇게 보였다.
export function DemoModeBanner({ ksureState = null, aiMode = null }: { ksureState?: string | null; aiMode?: string | null }) {
  return (
    <div className="rounded-[22px] border border-accent-200 bg-accent-50 px-5 py-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-accent-400/20 text-accent-500 text-sm font-bold">
            ⚡
          </div>
          <div className="min-w-0">
            <p className="text-xs font-bold text-accent-700">
              시연용 데이터 안내
            </p>
            <p className="text-[11px] text-accent-600 mt-0.5">
              시장 지표와 인증 정보는 예시입니다. 위험등급 출처는 국가별로 표시합니다.
            </p>
          </div>
        </div>
        <div className="flex max-w-full flex-wrap gap-2">
          <span className="rounded-full border border-accent-300 bg-white px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-accent-600">
            {ksureState === null ? "K-SURE 상태 확인 중" : ksureDataLabel(ksureState)}
          </span>
          <span className="rounded-full border border-slate-200 bg-white px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">
            {aiMode === "real" ? "AI 사용 설정" : aiMode === "mock" ? "템플릿 사용" : "작성 방식 확인 중"}
          </span>
          <span className="rounded-full border border-slate-200 bg-white px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">
            KOTRA · EXIM 미연동
          </span>
        </div>
      </div>
    </div>
  );
}
