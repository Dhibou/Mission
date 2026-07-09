function fillPct(value, min, max) {
  return `${((value - min) / (max - min)) * 100}%`;
}

export default function FiltersPanel({ bi }) {
  const { allDepartments, departments, toggleDepartment, ageBounds, ageRange, setAgeRange } = bi;

  return (
    <aside className="filters-panel">
      <h3>Filters</h3>
      <div className="filter-group">
        <label className="filter-label">Department</label>
        {allDepartments.map((dept) => (
          <label key={dept} className="checkbox-row">
            <input type="checkbox" checked={departments.includes(dept)} onChange={() => toggleDepartment(dept)} />
            {dept}
          </label>
        ))}
      </div>
      <div className="filter-group">
        <label className="filter-label">
          Age range: {ageRange[0]}–{ageRange[1]}
        </label>
        <input
          type="range"
          min={ageBounds.min}
          max={ageBounds.max}
          value={ageRange[0]}
          onChange={(e) => setAgeRange([Number(e.target.value), ageRange[1]])}
          style={{ "--fill": fillPct(ageRange[0], ageBounds.min, ageBounds.max) }}
        />
        <input
          type="range"
          min={ageBounds.min}
          max={ageBounds.max}
          value={ageRange[1]}
          onChange={(e) => setAgeRange([ageRange[0], Number(e.target.value)])}
          style={{ "--fill": fillPct(ageRange[1], ageBounds.min, ageBounds.max) }}
        />
      </div>
    </aside>
  );
}
