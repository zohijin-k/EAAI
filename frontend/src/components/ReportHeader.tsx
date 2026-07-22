export function ReportHeader() {
  return (
    <div className="rounded-[32px] border border-white/70 bg-white/95 p-8 shadow-panel">
      <p className="text-xs font-semibold uppercase tracking-[0.24em] text-mint-500">
        AI Export Strategy Report
      </p>
      <div className="mt-3 flex items-end justify-between gap-6">
        <div>
          <h2 className="text-3xl font-semibold tracking-tight text-navy-950">
            공공데이터 기반 AI 수출 전략 리포트
          </h2>
          <p className="mt-3 text-sm leading-6 text-slate-500">
            추천 국가, 점수 비교, K-SURE 리스크, 인증/규제, 전략, 로드맵을 하나의 SaaS 보고서처럼
            정리했습니다.
          </p>
        </div>
        <div className="rounded-[24px] border border-slate-200 bg-slate-50 px-5 py-4 text-right">
          <p className="text-xs uppercase tracking-[0.18em] text-slate-400">Report Type</p>
          <p className="mt-2 text-lg font-semibold text-navy-950">AI Export Report</p>
        </div>
      </div>
    </div>
  );
}
