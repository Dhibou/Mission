# Project Report

## Phase 1: Business Understanding

Employee attrition — unplanned turnover — costs companies in lost productivity, recruiting, and onboarding time. This project analyzes the IBM HR Analytics dataset (1470 employees, 35 attributes) to (1) understand which factors are associated with employees leaving, and (2) train a model that flags at-risk employees so HR can intervene before they leave.

Success criteria: a BI dashboard that clearly answers the business questions (which departments/roles churn most, and whether overtime/satisfaction/commute/income correlate with leaving), plus a deployed classifier that predicts attrition risk for a given employee profile.

Baseline to beat: the dataset's attrition rate is 16.1% (Yes), so a model must do meaningfully better at identifying leavers than a trivial "always predict No" baseline (which would score 83.9% accuracy while catching zero actual leavers).

## Phase 2: Data Exploration

Full checks on `data/raw/dataset.csv` (1470 rows, 35 columns), beyond the shape/target-balance/
constant-columns findings already used in Phase 3 cleaning:
- **Columns & types**: 26 numeric (`int64`), 9 categorical (`string`) — see `notebooks/exploration.ipynb`.
- **Primary key**: `EmployeeNumber` is a unique identifier (1470 distinct values for 1470 rows) — dropped
  before modeling since it's an ID, not a feature, but it's the natural primary key of the source data.
- **Relations**: not applicable — the source is a single flat CSV, not several tables to join.
- **Nulls**: 0 missing values across all columns.
- **Duplicates**: 0 fully-duplicate rows (`df.duplicated().sum() == 0`).
- **Outliers**: checked numeric columns via the IQR rule. `DistanceFromHome` has none. `MonthlyIncome`
  (114 rows), `YearsAtCompany` (104), `TotalWorkingYears` (63), and `NumCompaniesWorked` (52) all flag
  outliers on the high side — expected for income/tenure data (right-skewed, a few senior/high-earning
  employees stretch the tail), not data-entry errors. Kept as-is rather than removed or capped: trimming
  them would specifically remove the profiles (long-tenured, high earners) that matter for an attrition
  model to see, and Random Forest / Gradient Boosting aren't sensitive to outliers in numeric features
  the way a distance-based or linear model would be.

## Phase 4 (BI): Data Warehouse

An ETL pipeline (`src/build_warehouse.py`) builds a star-schema data warehouse from
`data/processed/cleaned.csv`, structured as three explicit stages:
- **Extract** — reads the Phase 3 cleaned CSV, assigns each employee a surrogate `EmployeeKey`.
- **Transform** — splits it into `FactAttrition` (grain: one row per employee) plus six dimension
  tables for the low-cardinality categorical attributes analysts slice by — `DimDepartment`,
  `DimJobRole`, `DimEducationField`, `DimMaritalStatus`, `DimGender`, `DimBusinessTravel`. `OverTime`
  and `Attrition` stay directly on the fact table as degenerate dimensions (binary flags, not worth
  their own table), alongside an `AttritionFlag` (0/1) column so BI tools can compute a rate with a
  plain `AVERAGE()`.
- **Load** — writes a `StagingEmployee` table (the extracted data, flat, pre-transform, sharing
  `EmployeeKey` with `FactAttrition` for traceability) plus the full star schema into the warehouse.

The warehouse database is **PostgreSQL** (`attrition_dw`, run locally), with a flat CSV copy of every
table also written to `data/warehouse/csv/` as a convenient backup/Excel-openable format. This is now
the input for the project's BI tool (Power BI, connected via its native PostgreSQL connector — see
`reports/powerbi_guide.md`), replacing the bar charts that used to live in the Streamlit app's "BI
Dashboard" tab.

## Phase 5: Model Evaluation

**BI insights** (see `src/bi_analysis.py`, computed on `data/processed/cleaned.csv`):
- **Overtime** is the strongest single factor found: 30.5% attrition among employees working overtime vs. 10.4% among those who don't — roughly 3x higher risk.
- **Income** is inversely related to attrition: employees earning under $3,000/month have a 28.6% attrition rate, dropping to 3.8% for those earning $15,000-20,000/month.
- **Department**: Sales has the highest attrition (20.6%), R&D the lowest (13.8%), HR in between (19.0%).
- These align with intuition (overworked, underpaid employees are more likely to leave), which supports trusting the dataset/pipeline. The same three findings are reproducible directly from the data warehouse (see the SQL join example and Power BI visuals in `reports/powerbi_guide.md`).

**Preparation**: features are one-hot encoded (`src/data_prep.py`) and every numeric column is
standardized (zero mean, unit variance) with a `StandardScaler` fit on the training split only, then
applied to both splits and exported to `models/scaler.pkl`. Scaling makes no difference to Random
Forest's or Gradient Boosting's actual decisions — both are tree ensembles that split on per-feature
thresholds, and a monotonic transform like `StandardScaler` can't change which threshold is best; it's
included because it's a required step for the pipeline (and what a distance-based or linear model on
this same warehouse would actually need). In practice, floating-point rounding from the transform
nudges a small number of split tie-breaks in a 100-tree Random Forest, which is why its numbers below
moved slightly from an earlier unscaled run — not a meaningful behavior change.

**Two models compared (`src/train_model.py`)**, both evaluated on the same stratified 20% held-out test set (294 employees), both given the same class-imbalance handling (`class_weight="balanced"` for Random Forest; equivalent `sample_weight` for Gradient Boosting, which has no `class_weight` option):

| Metric | Random Forest | Gradient Boosting |
|---|---|---|
| Accuracy | 0.837 | 0.806 |
| Precision (Yes) | 0.485 | 0.407 |
| Recall (Yes) | 0.340 | **0.468** |
| F1 (Yes) | 0.400 | **0.436** |

**Gradient Boosting is the deployed model** — it trades a little accuracy and precision for
meaningfully higher recall on the "Yes" class (0.468 vs 0.340), which is the metric that matters
most for this business problem: catching employees who are actually going to leave, even at the
cost of a few more false alarms. Random Forest still misses roughly two-thirds of actual leavers;
Gradient Boosting misses about half. `train_model.py` selects automatically by recall (tie-break
accuracy) and saves both models (`models/attrition_model_random_forest.pkl`,
`models/attrition_model_gradient_boosting.pkl`) plus a comparison `models/metrics.json`, so the
choice is reproducible and visible in the app's "Model Metrics" tab rather than hardcoded.

This is still a known limitation of a small (1470-row), imbalanced dataset with no hyperparameter
tuning — both models' recall has real room to improve. Given the project's priority on a working
end-to-end deployment over model sophistication, this result is accepted as a reasonable version;
hyperparameter tuning or feature engineering would be the natural next step if more time were available.
