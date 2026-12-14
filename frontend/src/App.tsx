import { useEffect, useRef, useState, type FormEvent } from "react";
import { analyzeExport, checkBackendHealth, checkReadiness } from "./api/exportApi";
import { DemoModeBanner } from "./components/DemoModeBanner";
import { EmptyState } from "./components/EmptyState";
import { ExportForm } from "./components/ExportForm";
import { Header } from "./components/Header";
import { LoadingAgentSteps } from "./components/LoadingAgentSteps";
import { LoadingOverlay } from "./components/LoadingOverlay";
import { ReportDashboard } from "./components/ReportDashboard";
import type {
  AnalyzeExportRequest,
  AnalyzeExportResponse,
  BackendHealthResponse
} from "./types/export";

const initialForm: AnalyzeExportRequest = {
  region: "Jeonbuk",
  industry: "food",
  product: "kimchi",
  company_size: "small",
  export_experience: "none",
  target_country: "United States"
};

// 발표용 김치 수출 데모 preset
const DEMO_PRESET: AnalyzeExportRequest = {
  region: "Jeonbuk",
  industry: "food",
  product: "kimchi",
  company_size: "small",
  export_experience: "none",
  target_country: "United States"
};

function readPresentationFlag(): boolean {
  if (typeof window === "undefined") return false;
  return new URLSearchParams(window.location.search).get("presentation") === "true";
}

export default function App() {
  const [form, setForm] = useState<AnalyzeExportRequest>(initialForm);
  const [report, setReport] = useState<AnalyzeExportResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>("");
  const [backendHealth, setBackendHealth] = useState<BackendHealthResponse | null>(null);
  const [backendConnected, setBackendConnected] = useState<boolean>(false);
  const [healthLoading, setHealthLoading] = useState<boolean>(true);
  const [submittedForm, setSubmittedForm] = useState<AnalyzeExportRequest>(initialForm);
  const [presentation, setPresentation] = useState<boolean>(readPresentationFlag);
  const [ksureWarming, setKsureWarming] = useState<boolean>(false);
  const [ksureState, setKsureState] = useState<string | null>(null);
  const [aiMode, setAiMode] = useState<string | null>(null);
  const reportRef = useRef<HTMLDivElement | null>(null);
  // 오래된 비동기 응답이 최신 결과를 덮어쓰지 못하도록 요청 시퀀스를 추적한다.
  const requestSeq = useRef(0);

  useEffect(() => {
    let mounted = true;
    async function loadHealth() {
      try {
        const result = await checkBackendHealth();
        if (!mounted) return;
        setBackendHealth(result);
        setBackendConnected(true);
      } catch {
        if (!mounted) return;
        setBackendConnected(false);
      } finally {
        if (mounted) setHealthLoading(false);
      }
    }
    loadHealth();
    return () => { mounted = false; };
  }, []);

  // 공공데이터(K-SURE) 웜업 상태를 폴링해 준비 중 안내를 표시한다.
  useEffect(() => {
    let mounted = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let attempts = 0;
    async function poll() {
      try {
        const ready = await checkReadiness();
        if (!mounted) return;
        const warming = ready.ksure.state === "warming";
        setKsureWarming(warming);
        setKsureState(ready.ksure.state);
        setAiMode(ready.ai_mode);
        // 준비 중이면 최대 ~2분 동안 주기적으로 재확인, 준비되면 중단
        if (warming && attempts < 30) {
          attempts += 1;
          timer = setTimeout(poll, 4000);
        }
      } catch {
        if (mounted) setKsureWarming(false);
      }
    }
    poll();
    return () => {
      mounted = false;
      if (timer) clearTimeout(timer);
    };
  }, []);

  useEffect(() => {
    if (report && reportRef.current) {
      reportRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [report]);

  const handleChange = (field: keyof AnalyzeExportRequest, value: string) => {
    setForm((cur) => ({ ...cur, [field]: value }));
  };

  const runAnalysis = async (values: AnalyzeExportRequest) => {
    const seq = ++requestSeq.current;
    setLoading(true);
    setError("");
    setSubmittedForm(values);
    try {
      const result = await analyzeExport(values);
      // 더 새로운 요청이 시작됐다면 이 응답은 폐기한다.
      if (seq !== requestSeq.current) return;
      setReport(result);
      // 깨어난 직후에는 분석이 웜업 완료를 기다려 실데이터로 오는데, 상단 상태는 4초 주기 폴링이라 늦게 바뀐다.
      // 결과가 온 시점에 한 번 다시 읽어 결과와 상단 표시가 엇갈리지 않게 한다.
      checkReadiness()
        .then((ready) => {
          setKsureState(ready.ksure.state);
          setKsureWarming(ready.ksure.state === "warming");
        })
        .catch(() => {});
    } catch (submitError) {
      if (seq !== requestSeq.current) return;
      setError(
        submitError instanceof Error && submitError.message
          ? submitError.message
          : "분석 중 오류가 발생했습니다. 백엔드 서버가 실행 중인지 확인해주세요."
      );
    } finally {
      if (seq === requestSeq.current) setLoading(false);
    }
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    await runAnalysis(form);
  };

  // 발표용 데모: 값만 채우고 자동 실행하지 않음
  const loadDemoPreset = () => setForm(DEMO_PRESET);

  // 데모 preset을 채운 뒤 분석 실행
  const runDemo = async () => {
    setForm(DEMO_PRESET);
    await runAnalysis(DEMO_PRESET);
  };

  const togglePresentation = () => {
    setPresentation((cur) => {
      const next = !cur;
      if (typeof window !== "undefined") {
        const url = new URL(window.location.href);
        if (next) url.searchParams.set("presentation", "true");
        else url.searchParams.delete("presentation");
        window.history.replaceState({}, "", url.toString());
      }
      return next;
    });
  };

  return (
    <div className="min-h-screen min-w-0 overflow-x-hidden bg-[#F6F8FB]">
      {loading && <LoadingOverlay />}

      {/* Hero */}
      <Header ksureState={ksureState} />

      {/* Presentation mode toggle */}
      <div className="no-print mx-auto flex max-w-[1440px] items-center justify-end px-4 pt-4 sm:px-8">
        <button
          type="button"
          onClick={togglePresentation}
          className={[
            "flex items-center gap-2 rounded-full border px-4 py-2 text-xs font-bold uppercase tracking-[0.16em] transition-colors",
            presentation
              ? "border-accent-300 bg-accent-50 text-accent-700"
              : "border-slate-200 bg-white text-slate-500 hover:border-accent-300 hover:text-accent-600"
          ].join(" ")}
        >
          <span className={`h-2 w-2 rounded-full ${presentation ? "bg-accent-400 animate-ping-slow" : "bg-slate-300"}`} />
          {presentation ? "발표 모드 ON" : "발표 모드"}
        </button>
      </div>

      {/* Main content */}
      <main className="mx-auto min-w-0 max-w-[1440px] px-4 py-6 pb-24 sm:px-8">
        {/* Grid: left sidebar (sticky) + right main */}
        <div className="grid grid-cols-1 items-start gap-8 xl:grid-cols-[380px_minmax(0,1fr)]">

          {/* ── Left sidebar ── */}
          <div className="no-print space-y-4 xl:sticky xl:top-6">
            {/* Backend status */}
            <BackendStatusCard
              connected={backendConnected}
              loading={healthLoading}
              health={backendHealth}
              presentation={presentation}
            />

            {/* 공공데이터 웜업 안내 */}
            {ksureWarming && (
              <div className="flex items-start gap-2.5 rounded-[18px] border border-amber-200 bg-amber-50 px-4 py-3">
                <span className="mt-0.5 h-2 w-2 flex-shrink-0 rounded-full bg-amber-400 animate-ping-slow" />
                <p className="text-xs leading-5 text-amber-700">
                  공공데이터를 준비 중입니다. 잠시 후 분석하면 최신 데이터를 반영할 수 있습니다.
                </p>
              </div>
            )}

            {/* Form */}
            <ExportForm
              form={form}
              onChange={handleChange}
              onSubmit={handleSubmit}
              loading={loading}
              onLoadDemo={loadDemoPreset}
              onRunDemo={runDemo}
            />

            {/* Demo mode & Guide (발표 모드에서는 숨김) */}
            {!presentation && (
              <>
                <DemoModeBanner ksureState={ksureState} aiMode={aiMode} />

                <div className="rounded-[22px] border border-slate-200 bg-white p-5 shadow-card">
                  <div className="flex items-center gap-2 mb-2">
                    <span className="text-base">💡</span>
                    <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
                      Demo Guide
                    </p>
                  </div>
                  <p className="text-xs leading-6 text-slate-500">
                    추천 국가는 시장성 · 성장성 · 경쟁도 · 리스크 · 인증 난이도 · 기업 준비도를 종합한{" "}
                    <strong className="text-navy-950">Export Suitability Score</strong>로 계산됩니다.
                  </p>
                </div>
              </>
            )}
          </div>

          {/* ── Right main ── */}
          <div ref={reportRef} className="min-w-0">
            {loading ? (
              <LoadingPanel />
            ) : error ? (
              <ErrorPanel message={error} />
            ) : report ? (
              <ReportDashboard
                report={report}
                submittedForm={submittedForm}
                presentation={presentation}
              />
            ) : (
              <EmptyState ksureState={ksureState} />
            )}
          </div>
        </div>
      </main>
    </div>
  );
}

/* ─── Backend Status Card ─── */
function BackendStatusCard({
  connected,
  loading,
  health,
  presentation = false,
}: {
  connected: boolean;
  loading: boolean;
  health: BackendHealthResponse | null;
  presentation?: boolean;
}) {
  return (
    <div className="rounded-[22px] border border-slate-200 bg-white px-5 py-4 shadow-card">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <div
            className={[
              "h-2 w-2 rounded-full",
              loading ? "bg-slate-300 animate-pulse" : connected ? "bg-accent-400 animate-ping-slow" : "bg-red-400",
            ].join(" ")}
          />
          <p className="text-xs font-bold text-slate-600">Backend</p>
        </div>
        <span
          className={[
            "rounded-full px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em]",
            loading
              ? "bg-slate-100 text-slate-400"
              : connected
              ? "bg-accent-100 text-accent-600 border border-accent-200"
              : "bg-red-100 text-red-600 border border-red-200",
          ].join(" ")}
        >
          {loading ? "Checking..." : connected ? "Connected" : "Disconnected"}
        </span>
      </div>

      {presentation ? null : health ? (
        <div className="mt-3 grid grid-cols-3 gap-2">
          <SmallMetric label="Status" value={health.status} />
          <SmallMetric label="Service" value={health.service} />
          <SmallMetric label="Version" value={health.version} />
        </div>
      ) : !loading ? (
        <p className="mt-2 text-[11px] text-slate-400">
          서버를 준비하고 있습니다. 잠시 후 다시 시도해 주세요.
        </p>
      ) : null}
    </div>
  );
}

function SmallMetric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-slate-100 bg-slate-50 px-2.5 py-2 text-center">
      <p className="text-[9px] uppercase tracking-[0.16em] text-slate-400">{label}</p>
      <p className="mt-0.5 text-[11px] font-bold text-navy-950 truncate">{value}</p>
    </div>
  );
}

/* ─── Loading Panel ─── */
function LoadingPanel() {
  return (
    <div className="rounded-[28px] border border-slate-200 bg-white shadow-card p-10">
      <div className="flex items-center gap-5 mb-2">
        <div className="flex h-14 w-14 flex-shrink-0 items-center justify-center rounded-2xl bg-navy-gradient shadow-glow-accent">
          <div className="h-6 w-6 animate-spin-slow rounded-full border-2 border-accent-400/30 border-t-accent-400" />
        </div>
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.26em] text-accent-500 mb-1">
            AI Multi-Agent
          </p>
          <h2 className="text-2xl font-extrabold text-navy-950">분석 실행 중...</h2>
        </div>
      </div>
      <p className="text-sm text-slate-500 leading-6 ml-[76px] mb-6">
        Company · Market · K-SURE · Regulation · Strategy Agent가 수출 전략 보고서를 생성하고 있습니다.
      </p>
      <LoadingAgentSteps />
    </div>
  );
}

/* ─── Error Panel ─── */
function ErrorPanel({ message }: { message: string }) {
  return (
    <div className="rounded-[28px] border-2 border-red-200 bg-red-50 p-10 shadow-card">
      <div className="flex items-center gap-3 mb-3">
        <span className="text-2xl">⚠️</span>
        <h2 className="text-xl font-extrabold text-red-800">분석 요청 실패</h2>
      </div>
      <p className="text-sm leading-6 text-red-700">{message}</p>
      <p className="mt-2 text-xs text-red-500">
        잠시 후 다시 시도해 주세요. 문제가 지속되면 새로고침 해주세요.
      </p>
    </div>
  );
}
