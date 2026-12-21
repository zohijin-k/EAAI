import { MerchandiseImports, ScoreComparison } from "../components/MarketEvidence";
import { FoodImports } from "../components/FoodImports";
import { AnimatePresence, motion, type Variants } from "framer-motion";
import { useMemo, useState } from "react";
import type { AnalyzeExportRequest, AnalyzeExportResponse } from "../types/export";
import { PdfReportDocument } from "../pdf/PdfReportDocument";
import { buildPdfFilename, generateExecutivePdf } from "../pdf/generatePdf";
import { AgentWorkflow } from "./AgentWorkflow";
import { CertificationRoadmap } from "./CertificationRoadmap";
import { DecisionFlow } from "./DecisionFlow";
import { DownloadReportButton } from "./DownloadReportButton";
import { ExecutiveSummaryCard } from "./ExecutiveSummaryCard";
import { HorizontalTimeline } from "./HorizontalTimeline";
import { KsureExecutiveCard } from "./KsureExecutiveCard";
import { PublicDataIntelligence } from "./PublicDataIntelligence";
import { ReportHero } from "./ReportHero";
import { aiTextLabel, ksureDataLabel } from "../utils/sourceLabels";
import { RiskSummaryCard } from "./RiskSummaryCard";
import { SectionTitle } from "./SectionTitle";
import { StrategyConsultingGrid } from "./StrategyConsultingCard";
import { TopCountryRanking } from "./TopCountryRanking";
import { WhyCountrySection } from "./WhyCountryCard";

interface ReportDashboardProps {
  report: AnalyzeExportResponse;
  submittedForm: AnalyzeExportRequest;
  presentation?: boolean;
}

const container: Variants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.1 } },
};
const reveal: Variants = {
  hidden: { opacity: 0, y: 24 },
  show: { opacity: 1, y: 0, transition: { duration: 0.55, ease: "easeOut" } },
};

export function ReportDashboard({ report, submittedForm, presentation = false }: ReportDashboardProps) {
  const recommended =
    report.country_scores.find((c) => c.country === report.recommended_country) ??
    report.country_scores[0];
  const recommendedRisk = report.risk_summary.find(
    (r) => r.country === report.recommended_country
  );
  const ksureSource = report.data_sources?.find((s) => s.name.startsWith("K-SURE"));
  const ksureDataStatus =
    ksureSource?.data_status ??
    (report.agent_trace.includes("K-SURE Risk Index API connected")
      ? "live"
      : report.agent_trace.includes("K-SURE Risk Index served from recent cache")
      ? "cached"
      : "mock");
  const ksureConnected = ksureDataStatus === "live" || ksureDataStatus === "cached";
  const aiLabel = aiTextLabel(report.provenance);
  const aiIsLlm = (report.provenance?.ai_generated_fields?.length ?? 0) > 0;

  // PDF 리포트 상태
  const reportDate = useMemo(() => new Date(), [report]);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [toast, setToast] = useState<{ msg: string; kind: "ok" | "error" } | null>(null);

  const handleDownload = async () => {
    if (pdfLoading) return;
    const root = document.querySelector<HTMLElement>("[data-pdf-root]");
    if (!root) {
      setToast({ msg: "PDF 생성 실패 · 레이아웃을 찾을 수 없습니다.", kind: "error" });
      return;
    }
    setPdfLoading(true);
    try {
      const filename = buildPdfFilename(report.recommended_country, reportDate);
      await generateExecutivePdf(root, filename);
      setToast({ msg: "PDF 저장 완료", kind: "ok" });
    } catch (err) {
      console.error("PDF generation failed", err);
      setToast({ msg: "PDF 생성 실패", kind: "error" });
    } finally {
      setPdfLoading(false);
      window.setTimeout(() => setToast(null), 3200);
    }
  };

  if (!recommended) return null;

  return (
    <motion.div
      variants={container}
      initial="hidden"
      animate="show"
      className={presentation ? "space-y-12 text-[1.04rem]" : "space-y-11"}
    >
      {/* status banners */}
      {ksureDataStatus === "mock" && (
        <div className="rounded-2xl border border-slate-200 bg-slate-50 px-5 py-3 text-xs text-slate-500">
          ℹ️ {mockReasonText(ksureSource?.fallback_reason)} 위험지수는 데모 데이터로 계산했습니다.
        </div>
      )}
      <div className="rounded-2xl border border-slate-200 bg-slate-50 px-5 py-3 text-xs text-slate-500">
        ℹ️ 시장규모·성장성·경쟁도·인증 요건은 예시(데모) 값입니다(KOTRA·EXIM 미연동). 실제 공공데이터는 K-SURE 위험지수뿐입니다.
      </div>
      {ksureDataStatus === "cached" && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 px-5 py-3 text-xs text-amber-700">
          🛡 K-SURE 최근 성공 데이터(Recent Cache)를 사용해 실제 위험지수를 반영했습니다.
        </div>
      )}

      {/* Off-screen 전용 PDF 레이아웃 (대시보드 UI를 캡쳐하지 않음) */}
      <div aria-hidden className="no-print pointer-events-none">
        <PdfReportDocument
          report={report}
          form={submittedForm}
          ksureStatus={ksureDataStatus}
          ksureSource={ksureSource}
          generatedAt={reportDate}
        />
      </div>

      {/* ═══ 1. Report Hero (full width) ═══ */}
      <motion.div variants={reveal}>
        <ReportHero
          country={recommended}
          risk={recommendedRisk}
          dataStatus={ksureDataStatus}
          aiLabel={aiLabel}
          aiIsLlm={aiIsLlm}
          onDownload={handleDownload}
          downloadLoading={pdfLoading}
        />
      </motion.div>

      {/* ═══ 2. Executive Summary (full width, 2-col inside) ═══ */}
      <motion.section variants={reveal}>
        <SectionTitle
          eyebrow="Executive Brief"
          title="AI 수출 전략 요약"
          description="Multi-Agent가 도출한 핵심 판단과 주요 지표"
        />
        <ExecutiveSummaryCard
          summary={report.executive_summary}
          country={recommended}
          readiness={report.provenance?.company_readiness}
          certCount={report.required_certifications.length}
          aiLabel={aiLabel}
        />
      </motion.section>

      {/* ═══ 3. Why This Country? (4-grid) ═══ */}
      <motion.section variants={reveal}>
        <SectionTitle
          eyebrow="Decision Rationale"
          title={`Why ${recommended.country}?`}
          description="추천 국가가 선정된 4가지 핵심 근거"
        />
        <WhyCountrySection country={recommended} />
        <ScoreComparison report={report} />
      </motion.section>

      {/* ═══ 4. AI Decision Flow + K-SURE Dashboard (2-col magazine) ═══ */}
      <motion.section variants={reveal}>
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
          <div>
            <SectionTitle
              eyebrow="AI Decision Flow"
              title="AI 의사결정 흐름"
              description="Company → Market → K-SURE → Score → Strategy → Report"
            />
            <DecisionFlow
              recommendedCountry={recommended.country}
              dataStatus={ksureDataStatus}
              riskIndex={recommended.risk_index}
            />
          </div>
          <div>
            <SectionTitle
              eyebrow="K-SURE Intelligence"
              title="K-SURE 위험지수 대시보드"
              description="실데이터 위험등급이 점수에 반영된 근거"
            />
            <KsureExecutiveCard
              country={recommended}
              risk={recommendedRisk}
              source={ksureSource}
              dataStatus={ksureDataStatus}
            />
          </div>
        </div>
      </motion.section>

      {/* ═══ 5. TOP3 Ranking (leaderboard) ═══ */}
      <motion.section variants={reveal}>
        <SectionTitle
          eyebrow="Top 3 Markets"
          title="추천 국가 TOP 3"
          description="시장 지표는 예시입니다. 위험등급의 출처는 국가별로 표시합니다."
        />
        <TopCountryRanking countries={report.country_scores} provenance={report.provenance} />
        <MerchandiseImports countries={report.country_scores} />
        <FoodImports countries={report.country_scores} form={submittedForm} />
      </motion.section>

      {/* ═══ 6. Country Risk Grid (기존 Risk 유지) ═══ */}
      <motion.section variants={reveal}>
        <SectionTitle
          eyebrow="Risk Radar"
          title="국가별 리스크 현황"
          description="K-SURE 공공데이터 기반 국가 리스크 지수 (RI1~RI5)"
        />
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {report.risk_summary.map((r, i) => (
            <RiskSummaryCard
              key={r.country}
              item={r}
              index={i}
              riskDataStatus={
                report.provenance?.country_risk_sources?.find((s) => s.country === r.country)?.risk_data_status ?? null
              }
            />
          ))}
        </div>
      </motion.section>

      {/* ═══ 7. Certification Roadmap ═══ */}
      <motion.section variants={reveal}>
        <SectionTitle
          eyebrow="Compliance"
          title="인증 · 규제 실행 계획"
          description="추천 국가 진출을 위한 Certification Action Plan"
        />
        <CertificationRoadmap items={report.required_certifications} />
      </motion.section>

      {/* ═══ 8. Strategy (consulting cards) ═══ */}
      <motion.section variants={reveal}>
        <SectionTitle
          eyebrow="Strategy Grid"
          title="수출 전략 설계"
          description="시장진입 · 포지셔닝 · 채널 · 가격 4축 컨설팅 제언"
        />
        <StrategyConsultingGrid strategy={report.strategy} />
      </motion.section>

      {/* ═══ 9. Export Timeline (horizontal) ═══ */}
      <motion.section variants={reveal}>
        <SectionTitle
          eyebrow="Execution Timeline"
          title="수출 실행 로드맵"
          description="Phase → Milestone → Output → Expected Time"
        />
        <HorizontalTimeline roadmap={report.roadmap} />
      </motion.section>

      {/* ═══ 10. Public Data Intelligence ═══ */}
      <motion.section variants={reveal}>
        <SectionTitle
          eyebrow="Public Data Intelligence"
          title="공공데이터 인텔리전스"
          description="공공데이터가 AI 추천에 어떻게 사용되었는지"
        />
        <PublicDataIntelligence
          dataSources={report.data_sources}
          ksureStatus={ksureDataStatus}
          recommendedCountry={recommended.country}
          riskIndex={recommended.risk_index}
        />
      </motion.section>

      {/* ═══ 11. Agent Workflow Detail (기존 Agent Workflow 유지) ═══ */}
      <motion.section variants={reveal}>
        <SectionTitle
          eyebrow="Multi-Agent Pipeline"
          title="Agent 실행 상세"
          description="각 Agent의 실행 과정과 Agent Trace"
        />
        <AgentWorkflow
          items={report.agent_trace}
          ksureConnected={ksureConnected}
          review={report.review}
        />
      </motion.section>

      {/* ═══ 12. Footer + Download ═══ */}
      <motion.footer
        variants={reveal}
        className="flex flex-col items-start justify-between gap-4 rounded-[24px] border border-slate-200 bg-white px-4 py-6 shadow-card sm:flex-row sm:items-center sm:px-8"
      >
        <div className="flex min-w-0 items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-navy-gradient text-lg">🤖</span>
          <div className="min-w-0">
            <p className="break-words text-sm font-extrabold text-navy-950">AI Export Report · {recommended.country}</p>
            <p className="break-words text-xs text-slate-400">
              {ksureDataLabel(ksureDataStatus)} · {aiLabel} · Export Suitability {recommended.export_suitability_score}
            </p>
          </div>
        </div>
        <DownloadReportButton onClick={handleDownload} loading={pdfLoading} />
      </motion.footer>

      {/* Toast */}
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
            className={[
              "no-print fixed bottom-6 left-1/2 z-50 -translate-x-1/2 rounded-full border px-5 py-3 text-sm font-bold shadow-card",
              toast.kind === "ok"
                ? "border-accent-200 bg-accent-50 text-accent-700"
                : "border-red-200 bg-red-50 text-red-700",
            ].join(" ")}
          >
            {toast.kind === "ok" ? "✓ " : "⚠️ "}
            {toast.msg}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

// 백엔드 data_sources[].fallback_reason -> 사용자 안내 문구
function mockReasonText(reason?: string | null): string {
  switch (reason) {
    case "invalid_risk_index":
      return "K-SURE 위험등급이 1~5 정수 형식으로 확인되지 않아";
    case "country_not_mapped":
    case "country_not_in_dataset":
      return "K-SURE 데이터셋에 이 국가가 없어";
    case "public_data_mode_mock":
      return "서버가 데모 모드(PUBLIC_DATA_MODE=mock)로 실행 중이어서";
    case "no_api_key":
      return "K-SURE API 키가 설정되지 않아";
    case "upstream_cooldown":
    case "cold_fetch_failed":
      return "K-SURE API 응답이 불안정해";
    case "refresh_in_progress":
      return "K-SURE 데이터를 불러오는 중이어서";
    default:
      return "K-SURE 실데이터를 사용할 수 없어";
  }
}
