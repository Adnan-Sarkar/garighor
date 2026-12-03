import { useEffect, useRef, useState } from 'react';

const PAD = { top: 16, right: 16, bottom: 30, left: 48 };
const round = (value) => Math.round(value * 10) / 10;

function niceMax(value) {
  const raw = Math.max(value, 1) / 4;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((n) => n * power).find((n) => n >= raw);
  return Math.max(1, step) * 4;
}

function useWidth() {
  const ref = useRef(null);
  const [width, setWidth] = useState(640);
  useEffect(() => {
    const node = ref.current;
    if (!node || typeof ResizeObserver === 'undefined') return undefined;
    const observer = new ResizeObserver(([entry]) => {
      setWidth(Math.max(240, Math.round(entry.contentRect.width)));
    });
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  return [ref, width];
}

function frame(data, width, height) {
  const max = niceMax(Math.max(0, ...data.map((d) => d.value)));
  const innerWidth = width - PAD.left - PAD.right;
  const innerHeight = height - PAD.top - PAD.bottom;
  const y = (value) => round(PAD.top + innerHeight - (value / max) * innerHeight);
  const ticks = [0, 1, 2, 3, 4].map((i) => (max / 4) * i);
  const labelEvery = Math.ceil(data.length / Math.max(2, Math.floor(innerWidth / 56)));
  return { max, innerWidth, innerHeight, y, ticks, labelEvery };
}

function Grid({ ticks, y, width, format }) {
  return (
    <g className="chart-grid">
      {ticks.map((tick) => (
        <g key={tick}>
          <line x1={PAD.left} x2={width - PAD.right} y1={y(tick)} y2={y(tick)} />
          <text x={PAD.left - 10} y={y(tick)} dy="0.32em" textAnchor="end">
            {format(tick)}
          </text>
        </g>
      ))}
    </g>
  );
}

function Tooltip({ point, width, height }) {
  if (!point) return null;
  return (
    <div
      className="chart-tooltip"
      style={{ left: `${(point.x / width) * 100}%`, top: `${(point.y / height) * 100}%` }}
    >
      <strong>{point.text}</strong>
      <span>{point.label}</span>
    </div>
  );
}

function monotonePath(points) {
  const n = points.length;
  if (n < 2) return '';
  const dx = [];
  const slope = [];
  for (let i = 0; i < n - 1; i += 1) {
    dx[i] = points[i + 1].x - points[i].x;
    slope[i] = (points[i + 1].y - points[i].y) / dx[i];
  }
  const tangent = [slope[0]];
  for (let i = 1; i < n - 1; i += 1) {
    tangent[i] = slope[i - 1] * slope[i] <= 0 ? 0 : (slope[i - 1] + slope[i]) / 2;
  }
  tangent[n - 1] = slope[n - 2];
  let d = `M${points[0].x},${points[0].y}`;
  for (let i = 0; i < n - 1; i += 1) {
    const h = dx[i] / 3;
    const c1 = `${round(points[i].x + h)},${round(points[i].y + tangent[i] * h)}`;
    const c2 = `${round(points[i + 1].x - h)},${round(points[i + 1].y - tangent[i + 1] * h)}`;
    d += ` C${c1} ${c2} ${points[i + 1].x},${points[i + 1].y}`;
  }
  return d;
}

export function AreaChart({ data, label, format = String, axis = format, height = 240, color = '#2563eb' }) {
  const [ref, width] = useWidth();
  const [active, setActive] = useState(null);
  const { innerWidth, y, ticks, labelEvery } = frame(data, width, height);
  const step = data.length > 1 ? innerWidth / (data.length - 1) : 0;
  const points = data.map((d, i) => ({ ...d, x: round(PAD.left + i * step), y: y(d.value) }));
  const line = monotonePath(points);
  const base = y(0);
  const area = line && `${line} L${points.at(-1).x},${base} L${points[0].x},${base} Z`;
  const point = active === null ? null : points[active];

  return (
    <div className="chart" ref={ref} onMouseLeave={() => setActive(null)}>
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label}>
        <Grid ticks={ticks} y={y} width={width} format={axis} />
        {area && <path d={area} fill={color} fillOpacity="0.1" />}
        {line && <path d={line} fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" />}
        {points.map((p, i) =>
          i % labelEvery === 0 ? (
            <text key={p.label} className="chart-axis" x={p.x} y={height - 8} textAnchor="middle">
              {p.label}
            </text>
          ) : null,
        )}
        {point && (
          <g>
            <line className="chart-guide" x1={point.x} x2={point.x} y1={PAD.top} y2={base} />
            <circle cx={point.x} cy={point.y} r="5" fill="#fff" stroke={color} strokeWidth="2.5" />
          </g>
        )}
        {points.map((p, i) => (
          <rect
            key={`hit-${p.label}`}
            className="chart-hit"
            x={p.x - step / 2}
            y={PAD.top}
            width={Math.max(step, 1)}
            height={base - PAD.top}
            onMouseEnter={() => setActive(i)}
          />
        ))}
      </svg>
      <Tooltip point={point && { ...point, text: format(point.value) }} width={width} height={height} />
    </div>
  );
}

export function BarChart({ data, label, format = String, axis = format, height = 240, color = '#2563eb' }) {
  const [ref, width] = useWidth();
  const [active, setActive] = useState(null);
  const { innerWidth, y, ticks, labelEvery } = frame(data, width, height);
  const slot = innerWidth / data.length;
  const barWidth = Math.min(36, slot * 0.62);
  const base = y(0);
  const bars = data.map((d, i) => {
    const x = round(PAD.left + i * slot + (slot - barWidth) / 2);
    return { ...d, x, top: y(d.value), center: round(x + barWidth / 2) };
  });
  const bar = active === null ? null : bars[active];

  return (
    <div className="chart" ref={ref} onMouseLeave={() => setActive(null)}>
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label}>
        <Grid ticks={ticks} y={y} width={width} format={axis} />
        {bars.map((b, i) => (
          <g key={b.label} onMouseEnter={() => setActive(i)}>
            <rect className="chart-hit" x={b.x - (slot - barWidth) / 2} y={PAD.top} width={slot} height={base - PAD.top} />
            <rect
              x={b.x}
              y={Math.min(b.top, base - 2)}
              width={round(barWidth)}
              height={Math.max(base - b.top, 2)}
              rx="5"
              fill={color}
              fillOpacity={active === null || active === i ? 1 : 0.35}
            />
            {i % labelEvery === 0 && (
              <text className="chart-axis" x={b.center} y={height - 8} textAnchor="middle">
                {b.label}
              </text>
            )}
          </g>
        ))}
      </svg>
      <Tooltip point={bar && { x: bar.center, y: bar.top, label: bar.label, text: format(bar.value) }} width={width} height={height} />
    </div>
  );
}

export function Donut({ segments, centerValue, centerLabel, size = 200 }) {
  const radius = 80;
  const circumference = 2 * Math.PI * radius;
  const total = segments.reduce((sum, s) => sum + s.value, 0);
  let offset = 0;

  return (
    <div className="donut">
      <svg viewBox="0 0 200 200" width={size} height={size} role="img" aria-label={`${centerLabel}: ${centerValue}`}>
        <circle cx="100" cy="100" r={radius} fill="none" stroke="#eef1f6" strokeWidth="22" />
        {total > 0 &&
          segments.map((s) => {
            const length = (s.value / total) * circumference;
            const dash = `${round(length)} ${round(circumference - length)}`;
            const shift = round(-offset);
            offset += length;
            return s.value > 0 ? (
              <circle
                key={s.label}
                cx="100"
                cy="100"
                r={radius}
                fill="none"
                stroke={s.color}
                strokeWidth="22"
                strokeDasharray={dash}
                strokeDashoffset={shift}
                transform="rotate(-90 100 100)"
              />
            ) : null;
          })}
        <text x="100" y="96" textAnchor="middle" className="donut-value">
          {centerValue}
        </text>
        <text x="100" y="120" textAnchor="middle" className="donut-label">
          {centerLabel}
        </text>
      </svg>
      <ul className="legend">
        {segments.map((s) => (
          <li key={s.label}>
            <span className="legend-dot" style={{ background: s.color }} />
            <span>{s.label}</span>
            <strong>{s.value}</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}
