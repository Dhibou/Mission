import { toEntries } from "../../hooks/useBiData";
import BarChart from "../BarChart";
import DashboardShell from "./DashboardShell";

export default function DepartmentView({ bi }) {
  return (
    <DashboardShell bi={bi}>
      <div className="chart-card">
        <h3>Attrition by department</h3>
        <BarChart data={toEntries(bi.byDept)} color="var(--series-1)" />
      </div>
    </DashboardShell>
  );
}
