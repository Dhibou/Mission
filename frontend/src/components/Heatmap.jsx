import { useState } from "react";

function hexToRgb(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function mix(a, b, t) {
  return a.map((v, i) => Math.round(v + (b[i] - v) * t));
}

const RED = hexToRgb("#e34948");
const NEUTRAL = hexToRgb("#f0efec");
const BLUE = hexToRgb("#2a78d6");

/** Diverging blue<->red scale, neutral gray at 0 -- never a rainbow. */
function correlationColor(value) {
  const t = Math.max(-1, Math.min(1, value));
  const rgb = t < 0 ? mix(NEUTRAL, RED, -t) : mix(NEUTRAL, BLUE, t);
  return `rgb(${rgb.join(",")})`;
}

export default function Heatmap({ matrix }) {
  const [hovered, setHovered] = useState(null);

  if (!matrix) return <p className="muted">No data.</p>;

  const columns = Object.keys(matrix);
  const rows = columns;

  return (
    <div className="heatmap-wrap">
      <div className="heatmap-scroll">
        <div className="heatmap-grid" style={{ gridTemplateColumns: `140px repeat(${columns.length}, 28px)` }}>
          <div className="heatmap-corner" />
          {columns.map((col) => (
            <div key={col} className="heatmap-col-label">
              {col}
            </div>
          ))}
          {rows.map((row) => (
            <div key={row} className="heatmap-row-group" style={{ display: "contents" }}>
              <div className="heatmap-row-label">{row}</div>
              {columns.map((col) => {
                const value = matrix[col]?.[row] ?? 0;
                const key = `${row}-${col}`;
                return (
                  <div
                    key={key}
                    className="heatmap-cell"
                    style={{ background: correlationColor(value) }}
                    onMouseEnter={() => setHovered({ row, col, value })}
                    onMouseLeave={() => setHovered(null)}
                  />
                );
              })}
            </div>
          ))}
        </div>
      </div>
      {hovered && (
        <div className="heatmap-tooltip">
          <strong>{hovered.row}</strong> × <strong>{hovered.col}</strong>: {hovered.value.toFixed(2)}
        </div>
      )}
    </div>
  );
}
