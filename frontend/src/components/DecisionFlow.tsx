import { motion } from "framer-motion";

type Step = { icon: string; title: string; desc: string };

export function DecisionFlow({
  recommendedCountry,
  dataStatus = "mock",
  riskIndex,
}: {
  recommendedCountry: string;
  dataStatus?: string;
  riskIndex?: string | null;
}) {
  const ksureDesc =
    dataStatus === "live"
      ? "K-SURE 위험지수 API 조회값 사용(30분 캐시)"
      : dataStatus === "cached"
      ? "K-SURE 최근 성공 데이터 사용"
      : "K-SURE 데모 데이터 사용";

  const steps: Step[] = [
    { icon: "🏢", title: "Company", desc: "기업 규모·수출 경험으로 준비도와 단계를 산정" },
    { icon: "📊", title: "Market", desc: "후보 국가 시장성·성장성·경쟁 환경 분석" },
    { icon: "🛡", title: "K-SURE", desc: `${ksureDesc}${riskIndex ? ` · ${riskIndex}` : ""}` },
    { icon: "⭐", title: "Score Engine", desc: "6개 지표 가중 합산으로 Export Suitability Score 산출" },
    { icon: "🎯", title: "Strategy", desc: `${recommendedCountry} 기준 진입 전략·실행 로드맵 수립` },
    { icon: "📄", title: "Final Report", desc: "Executive Report 및 Agent Trace 생성 완료" },
  ];

  return (
    <div className="relative rounded-[28px] border border-slate-200 bg-white p-4 shadow-card sm:p-8">
      {/* vertical line */}
      <div className="absolute bottom-12 left-[39px] top-12 w-0.5 bg-gradient-to-b from-accent-400 via-blue-400 to-navy-800 sm:left-[43px]" />

      <div className="space-y-4">
        {steps.map((s, i) => (
          <motion.div
            key={s.title}
            initial={{ opacity: 0, x: -18 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.4, delay: i * 0.1 }}
            className="relative flex items-start gap-3 sm:items-center sm:gap-5"
          >
            <div className="relative z-10 flex h-12 w-12 flex-shrink-0 items-center justify-center rounded-2xl border-2 border-accent-200 bg-white text-xl shadow-sm">
              {s.icon}
            </div>
            <div className="flex min-w-0 flex-1 flex-col items-start justify-between gap-3 rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3.5 sm:flex-row sm:items-center sm:px-5">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">
                    Step {i + 1}
                  </span>
                  <p className="text-base font-extrabold text-navy-950">{s.title}</p>
                </div>
                <p className="mt-0.5 text-[13px] leading-5 text-slate-500">{s.desc}</p>
              </div>
              <span className="flex flex-shrink-0 items-center gap-1.5 rounded-full border border-accent-200 bg-accent-100 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-accent-700">
                <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="4">
                  <path d="M20 6L9 17l-5-5" />
                </svg>
                실행 완료
              </span>
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
}
