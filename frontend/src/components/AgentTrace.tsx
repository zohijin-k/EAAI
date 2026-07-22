export function AgentTrace({ items }: { items: string[] }) {
  const workflowLabels = [
    "Company Agent",
    "Market Agent",
    "Score Engine",
    "Risk Agent",
    "Regulation Agent",
    "Strategy Agent",
    "AI Service",
    "Public Data Service"
  ];

  return (
    <div className="rounded-[28px] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-5">
        <h2 className="text-2xl font-semibold text-navy-950">Agent Trace</h2>
        <p className="mt-2 text-sm text-slate-500">
          단순 챗봇이 아니라 Multi-Agent Workflow 기반으로 어떤 순서로 분석이 진행되는지 보여줍니다.
        </p>
      </div>

      <div className="grid grid-cols-9 gap-3">
        {["Company", "Market", "Score", "Risk", "Regulation", "Strategy", "AI", "K-SURE", "Completed"].map((step) => (
          <div key={step} className="rounded-2xl border border-slate-200 bg-slate-50 px-3 py-4 text-center">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">{step}</p>
          </div>
        ))}
      </div>

      <div className="mt-5 space-y-4">
        {items.map((item, index) => (
          <div
            key={`${index}-${item}`}
            className="flex gap-4 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-4"
          >
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-mint-400 text-sm font-semibold text-navy-950">
              {index + 1}
            </div>
            <div className="min-w-0">
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">
                {workflowLabels[index] || "Workflow Step"}
              </p>
              <p className="mt-2 text-sm leading-6 text-slate-700">{item}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
