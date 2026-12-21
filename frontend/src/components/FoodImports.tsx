import type { AnalyzeExportRequest, CountryScore } from "../types/export";
import { labelOf } from "../utils/countries";
import data from "../data/food-imports.json";

const values: Record<string, number> = data.percent;

// Match the submitted input only. Keep context out of scores and AI prompts.
export function FoodImports({ form, countries, print = false }: {
  form: AnalyzeExportRequest;
  countries: CountryScore[];
  print?: boolean;
}) {
  const input = form.industry + " " + form.product;
  if (!/\b(food|foods|kimchi|beverages?|snacks?|sauces?)\b|식품|김치|음료|과자|스낵|소스류/i.test(input)) return null;
  return (
    <div className={print ? undefined : "mt-5 rounded-2xl border border-slate-200 bg-white p-5"}
      style={print ? { marginTop: 14, lineHeight: 1.6, fontSize: 12, color: "#334155" } : undefined}>
      <h3 className="font-bold">{data.year}년 상품 수입액 중 식품 비중</h3>
      <p className="my-2 text-sm">
        {countries.map(({ country }) => {
          const value = values[country];
          return (print ? country : labelOf(country)) + " " + (Number.isFinite(value) ? value.toFixed(2) + "%" : "자료 없음");
        }).join(" · ")}
      </p>
      <p className="text-xs leading-relaxed">
        국가 전체의 수입 구성입니다. 개별 품목 수요나 수출 적합도 점수에는 반영하지 않습니다.
        {" "}<a href={data.source} className="underline" target="_blank" rel="noopener noreferrer">
          World Bank WDI · {data.indicator}
        </a> · UN Comtrade / WITS · CC BY 4.0 · 소수 둘째 자리 반올림
      </p>
    </div>
  );
}
