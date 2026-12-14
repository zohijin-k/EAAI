// ksureState: /api/ready 의 ksure.state. 예전에는 상태와 무관하게 'K-SURE LIVE' 를 고정 표시했다.
export function Header({ ksureState = null }: { ksureState?: string | null }) {
  const ksureReal = ksureState === "live" || ksureState === "cached";
  const ksureLabel =
    ksureState === "live"
      ? "K-SURE LIVE"
      : ksureState === "cached"
      ? "K-SURE CACHED"
      : ksureState === "warming"
      ? "K-SURE 준비 중"
      : "K-SURE DEMO DATA";
  return (
    <header className="relative overflow-hidden bg-hero-gradient">
      {/* Grid overlay */}
      <div className="absolute inset-0 bg-grid bg-[size:44px_44px] opacity-100" />

      {/* Ambient glow orbs */}
      <div className="absolute -left-32 top-16 h-[500px] w-[500px] rounded-full bg-accent-400/15 blur-[120px] pointer-events-none" />
      <div className="absolute right-0 top-0 h-[400px] w-[400px] rounded-full bg-navy-800/50 blur-[80px] pointer-events-none" />
      <div className="absolute bottom-0 left-1/2 -translate-x-1/2 h-64 w-[600px] rounded-full bg-accent-400/10 blur-[80px] pointer-events-none" />

      {/* Top nav bar */}
      <div className="relative z-10 mx-auto flex max-w-[1440px] flex-col items-start justify-between gap-4 px-4 pb-2 pt-5 sm:px-10 md:flex-row md:items-center md:pt-7">
        <div className="flex flex-wrap items-center gap-2 sm:gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent-gradient text-navy-950 font-black text-sm tracking-tight shadow-glow-accent">
            EA
          </div>
          <div>
            <span className="text-sm font-bold text-white tracking-tight">EAAI</span>
            <span className="ml-2 text-xs text-slate-400 tracking-[0.15em]">· Export Agent AI</span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* KOTRA·EXIM 어댑터는 빈 값을 돌려주는 자리표시자라 '미연동'으로 적는다. 예전에는 이름만 있어 연결된 것처럼 읽혔다. */}
          <ApiStatusBadge label="K-SURE" connected={ksureReal} />
          <ApiStatusBadge label="KOTRA 미연동" connected={false} />
          <ApiStatusBadge label="EXIM 미연동" connected={false} />
        </div>
      </div>

      {/* Hero content */}
      <div className="relative z-10 mx-auto grid max-w-[1440px] grid-cols-1 items-center gap-8 px-4 pb-24 pt-8 sm:px-10 lg:grid-cols-[minmax(0,1fr)_minmax(360px,500px)] lg:gap-14 lg:pb-40 lg:pt-14">
        {/* Left */}
        <div className="animate-fade-in">
          <div className="rounded-[28px] border border-white/10 bg-navy-950/58 px-5 py-6 shadow-2xl backdrop-blur-md sm:rounded-[34px] sm:px-8 sm:py-8">
          <div className="mb-7 flex flex-wrap gap-3">
            <span className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-xs font-semibold uppercase tracking-[0.24em] shadow-sm ${ksureReal ? "border-emerald-200/55 bg-emerald-50 text-emerald-800" : "border-slate-200/70 bg-slate-50 text-slate-600"}`}>
              <span className="relative flex h-2 w-2">
                {ksureReal && <span className="animate-ping-slow absolute inline-flex h-full w-full rounded-full bg-emerald-500 opacity-75" />}
                <span className={`relative inline-flex h-2 w-2 rounded-full ${ksureReal ? "bg-emerald-500" : "bg-slate-400"}`} />
              </span>
              {ksureLabel}
            </span>
            <span className="rounded-full border border-slate-200/70 bg-white px-4 py-2 text-xs font-semibold text-navy-950 uppercase tracking-[0.18em] shadow-sm">
              산업통상부 공공데이터 기반
            </span>
          </div>

          <h1 className="text-[39px] font-extrabold leading-[1.08] tracking-tight text-white [text-wrap:balance] sm:text-[50px] lg:text-[62px]">
            AI가 기업의<br />
            <span className="bg-gradient-to-r from-mint-200 via-emerald-300 to-mint-100 bg-clip-text text-transparent">
              첫 번째
            </span>{" "}
            수출<br />
            담당자가 됩니다.
          </h1>

          <p className="mt-7 max-w-lg text-[17px] font-medium leading-8 text-slate-100">
            기업 정보를 입력하면 AI Multi-Agent가
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {["시장분석", "리스크", "인증", "로드맵"].map((tag) => (
              <span
                key={tag}
                className="rounded-full border border-mint-200/35 bg-mint-50/10 px-3 py-1 text-sm font-semibold text-mint-100"
              >
                {tag}
              </span>
            ))}
            <span className="rounded-full px-3 py-1 text-sm text-slate-200">을 자동 생성합니다.</span>
          </div>

          <div className="mt-10 flex flex-wrap items-center gap-3 sm:gap-4">
            <span className="text-xs font-semibold uppercase tracking-[0.22em] text-slate-300">
              {/* 예전 문구 'Connected with' 는 미연동인 KOTRA·EXIM 까지 연결된 것처럼 보이게 했다. */}
              Data sources
            </span>
            <div className="flex flex-wrap gap-2">
              {[
                // K-SURE 는 실제 상태(/api/ready)를 따른다. 예전에는 항상 활성으로 표시했다.
                { label: "K-SURE", active: ksureReal },
                { label: "KOTRA 미연동", active: false },
                { label: "EXIM 미연동", active: false },
                { label: "Public Data", active: ksureReal },
              ].map(({ label, active }) => (
                <span
                  key={label}
                  className={[
                    "rounded-full px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.14em]",
                    active
                      ? "border border-emerald-200/40 bg-emerald-400/12 text-emerald-100"
                      : "border border-white/15 bg-white/8 text-slate-200",
                  ].join(" ")}
                >
                  {label}
                </span>
              ))}
            </div>
          </div>
          </div>
        </div>

        {/* Right: World map + floating cards */}
        <div className="relative h-[300px] sm:h-[360px] lg:h-[420px]">
          <HeroMapPanel />
          {/* 떠 있는 국가 카드의 점수는 장식용 고정값이라 분석 결과로 오해하지 않게 표시한다. */}
          <span className="absolute bottom-3 left-1/2 -translate-x-1/2 rounded-full bg-navy-950/60 px-3 py-1 text-[10px] font-semibold tracking-[0.12em] text-slate-300">
            예시 화면 · 실제 분석 결과 아님
          </span>
        </div>
      </div>

      {/* Bottom gradient fade */}
      <div className="absolute bottom-0 left-0 right-0 h-36 bg-gradient-to-t from-[#F6F8FB] to-transparent pointer-events-none" />
    </header>
  );
}

function HeroMapPanel() {
  return (
    <div className="relative h-full w-full">
      {/* Map background */}
      <div className="absolute inset-0 rounded-[32px] border border-white/10 bg-white/5 backdrop-blur-sm overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,rgba(61,220,151,0.12),transparent_60%)]" />
        <svg
          viewBox="0 0 520 280"
          className="absolute inset-0 h-full w-full opacity-20"
          aria-hidden="true"
        >
          {/* Simplified world continents */}
          <path
            d="M50 130c25-32 58-50 90-48 28 1 42 14 60 16 26 2 41-15 64-14 34 0 64 14 106 52 22 21 37 29 62 31 28 3 55 20 70 44-15 16-45 28-80 25-35-2-58-16-87-17-36-2-60 9-96 11-37 2-68-12-112-12-26 0-48 8-73 7-20-1-38-10-52-25 9-20 26-43 48-70z"
            fill="rgba(61,220,151,0.4)"
          />
          <path
            d="M100 75c12-16 33-30 56-34 20-4 44 2 52 16-12 14-34 23-55 25-24 3-44 1-53-7z"
            fill="rgba(61,220,151,0.35)"
          />
          <path
            d="M360 98c20-15 42-23 63-22 23 1 41 12 46 25-12 12-34 20-59 18-21-1-39-9-50-21z"
            fill="rgba(61,220,151,0.35)"
          />
          <path
            d="M420 145c14-10 30-15 44-14 16 1 28 9 32 18-8 9-23 14-41 13-15-1-27-7-35-17z"
            fill="rgba(61,220,151,0.3)"
          />
        </svg>

        {/* Connection lines */}
        <svg className="absolute inset-0 h-full w-full" aria-hidden="true">
          <line x1="50%" y1="50%" x2="72%" y2="38%" stroke="rgba(61,220,151,0.3)" strokeWidth="1" strokeDasharray="4 3" />
          <line x1="50%" y1="50%" x2="80%" y2="56%" stroke="rgba(61,220,151,0.3)" strokeWidth="1" strokeDasharray="4 3" />
          <line x1="50%" y1="50%" x2="65%" y2="28%" stroke="rgba(61,220,151,0.3)" strokeWidth="1" strokeDasharray="4 3" />
          <circle cx="50%" cy="50%" r="4" fill="#3DDC97" opacity="0.8" />
        </svg>
      </div>

      {/* Floating country cards */}
      <FloatingCountryCard
        className="absolute right-2 top-5 animate-float sm:right-6 sm:top-8"
        flag="🇺🇸"
        country="United States"
        score={92}
        rank={1}
      />
      <FloatingCountryCard
        className="absolute bottom-8 right-5 animate-float-2 sm:bottom-16 sm:right-12"
        flag="🇻🇳"
        country="Vietnam"
        score={84}
        rank={2}
      />
      <FloatingCountryCard
        className="absolute left-2 top-[42%] animate-float-3 sm:left-6 sm:top-[45%]"
        flag="🇦🇪"
        country="UAE"
        score={78}
        rank={3}
      />
    </div>
  );
}

function FloatingCountryCard({
  className,
  flag,
  country,
  score,
  rank,
}: {
  className: string;
  flag: string;
  country: string;
  score: number;
  rank: number;
}) {
  const rankColors = ["#F59E0B", "#94A3B8", "#B45309"];
  const color = rankColors[rank - 1] ?? "#94A3B8";

  return (
    <div
      className={`${className} w-[150px] rounded-2xl border border-white/15 bg-navy-950/70 px-3 py-3 backdrop-blur-md shadow-hero sm:w-[180px] sm:px-4`}
    >
      <div className="flex items-center justify-between gap-2 mb-2">
        <span className="text-xl">{flag}</span>
        <span
          className="rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide"
          style={{ background: `${color}22`, color }}
        >
          #{rank}
        </span>
      </div>
      <p className="text-xs font-semibold text-white">{country}</p>
      <div className="mt-2 flex items-center gap-2">
        <div className="h-1.5 flex-1 rounded-full bg-white/10 overflow-hidden">
          <div
            className="h-full rounded-full"
            style={{
              width: `${score}%`,
              background: `linear-gradient(90deg, ${color}, ${color}aa)`,
            }}
          />
        </div>
        <span className="text-xs font-bold text-white">{score}</span>
      </div>
    </div>
  );
}

function ApiStatusBadge({ label, connected }: { label: string; connected: boolean }) {
  return (
    <div className="flex items-center gap-1.5 rounded-full border border-white/15 bg-navy-950/45 px-3 py-1.5 backdrop-blur-sm">
      <span
        className={[
          "h-1.5 w-1.5 rounded-full",
          connected ? "bg-accent-400" : "bg-slate-500",
        ].join(" ")}
      />
      <span className="whitespace-nowrap text-[11px] font-semibold text-slate-300 uppercase tracking-[0.15em]">
        {label}
      </span>
    </div>
  );
}
