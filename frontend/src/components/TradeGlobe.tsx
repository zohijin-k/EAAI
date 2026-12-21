import { useEffect, useRef } from "react";
import land from "../data/land.json";

// Orthographic projection, looking toward East Asia.
const rad = Math.PI / 180,
  tilt = 16 * rad;
function project(lon: number, lat: number) {
  const l = (lon - 109) * rad,
    b = lat * rad,
    t = Math.cos(b) * Math.cos(l);
  return [
    414 + 313 * Math.cos(b) * Math.sin(l),
    366 - 313 * (Math.sin(b) * Math.cos(tilt) - t * Math.sin(tilt)),
    Math.sin(b) * Math.sin(tilt) + t * Math.cos(tilt),
  ];
}
function draw(ctx: CanvasRenderingContext2D) {
  ctx.setTransform(2, 0, 0, 2, 0, 0);
  ctx.clearRect(0, 0, 828, 730);
  let seed = 38;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  // Light from the upper left, with a narrow rim along the horizon.
  const surface = ctx.createRadialGradient(301, 207, 28, 414, 366, 313);
  surface.addColorStop(0, "#fff");
  surface.addColorStop(0.63, "#e6f2fc");
  surface.addColorStop(0.92, "#b4d6ee");
  surface.addColorStop(0.986, "#92bfdf");
  surface.addColorStop(1, "#fff");
  ctx.beginPath();
  ctx.arc(414, 366, 313, 0, 2 * Math.PI);
  ctx.save();
  ctx.shadowBlur = 80;
  ctx.shadowOffsetY = 16;
  ctx.shadowColor = "#3687c133";
  ctx.fillStyle = surface;
  ctx.fill();
  ctx.restore();
  ctx.save();
  ctx.clip();
  ctx.strokeStyle = "rgba(39,94,150,0.17)";
  ctx.lineWidth = 0.7;
  function mesh(points: number[][]) {
    ctx.beginPath();
    let move = true;
    for (const [x, y, z] of points) {
      if (z <= 0) {
        move = true;
        continue;
      }
      if (move) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
      move = false;
    }
    ctx.stroke();
  }
  for (let j = -180; j < 180; j += 15) mesh(Array.from({ length: 181 }, (_, i) => project(j, i - 90)));
  for (let j = -75; j <= 75; j += 15) mesh(Array.from({ length: 361 }, (_, i) => project(i - 180, j)));
  for (const [lat, ...spans] of land) {
    const dx = 0.66 / Math.cos(lat * rad);
    for (let i = 0; i < spans.length; i += 2) {
      for (let lon = Math.ceil(spans[i] / dx) * dx; lon <= spans[i + 1]; lon += dx) {
        const [x, y, z] = project(lon, lat);
        if (z < 0.01) continue;
        const bright = rand();
        ctx.fillStyle = bright > 0.8 ? "#195a98" : "#3d88c6";
        ctx.globalAlpha = (0.44 + rand() * 0.46) * Math.min(1, 0.28 + z * 2);
        ctx.beginPath();
        ctx.arc(x, y, (0.72 + 0.48 * bright) * (0.6 + 0.4 * z), 0, 2 * Math.PI);
        ctx.fill();
      }
    }
  }
  ctx.restore();
}
const [x, y] = project(127, 37.5);
const targets = [
  [13, 52, 283, 20],
  [55, 25, 295, 100],
  [106, 21, 419, 232],
  [139.7, 35.7, 556, 182],
  [103, 1, 433, 278],
  [151, -34, 691, 301],
  [78, 28, 350, 176],
  [30, 60, 331, 53],
];
export function TradeGlobe() {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const ctx = canvas.current?.getContext("2d");
    if (ctx) draw(ctx);
  }, []);
  return (
    <div className="world" aria-hidden="true">
      <canvas ref={canvas} width={1656} height={1460} />
      <svg viewBox="0 0 828 730" fill="none">
        <defs>
          <radialGradient id="light">
            <stop stopColor="#ffffff" />
            <stop offset=".24" stopColor="#54e5c6" stopOpacity=".66" />
            <stop offset="1" stopColor="#ffffff" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="arc">
            <stop stopColor="#2894cc" stopOpacity=".58" />
            <stop offset=".55" stopColor="#00a293" />
            <stop offset="1" stopColor="#008c7a" />
          </linearGradient>
        </defs>
        {targets.map(([lng, lat, a, b], i) => {
          const [u, v] = project(lng, lat);
          const path = "M" + x + " " + y + " Q" + a + " " + b + " " + u + " " + v;
          return (
            <g key={lng}>
              <path
                d={path}
                stroke="url(#arc)"
                strokeWidth={i < 4 ? 1.6 : 1}
                opacity={i < 4 ? 0.97 : 0.64}
              />
              <path
                d={path}
                className="signal"
                pathLength="120"
                stroke="#fff"
                strokeWidth="2"
                strokeLinecap="round"
                strokeDasharray="3 117"
                style={{ animationDelay: -i * 0.63 + "s" }}
              />
              <circle cx={u} cy={v} r="15" fill="url(#light)" />
              <circle cx={u} cy={v} r="4.5" fill="#009984" stroke="white" strokeWidth="1.8" />
            </g>
          );
        })}
        <path d={"M" + x + " " + y + " Q649 55 772 173"} stroke="url(#arc)" strokeWidth="1.5" />
        <circle cx={x} cy={y} r="35" fill="url(#light)" />
        <circle cx={x} cy={y} r="15" stroke="#049884" />
        <circle cx={x} cy={y} r="7" fill="#008673" stroke="white" strokeWidth="2.5" />
      </svg>
    </div>
  );
}
