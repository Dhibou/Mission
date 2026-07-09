import { useEffect, useState } from "react";
import { api } from "../api";
import StatTile from "./StatTile";
import { IconCheck, IconChart, IconShield, IconTarget } from "./Icons";

const MODEL_DISPLAY_NAMES = {
  random_forest: "Random Forest",
  gradient_boosting: "Gradient Boosting",
};

export default function ModelMetrics() {
  const [metrics, setMetrics] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.metrics().then(setMetrics).catch(() => setError("Could not reach the API."));
  }, []);

  if (error) return <p className="error-text">{error}</p>;
  if (!metrics) return <p className="muted">Loading…</p>;
  if (metrics.error) return <p className="muted">{metrics.error}</p>;

  const { models, selected_model: selected, selection_reason: reason } = metrics;

  return (
    <div className="dashboard-main">
      <div className="insight-callout">
        <IconCheck width={20} height={20} />
        <span>
          <strong>Deployed model: {MODEL_DISPLAY_NAMES[selected] || selected}</strong> — {reason}
        </span>
      </div>

      <div className="model-compare-grid">
        {Object.entries(models).map(([name, m]) => (
          <div key={name} className={`chart-card model-card${name === selected ? " model-card-selected" : ""}`}>
            <h3 className="model-card-title">
              {MODEL_DISPLAY_NAMES[name] || name}
              {name === selected && <span className="model-badge">Deployed</span>}
            </h3>

            <div className="chart-grid stat-row">
              <StatTile icon={IconCheck} color="var(--series-1)" label="Accuracy" value={`${(m.accuracy * 100).toFixed(1)}%`} />
              <StatTile icon={IconTarget} color="var(--series-2)" label="Precision (Yes)" value={`${(m.precision * 100).toFixed(1)}%`} />
              <StatTile icon={IconShield} color="var(--series-6)" label="Recall (Yes)" value={`${(m.recall * 100).toFixed(1)}%`} />
              <StatTile icon={IconChart} color="var(--series-3)" label="F1 (Yes)" value={`${(m.f1 * 100).toFixed(1)}%`} />
            </div>

            <table className="confusion-matrix">
              <thead>
                <tr>
                  <th></th>
                  <th>Predicted: No</th>
                  <th>Predicted: Yes</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th>Actual: No</th>
                  <td>{m.confusion_matrix[0][0]}</td>
                  <td>{m.confusion_matrix[0][1]}</td>
                </tr>
                <tr>
                  <th>Actual: Yes</th>
                  <td>{m.confusion_matrix[1][0]}</td>
                  <td>{m.confusion_matrix[1][1]}</td>
                </tr>
              </tbody>
            </table>
          </div>
        ))}
      </div>

      <div className="insight-callout">
        <IconTarget width={20} height={20} />
        <span>
          Recall on the "Yes" (attrition) class is the metric that matters most for this business
          problem — see <code>reports/report.md</code>.
        </span>
      </div>
    </div>
  );
}
