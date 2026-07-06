# Mission

Employee attrition prediction and BI dashboard project.

## Structure

- `data/raw` — original Kaggle CSV, untouched
- `data/processed` — cleaned CSV after Phase 3
- `notebooks/exploration.ipynb` — data exploration + cleaning
- `src/data_prep.py` — cleaning/encoding functions
- `src/train_model.py` — trains and saves the model
- `src/bi_analysis.py` — aggregations + chart functions
- `models/attrition_model.pkl` — saved trained model
- `app/streamlit_app.py` — deployed dashboard + prediction app
- `reports/report.md` — business understanding + evaluation write-up

## Setup

```
pip install -r requirements.txt
```
