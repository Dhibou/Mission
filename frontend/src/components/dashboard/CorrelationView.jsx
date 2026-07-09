import Heatmap from "../Heatmap";
import DashboardShell from "./DashboardShell";

export default function CorrelationView({ bi }) {
  return (
    <DashboardShell bi={bi}>
      <div className="chart-card">
        <h3>Correlation heatmap (numeric features)</h3>
        <Heatmap matrix={bi.correlation} />
      </div>
    </DashboardShell>
  );
}
