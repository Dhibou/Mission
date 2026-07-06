# Dev Process Log

Running log of what was done at each step of building this project, in order. One entry per action taken.

## 2026-07-06

- **Setup check**: Confirmed repo skeleton already in place (src/, app/, notebooks/, reports/, models/ with stub code) and `data/raw/dataset.csv` present (Kaggle IBM HR Attrition CSV).
- **Plan agreed**: Working phase-by-phase through CRISP-DM (Phases 2-6 remaining). User writes the code; guidance + review provided per phase. Deadline: within a few days, so each phase targets "working" before "polished."
- **Phase 2 (Data Understanding)**: Environment set up (`py -m pip install -r requirements.txt`, Jupyter kernel selected in VS Code). Ran exploration checks on `data/raw/dataset.csv`:
  - Shape: 1470 rows x 35 columns, 0 missing values.
  - Target balance: `Attrition` is 83.9% No / 16.1% Yes — confirmed class imbalance, so training must use `class_weight="balanced"` and evaluation must look at recall/precision on the "Yes" class, not just accuracy.
  - Constant columns (nunique = 1, no predictive value): `EmployeeCount`, `Over18`, `StandardHours` — to be dropped in Phase 3.
  - `EmployeeNumber` is a unique ID per row (nunique = 1470) — also to be dropped in Phase 3, it's an identifier, not a feature.
  - Noted `pandas==3.0.3` got installed (latest on PyPI). It types string columns as `str` dtype instead of the old `object` dtype — anything using `select_dtypes(include="object")` would silently miss them.
- **Phase 3 (Data Preparation)**: Updated `src/data_prep.py`:
  - `clean_data` now drops `EmployeeCount`, `Over18`, `StandardHours` (constant) and `EmployeeNumber` (ID) in addition to duplicates/nulls.
  - Added `encode_target()` to map `Attrition` Yes/No -> 1/0 explicitly, run *before* one-hot encoding so the target isn't accidentally one-hot encoded into `Attrition_Yes`.
  - Categorical column detection uses `select_dtypes(exclude="number")` instead of `include="object"`, since pandas 3.0 no longer types strings as `object`.
  - Ran `py src/data_prep.py` — verified `data/processed/cleaned.csv`: 1470 rows x 45 columns (24 int64 + 21 bool from one-hot), `Attrition` correctly 0/1 with 1233/237 split matching the original 83.9%/16.1% ratio.
- **Phase 4 (Modeling / IA)**: Updated `src/train_model.py`:
  - `RandomForestClassifier(class_weight="balanced")` to counter the class imbalance found in Phase 2.
  - `train_test_split(..., stratify=y)` so the 80/20 split keeps the same Yes/No ratio in both sets.
  - Added `evaluate()` (accuracy, precision, recall, confusion matrix, full classification report), since the stub trained a model but never reported anything.
  - Ran `py src/train_model.py` — results: accuracy 0.833, precision 0.469, recall 0.319 on the "Yes" (attrition) class. Model is noticeably weaker at catching actual leavers than at overall accuracy (expected, given imbalance and a small dataset) — this is worth stating plainly in `reports/report.md` rather than hiding behind the accuracy number. Saved to `models/attrition_model.pkl`.
- **Design fix — split processed data in two**: `bi_analysis.py`'s functions need readable columns (`Department`, `OverTime`, `Attrition` as Yes/No), but the one-hot-encoded CSV built for modeling doesn't have those anymore. Changed `src/data_prep.py` to output two files instead of one:
  - `data/processed/cleaned.csv` — cleaned but human-readable (BI input).
  - `data/processed/encoded.csv` — target mapped to 0/1 + one-hot encoded (ML input). Updated `src/train_model.py` to read this file instead of `cleaned.csv`.
- **Phase 4 (Modeling / BI)**: Extended `src/bi_analysis.py` with the remaining questions from the business brief: `attrition_by_income_bracket`, `attrition_by_overtime`, `attrition_by_job_satisfaction`, `attrition_by_distance`, and `numeric_correlation_matrix` (for a heatmap). Smoke-tested against `cleaned.csv`:
  - OverTime: 30.5% attrition when working overtime vs. 10.4% when not — nearly a 3x difference.
  - Income: lowest bracket (<3000/mo) has 28.6% attrition vs. 3.8% in the highest bracket (15-20k/mo) — clear inverse relationship.
  - Department: Sales highest at 20.6%, R&D lowest at 13.8%.
- **Phase 6 (Deployment)**: Built out `app/streamlit_app.py`:
  - Two tabs: "BI Dashboard" (uses `bi_analysis.py` functions + a seaborn correlation heatmap) and "Predict Attrition" (a 15-field form -> live prediction).
  - Prediction form only asks for the 15 most relevant fields; the ~29 features it doesn't ask about default to the training data's median (`load_median_row()`), not zero, since 0 is out-of-distribution for 1-4 satisfaction scales.
  - Model's own `feature_names_in_` is used to build the one-hot encoded input row, instead of hardcoding column order — avoids drift if `data_prep.py` changes.
  - **Verified end-to-end** by installing Playwright + Chromium and driving the running app in a real headless browser (no project run-skill existed yet for this repo, so this was a one-off setup): BI Dashboard renders all 5 charts with zero console errors; Predict form submission returns a correct result ("Likely to stay — 9.0%"), matching a direct Python test of the same input (`model.predict_proba` gave 0.09).
  - **Gotcha hit during verification**: clicking the submit button via a `button:has-text('Predict')` selector silently failed/no-opped (the app just kept re-rendering, never showing a result) even though the same click via `get_by_role("button", name="Predict", exact=True)` worked — likely because that fuzzy selector's match was ambiguous against the "Predict Attrition" tab button, which also contains the substring "Predict". Worth remembering if writing E2E tests against this app later.
  - **Also noted**: every widget interaction reruns the *entire* script (both tabs, not just the active one) — the BI tab's uncached matplotlib/seaborn heatmap regenerates on every rerun, so a full form-submit-to-result cycle took ~8s locally. Not a bug, just a real latency cost worth knowing about; caching the heatmap figure would be the fix if this needs to feel snappier.
- **Phase 5 (Evaluation)**: Filled in `reports/report.md` — Business Understanding (problem, success criteria, baseline to beat) and Model Evaluation (BI insights + model metrics table, with an honest note that recall on the "Yes" class, 0.319, is the real bottleneck and why that's an acceptable tradeoff given the deadline).
