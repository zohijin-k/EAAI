import { motion } from "framer-motion";
import type { Strategy } from "../types/export";

const CARDS: {
  key: keyof Strategy;
  emoji: string;
  title: string;
  benefit: string;
  tone: { ring: string; iconBg: string; accent: string; benefitBg: string };
}[] = [
  {
    key: "market_entry",
    emoji: "🚀",
    title: "Market Entry",
    benefit: "초기 진입 리스크를 낮추고 검증 속도를 높입니다.",
    tone: { ring: "border-blue-200", iconBg: "bg-blue-100", accent: "text-blue-600", benefitBg: "bg-blue-50 border-blue-100" },
  },
  {
    key: "positioning",
    emoji: "🎯",
    title: "Positioning",
    benefit: "브랜드 신뢰도를 확보해 프리미엄 가격 여지를 만듭니다.",
    tone: { ring: "border-violet-200", iconBg: "bg-violet-100", accent: "text-violet-600", benefitBg: "bg-violet-50 border-violet-100" },
  },
  {
    key: "channel_strategy",
    emoji: "📡",
    title: "Channel Strategy",
    benefit: "핵심 바이어 접점을 확보해 초기 매출을 견인합니다.",
    tone: { ring: "border-accent-200", iconBg: "bg-accent-100", accent: "text-accent-600", benefitBg: "bg-accent-50 border-accent-100" },
  },
  {
    key: "pricing_strategy",
    emoji: "💰",
    title: "Pricing Strategy",
    benefit: "테스트 물량과 정상 마진 사이의 전환 시점을 최적화합니다.",
    tone: { ring: "border-amber-200", iconBg: "bg-amber-100", accent: "text-amber-600", benefitBg: "bg-amber-50 border-amber-100" },
  },
];

export function StrategyConsultingGrid({ strategy }: { strategy: Strategy }) {
  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
      {CARDS.map((c, i) => (
        <motion.article
          key={c.key}
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.45, delay: i * 0.08 }}
          whileHover={{ y: -3, boxShadow: "0 18px 50px rgba(11,31,58,0.14)" }}
          className={`flex flex-col rounded-[24px] border-2 bg-white p-6 shadow-card ${c.tone.ring}`}
        >
          <div className="mb-4 flex items-center gap-3">
            <div className={`flex h-11 w-11 items-center justify-center rounded-xl text-xl ${c.tone.iconBg}`}>{c.emoji}</div>
            <div>
              <p className={`text-[10px] font-bold uppercase tracking-[0.2em] ${c.tone.accent}`}>Consulting Recommendation</p>
              <h3 className="text-lg font-extrabold text-navy-950">{c.title}</h3>
            </div>
          </div>
          <p className="flex-1 text-[15px] leading-7 text-slate-600">{strategy[c.key]}</p>
          <div className={`mt-4 rounded-xl border px-4 py-3 ${c.tone.benefitBg}`}>
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">📈 Expected Benefit</p>
            <p className="mt-0.5 text-[13px] font-semibold text-navy-900">{c.benefit}</p>
          </div>
        </motion.article>
      ))}
    </div>
  );
}
