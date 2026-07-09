import { toEntries } from "../../hooks/useBiData";
import BarChart from "../BarChart";
import DashboardShell from "./DashboardShell";

export default function OvertimeView({ bi }) {
  const multiplier =
    bi.byOvertime && bi.byOvertime.No > 0 ? (bi.byOvertime.Yes / bi.byOvertime.No).toFixed(1) : null;

  return (
    <DashboardShell bi={bi}>
      <div className="chart-card">
        <h3>Attrition by overtime</h3>
        <BarChart data={toEntries(bi.byOvertime)} color="var(--series-3)" />
      </div>
      {multiplier && (
        <p className="muted">
          Employees working overtime leave at {multiplier}× the rate of those who don't.
        </p>
      )}
    </DashboardShell>
  );
}
