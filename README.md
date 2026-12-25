# Automated Data Analysis & Visualization Platform

A dynamic Streamlit web application that lets users upload **any CSV or Excel dataset** and automatically
explore, clean, analyze, visualize, preprocess and export it, without changing the source code.

**Live demo:** [data-analysis-platform.streamlit.app](https://data-analysis-platform-6anphnkrpi8qvz3ohxkmpu.streamlit.app/)

GitHub: https://github.com/amaneysalheen68-dot/data-analysis-platform

Documentation: [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md) · Answers to the analysis questions: [docs/Questions_Answers.docx](docs/Questions_Answers.docx) · Screenshots: [docs/screenshots](docs/screenshots)

Built for the *Stack Overflow Developer Survey 2026* project, and tested on a second, unseen dataset
(`data/test_dataset/employees_messy.csv`).

## My role

Five-person university project. My commits built the integration layer the rest of the team's modules plug into:

| What | Files | Detail |
|---|---|---|
| Application shell | `app.py` | 598 lines: the whole Streamlit flow, upload, sheet selection, step navigation, session state, and the wiring between cleaning, analysis, preprocessing, charts and export |
| Tests | `tests/` | Five pytest files covering the app, filters, summaries and fixes |
| Documentation | `README.md`, `docs/` | Feature docs, architecture diagram, 16 UI screenshots, presentation and project report |
| Packaging | `requirements.txt`, `run_app.bat`, `run_app.ipynb`, `.gitignore`, `.streamlit/config.toml` | One-command local run, plus the app theme |

Teammates owned the analysis modules: data loading, cleaning, EDA and charts, preprocessing, reports, and the dashboard.

## Features

| Section | What it does |
|---|---|
| **Dashboard** | Rows, columns, missing %, duplicates and a data-quality score (before vs after cleaning), column-type chart, automatic insights |
| **Data Explorer** | Dimensions, column names and data types, first and last rows, numerical vs categorical columns, descriptive statistics |
| **Data Cleaning** | Text standardization, hidden missing values (`Unknown`, `N/A`), invalid values, type conversion (numeric, text, datetime, category), valid ranges, exact and near duplicates, IQR outliers, missing-value strategies per column |
| **Exploratory Analysis** | Mean, median, mode, std, min, max, skew; frequency distributions (including multi-select answers like `Python;SQL`); group-by and aggregation; Pearson/Spearman correlation; relationship between any two columns (correlation, group comparison, or Cramér's V) |
| **Visualization** | Interactive Plotly charts: Histogram, Bar, Pie, Box, Scatter (with trend line), Line, Correlation Heatmap. User selects chart type and columns |
| **Data Preprocessing** | Missing-data handling, Label Encoding, One-Hot Encoding (with `drop_first`), Ordinal and Multi-hot encoding, StandardScaler, MinMaxScaler |
| **Export & Download** | Cleaned and preprocessed data as CSV or Excel, analysis report as HTML or PDF, each chart as PNG or interactive HTML |

**Bonus features:** automatic data-quality report, PDF report, interactive row filtering (sidebar), modular code,
automatic data-type detection (numbers stored as text, dates, IDs, multi-select columns), error handling.

## Project structure

```
app.py                # Streamlit interface (7 sections)
data_loader.py        # read CSV / Excel
data_cleaning.py      # cleaning, duplicates, IQR outliers, missing values
data_analysis.py      # statistics, frequency, group-by, correlation
visualization.py      # Plotly charts
preprocessing.py      # imputation, encoding, scaling
reports.py            # quality report, HTML, PDF, Excel
dashboard.py          # dashboard section
export.py             # safe downloads
requirements.txt
tests/                # python -m pytest
analysis/             # answer_questions.py, answers.md
data/                 # survey file and unseen test dataset
```

## How to run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501 and upload a file from the sidebar.
On Windows you can also double-click `run_app.bat`, or run the cell in `run_app.ipynb` from Jupyter.

## Cleaning rules (all can be changed in the app)

Suggested invalid values and valid ranges are applied only after the user reviews them and ticks "I reviewed the suggested invalid values and ranges: apply them". The cleaned figures in this document are with that box ticked.

Optional train/test split in Data Preprocessing: imputation, encoding and scaling learn from the training rows only, and train and test files can be downloaded. Filling or outlier handling chosen in Data Cleaning uses all rows.

- Text: extra spaces removed and each value unified to its most common spelling (`" EMPLOYED "` → `Employed`).
- `Unknown`, `N/A`, `Not Specified`, `?` → real missing values.
- Columns where 90% of values are numbers are converted to numeric (`" 125000 "` → 125000).
- Numbers below 0 in mostly-positive columns, and values above a logical maximum (age 100, experience 70, or codes such as 999999999), are set to missing (editable range).
- Exact duplicates and near duplicates (same answers, ID with a suffix such as `_DUP`) are removed.
- By default missing values are kept empty; ticking “Fill missing values with the suggested methods” applies these rules.
- Missing values: column dropped above the chosen threshold (default 70%, because survey questions are optional);
  numeric up to 30% missing → Mean if |skew| < 0.5 else Median; text up to 5% → Mode, more → `Unknown` category.
