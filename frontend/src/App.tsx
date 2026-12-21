import { useEffect, useRef, useState, type FormEvent } from "react";
import { analyzeExport, checkBackendHealth, checkReadiness } from "./api/exportApi";
import { WorldMap } from "./components/WorldMap";
import { Icon } from "./components/Icon";
import { ExportForm } from "./components/ExportForm";
import { Header } from "./components/Header";
import { ReportDashboard } from "./components/ReportDashboard";
import type { AnalyzeExportRequest, AnalyzeExportResponse, BackendHealthResponse } from "./types/export";

const initialForm: AnalyzeExportRequest = {
  region: "전북",
  industry: "식품",
  product: "김치",
  company_size: "small",
  export_experience: "none",
  target_country: "미국",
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
  const [editing, setEditing] = useState(true);
  const loadingRef = useRef<HTMLDialogElement>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);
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
    return () => {
      mounted = false;
    };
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
    const dialog = loadingRef.current;
    if (loading) dialog?.showModal();
    else dialog?.close();
  }, [loading]);

  useEffect(() => {
    if (!report) return;
    window.scrollTo(0, 0);
    titleRef.current?.focus({ preventScroll: true });
  }, [editing, report]);

  const handleChange = (field: keyof AnalyzeExportRequest, value: string) => {
    setForm((cur) => ({ ...cur, [field]: value }));
  };

  const runAnalysis = async (values: AnalyzeExportRequest) => {
    const seq = ++requestSeq.current;
    setLoading(true);
    setError("");

    try {
      const result = await analyzeExport(values);
      // 더 새로운 요청이 시작됐다면 이 응답은 폐기한다.
      if (seq !== requestSeq.current) return;
      setBackendConnected(true);
      setSubmittedForm(values);
      setReport(result);
      setEditing(false);
      // 깨어난 직후에는 분석이 웜업 완료를 기다려 실데이터로 오는데, 상단 상태는 4초 주기 폴링이라 늦게 바뀐다.
      // 결과가 온 시점에 한 번 다시 읽어 결과와 상단 표시가 엇갈리지 않게 한다.
      checkReadiness()
        .then((ready) => {
          setAiMode(ready.ai_mode);
          setKsureState(ready.ksure.state);
          setKsureWarming(ready.ksure.state === "warming");
        })
        .catch(() => {});
    } catch (submitError) {
      if (seq !== requestSeq.current) return;
      setError(
        submitError instanceof Error && submitError.message
          ? submitError.message
          : "분석 중 오류가 발생했습니다. 백엔드 서버가 실행 중인지 확인해주세요.",
      );
    } finally {
      if (seq === requestSeq.current) setLoading(false);
    }
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const values = {
      ...form,
      region: form.region.trim(),
      industry: form.industry.trim(),
      product: form.product.trim(),
      target_country: form.target_country.trim(),
    };
    setForm(values);
    await runAnalysis(values);
  };

  // 발표용 데모: 값만 채우고 자동 실행하지 않음
  const loadDemoPreset = () => setForm(initialForm);

  // 데모 preset을 채운 뒤 분석 실행
  const runDemo = async () => {
    setForm(initialForm);
    await runAnalysis(initialForm);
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

  const stopWaiting = () => {
    requestSeq.current++;
    setLoading(false);
  };
  const showReport = report && !editing;
  return (
    <div className={presentation ? "ea present" : "ea"}>
      <Header
        ksureState={ksureState}
        aiMode={aiMode}
        health={backendHealth}
        connected={backendConnected}
        checking={healthLoading}
        presentation={presentation}
        toggle={togglePresentation}
        home={() => {
          setEditing(true);
          window.scrollTo(0, 0);
        }}
      />
      <main className="wrap">
        {showReport ? (
          <ReportDashboard
            report={report}
            submittedForm={submittedForm}
            presentation={presentation}
            onEdit={() => setEditing(true)}
            titleRef={titleRef}
          />
        ) : (
          <>
            <div className="intro between">
              <div>
                <h1 ref={titleRef} tabIndex={-1}>
                  수출 시장 분석
                </h1>
                <p>기업과 제품 정보를 입력하면 수출 후보국을 비교하고 진출 전략을 제안합니다.</p>
              </div>
              {report && (
                <button className="secondary" onClick={() => setEditing(false)}>
                  이전 결과 보기 <Icon name="arrow" />
                </button>
              )}
            </div>
            {ksureWarming && (
              <p className="notice" role="status">
                K-SURE 위험지수를 불러오고 있습니다. 자료가 준비되지 않으면 예시 등급을 적용합니다.
              </p>
            )}
            {!healthLoading && !backendConnected && !error && (
              <p className="notice" role="status">
                분석 서버의 응답이 늦어지고 있습니다. 잠시 후 분석을 시도해 주세요.
              </p>
            )}
            {error && (
              <p className="notice failure" role="alert">
                {error}
              </p>
            )}
            <div className="workspace">
              <ExportForm
                form={form}
                onChange={handleChange}
                onSubmit={handleSubmit}
                loading={loading}
                onLoadDemo={loadDemoPreset}
                onRunDemo={runDemo}
              />
              <WorldMap />
            </div>
            <div className="footnote">
              <Icon name="circle" size={16} />
              <p>
                시연용 분석입니다. 시장·인증 정보는 예시이며, 국가별 상품 수입액은 비교용 통계로 점수에
                반영되지 않습니다.
              </p>
            </div>
          </>
        )}
      </main>
      <dialog ref={loadingRef} className="waiting" aria-label="분석 중" onCancel={stopWaiting}>
        <div className="panel block-pad">
          <i />
          수출 시장을 분석하고 있습니다
          <p>위험등급을 확인하고 후보국별 점수를 계산합니다.</p>
          <button className="subtle" onClick={stopWaiting}>
            입력 화면으로 돌아가기
          </button>
        </div>
      </dialog>
    </div>
  );
}
