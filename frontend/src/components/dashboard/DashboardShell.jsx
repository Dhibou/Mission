import FiltersPanel from "../FiltersPanel";

export default function DashboardShell({ bi, children }) {
  if (bi.errored) {
    return (
      <div className="api-error">
        Could not reach the API at <code>http://127.0.0.1:8000</code>. Make sure it's running:
        <pre>py -m uvicorn api.main:app --reload</pre>
      </div>
    );
  }

  return (
    <div className="dashboard-layout">
      {bi.showFilters && <FiltersPanel bi={bi} />}
      <div className="dashboard-main">
        {bi.loading && <p className="muted">Loading…</p>}
        {!bi.loading && bi.rate && bi.rate.n_employees === 0 && (
          <div className="chart-card">
            <span className="muted">No employees match the current filters.</span>
          </div>
        )}
        {!bi.loading && bi.rate && bi.rate.n_employees > 0 && children}
      </div>
    </div>
  );
}
