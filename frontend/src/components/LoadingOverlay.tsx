import { LoadingAgentSteps } from "./LoadingAgentSteps";

export function LoadingOverlay() {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-navy-950/40 backdrop-blur-sm">
      <div className="w-full max-w-lg rounded-[32px] border border-white/30 bg-white shadow-hero p-8">
        <div className="flex items-center gap-4 mb-2">
          <div className="h-10 w-10 flex-shrink-0 rounded-2xl bg-navy-gradient flex items-center justify-center">
            <div className="h-5 w-5 animate-spin-slow rounded-full border-2 border-accent-400/30 border-t-accent-400" />
          </div>
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.26em] text-accent-500">
              AI Export Analysis
            </p>
            <h2 className="text-xl font-extrabold text-navy-950">
              Multi-Agent 분석 실행 중
            </h2>
          </div>
        </div>
        <p className="text-sm text-slate-500 leading-6 mb-2">
          Company · Market · K-SURE · Regulation · Strategy Agent가 순차 수행 중입니다.
        </p>
        <LoadingAgentSteps />
      </div>
    </div>
  );
}
