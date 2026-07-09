import { useState } from "react";
import Login from "./components/Login";
import Sidebar from "./components/Sidebar";
import PredictForm from "./components/PredictForm";
import ModelMetrics from "./components/ModelMetrics";
import RiskLeaderboard from "./components/RiskLeaderboard";
import Overview from "./components/dashboard/Overview";
import DepartmentView from "./components/dashboard/DepartmentView";
import IncomeView from "./components/dashboard/IncomeView";
import OvertimeView from "./components/dashboard/OvertimeView";
import SatisfactionView from "./components/dashboard/SatisfactionView";
import CorrelationView from "./components/dashboard/CorrelationView";
import { useBiData } from "./hooks/useBiData";
import { getAllNavItems } from "./navConfig";

const DASHBOARD_PAGES = {
  overview: Overview,
  department: DepartmentView,
  income: IncomeView,
  overtime: OvertimeView,
  satisfaction: SatisfactionView,
  correlation: CorrelationView,
};

export default function App() {
  const [session, setSession] = useState(() => {
    const saved = sessionStorage.getItem("session");
    return saved ? JSON.parse(saved) : null;
  });
  const [activeKey, setActiveKey] = useState("overview");

  const showFilters = session ? session.role === "Data Analyst" || session.role === "Admin" : false;
  const bi = useBiData({ showFilters, needsCorrelation: showFilters });

  function handleLogin(newSession) {
    sessionStorage.setItem("session", JSON.stringify(newSession));
    setSession(newSession);
    setActiveKey("overview");
  }

  function handleLogout() {
    sessionStorage.removeItem("session");
    setSession(null);
  }

  if (!session) {
    return <Login onLogin={handleLogin} />;
  }

  const navItems = getAllNavItems(session.role);
  const activeItem = navItems.find((i) => i.key === activeKey) || navItems[0];
  const DashboardPage = DASHBOARD_PAGES[activeItem.key];

  return (
    <div className="app-shell">
      <Sidebar
        role={session.role}
        activeKey={activeItem.key}
        onNavigate={setActiveKey}
        session={session}
        onLogout={handleLogout}
      />

      <div className="app-content">
        <header className="page-header">
          <h1>{activeItem.label}</h1>
          <p className="muted">{activeItem.subtitle}</p>
        </header>

        <main className="app-main">
          {DashboardPage && <DashboardPage bi={bi} />}
          {activeItem.key === "predict" && <PredictForm />}
          {activeItem.key === "leaderboard" && <RiskLeaderboard />}
          {activeItem.key === "metrics" && <ModelMetrics />}
        </main>
      </div>
    </div>
  );
}
