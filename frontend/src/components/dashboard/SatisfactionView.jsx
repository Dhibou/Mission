import { toEntries } from "../../hooks/useBiData";
import BarChart from "../BarChart";
import DashboardShell from "./DashboardShell";

export default function SatisfactionView({ bi }) {
  return (
    <DashboardShell bi={bi}>
      <div className="chart-card">
        <h3>Attrition by job satisfaction (1=low, 4=high)</h3>
        <BarChart data={toEntries(bi.byJobSat)} color="var(--series-5)" />
      </div>
    </DashboardShell>
  );
}
