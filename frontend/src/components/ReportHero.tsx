import type { CountryScore } from "../types/export";
import { DownloadReportButton } from "./DownloadReportButton";
import { localName } from "./TradePanel";
import { ksureDataLabel } from "../utils/sourceLabels";

export function ReportHero({
  country,
  dataStatus,
  aiIsLlm,
  onDownload,
  downloadLoading,
}: {
  country: CountryScore;
  dataStatus: string;
  aiIsLlm: boolean;
  onDownload: () => void;
  downloadLoading: boolean;
}) {
  return (
    <section className="verdict">
      <div>
        <span>추천 시장 1위</span>
        <h2>{localName(country.country)}</h2>
        <p>{country.score_reason}</p>
        <small>
          {ksureDataLabel(dataStatus)} · {aiIsLlm ? "AI 작성" : "기본 문안"}
        </small>
      </div>
      <div className="total">
        <span>수출 적합도</span>
        <strong>
          {country.export_suitability_score}
          <small> / 100</small>
        </strong>
        <DownloadReportButton variant="dark" onClick={onDownload} loading={downloadLoading} />
      </div>
    </section>
  );
}
