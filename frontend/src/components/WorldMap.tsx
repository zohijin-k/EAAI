import { useState } from "react";
import imports from "../data/merchandise.json";
import { flagOf, labelOf } from "../utils/countries";
import { Icon } from "./Icon";

// Pacific-centred equirectangular projection shared with the Natural Earth land layer.
const ports = [
  ["United States", 562, 93, 66],
  ["Germany", 109, 68, 58],
  ["Japan", 342, 97, 15],
  ["United Arab Emirates", 189, 118, 44],
  ["Vietnam", 282, 137, 9],
] as const;

export function WorldMap() {
  const [selected, setSelected] = useState<string>("United States");
  return (
    <section className="trade panel" aria-labelledby="trade-title">
      <div className="between">
        <h2 id="trade-title">
          <Icon name="globe" size={21} />
          주요국 수입 동향
        </h2>
        <a href={imports.source} target="_blank" rel="noopener noreferrer">
          World Bank WDI ↗
        </a>
      </div>
      <svg
        className="atlas"
        viewBox="0 0 648 266"
        role="img"
        aria-label={"한국과 주요국의 위치 · " + labelOf(selected) + " 선택됨"}
      >
        <image href="/land.svg" width="648" height="266" opacity="0.7" />
        {ports.map(([country, x, y, h]) => (
          <path
            key={country}
            d={`M321 95 Q${(321 + x) / 2} ${Math.min(y, 95) - h} ${x} ${y}`}
            fill="none"
            stroke={selected === country ? "#56edc0" : "#a7ccdd"}
            strokeWidth={selected === country ? 2.3 : 1.3}
            opacity={selected === country ? 1 : 0.75}
            strokeDasharray={selected === country ? undefined : "4 4"}
          />
        ))}
        {ports.map(([country, x, y]) => (
          <g transform={`translate(${x} ${y})`} key={country}>
            {selected === country && <circle r="14" fill="#47f6c5" opacity=".22" />}
            <circle
              r="5"
              fill={selected === country ? "#52f6c2" : "white"}
              stroke="#113151"
              strokeWidth="2"
            />
            {selected === country && (
              <g transform={country === "Japan" ? "translate(32 8)" : "translate(0 9)"}>
                <text
                  y="18"
                  fontSize="16"
                  fill="#fff"
                  stroke="#102947"
                  strokeWidth="5"
                  paintOrder="stroke"
                  textAnchor="middle"
                  fontWeight="700"
                >
                  {labelOf(country)}
                </text>
              </g>
            )}
          </g>
        ))}
        <circle cx="321" cy="95" r="14" fill="#48ffc8" opacity=".19" />
        <circle cx="321" cy="95" r="5" stroke="white" strokeWidth="2" fill="#27d5ab" />
        <text
          x="319"
          y="75"
          textAnchor="middle"
          fill="white"
          stroke="#112d49"
          strokeWidth="4"
          paintOrder="stroke"
          fontWeight="700"
          fontSize="16"
        >
          한국
        </text>
      </svg>
      <div className="markets">
        <div className="market-row">
          <span>국가</span>
          <span>{imports.years[1]}년 상품 수입액</span>
          <span>전년 대비</span>
        </div>
        {ports.map(([country]) => {
          const [from, to] = imports.usd[country];
          const change = (to / from - 1) * 100;
          return (
            <button
              className="market-row"
              type="button"
              key={country}
              aria-pressed={selected === country}
              onClick={() => setSelected(country)}
            >
              <span>
                <span aria-hidden="true">{flagOf(country)}</span>
                {labelOf(country)}
              </span>
              <span>{(to / 1e8).toLocaleString("ko-KR", { maximumFractionDigits: 1 })}억 달러</span>
              <span>
                {change > 0 ? "+" : ""}
                {change.toFixed(1)}%
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
