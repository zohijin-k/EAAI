import { useEffect, useRef, useState } from "react";
import { analyzeExport, checkReadiness } from "./api/exportApi";
import { ExportForm } from "./components/ExportForm";
import { Header, type Section } from "./components/Header";
import { Icon } from "./components/Icon";
import { ReportDashboard } from "./components/ReportDashboard";
import type { AnalyzeExportRequest, AnalyzeExportResponse, ReadinessResponse } from "./types/export";

export default function App() {
  const [ready, setReady] = useState<ReadinessResponse | null>(null);
  const [offline, setOffline] = useState(false);
  const [presentation, setPresentation] = useState(
    () => new URLSearchParams(location.search).get("presentation") === "true",
  );
  const [result, setResult] = useState<{
    report: AnalyzeExportResponse;
    form: AnalyzeExportRequest;
  } | null>(null);
  const [loading, busy] = useState(false);
  const [error, setError] = useState("");
  const [section, navigate] = useState<Section>("분석 조건");
  const requestId = useRef(0);
  const pending = useRef<HTMLDialogElement>(null);
  const request = useRef<AbortController>();
  useEffect(() => {
    let stopped = false,
      timer: number;
    async function check() {
      try {
        const state = await checkReadiness();
        if (stopped) return;
        setReady(state);
        setOffline(false);
        if (state.ksure.state === "warming") timer = window.setTimeout(check, 4000);
      } catch {
        if (!stopped) {
          setOffline(true);
          timer = window.setTimeout(check, 15000);
        }
      }
    }
    check();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [result]);
  useEffect(() => {
    if (loading) pending.current?.showModal();
    else pending.current?.close();
  }, [loading]);
  function toggle() {
    const url = new URL(location.href);
    if (presentation) url.searchParams.delete("presentation");
    else url.searchParams.set("presentation", "true");
    history.replaceState({}, "", url);
    setPresentation(!presentation);
  }
  async function submit(form: AnalyzeExportRequest) {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    busy(true);
    setError("");

    try {
      const report = await analyzeExport(form, controller.signal);
      if (!controller.signal.aborted) {
        requestId.current += 1;
        setResult({ form, report });
        navigate("분석 요약");
      }
    } catch (e) {
      if (!controller.signal.aborted)
        setError(e instanceof Error ? e.message : "분석 중 오류가 발생했습니다.");
    } finally {
      if (request.current === controller) busy(false);
    }
  }
  function cancel() {
    request.current?.abort();
    busy(false);
  }
  const notice = offline
    ? "분석 서버에 연결할 수 없습니다. 연결을 다시 확인하고 있습니다."
    : ready?.ksure.state === "warming"
      ? "K-SURE 위험지수를 준비 중입니다."
      : ready?.public_data_mode === "mock"
        ? "예시 데이터로 분석합니다."
        : "";
  return (
    <>
      <div className="ocean">
        <div className="shell">
          <Header
            section={section}
            navigate={navigate}
            available={!!result}
            ready={ready}
            offline={offline}
            presentation={presentation}
            toggle={toggle}
          />
          <div className="entry" hidden={section !== "분석 조건"}>
            <ExportForm submit={submit} loading={loading} notice={error || notice} />
            <div className="feeds">
              <Icon name="database" size={15} />
              데이터 출처
              <span />
              관세청
              <b />
              UN Comtrade
              <b />
              K-SURE
              <b />
              KOTRA
            </div>
          </div>
          {result && (
            <ReportDashboard
              key={requestId.current}
              report={result.report}
              section={section}
              submittedForm={result.form}
              presentation={presentation}
            />
          )}
        </div>
      </div>
      <dialog ref={pending} className="guide pending" onCancel={cancel} aria-labelledby="busy-title">
        <span className="spinner" />
        <h2 id="busy-title">수출 시장을 비교하고 있습니다</h2>
        <p>품목별 통계와 국가별 위험을 확인하고 보고서를 작성합니다.</p>
        <button type="button" onClick={cancel}>
          기다리기 중단
        </button>
      </dialog>
    </>
  );
}
