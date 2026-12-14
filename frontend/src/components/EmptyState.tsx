import { useEffect, useState } from "react";

const WORKFLOW_PREVIEW = [
  { icon: "🏢", label: "Company" },
  { icon: "📊", label: "Market" },
  { icon: "⭐", label: "Score" },
  { icon: "🛡", label: "Risk" },
  { icon: "📋", label: "Regulation" },
  { icon: "🎯", label: "Strategy" },
  { icon: "🤖", label: "AI Summary" },
  { icon: "🔗", label: "K-SURE API" },
];

// ksureState: /api/ready 의 ksure.state. 예전에는 K-SURE 를 항상 연결됨으로 표시했다.
export function EmptyState({ ksureState = null }: { ksureState?: string | null }) {
  const ksureReal = ksureState === "live" || ksureState === "cached";
  const [activeIdx, setActiveIdx] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setActiveIdx((i) => (i + 1) % WORKFLOW_PREVIEW.length);
    }, 900);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="rounded-[28px] border border-slate-200 bg-white shadow-card overflow-hidden">
      {/* Top banner */}
      <div className="bg-hero-gradient px-5 py-7 sm:px-8 sm:py-8">
        <p className="text-[10px] font-bold uppercase tracking-[0.28em] text-accent-400 mb-2">
          AI Export Report
        </p>
        <h2 className="text-2xl font-extrabold text-white leading-tight">
          기업 정보를 입력하면<br />
          AI Export Report가 생성됩니다
        </h2>
        <p className="mt-2 text-sm text-slate-300 leading-6">
          추천 국가 · 리스크 · 인증 · 로드맵을 한 번에 확인하세요
        </p>

        {/* Workflow preview animation */}
        <div className="mt-6 flex flex-wrap items-center gap-1">
          {WORKFLOW_PREVIEW.map((step, index) => {
            const isActive = index === activeIdx;
            const isPast = index < activeIdx;
            return (
              <div key={step.label} className="flex items-center gap-1">
                <div
                  className={[
                    "flex flex-col items-center gap-1 rounded-xl px-2.5 py-2 text-center transition-all duration-300",
                    isActive
                      ? "bg-accent-400/20 border border-accent-400/40"
                      : isPast
                      ? "bg-white/5 border border-white/10"
                      : "border border-white/5",
                  ].join(" ")}
                >
                  <span className="text-sm">{step.icon}</span>
                  <span
                    className={[
                      "text-[9px] font-bold uppercase",
                      isActive ? "text-accent-300" : "text-slate-400",
                    ].join(" ")}
                  >
                    {step.label}
                  </span>
                </div>
                {index < WORKFLOW_PREVIEW.length - 1 && (
                  <div
                    className={[
                      "h-px w-3 flex-shrink-0 transition-all duration-300",
                      isPast ? "bg-accent-400/60" : "bg-white/15",
                    ].join(" ")}
                  />
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Feature grid */}
      <div className="p-5 sm:p-8">
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-400 mb-4">
          이런 분석 결과를 받게 됩니다
        </p>
        <div className="mb-4 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <FeatureCard
            icon="🏆"
            title="추천 국가 TOP3"
            body="수출 적합도 점수로 Gold·Silver·Bronze 랭킹"
          />
          <FeatureCard
            icon="🛡"
            title="K-SURE Risk Dashboard"
            body="K-SURE 공공데이터 기반 국가별 리스크 분석"
          />
          <FeatureCard
            icon="🗺"
            title="실행 로드맵"
            body="5단계 수출 실행 플랜 자동 생성"
          />
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <FeatureCard
            icon="✅"
            title="인증/규제 체크리스트"
            body="HACCP · FDA · 원산지 인증 준비 현황"
          />
          <FeatureCard
            icon="📊"
            title="전략 그리드"
            body="시장진입·포지셔닝·채널·가격 전략 4종"
          />
          <FeatureCard
            icon="📄"
            title="AI Report Preview"
            body="Executive Summary 포함 PDF 미리보기"
          />
        </div>
      </div>

      {/* Data sources */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 bg-slate-50 px-5 py-5 sm:px-8">
        <p className="text-xs font-semibold text-slate-400">Public Data Sources</p>
        <div className="flex flex-wrap gap-2 sm:gap-3">
          {[
            { label: "K-SURE", connected: ksureReal },
            // KOTRA·EXIM 은 어댑터가 자리표시자라 연결된 적이 없다.
            { label: "KOTRA 미연동", connected: false },
            { label: "EXIM 미연동", connected: false },
          ].map(({ label, connected }) => (
            <span
              key={label}
              className={[
                "flex items-center gap-1.5 rounded-full px-3 py-1.5 text-[11px] font-semibold uppercase tracking-[0.14em]",
                connected
                  ? "bg-accent-100 text-accent-600 border border-accent-200"
                  : "bg-slate-100 text-slate-400 border border-slate-200",
              ].join(" ")}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${connected ? "bg-accent-400" : "bg-slate-300"}`}
              />
              {label}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

function FeatureCard({ icon, title, body }: { icon: string; title: string; body: string }) {
  return (
    <div className="card-lift rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
      <div className="text-xl mb-2">{icon}</div>
      <p className="text-sm font-bold text-navy-950 mb-1">{title}</p>
      <p className="text-xs leading-5 text-slate-500">{body}</p>
    </div>
  );
}
