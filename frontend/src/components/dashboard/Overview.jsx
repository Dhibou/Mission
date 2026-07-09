import { toEntries, topEntry } from "../../hooks/useBiData";
import StatTile from "../StatTile";
import DashboardShell from "./DashboardShell";
import { IconBriefcase, IconClock, IconLightbulb, IconUsers } from "../Icons";

export default function Overview({ bi }) {
  const topDept = topEntry(bi.byDept);
  const overtimeMultiplier =
    bi.byOvertime && bi.byOvertime.No > 0 ? (bi.byOvertime.Yes / bi.byOvertime.No).toFixed(1) : null;
  const lowestSatisfaction = bi.byJobSat ? topEntry(bi.byJobSat) : null;

  return (
    <DashboardShell bi={bi}>
      <div className="chart-grid stat-row">
        <StatTile
          icon={IconUsers}
          color="var(--series-1)"
          label="Attrition rate"
          value={bi.rate ? `${(bi.rate.attrition_rate * 100).toFixed(1)}%` : "—"}
          hint={bi.rate ? `${bi.rate.n_employees} employees in view` : ""}
        />
        {topDept && (
          <StatTile
            icon={IconBriefcase}
            color="var(--series-6)"
            label="Highest-risk department"
            value={topDept.label}
            hint={`${(topDept.value * 100).toFixed(1)}% attrition`}
          />
        )}
        {overtimeMultiplier && (
          <StatTile
            icon={IconClock}
            color="var(--series-8)"
            label="Overtime risk multiplier"
            value={`${overtimeMultiplier}×`}
            hint="vs. employees without overtime"
          />
        )}
      </div>

      {overtimeMultiplier && (
        <div className="insight-callout">
          <IconLightbulb width={20} height={20} />
          <span>
            Employees working overtime are <strong>{overtimeMultiplier}× more likely</strong> to leave
            than those who aren't ({(bi.byOvertime.Yes * 100).toFixed(1)}% vs.{" "}
            {(bi.byOvertime.No * 100).toFixed(1)}%). Overtime load is worth a closer look for retention
            planning.
          </span>
        </div>
      )}

      {lowestSatisfaction && (
        <div className="insight-callout">
          <IconLightbulb width={20} height={20} />
          <span>
            Job satisfaction level <strong>{lowestSatisfaction.label}</strong> (the lowest band) has the
            highest attrition at <strong>{(lowestSatisfaction.value * 100).toFixed(1)}%</strong> — use the
            "By Satisfaction" dashboard for the full breakdown.
          </span>
        </div>
      )}

      <div className="chart-card">
        <h3>Quick summary</h3>
        <p className="muted">
          {bi.rate?.n_employees} employees currently in view across {toEntries(bi.byDept).length}{" "}
          department(s). Use the dashboards on the left for a breakdown by department, income, overtime
          and job satisfaction, or jump to Predict Attrition to score an individual profile.
        </p>
      </div>
    </DashboardShell>
  );
}
