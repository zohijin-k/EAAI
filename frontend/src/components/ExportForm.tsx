import { useState, useRef, type FormEvent } from "react";
import type { AnalyzeExportRequest } from "../types/export";
import { Icon } from "./Icon";
const presets = [
  ["김치", "식품", "미국"],
  ["라면", "식품", "일본"],
  ["립스틱", "화장품", "베트남"],
];
const codes: Record<string, string> = {
  김치: "2005991000",
  kimchi: "2005991000",
  라면: "190230",
  ramen: "190230",
  립스틱: "330410",
  lipstick: "330410",
};
const basic: AnalyzeExportRequest = {
  product: "",
  industry: "",
  region: "",
  company_size: "small",
  export_experience: "none",
  target_country: "",
};
function example(i: number): AnalyzeExportRequest {
  const [product, industry, target_country] = presets[i];
  return { ...basic, product, industry, target_country, region: "전북" };
}
export function ExportForm({
  submit,
  loading,
  notice,
}: {
  submit: (form: AnalyzeExportRequest) => void;
  loading: boolean;
  notice: string;
}) {
  const [form, set] = useState(() => example(0));
  const product = useRef<HTMLInputElement>(null);
  const key = form.product.trim().toLowerCase();
  const suggested = Object.prototype.hasOwnProperty.call(codes, key) ? codes[key] : undefined;
  function change(name: keyof AnalyzeExportRequest, value: string) {
    set((old) => ({ ...old, [name]: value, ...(name === "product" ? { hs_code: undefined } : {}) }));
  }
  function analyze(e: FormEvent) {
    e.preventDefault();
    submit({
      ...form,
      region: form.region.trim(),
      product: form.product.trim(),
      industry: form.industry.trim(),
      target_country: form.target_country.trim(),
      hs_code: form.hs_code || undefined,
    });
  }
  return (
    <form className="glass" onSubmit={analyze}>
      <div className="form-head">
        <h2>
          <Icon name="layers" size={21} />
          수출 조건
        </h2>
        <div>
          <label className="example">
            예시 불러오기
            <Icon name="chevron" size={15} />
            <select
              aria-label="예시 불러오기"
              value=""
              onChange={(e) => set(example(Number(e.target.value)))}
            >
              <option disabled value="">
                예시 불러오기
              </option>
              {presets.map(([name, , market], i) => (
                <option key={name} value={i}>
                  {name} · {market}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            onClick={() => {
              set({ ...basic });
              product.current?.focus();
            }}
          >
            <Icon name="reset" size={16} />
            초기화
          </button>
        </div>
      </div>
      <fieldset disabled={loading} className="fields">
        <label>
          수출 품목
          <input
            required
            pattern=".*\S.*"
            ref={product}
            maxLength={200}
            value={form.product}
            onChange={(e) => change("product", e.target.value)}
            placeholder="제품명 입력"
          />
        </label>
        <label>
          HS 코드 <small>{suggested && !form.hs_code ? "자동 추천" : "선택"}</small>
          <input
            value={form.hs_code ?? ""}
            onChange={(e) => change("hs_code", e.target.value.replace(/[^0-9]/g, "").slice(0, 10))}
            inputMode="numeric"
            pattern="[0-9]{6}([0-9]{4})?"
            title="HS 6자리 또는 HSK 10자리"
            placeholder={suggested || "6자리 또는 10자리"}
          />
        </label>
        <label>
          업종
          <input
            required
            pattern=".*\S.*"
            maxLength={100}
            value={form.industry}
            onChange={(e) => change("industry", e.target.value)}
            placeholder="업종 입력"
          />
        </label>
        <label>
          목표 국가 <small>선택</small>
          <input
            maxLength={60}
            value={form.target_country}
            onChange={(e) => change("target_country", e.target.value)}
            placeholder="전체 후보국 비교"
          />
        </label>
        <label>
          소재 지역
          <input
            required
            pattern=".*\S.*"
            maxLength={100}
            value={form.region}
            onChange={(e) => change("region", e.target.value)}
            placeholder="본사 소재지"
          />
        </label>
        <label>
          기업 규모
          <select value={form.company_size} onChange={(e) => change("company_size", e.target.value)}>
            <option value="small">소기업</option>
            <option value="medium">중기업</option>
            <option value="large">대기업</option>
          </select>
          <Icon name="chevron" size={17} />
        </label>
        <label>
          수출 경험
          <select
            value={form.export_experience}
            onChange={(e) => change("export_experience", e.target.value)}
          >
            <option value="none">없음</option>
            <option value="beginner">초급</option>
            <option value="intermediate">중급</option>
            <option value="advanced">고급</option>
          </select>
          <Icon name="chevron" size={17} />
        </label>
        <button className="start-button" type="submit">
          {loading ? "분석 중…" : "수출 시장 분석하기"}
          <Icon name="right" size={20} />
        </button>
      </fieldset>
      {notice && <p role="status">{notice}</p>}
    </form>
  );
}
