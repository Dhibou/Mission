import { useState } from "react";

/**
 * Single-series sensitivity curve: thin line, subtle area fill, recessive
 * gridlines, hover tooltip per point, and a highlighted marker + guide line
 * at the profile's actual submitted value.
 */
export default function LineChart({
  data,
  currentValue,
  color = "var(--series-1)",
  formatY = (v) => `${(v * 100).toFixed(0)}%`,
  formatX = (v) => `${v}`,
}) {
  const [hovered, setHovered] = useState(null);

  if (!data || data.length === 0) {
    return <p className="muted">No data.</p>;
  }

  const width = 600;
  const height = 220;
  const padLeft = 44;
  const padRight = 16;
  const padTop = 16;
  const padBottom = 28;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const xMin = Math.min(...data.map((d) => d.value));
  const xMax = Math.max(...data.map((d) => d.value));
  const yDataMax = Math.max(...data.map((d) => d.probability));
  const yMax = Math.max(yDataMax * 1.15, 0.1);

  const xScale = (v) => padLeft + (xMax === xMin ? plotW / 2 : ((v - xMin) / (xMax - xMin)) * plotW);
  const yScale = (v) => padTop + plotH - (v / yMax) * plotH;

  const points = data.map((d) => ({ ...d, x: xScale(d.value), y: yScale(d.probability) }));
  const linePath = points.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`).join(" ");
  const areaPath = `${linePath} L ${points[points.length - 1].x} ${padTop + plotH} L ${points[0].x} ${padTop + plotH} Z`;

  const gridLevels = [0, 0.25, 0.5, 0.75, 1].map((f) => f * yMax);

  const closestIndex = currentValue == null
    ? null
    : points.reduce((best, p, i) => (Math.abs(p.value - currentValue) < Math.abs(points[best].value - currentValue) ? i : best), 0);

  const gradientId = "linechart-fill";

  return (
    <div className="linechart">
      <svg viewBox={`0 0 ${width} ${height}`} className="linechart-svg" preserveAspectRatio="none">
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.28" />
            <stop offset="100%" stopColor={color} stopOpacity="0" />
          </linearGradient>
        </defs>

        {gridLevels.map((level) => (
          <g key={level}>
            <line
              x1={padLeft} x2={width - padRight}
              y1={yScale(level)} y2={yScale(level)}
              className="linechart-gridline"
            />
            <text x={padLeft - 8} y={yScale(level)} className="linechart-axis-label" textAnchor="end" dominantBaseline="middle">
              {formatY(level)}
            </text>
          </g>
        ))}

        <path d={areaPath} fill={`url(#${gradientId})`} stroke="none" />
        <path d={linePath} fill="none" stroke={color} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />

        {closestIndex !== null && (
          <line
            x1={points[closestIndex].x} x2={points[closestIndex].x}
            y1={padTop} y2={padTop + plotH}
            className="linechart-guide"
          />
        )}

        {points.map((p, i) => (
          <g key={p.value}>
            {i === closestIndex && (
              <circle cx={p.x} cy={p.y} r="6" fill={color} className="linechart-current-marker" />
            )}
            <circle
              cx={p.x} cy={p.y}
              r={hovered === i ? 5 : 3}
              fill={hovered === i ? color : "var(--surface-1)"}
              stroke={color}
              strokeWidth="1.6"
            />
            <circle
              cx={p.x} cy={p.y} r="12"
              fill="transparent"
              onMouseEnter={() => setHovered(i)}
              onMouseLeave={() => setHovered(null)}
            />
          </g>
        ))}

        {[data[0], data[data.length - 1]].map((d, i) => (
          <text
            key={i}
            x={xScale(d.value)}
            y={height - 8}
            className="linechart-axis-label"
            textAnchor={i === 0 ? "start" : "end"}
          >
            {formatX(d.value)}
          </text>
        ))}
      </svg>

      {hovered !== null && (
        <div
          className="linechart-tooltip"
          style={{
            left: `${(points[hovered].x / width) * 100}%`,
            top: `${(points[hovered].y / height) * 100}%`,
          }}
        >
          <strong>{formatX(points[hovered].value)}</strong>
          <span>{formatY(points[hovered].probability)} risk</span>
        </div>
      )}
    </div>
  );
}
