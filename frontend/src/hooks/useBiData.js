import { useEffect, useState } from "react";
import { api } from "../api";

export function toEntries(obj) {
  return Object.entries(obj || {}).map(([label, value]) => ({ label, value }));
}

export function topEntry(obj) {
  const entries = toEntries(obj);
  if (entries.length === 0) return null;
  return entries.reduce((a, b) => (b.value > a.value ? b : a));
}

/** Shared data-fetching + filter state for every BI dashboard page. */
export function useBiData({ showFilters, needsCorrelation }) {
  const [allDepartments, setAllDepartments] = useState([]);
  const [ageBounds, setAgeBounds] = useState({ min: 18, max: 65 });
  const [departments, setDepartments] = useState([]);
  const [ageRange, setAgeRange] = useState([18, 65]);

  const [rate, setRate] = useState(null);
  const [byDept, setByDept] = useState(null);
  const [byOvertime, setByOvertime] = useState(null);
  const [byIncome, setByIncome] = useState(null);
  const [byJobSat, setByJobSat] = useState(null);
  const [correlation, setCorrelation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errored, setErrored] = useState(false);

  useEffect(() => {
    api.departments().then((d) => {
      setAllDepartments(d);
      setDepartments(d);
    });
    api.ageRange().then((r) => {
      setAgeBounds(r);
      setAgeRange([r.min, r.max]);
    });
  }, []);

  useEffect(() => {
    if (departments.length === 0) return;
    const filters = { department: departments, age_min: ageRange[0], age_max: ageRange[1] };
    setLoading(true);
    setErrored(false);
    Promise.all([
      api.attritionRate(filters),
      api.byDepartment(filters),
      api.byOvertime(filters),
      api.byIncome(filters),
      api.byJobSatisfaction(filters),
      needsCorrelation ? api.correlation(filters) : Promise.resolve(null),
    ])
      .then(([rateRes, deptRes, otRes, incomeRes, jsRes, corrRes]) => {
        setRate(rateRes);
        setByDept(deptRes);
        setByOvertime(otRes);
        setByIncome(incomeRes);
        setByJobSat(jsRes);
        setCorrelation(corrRes);
      })
      .catch(() => setErrored(true))
      .finally(() => setLoading(false));
  }, [departments, ageRange, needsCorrelation]);

  function toggleDepartment(dept) {
    setDepartments((prev) => (prev.includes(dept) ? prev.filter((d) => d !== dept) : [...prev, dept]));
  }

  return {
    allDepartments,
    ageBounds,
    departments,
    ageRange,
    setAgeRange,
    toggleDepartment,
    rate,
    byDept,
    byOvertime,
    byIncome,
    byJobSat,
    correlation,
    loading,
    errored,
    showFilters,
  };
}
