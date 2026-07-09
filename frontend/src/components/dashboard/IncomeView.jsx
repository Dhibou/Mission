import { toEntries } from "../../hooks/useBiData";
import BarChart from "../BarChart";
import DashboardShell from "./DashboardShell";

export default function IncomeView({ bi }) {
  return (
    <DashboardShell bi={bi}>
      <div className="chart-card">
        <h3>Attrition by income bracket</h3>
        <BarChart data={toEntries(bi.byIncome)} color="var(--series-2)" />
      </div>
    </DashboardShell>
  );
}
