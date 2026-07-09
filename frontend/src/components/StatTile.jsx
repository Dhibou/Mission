export default function StatTile({ label, value, hint, icon: Icon, color = "var(--series-1)" }) {
  return (
    <div className="stat-tile">
      {Icon && (
        <div className="stat-icon" style={{ background: `color-mix(in srgb, ${color} 16%, transparent)`, color }}>
          <Icon width={18} height={18} />
        </div>
      )}
      <div>
        <div className="stat-label">{label}</div>
        <div className="stat-value">{value}</div>
        {hint && <div className="stat-hint muted">{hint}</div>}
      </div>
    </div>
  );
}
