import type { FormEvent } from "react";
import type { AnalyzeExportRequest } from "../types/export";
import { Icon } from "./Icon";

interface ExportFormProps {
  form: AnalyzeExportRequest;
  onChange: (field: keyof AnalyzeExportRequest, value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  loading: boolean;
  onLoadDemo: () => void;
  onRunDemo: () => void;
}

export function ExportForm({ form, onChange, onSubmit, loading, onLoadDemo, onRunDemo }: ExportFormProps) {
  function field(key: keyof AnalyzeExportRequest) {
    return {
      name: key,
      value: form[key],
      onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => onChange(key, e.target.value),
    };
  }
  return (
    <form className="panel block-pad export-form" onSubmit={onSubmit}>
      <div className="between">
        <h2>기업 정보</h2>
        <button type="button" className="subtle" onClick={onLoadDemo}>
          <Icon name="reset" size={15} />
          예시 불러오기
        </button>
      </div>
      <div className="fields">
        <label>
          소재 지역
          <input
            {...field("region")}
            required
            pattern=".*\S.*"
            title="공백 이외의 문자를 입력하세요"
            maxLength={100}
            placeholder="예시  전북"
          />
        </label>
        <label>
          기업 규모
          <span>
            <select {...field("company_size")}>
              <option value="small">소기업</option>
              <option value="medium">중기업</option>
              <option value="large">대기업</option>
            </select>
            <Icon name="expand" />
          </span>
        </label>
        <label>
          업종
          <input
            {...field("industry")}
            list="sectors"
            required
            pattern=".*\S.*"
            title="공백 이외의 문자를 입력하세요"
            maxLength={100}
            placeholder="예시  식품"
          />
        </label>
        <label>
          수출 품목
          <input
            {...field("product")}
            required
            pattern=".*\S.*"
            title="공백 이외의 문자를 입력하세요"
            maxLength={200}
            placeholder="예시  김치"
          />
        </label>
        <label>
          수출 경험
          <span>
            <select {...field("export_experience")}>
              <option value="none">없음</option>
              <option value="beginner">초급</option>
              <option value="intermediate">중급</option>
              <option value="advanced">고급</option>
            </select>
            <Icon name="expand" />
          </span>
        </label>
        <label>
          목표 국가 <small>선택</small>
          <input {...field("target_country")} list="destinations" maxLength={60} placeholder="국가명 입력" />
        </label>
      </div>
      <datalist id="sectors">
        {["식품", "화장품", "전자", "기계", "섬유"].map((x) => (
          <option key={x}>{x}</option>
        ))}
      </datalist>
      <datalist id="destinations">
        {["미국", "베트남", "일본", "아랍에미리트", "독일"].map((x) => (
          <option key={x}>{x}</option>
        ))}
      </datalist>
      <div className="form-end">
        <button type="submit" disabled={loading} className="primary">
          수출 시장 분석하기 <Icon name="arrow" size={20} />
        </button>
        <button type="button" disabled={loading} className="run-demo" onClick={onRunDemo}>
          <Icon name="play" />
          김치 수출 예시로 바로 분석
        </button>
      </div>
    </form>
  );
}
