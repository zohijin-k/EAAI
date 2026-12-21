import { motion } from "framer-motion";
import {marketSources} from "./TradePanel";
import type { CountryScore, TradeEvidence } from "../types/export";
import { AnimatedCounter } from "./AnimatedCounter";

type Reason = {
  icon: string;
  title: string;
  description: string;
  score: number;
  suffix?: string;
  tone: { ring: string; bg: string; text: string; bar: string };
};

const TONES = {
  blue: { ring: "border-blue-200", bg: "bg-blue-50", text: "text-blue-600", bar: "from-blue-400 to-blue-600" },
  accent: { ring: "border-accent-200", bg: "bg-accent-50", text: "text-accent-600", bar: "from-accent-400 to-accent-600" },
  amber: { ring: "border-amber-200", bg: "bg-amber-50", text: "text-amber-600", bar: "from-amber-400 to-amber-600" },
  violet: { ring: "border-violet-200", bg: "bg-violet-50", text: "text-violet-600", bar: "from-violet-400 to-violet-600" },
};

export function WhyCountrySection({ country, trade }: { country: CountryScore; trade?: TradeEvidence }) {
  const reasons: Reason[] = [
    {
      icon: "🌏",
      title: "Market Opportunity",
      description: marketSources(trade)[0],
      score: country.market_size,
      tone: TONES.blue,
    },
    {
      icon: "📈",
      title: "Growth Potential",
      description: marketSources(trade)[1],
      score: country.growth_potential,
      tone: TONES.accent,
    },
    {
      icon: "🛡",
      title: "Risk Level",
      description: `${country.data_source === "K-SURE" ? "K-SURE" : "데모"} 위험등급 ${country.risk_index ?? "—"} — 위험점수 ${country.risk_score ?? "—"}로 결제·국가 리스크를 반영했습니다.`,
      score: country.risk_score ?? 0,
      tone: TONES.amber,
    },
    {
      icon: "🎯",
      title: "Strategic Fit",
      description: `기업 특성과 진입 여건을 예시 자료로 비교한 점수입니다. 동점일 때 우선 적용합니다.`,
      score: country.export_fit,
      tone: TONES.violet,
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">
      {reasons.map((r, i) => (
        <motion.article
          key={r.title}
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.45, delay: i * 0.08 }}
          whileHover={{ y: -4 }}
          className={`card-lift flex flex-col rounded-[22px] border-2 bg-white p-5 shadow-card ${r.tone.ring}`}
        >
          <div className={`mb-3 flex h-11 w-11 items-center justify-center rounded-xl text-xl ${r.tone.bg}`}>{r.icon}</div>
          <h3 className="text-base font-extrabold text-navy-950">{r.title}</h3>
          <p className="mt-2 flex-1 text-[13px] leading-6 text-slate-500">{r.description}</p>
          <div className="mt-4">
            <div className="flex items-end justify-between">
              <span className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">Score</span>
              <span className={`text-3xl font-black ${r.tone.text}`}>
                <AnimatedCounter value={r.score} suffix={r.suffix ?? ""} />
              </span>
            </div>
            <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-100">
              <motion.div
                className={`h-full rounded-full bg-gradient-to-r ${r.tone.bar}`}
                initial={{ width: 0 }}
                whileInView={{ width: `${Math.max(0, Math.min(100, r.score))}%` }}
                viewport={{ once: true }}
                transition={{ duration: 1.1, ease: "easeOut", delay: i * 0.08 + 0.2 }}
              />
            </div>
          </div>
        </motion.article>
      ))}
    </div>
  );
}
