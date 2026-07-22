import type { AnalyzeExportRequest } from "../types/export";

export function CompanyInputSummary({ form }: { form: AnalyzeExportRequest }) {
  const items = [
    { label: "Region", value: form.region },
    { label: "Industry", value: form.industry },
    { label: "Product", value: form.product },
    { label: "Company Size", value: form.company_size },
    { label: "Export Experience", value: form.export_experience },
    { label: "Target Country", value: form.target_country || "Not specified" }
  ];

  return (
    <div className="rounded-[28px] border border-slate-200 bg-white p-8 shadow-sm">
      <p className="text-xs font-semibold uppercase tracking-[0.22em] text-mint-500">
        Input Snapshot
      </p>
      <h3 className="mt-2 text-2xl font-semibold text-navy-950">기업 입력값 요약</h3>
      <div className="mt-5 grid grid-cols-3 gap-4">
        {items.map((item) => (
          <div key={item.label} className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-4">
            <p className="text-xs uppercase tracking-[0.18em] text-slate-400">{item.label}</p>
            <p className="mt-2 text-sm font-semibold text-navy-950">{item.value}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
