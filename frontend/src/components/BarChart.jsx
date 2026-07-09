import { useEffect, useState } from "react";

/**
 * Single-series bar chart: thin bars, 4px rounded data-ends, recessive gridlines,
 * a hover tooltip, a direct label on the hovered bar, and a subtle gradient fill.
 */
export default function BarChart({ data, color = "var(--series-1)", format = (v) => `${(v * 100).toFixed(1)}%` }) {
  const [hovered, setHovered] = useState(null);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    const id = requestAnimationFrame(() => setMounted(true));
    return () => cancelAnimationFrame(id);
  }, []);

  if (!data || data.length === 0) {
    return <p className="muted">No data.</p>;
  }

  const max = Math.max(...data.map((d) => d.value), 0.0001);
  const gridLines = [0, 0.25, 0.5, 0.75, 1];

  return (
    <div className="barchart">
      <div className="barchart-plot">
        {gridLines.map((g) => (
          <div key={g} className="barchart-gridline" style={{ bottom: `${g * 100}%` }} />
        ))}
        <div className="barchart-bars">
          {data.map((d, i) => {
            const heightPct = mounted ? (d.value / max) * 100 : 0;
            const isHovered = hovered === i;
            return (
              <div
                key={d.label}
                className="barchart-col"
                onMouseEnter={() => setHovered(i)}
                onMouseLeave={() => setHovered(null)}
              >
                {isHovered && (
                  <div className="barchart-tooltip">
                    <strong>{d.label}</strong>
                    <span>{format(d.value)}</span>
                    <i className="barchart-tooltip-arrow" />
                  </div>
                )}
                <div className="barchart-bar-track">
                  <div
                    className={`barchart-bar ${isHovered ? "is-hovered" : ""}`}
                    style={{
                      height: `${heightPct}%`,
                      background: `linear-gradient(180deg, ${color}, color-mix(in srgb, ${color} 55%, transparent))`,
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>
      <div className="barchart-labels">
        {data.map((d) => (
          <div key={d.label} className="barchart-label" title={d.label}>
            {d.label}
          </div>
        ))}
      </div>
    </div>
  );
}
