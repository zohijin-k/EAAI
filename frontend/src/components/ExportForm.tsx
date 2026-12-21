import { motion } from "framer-motion";
import type { FormEvent, ReactNode } from "react";
import type { AnalyzeExportRequest } from "../types/export";

interface ExportFormProps {
  form: AnalyzeExportRequest;
  onChange: (field: keyof AnalyzeExportRequest, value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  loading: boolean;
  onLoadDemo?: () => void;
  onRunDemo?: () => void;
}

const fieldClass =
  "mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-700 outline-none transition-all focus:border-accent-400 focus:ring-2 focus:ring-accent-400/20 hover:border-slate-300";

export function ExportForm({
  form,
  onChange,
  onSubmit,
  loading,
  onLoadDemo,
  onRunDemo,
}: ExportFormProps) {
  return (
    <section className="overflow-hidden rounded-[28px] border border-slate-200 bg-white shadow-card">
      {/* Header */}
      <div className="bg-navy-gradient px-6 pt-6 pb-5">
        <div className="flex items-center gap-2 mb-1">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-accent-400/20">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#3DDC97" strokeWidth="2.5">
              <path d="M12 20V10M18 20V4M6 20v-6" />
            </svg>
          </div>
          <p className="text-[10px] font-bold uppercase tracking-[0.26em] text-accent-400">
            Start Analysis
          </p>
        </div>
        <h2 className="text-lg font-extrabold text-white">기업 기본 정보 입력</h2>
        <p className="mt-0.5 text-xs text-slate-400">
          AI Multi-Agent가 수출 전략 보고서를 자동 생성합니다
        </p>
      </div>

      {/* Demo preset toolbar */}
      {(onLoadDemo || onRunDemo) && (
        <div className="flex flex-wrap gap-2 border-b border-slate-100 bg-slate-50 px-5 py-3">
          {onLoadDemo && (
            <button
              type="button"
              onClick={onLoadDemo}
              disabled={loading}
              className="flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-[11px] font-bold text-slate-600 transition-colors hover:border-accent-300 hover:text-accent-600 disabled:opacity-60"
            >
              🥬 김치 수출 데모 불러오기
            </button>
          )}
          {onRunDemo && (
            <button
              type="button"
              onClick={onRunDemo}
              disabled={loading}
              className="flex items-center gap-1.5 rounded-full border border-accent-300 bg-accent-50 px-3.5 py-1.5 text-[11px] font-bold text-accent-700 transition-colors hover:bg-accent-100 disabled:opacity-60"
            >
              ⚡ 데모 분석 시작
            </button>
          )}
        </div>
      )}

      {/* Form */}
      <form className="p-5 space-y-4" onSubmit={onSubmit}>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <FieldGroup label="지역 (Region)" hint="운영 거점">
            <input className={fieldClass} required maxLength={100} value={form.region}
              onChange={(e) => onChange("region", e.target.value)} placeholder="예: Jeonbuk" />
          </FieldGroup>
          <FieldGroup label="산업 (Industry)" hint="제품 카테고리">
            <input className={fieldClass} required maxLength={100} value={form.industry}
              onChange={(e) => onChange("industry", e.target.value)} placeholder="예: food" />
          </FieldGroup>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <FieldGroup label="제품 (Product)" hint="수출 대표 제품">
            <input className={fieldClass} required maxLength={200} value={form.product}
              onChange={(e) => onChange("product", e.target.value)} placeholder="예: kimchi" />
          </FieldGroup>
          <FieldGroup label="목표 국가" hint="우선 검토 국가">
            <input className={fieldClass} maxLength={60} value={form.target_country}
              onChange={(e) => onChange("target_country", e.target.value)} placeholder="예: 미국 또는 United States" />
          </FieldGroup>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <FieldGroup label="기업 규모" hint="수출 대응 역량">
            <select className={fieldClass} value={form.company_size}
              onChange={(e) => onChange("company_size", e.target.value)}>
              <option value="small">소기업 (Small)</option>
              <option value="medium">중기업 (Medium)</option>
              <option value="large">대기업 (Large)</option>
            </select>
          </FieldGroup>
          <FieldGroup label="수출 경험" hint="실제 운영 경험">
            <select className={fieldClass} value={form.export_experience}
              onChange={(e) => onChange("export_experience", e.target.value)}>
              <option value="none">없음 (None)</option>
              <option value="beginner">초급 (Beginner)</option>
              <option value="intermediate">중급 (Intermediate)</option>
              <option value="advanced">고급 (Advanced)</option>
            </select>
          </FieldGroup>
        </div>

        {/* Glow submit button */}
        <div className="relative mt-1">
          {/* Glow layer */}
          {!loading && (
            <div className="absolute inset-0 rounded-2xl bg-accent-400/20 blur-xl transition-opacity group-hover:opacity-100" />
          )}
          <motion.button
            type="submit"
            disabled={loading}
            whileHover={!loading ? { scale: 1.01, boxShadow: "0 0 0 1px rgba(61,220,151,0.5), 0 10px 36px rgba(11,31,58,0.3)" } : {}}
            whileTap={!loading ? { scale: 0.99 } : {}}
            className="relative flex w-full items-center justify-center gap-3 rounded-2xl bg-navy-gradient px-6 py-4 text-sm font-bold text-white uppercase tracking-[0.16em] shadow-card transition-shadow disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <>
                <motion.span
                  animate={{ rotate: 360 }}
                  transition={{ repeat: Infinity, duration: 1, ease: "linear" }}
                  className="h-4 w-4 rounded-full border-2 border-white/30 border-t-white block"
                />
                <span>AI Agent 분석 중...</span>
              </>
            ) : (
              <>
                <motion.span
                  animate={{ scale: [1, 1.2, 1] }}
                  transition={{ repeat: Infinity, duration: 2, ease: "easeInOut" }}
                  className="text-accent-400 text-base"
                >
                  ⚡
                </motion.span>
                <span>AI 수출 전략 분석하기</span>
              </>
            )}
          </motion.button>
        </div>

        <p className="text-center text-[11px] text-slate-400">
          시장분석 · 리스크 · 인증/규제 · 실행 로드맵 자동 생성
        </p>
      </form>
    </section>
  );
}

function FieldGroup({
  label, hint, children,
}: {
  label: string; hint: string; children: ReactNode;
}) {
  return (
    <label className="block">
      <span className="block text-xs font-semibold text-slate-700">{label}</span>
      <span className="block text-[10px] text-slate-400">{hint}</span>
      {children}
    </label>
  );
}
