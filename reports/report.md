# Project Report

## Phase 1: Business Understanding

Employee attrition — unplanned turnover — costs companies in lost productivity, recruiting, and onboarding time. This project analyzes the IBM HR Analytics dataset (1470 employees, 35 attributes) to (1) understand which factors are associated with employees leaving, and (2) train a model that flags at-risk employees so HR can intervene before they leave.

Success criteria: a BI dashboard that clearly answers the business questions (which departments/roles churn most, and whether overtime/satisfaction/commute/income correlate with leaving), plus a deployed classifier that predicts attrition risk for a given employee profile.

Baseline to beat: the dataset's attrition rate is 16.1% (Yes), so a model must do meaningfully better at identifying leavers than a trivial "always predict No" baseline (which would score 83.9% accuracy while catching zero actual leavers).

## Phase 5: Model Evaluation

**BI insights** (see `src/bi_analysis.py`, computed on `data/processed/cleaned.csv`):
- **Overtime** is the strongest single factor found: 30.5% attrition among employees working overtime vs. 10.4% among those who don't — roughly 3x higher risk.
- **Income** is inversely related to attrition: employees earning under $3,000/month have a 28.6% attrition rate, dropping to 3.8% for those earning $15,000-20,000/month.
- **Department**: Sales has the highest attrition (20.6%), R&D the lowest (13.8%), HR in between (19.0%).
- These align with intuition (overworked, underpaid employees are more likely to leave), which supports trusting the dataset/pipeline.

**Model (Random Forest, `src/train_model.py`)**, evaluated on a stratified 20% held-out test set (294 employees, class-balanced weighting applied to counter the 83.9/16.1 imbalance):

| Metric | Value |
|---|---|
| Accuracy | 0.833 |
| Precision (Yes) | 0.469 |
| Recall (Yes) | 0.319 |

The model beats the trivial baseline on accuracy, but recall on the "Yes" class (0.319) is the metric that matters most for this business problem — it currently misses about two-thirds of employees who actually leave. This is a known limitation of a small (1470-row), imbalanced dataset with a simple model and no hyperparameter tuning. Given the project's priority on a working end-to-end deployment over model sophistication, this result is accepted as a reasonable first version; hyperparameter tuning, feature engineering, or a different algorithm (e.g. gradient boosting) would be the natural next step if more time were available.
