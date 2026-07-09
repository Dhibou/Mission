import { useEffect, useState } from "react";
import { api } from "../api";
import { IconAlert } from "./Icons";

function riskColor(probability) {
  if (probability < 0.3) return "var(--status-good)";
  if (probability < 0.6) return "var(--status-warning)";
  return "var(--status-critical)";
}

const money = (v) => `$${Number(v).toLocaleString()}`;

export default function RiskLeaderboard() {
  const [topN, setTopN] = useState(20);
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setRows(null);
    api
      .riskLeaderboard(topN)
      .then(setRows)
      .catch(() => setError("Could not reach the prediction API. Is it running on port 8000?"));
  }, [topN]);

  return (
    <div className="dashboard-main">
      <div className="insight-callout">
        <IconAlert width={20} height={20} />
        <span>
          The deployed model's highest-risk employees among those the dataset marks as still on the
          roster (<code>Attrition = No</code>) — a watchlist, not a prediction about people who already left.
        </span>
      </div>

      <div className="chart-card">
        <div className="leaderboard-controls">
          <label>
            Show top
            <select value={topN} onChange={(e) => setTopN(Number(e.target.value))}>
              {[10, 20, 30, 50].map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
            employees
          </label>
        </div>

        {error && <p className="error-text">{error}</p>}
        {!error && !rows && <p className="muted">Loading…</p>}

        {rows && rows.length > 0 && (
          <table className="leaderboard-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Department</th>
                <th>Job Role</th>
                <th>Age</th>
                <th>Monthly Income</th>
                <th>Years At Company</th>
                <th>Overtime</th>
                <th>Attrition Risk</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.rank}>
                  <td className="muted">{r.rank}</td>
                  <td>{r.department}</td>
                  <td>{r.job_role}</td>
                  <td>{r.age}</td>
                  <td>{money(r.monthly_income)}</td>
                  <td>{r.years_at_company}</td>
                  <td>{r.over_time}</td>
                  <td>
                    <div className="leaderboard-risk-cell">
                      <div className="leaderboard-risk-track">
                        <div
                          className="leaderboard-risk-fill"
                          style={{
                            width: `${Math.max(r.attrition_probability * 100, 3)}%`,
                            background: riskColor(r.attrition_probability),
                          }}
                        />
                      </div>
                      <span className="leaderboard-risk-value">{(r.attrition_probability * 100).toFixed(1)}%</span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
