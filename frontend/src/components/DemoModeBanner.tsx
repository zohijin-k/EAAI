export function DemoModeBanner() {
  return (
    <div className="rounded-[22px] border border-accent-200 bg-accent-50 px-5 py-4">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-accent-400/20 text-accent-500 text-sm font-bold">
            ⚡
          </div>
          <div>
            <p className="text-xs font-bold text-accent-700">
              Mock + Real Adapter 기반 발표용 데모 모드
            </p>
            <p className="text-[11px] text-accent-600 mt-0.5">
              K-SURE 실데이터 연동 · KOTRA / EXIM 확장 구조 준비 완료
            </p>
          </div>
        </div>
        <div className="flex gap-2 flex-shrink-0">
          <span className="rounded-full border border-accent-300 bg-white px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-accent-600">
            K-SURE Ready
          </span>
          <span className="rounded-full border border-slate-200 bg-white px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">
            KOTRA Expandable
          </span>
        </div>
      </div>
    </div>
  );
}
