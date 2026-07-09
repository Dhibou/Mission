import { useState } from "react";
import { getNavTree } from "../navConfig";
import { IconBriefcase, IconChevron, IconLogout } from "./Icons";

function initials(name) {
  return name
    .split(/[_\s]/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join("");
}

export default function Sidebar({ role, activeKey, onNavigate, session, onLogout }) {
  const tree = getNavTree(role);
  const [expanded, setExpanded] = useState(true);

  return (
    <aside className="app-sidebar">
      <div className="brand">
        <span className="brand-mark">
          <IconBriefcase width={20} height={20} />
        </span>
        <div>
          <div className="brand-title">Attrition</div>
          <div className="brand-subtitle">HR Analytics</div>
        </div>
      </div>

      <nav className="side-nav">
        {tree.map((node) => {
          if (node.type === "item") {
            const Icon = node.icon;
            return (
              <button
                key={node.key}
                className={`side-nav-item ${activeKey === node.key ? "active" : ""}`}
                onClick={() => onNavigate(node.key)}
              >
                <Icon width={18} height={18} />
                <span>{node.label}</span>
              </button>
            );
          }

          // Collapsible "Dashboard" parent
          const Icon = node.icon;
          const childActive = node.children.some((c) => c.key === activeKey);
          const isActive = activeKey === node.key;

          return (
            <div key={node.key} className="side-nav-parent-group">
              <button
                className={`side-nav-item side-nav-parent ${isActive ? "active" : ""}`}
                onClick={() => {
                  onNavigate(node.key);
                  setExpanded(true);
                }}
              >
                <Icon width={18} height={18} />
                <span>{node.label}</span>
                <span
                  className="chevron-btn"
                  role="button"
                  tabIndex={0}
                  onClick={(e) => {
                    e.stopPropagation();
                    setExpanded((x) => !x);
                  }}
                >
                  <IconChevron width={14} height={14} className={`chevron ${expanded ? "chevron-open" : ""}`} />
                </span>
              </button>

              {expanded && (
                <div className={`side-nav-children ${childActive || isActive ? "in-active-branch" : ""}`}>
                  {node.children.map((child) => {
                    const ChildIcon = child.icon;
                    return (
                      <button
                        key={child.key}
                        className={`side-nav-item side-nav-child ${activeKey === child.key ? "active" : ""}`}
                        onClick={() => onNavigate(child.key)}
                      >
                        <ChildIcon width={16} height={16} />
                        <span>{child.label}</span>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </nav>

      <div className="sidebar-spacer" />

      <div className="user-card">
        <div className="avatar">{initials(session.username)}</div>
        <div className="user-card-info">
          <div className="user-card-name">{session.username}</div>
          <div className="user-card-role">{session.role}</div>
        </div>
        <button className="icon-btn" onClick={onLogout} title="Log out" aria-label="Log out">
          <IconLogout width={17} height={17} />
        </button>
      </div>
    </aside>
  );
}
