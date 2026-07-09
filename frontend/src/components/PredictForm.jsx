import { useState } from "react";
import { api } from "../api";
import { CATEGORICAL_OPTIONS } from "../constants";
import { IconAlert, IconBriefcase, IconChart, IconCheck, IconGrid, IconLightbulb, IconShield, IconTarget, IconTrendUp, IconUsers } from "./Icons";
import LineChart from "./LineChart";
import ShapWaterfall from "./ShapWaterfall";

const DEFAULTS = {
  Age: 30,
  DistanceFromHome: 5,
  MonthlyIncome: 5000,
  JobSatisfaction: 3,
  YearsAtCompany: 3,
  Department: CATEGORICAL_OPTIONS.Department[0],
  JobRole: CATEGORICAL_OPTIONS.JobRole[0],
  OverTime: "No",
  BusinessTravel: CATEGORICAL_OPTIONS.BusinessTravel[0],
  MaritalStatus: CATEGORICAL_OPTIONS.MaritalStatus[0],
  Gender: CATEGORICAL_OPTIONS.Gender[0],
  EducationField: CATEGORICAL_OPTIONS.EducationField[0],
  NumCompaniesWorked: 1,
  WorkLifeBalance: 3,
  TotalWorkingYears: 5,
};

const money = (v) => `$${Number(v).toLocaleString()}`;

const SECTIONS = [
  {
    title: "Personal",
    icon: IconUsers,
    fields: [
      { key: "Age", type: "slider", min: 18, max: 65 },
      { key: "Gender", type: "select", options: CATEGORICAL_OPTIONS.Gender },
      { key: "MaritalStatus", type: "select", options: CATEGORICAL_OPTIONS.MaritalStatus, label: "Marital status" },
      { key: "DistanceFromHome", type: "slider", min: 0, max: 30, label: "Distance from home", format: (v) => `${v} km` },
    ],
  },
  {
    title: "Job & Career",
    icon: IconBriefcase,
    fields: [
      { key: "Department", type: "select", options: CATEGORICAL_OPTIONS.Department },
      { key: "JobRole", type: "select", options: CATEGORICAL_OPTIONS.JobRole, label: "Job role" },
      { key: "EducationField", type: "select", options: CATEGORICAL_OPTIONS.EducationField, label: "Education field" },
      { key: "BusinessTravel", type: "select", options: CATEGORICAL_OPTIONS.BusinessTravel, label: "Business travel" },
      { key: "YearsAtCompany", type: "slider", min: 0, max: 40, label: "Years at company" },
      { key: "TotalWorkingYears", type: "slider", min: 0, max: 40, label: "Total working years" },
      { key: "NumCompaniesWorked", type: "slider", min: 0, max: 10, label: "Companies worked at" },
    ],
  },
  {
    title: "Compensation & Satisfaction",
    icon: IconTarget,
    fields: [
      { key: "MonthlyIncome", type: "slider", min: 1000, max: 20000, step: 100, format: money, label: "Monthly income" },
      { key: "OverTime", type: "select", options: CATEGORICAL_OPTIONS.OverTime, label: "Overtime", hint: "Overtime roughly triples attrition risk" },
      { key: "JobSatisfaction", type: "slider", min: 1, max: 4, label: "Job satisfaction (1-4)" },
      { key: "WorkLifeBalance", type: "slider", min: 1, max: 4, label: "Work-life balance (1-4)" },
    ],
  },
];

const ALL_FIELDS = SECTIONS.flatMap((s) => s.fields);
const FIELD_META = Object.fromEntries(ALL_FIELDS.map((f) => [f.key, f]));
const NUMERIC_FIELDS = ALL_FIELDS.filter((f) => f.type === "slider").map((f) => f.key);

// Fields the trained model uses but the form doesn't collect -- only the *global*
// SHAP view (dataset-wide, not tied to one profile) can surface these.
const EXTRA_FIELD_LABELS = {
  StockOptionLevel: "Stock option level",
  DailyRate: "Daily rate",
  HourlyRate: "Hourly rate",
  MonthlyRate: "Monthly rate",
  PercentSalaryHike: "Percent salary hike",
  PerformanceRating: "Performance rating",
  EnvironmentSatisfaction: "Environment satisfaction",
  JobInvolvement: "Job involvement",
  JobLevel: "Job level",
  Education: "Education",
  RelationshipSatisfaction: "Relationship satisfaction",
  TrainingTimesLastYear: "Training times last year",
  YearsInCurrentRole: "Years in current role",
  YearsSinceLastPromotion: "Years since last promotion",
  YearsWithCurrManager: "Years with current manager",
};

function fieldLabel(field) {
  return FIELD_META[field]?.label || EXTRA_FIELD_LABELS[field] || field;
}

const MODEL_DISPLAY_NAMES = {
  random_forest: "Random Forest",
  gradient_boosting: "Gradient Boosting",
};

const COMPARISON_LABELS = {
  above_typical: "above typical",
  below_typical: "below typical",
  typical: "typical",
  atypical: "less common",
};

function formatFactorValue(factor) {
  const field = FIELD_META[factor.field];
  return field?.format ? field.format(factor.value) : factor.value;
}

function riskColor(probability) {
  if (probability < 0.3) return "var(--status-good)";
  if (probability < 0.6) return "var(--status-warning)";
  return "var(--status-critical)";
}

export default function PredictForm() {
  const [form, setForm] = useState(DEFAULTS);
  const [result, setResult] = useState(null);
  const [lastPayload, setLastPayload] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const [compareResult, setCompareResult] = useState(null);
  const [compareLoading, setCompareLoading] = useState(false);

  const [whatifField, setWhatifField] = useState(NUMERIC_FIELDS[0]);
  const [whatifResult, setWhatifResult] = useState(null);
  const [whatifLoading, setWhatifLoading] = useState(false);

  const [shapResult, setShapResult] = useState(null);
  const [globalShap, setGlobalShap] = useState(null);
  const [globalShapLoading, setGlobalShapLoading] = useState(false);
  const [showGlobalShap, setShowGlobalShap] = useState(false);

  function setField(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function resetForm() {
    setForm(DEFAULTS);
    setResult(null);
    setLastPayload(null);
    setCompareResult(null);
    setWhatifResult(null);
    setShapResult(null);
    setError("");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setCompareResult(null);
    setWhatifResult(null);
    setShapResult(null);
    try {
      const payload = { ...form };
      for (const field of ALL_FIELDS) {
        if (field.type === "slider") payload[field.key] = Number(payload[field.key]);
      }
      const [res, shap] = await Promise.all([api.predict(payload), api.predictShap(payload)]);
      setResult(res);
      setShapResult(shap);
      setLastPayload(payload);
    } catch (err) {
      setError("Could not reach the prediction API. Is it running on port 8000?");
    } finally {
      setLoading(false);
    }
  }

  async function toggleGlobalShap() {
    const next = !showGlobalShap;
    setShowGlobalShap(next);
    if (next && !globalShap) {
      setGlobalShapLoading(true);
      try {
        const rows = await api.shapGlobalImportance();
        setGlobalShap(rows);
      } catch (err) {
        setError("Could not reach the prediction API. Is it running on port 8000?");
      } finally {
        setGlobalShapLoading(false);
      }
    }
  }

  async function handleCompare() {
    if (!lastPayload) return;
    setCompareLoading(true);
    try {
      const res = await api.predictCompare(lastPayload);
      setCompareResult(res);
    } catch (err) {
      setError("Could not reach the prediction API. Is it running on port 8000?");
    } finally {
      setCompareLoading(false);
    }
  }

  async function handleWhatIf() {
    if (!lastPayload) return;
    setWhatifLoading(true);
    try {
      const res = await api.predictWhatIf(lastPayload, whatifField);
      setWhatifResult(res);
    } catch (err) {
      setError("Could not reach the prediction API. Is it running on port 8000?");
    } finally {
      setWhatifLoading(false);
    }
  }

  return (
    <div className="predict-layout">
      <form className="predict-form" onSubmit={handleSubmit}>
        {SECTIONS.map(({ title, icon: Icon, fields }) => (
          <div key={title} className="form-section chart-card">
            <h3 className="form-section-title">
              <Icon width={17} height={17} />
              {title}
            </h3>
            <div className="form-grid">
              {fields.map((field) => (
                <label key={field.key} className="field">
                  {field.label || field.key}
                  {field.type === "select" && (
                    <>
                      <select value={form[field.key]} onChange={(e) => setField(field.key, e.target.value)}>
                        {field.options.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </select>
                      {field.hint && <span className="field-hint">{field.hint}</span>}
                    </>
                  )}
                  {field.type === "slider" && (
                    <div className="scale-field">
                      <input
                        type="range"
                        min={field.min}
                        max={field.max}
                        step={field.step || 1}
                        value={form[field.key]}
                        onChange={(e) => setField(field.key, e.target.value)}
                        style={{ "--fill": `${((form[field.key] - field.min) / (field.max - field.min)) * 100}%` }}
                      />
                      <span className="scale-value">
                        {field.format ? field.format(form[field.key]) : form[field.key]}
                      </span>
                    </div>
                  )}
                </label>
              ))}
            </div>
          </div>
        ))}

        <div className="predict-actions">
          <button type="submit" className="btn-primary btn-block" disabled={loading}>
            {loading ? "Predicting…" : "Predict attrition risk"}
          </button>
          <button type="button" className="btn-secondary" onClick={resetForm}>
            Reset
          </button>
        </div>
      </form>

      <div className="predict-result-side">
        {!result && !error && (
          <div className="chart-card result-placeholder">
            <IconTarget width={28} height={28} />
            <p className="muted">Fill in the form and submit to see an attrition risk estimate.</p>
          </div>
        )}

        {error && (
          <div className="result-banner critical">
            <IconAlert width={18} height={18} />
            <span>{error}</span>
          </div>
        )}

        {result && (
          <div className={`result-card ${result.prediction === "Yes" ? "critical" : "good"}`}>
            <div className="result-icon-large">
              {result.prediction === "Yes" ? <IconAlert width={28} height={28} /> : <IconCheck width={28} height={28} />}
            </div>
            <div className="result-title">
              {result.prediction === "Yes" ? "At risk of leaving" : "Likely to stay"}
            </div>
            <div className="result-probability">{(result.attrition_probability * 100).toFixed(1)}%</div>
            <div className="muted small">estimated attrition probability</div>

            <div className="risk-gauge">
              <div
                className="risk-gauge-fill"
                style={{
                  width: `${Math.max(result.attrition_probability * 100, 3)}%`,
                  background: riskColor(result.attrition_probability),
                }}
              />
            </div>
            <div className="risk-gauge-labels muted small">
              <span>Low risk</span>
              <span>High risk</span>
            </div>
          </div>
        )}

        {result && result.top_factors?.length > 0 && (
          <div className="chart-card top-factors">
            <h3 className="form-section-title">
              <IconLightbulb width={17} height={17} />
              Top factors behind this prediction
            </h3>
            <p className="muted small">Fields the model relies on most, compared to the typical employee.</p>
            <ul className="factor-list">
              {result.top_factors.map((factor) => (
                <li key={factor.field} className="factor-row">
                  <div className="factor-row-head">
                    <span className="factor-field">{FIELD_META[factor.field]?.label || factor.field}</span>
                    <span className="muted small">{(factor.importance * 100).toFixed(1)}% weight</span>
                  </div>
                  <div className="factor-bar-track">
                    <div
                      className="factor-bar-fill"
                      style={{ width: `${(factor.importance / result.top_factors[0].importance) * 100}%` }}
                    />
                  </div>
                  <div className="factor-detail muted small">
                    {formatFactorValue(factor)}
                    {factor.comparison && (
                      <span className={`factor-badge factor-badge-${factor.comparison}`}>
                        {COMPARISON_LABELS[factor.comparison]}
                      </span>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}

        {shapResult && (
          <div className="chart-card">
            <h3 className="form-section-title">
              <IconGrid width={17} height={17} />
              Why? (SHAP breakdown)
            </h3>
            <p className="muted small">
              How the deployed model actually arrived at this number, feature by feature — starting from the
              average employee's risk and adding/subtracting each field's exact contribution until it lands on
              the prediction above. Red pushes risk up, green pulls it down.
            </p>
            <ShapWaterfall data={shapResult} formatField={fieldLabel} />
          </div>
        )}

        {result && (
          <div className="chart-card">
            <h3 className="form-section-title">
              <IconShield width={17} height={17} />
              Compare both models
            </h3>
            <p className="muted small">See whether Random Forest and Gradient Boosting agree on this profile.</p>
            <button type="button" className="btn-secondary" onClick={handleCompare} disabled={compareLoading}>
              {compareLoading ? "Comparing…" : "Show both models' predictions"}
            </button>

            {compareResult && (
              <>
                <div className="compare-grid">
                  {Object.entries(compareResult.models).map(([name, m]) => (
                    <div key={name} className="compare-model-result">
                      <div className="compare-model-name">{MODEL_DISPLAY_NAMES[name] || m.model}</div>
                      <div className={`compare-model-badge ${m.prediction === "Yes" ? "critical" : "good"}`}>
                        {m.prediction === "Yes" ? "At risk" : "Likely to stay"}
                      </div>
                      <div className="compare-model-probability">{(m.attrition_probability * 100).toFixed(1)}%</div>
                    </div>
                  ))}
                </div>
                <div className={`result-banner ${compareResult.agree ? "good" : "critical"}`}>
                  {compareResult.agree ? <IconCheck width={16} height={16} /> : <IconAlert width={16} height={16} />}
                  <span>
                    {compareResult.agree
                      ? "Both models agree on this profile."
                      : "The two models disagree on this profile — a borderline case."}
                  </span>
                </div>
              </>
            )}
          </div>
        )}

        {result && (
          <div className="chart-card">
            <h3 className="form-section-title">
              <IconChart width={17} height={17} />
              What-if analysis
            </h3>
            <p className="muted small">See how the risk changes as one field varies, everything else held fixed.</p>
            <div className="whatif-controls">
              <select value={whatifField} onChange={(e) => setWhatifField(e.target.value)}>
                {NUMERIC_FIELDS.map((key) => (
                  <option key={key} value={key}>
                    {FIELD_META[key]?.label || key}
                  </option>
                ))}
              </select>
              <button type="button" className="btn-secondary" onClick={handleWhatIf} disabled={whatifLoading}>
                {whatifLoading ? "Computing…" : "Show sensitivity curve"}
              </button>
            </div>

            {whatifResult && (
              <>
                <LineChart
                  data={whatifResult.curve}
                  currentValue={whatifResult.current_value}
                  formatX={(v) => (FIELD_META[whatifResult.field]?.format ? FIELD_META[whatifResult.field].format(v) : v)}
                />
                <p className="muted small">
                  At the submitted value ({FIELD_META[whatifResult.field]?.label || whatifResult.field} ={" "}
                  {FIELD_META[whatifResult.field]?.format
                    ? FIELD_META[whatifResult.field].format(whatifResult.current_value)
                    : whatifResult.current_value}
                  ): {(whatifResult.current_probability * 100).toFixed(1)}% risk.
                </p>
              </>
            )}
          </div>
        )}

        {result && (
          <div className="chart-card">
            <h3 className="form-section-title">
              <IconTrendUp width={17} height={17} />
              Global feature importance (SHAP)
            </h3>
            <p className="muted small">
              Not specific to this employee — the average |SHAP impact| of each field across every employee in
              the dataset, i.e. what the deployed model leans on most overall.
            </p>
            <button type="button" className="btn-secondary" onClick={toggleGlobalShap} disabled={globalShapLoading}>
              {globalShapLoading ? "Loading…" : showGlobalShap ? "Hide" : "Show"}
            </button>

            {showGlobalShap && globalShap && (
              <ul className="factor-list">
                {globalShap.map((row) => (
                  <li key={row.field} className="factor-row">
                    <div className="factor-row-head">
                      <span className="factor-field">{fieldLabel(row.field)}</span>
                      <span className="muted small">{(row.mean_abs_shap * 100).toFixed(1)} pts</span>
                    </div>
                    <div className="factor-bar-track">
                      <div
                        className="factor-bar-fill"
                        style={{ width: `${(row.mean_abs_shap / globalShap[0].mean_abs_shap) * 100}%` }}
                      />
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
