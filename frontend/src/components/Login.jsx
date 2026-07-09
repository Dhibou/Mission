import { useState } from "react";
import { USERS } from "../constants";
import { IconBriefcase, IconCheck, IconChart, IconDashboard, IconShield, IconTarget } from "./Icons";

const HIGHLIGHTS = [
  { icon: IconDashboard, text: "Explore attrition trends across department, income and tenure" },
  { icon: IconTarget, text: "Score any employee profile for attrition risk in real time" },
  { icon: IconCheck, text: "Role-based views for HR, Analysts and Admins" },
];

const ROLE_ICON = {
  "HR Manager": IconBriefcase,
  "Data Analyst": IconChart,
  Admin: IconShield,
};

const QUICK_ACCOUNTS = Object.entries(USERS).map(([username, { role }]) => ({ username, role }));

export default function Login({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  function attemptLogin(user, pass) {
    const match = USERS[user];
    if (match && match.password === pass) {
      onLogin({ username: user, role: match.role });
      return true;
    }
    return false;
  }

  function handleSubmit(e) {
    e.preventDefault();
    if (!attemptLogin(username, password)) {
      setError("Invalid username or password.");
    }
  }

  function handleQuickLogin(user) {
    setError("");
    attemptLogin(user, USERS[user].password);
  }

  return (
    <div className="login-screen">
      <div className="login-panel">
        <div className="login-panel-brand">
          <span className="brand-mark on-dark">
            <IconBriefcase width={22} height={22} />
          </span>
          <span className="login-panel-name">Attrition Intelligence</span>
        </div>

        <h2 className="login-panel-headline">
          Know who's at risk before you lose them.
        </h2>

        <ul className="login-highlights">
          {HIGHLIGHTS.map(({ icon: Icon, text }) => (
            <li key={text}>
              <Icon width={18} height={18} />
              <span>{text}</span>
            </li>
          ))}
        </ul>

        <div className="login-panel-stat">
          <div className="login-panel-stat-value">1,470</div>
          <div className="login-panel-stat-label">employees analyzed · 16.1% attrition rate</div>
        </div>
      </div>

      <div className="login-form-side">
        <div className="login-card">
          <h1>Sign in</h1>
          <p className="muted">Choose an account, or sign in manually below</p>

          <div className="quick-accounts">
            {QUICK_ACCOUNTS.map(({ username: u, role }) => {
              const Icon = ROLE_ICON[role] || IconBriefcase;
              return (
                <button key={u} type="button" className="quick-account-card" onClick={() => handleQuickLogin(u)}>
                  <span className="quick-account-icon">
                    <Icon width={18} height={18} />
                  </span>
                  <span className="quick-account-info">
                    <span className="quick-account-role">{role}</span>
                    <span className="quick-account-user">{u}</span>
                  </span>
                </button>
              );
            })}
          </div>

          <div className="login-divider">
            <span>or sign in manually</span>
          </div>

          <form onSubmit={handleSubmit}>
            <label>
              Username
              <input value={username} onChange={(e) => setUsername(e.target.value)} />
            </label>
            <label>
              Password
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
            </label>
            {error && <p className="error-text">{error}</p>}
            <button type="submit" className="btn-primary btn-block">Log in</button>
          </form>
        </div>
      </div>
    </div>
  );
}
