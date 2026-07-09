# Power BI Guide

BI exploration for this project now lives in Power BI, connected to the star-schema
data warehouse built by `src/build_warehouse.py`. This guide covers installing Power BI
Desktop, connecting to the warehouse, building the model, the visuals to build, and
publishing the finished report to Power BI on the web (app.powerbi.com).

## 1. Install Power BI Desktop

Power BI Desktop is free. Install it either from the Microsoft Store ("Power BI Desktop")
or from https://powerbi.microsoft.com/desktop/ — either is fine, the Store version
auto-updates.

## 2. Connect to the data warehouse

The warehouse lives in **PostgreSQL** (built by `py src/build_warehouse.py`), database
`attrition_dw`, running locally on the default port. Power BI Desktop has a **native
PostgreSQL connector** — no ODBC driver needed:

1. Home → Get Data → **PostgreSQL database**.
2. Server: `localhost:5432`. Database: `attrition_dw`.
3. Data Connectivity mode: **Import** (not DirectQuery — this dataset is small and
   static, Import is simpler and faster for the visuals below).
4. Credentials: Database, username `postgres`, password `postgres` (the local defaults
   this project's warehouse was set up with — if yours differ, use your own).
5. In the Navigator, select the 7 star-schema tables: `FactAttrition`, `DimDepartment`,
   `DimJobRole`, `DimEducationField`, `DimMaritalStatus`, `DimGender`, `DimBusinessTravel`
   → Load.

There's an 8th table, `StagingEmployee` — the ETL's staging layer (the extracted data
before it was split into the star schema, one flat row per employee, same `EmployeeKey`
as `FactAttrition`). **Don't import it into the Power BI model** unless you specifically
want it for traceability back to the source row — it isn't part of the star schema and
relating it to `FactAttrition` would double-count every measure.

(A flat CSV copy of every table is also kept in `data/warehouse/csv/` as a convenient
backup/Excel-openable format, but PostgreSQL is the warehouse of record — connect Power
BI to that.)

## 3. Build the model (relationships)

Open Model view and connect each dimension to the fact table on its key column
(Power BI usually auto-detects these from the matching column names — verify each one):

| From | To | Cardinality |
|---|---|---|
| `FactAttrition[DepartmentKey]` | `DimDepartment[DepartmentKey]` | Many-to-one |
| `FactAttrition[JobRoleKey]` | `DimJobRole[JobRoleKey]` | Many-to-one |
| `FactAttrition[EducationFieldKey]` | `DimEducationField[EducationFieldKey]` | Many-to-one |
| `FactAttrition[MaritalStatusKey]` | `DimMaritalStatus[MaritalStatusKey]` | Many-to-one |
| `FactAttrition[GenderKey]` | `DimGender[GenderKey]` | Many-to-one |
| `FactAttrition[BusinessTravelKey]` | `DimBusinessTravel[BusinessTravelKey]` | Many-to-one |

Cross-filter direction: single (dimension filters fact), the Power BI default.

`OverTime` and `Attrition` stay directly on `FactAttrition` (no dimension table) — they're
binary flags, and `AttritionFlag` (0/1) is there specifically so `AVERAGE()` gives you a
rate directly.

## 4. Core DAX measures

Create these on `FactAttrition` (New Measure):

```
Attrition Rate = AVERAGE(FactAttrition[AttritionFlag])
Employee Count = COUNTROWS(FactAttrition)
Leavers = SUM(FactAttrition[AttritionFlag])
```

Format `Attrition Rate` as a percentage (Measure tools → Format → Percentage).

## 5. Suggested visuals (mirrors the findings in `reports/report.md`)

- **Card** — `Attrition Rate` and `Employee Count`, top of the page.
- **Bar chart** — `DimDepartment[Department]` (axis) × `Attrition Rate` (value). Should
  reproduce Sales 20.6%, HR 19.0%, R&D 13.8%.
- **Bar chart** — `FactAttrition[OverTime]` (axis) × `Attrition Rate`. Should reproduce
  ~30.5% (Yes) vs ~10.4% (No).
- **Bar chart** — `FactAttrition[JobSatisfaction]` (axis, 1-4) × `Attrition Rate`.
- **Bar chart** — `MonthlyIncome` bucketed by a Power BI group (right-click the field in
  the Fields pane → New group → bins of size 3000, to mirror the $3k/$6k/$10k/$15k/$20k
  bands already used in `src/bi_analysis.py`) × `Attrition Rate`.
- **Slicers** — `Department`, `Gender`, `MaritalStatus`, `OverTime`, and an `Age` range
  slicer, so the page filters the same way the old Streamlit "Data Analyst" filters did.
- **Table or matrix** — `JobRole` × `Attrition Rate` × `Employee Count`, sorted descending,
  to spot small-but-high-risk roles the department-level chart hides.

## 6. Save the file

Save the `.pbix` as `reports/powerbi/attrition_dashboard.pbix` so it stays with the rest
of the project's reporting artifacts.

## 7. Publish to Power BI web (app.powerbi.com)

Desktop and the web service aren't alternatives — Desktop is where you *build* the model
(relationships, DAX, visuals) since the web service can't do that against a local
CSV/SQLite file sitting on your disk; the web service is where you *view/share* the
finished report once it's built. The normal flow is Desktop → Publish:

1. In Power BI Desktop, with the file open: **Home → Publish**.
2. Sign in with the same Microsoft account you use for Power BI on the web.
3. Pick a workspace (your personal "My workspace" is fine for this project) → Publish.
4. Open https://app.powerbi.com — the report (and the dataset behind it) now shows up
   there, fully interactive, shareable by link.

One thing to know: the data itself doesn't "sync" automatically after publishing — the
web copy is a snapshot of what Desktop had loaded at publish time. If you rerun
`py src/build_warehouse.py` and get new numbers, you need to reload the data in Desktop
(Home → Refresh) and **Publish again** to push the update to the web. There's no gateway
needed for this (that's only for scheduled/automatic refresh against a database Power BI
can reach on its own) — a manual refresh + republish is the right amount of process for
a project snapshot like this one.
