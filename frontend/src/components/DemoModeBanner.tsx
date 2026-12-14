export function DemoModeBanner() {
  return (
    <div className="rounded-[22px] border border-accent-200 bg-accent-50 px-5 py-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-accent-400/20 text-accent-500 text-sm font-bold">
            ⚡
          </div>
          <div className="min-w-0">
            <p className="text-xs font-bold text-accent-700">
              Mock + Real Adapter 기반 발표용 데모 모드
            </p>
            <p className="text-[11px] text-accent-600 mt-0.5">
              K-SURE 위험지수 API: 키·real 모드에서만 실데이터 · KOTRA / EXIM 미연동(예시 데이터)
            </p>
          </div>
        </div>
        <div className="flex max-w-full flex-wrap gap-2">
          {/* 예전 'K-SURE Ready' 는 상태와 무관한 고정 문구라 실제 연동이 확인된 것처럼 읽혔다. 실제 상태는 상단 배지가 보여 준다. */}
          <span className="rounded-full border border-accent-300 bg-white px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-accent-600">
            K-SURE 키 필요
          </span>
          <span className="rounded-full border border-slate-200 bg-white px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">
            KOTRA · EXIM 미연동
          </span>
        </div>
      </div>
    </div>
  );
}
