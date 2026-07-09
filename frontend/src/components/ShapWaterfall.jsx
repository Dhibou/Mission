/**
 * SHAP waterfall: cascades from the dataset's base attrition rate through each
 * contributing field (red = pushes risk up, green = pulls it down) to the exact
 * predicted probability. Every bar's left/right edge is an exact cumulative
 * probability -- the last row always lands on `final_probability`.
 */
export default function ShapWaterfall({ data, formatField = (f) => f }) {
  if (!data) return null;

  const rows = [{ key: "__base", label: "Base rate", left: 0, right: data.base_probability, kind: "base" }];
  let prev = data.base_probability;
  for (const step of data.steps) {
    rows.push({
      key: step.field,
      label: formatField(step.field),
      left: Math.min(prev, step.cumulative),
      right: Math.max(prev, step.cumulative),
      kind: step.contribution > 0 ? "increase" : "decrease",
      contribution: step.contribution,
      cumulative: step.cumulative,
    });
    prev = step.cumulative;
  }
  const lastKey = rows[rows.length - 1].key;

  return (
    <div className="shap-waterfall">
      {rows.map((row) => (
        <div key={row.key} className={`shap-row${row.key === lastKey ? " shap-row-final" : ""}`}>
          <div className="shap-row-head">
            <span className="shap-row-label">{row.label}</span>
            <span className="shap-row-value muted small">
              {row.kind === "base"
                ? `${(row.right * 100).toFixed(1)}%`
                : `${row.contribution > 0 ? "+" : ""}${(row.contribution * 100).toFixed(1)}% → ${(row.cumulative * 100).toFixed(1)}%`}
            </span>
          </div>
          <div className="shap-row-track">
            <div
              className={`shap-row-bar shap-row-bar-${row.kind}`}
              style={{ left: `${row.left * 100}%`, width: `${Math.max((row.right - row.left) * 100, 0.6)}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
