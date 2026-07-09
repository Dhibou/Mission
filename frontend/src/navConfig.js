import {
  IconBriefcase,
  IconChart,
  IconClock,
  IconDashboard,
  IconGrid,
  IconShield,
  IconSmile,
  IconTarget,
  IconTrendUp,
} from "./components/Icons";

const DASHBOARD_CHILDREN = [
  { key: "department", label: "Department", icon: IconBriefcase, subtitle: "Which departments lose the most people." },
  { key: "income", label: "Income", icon: IconChart, subtitle: "How pay relates to attrition." },
  { key: "overtime", label: "Overtime", icon: IconClock, subtitle: "The overtime effect on attrition." },
  { key: "satisfaction", label: "Satisfaction", icon: IconSmile, subtitle: "Job satisfaction vs. attrition." },
];

const CORRELATION_ITEM = {
  key: "correlation",
  label: "Correlation",
  icon: IconGrid,
  subtitle: "How numeric features relate to each other.",
};

const PREDICT_ITEM = {
  key: "predict",
  label: "Predict Attrition",
  icon: IconTarget,
  subtitle: "Score an individual employee's attrition risk.",
};

const LEADERBOARD_ITEM = {
  key: "leaderboard",
  label: "Risk Leaderboard",
  icon: IconTrendUp,
  subtitle: "The current employees the model is most worried about.",
};

const METRICS_ITEM = {
  key: "metrics",
  label: "Model Metrics",
  icon: IconShield,
  subtitle: "How the underlying model performs on held-out data.",
};

/**
 * Returns a tree: a "Dashboard" parent (itself a page: the Overview) with
 * Department/Income/Overtime/Satisfaction(/Correlation) nested under it,
 * plus any flat top-level items (Predict Attrition, Model Metrics).
 */
export function getNavTree(role) {
  const showFilters = role === "Data Analyst" || role === "Admin";
  const children = showFilters ? [...DASHBOARD_CHILDREN, CORRELATION_ITEM] : DASHBOARD_CHILDREN;

  const tree = [
    {
      type: "parent",
      key: "overview",
      label: "Dashboard",
      icon: IconDashboard,
      subtitle: "The key numbers, at a glance.",
      children,
    },
  ];

  if (role === "HR Manager" || role === "Admin") {
    tree.push({ type: "item", ...PREDICT_ITEM });
    tree.push({ type: "item", ...LEADERBOARD_ITEM });
  }
  if (role === "Admin") tree.push({ type: "item", ...METRICS_ITEM });

  return tree;
}

export function getAllNavItems(role) {
  return getNavTree(role).flatMap((node) => (node.type === "parent" ? [node, ...node.children] : [node]));
}
