# Automated Data Analysis & Visualization Platform

Stack Overflow Developer Survey 2026 · Project Documentation · Dec 23, 2026

## Team and project overview

We built a Streamlit web application that analyzes any uploaded CSV or Excel dataset (cleaning, EDA, interactive charts, preprocessing and export) without changing a single line of code. It was developed on the Stack Overflow Developer Survey 2026 dataset (10,080 responses, 24 columns) and tested on a second dataset it had never seen.

| Team member |
| --- |
| Tasneem Mohamed Sabra |
| Amany Salheen Sayed |
| Jumana Hussein Abdelaziz |
| Dan Mohamed Abdellatif |
| Aya Mohamed Hussein |

**Tech stack:** Python, Pandas, NumPy, Streamlit, Plotly, scikit-learn, SciPy, Matplotlib, fpdf2, openpyxl.

## Requirements coverage

Every functional requirement in the project brief is implemented; the table maps each one to the section of the app where it lives.

| Requirement | Where in the app | How |
| --- | --- | --- |
| Upload CSV and Excel | Sidebar | File uploader; sheet selector for Excel files |
| Dimensions, columns, data types | Data Explorer | Metrics + column table (type, kind, unique, missing %, example) |
| First and last rows | Data Explorer | `head(n)` and `tail(n)` with a row-count slider |
| Numerical and categorical columns | Data Explorer | Detected with `select_dtypes`; multi-select columns flagged |
| Descriptive statistics | Data Explorer, EDA | `describe()` + mean, median, mode, std, min, max, skew |
| Detect and handle missing values | Data Cleaning step 7 | Missing table + chart; per-column method (Mean, Median, Mode, Fill 'Unknown', Fill 0, Drop rows, Drop column, Keep empty) |
| Detect and remove duplicates | Data Cleaning step 5 | Exact duplicates + near duplicates (same answers, ID with a suffix) |
| Convert data types | Data Cleaning step 3 | Numeric, Text, Datetime, Category; numeric and datetime auto-detected |
| Outliers with IQR | Data Cleaning step 6 | Bounds Q1 − k·IQR and Q3 + k·IQR; Cap, Remove rows or Set to NaN |
| User selects cleaning operations | Data Cleaning | Every step has its own checkbox or selector |
| Frequency distributions | EDA | Counts and % per value; multi-select answers split on `;` |
| Group-by and aggregation | EDA | Any category × any number × count, mean, median, min, max, std, sum |
| Correlation analysis | EDA | Pearson or Spearman heatmap + top 10 pairs explained in words |
| Relationships between columns | EDA | Auto-picks the test: correlation, group comparison, or Cramér's V |
| 7 chart types, user picks columns | Visualization | Histogram, Bar, Pie, Box, Scatter, Line, Correlation Heatmap (Plotly, interactive) |
| Label, One-Hot, StandardScaler, MinMaxScaler | Data Preprocessing | Per-column encoding (+ Ordinal, Multi-hot), `drop_first`, scaler + columns chosen by the user |
| Download cleaned data (CSV, Excel) | Export & Download | Cleaned and preprocessed datasets |
| Export analysis report | Export & Download | HTML and PDF report |
| Download visualizations | Visualization | PNG (chart toolbar) or interactive HTML |
| Works on a new dataset | Whole app | Tested on an unseen employees dataset (see Testing) |

## Architecture and code structure

The code is modular: `app.py` holds only the interface, and each stage of the pipeline is its own module, so a module can be changed or tested alone.

![Code architecture](architecture.png)

The uploaded file moves left to right and down: it is read, cleaned, analyzed, drawn, prepared for modeling and finally exported. `analysis/answer_questions.py` reuses the same modules to answer the 22 analysis questions.

## Dataset and data quality

The raw survey data had a quality score of 89/100 (89/100 after cleaning with the suggestions approved): 42.6% of all cells were empty, 23 of 24 columns had missing values, and the file contained duplicates, inconsistent text and invalid numbers.

The Excel file has four sheets: Student Dataset (10,080 rows × 24 columns), Data Dictionary, Analysis Questions (22) and Preprocessing Notes. Columns cover demographics (Age, Country, Education, Employment), work (Role, WorkExp, YearsCode, Industry, OrgSize, JobSat, ConvertedCompYearly), technology (eight multi-select columns (six technology ones plus AISelect and AIWorkCurrentlyUse), such as `LanguagesHaveWorkedWith`, where answers are separated by `;`) and AI usage (AISelect, AIDaily, AISentiment, AITrust, AIWorkCurrentlyUse).

| Issue found | Size | Example |
| --- | --- | --- |
| Missing values | 103,176 cells (42.6%); from 4% (Age) to 69% (WebFrameworkHaveWorkedWith) | Survey questions are optional |
| Exact duplicates | 43 rows (48 after fixing text case) | Same row copied, same ResponseId |
| Near duplicates | 20 rows (26 after fixing text case; 27 after all cleaning) | ResponseId `12544` and `12544_DUP` |
| Inconsistent text | 14 columns, up to 75 values each | `EMPLOYED`, `  employed `, `Employed` |
| Hidden missing values | 217 values | `Unknown`, `N/A`, `Not Specified` |
| Numbers stored as text | 4 columns | `" 125000 "`, `"7.0"`, `"unknown"` |
| Invalid values | Age: 5, 150, −3, 999, 42; WorkExp: −4, 85, 120, 999; ConvertedCompYearly: −5,000, 888,888,888, 999,999,999 | Impossible ages, negative pay |

## Data cleaning pipeline

Cleaning runs as eight ordered steps; the app suggests a decision for every column and the user can change any of them. On the survey data, once the suggestions are approved, the steps take 10,080 rows to 10,005 and the quality score stays at 89.

1. **Text formatting.** Strip extra spaces and unify each value to its most common spelling (`" EMPLOYED "` → `Employed`). Reason: otherwise one answer is counted as several categories. We keep the most common spelling instead of `title()` so names like `AWS` and `Bash/Shell` stay correct.
2. **Hidden missing values.** `Unknown`, `N/A`, `Not Specified`, `?` become real NaN. Reason: pandas cannot see them as missing, so they would be analyzed as a real category.
3. **Invalid category values.** In a column with few categories, values that appear only once are suggested (Age: 5, 150, −3, 999, 42). Reason: they are typing errors inside an age-group column.
4. **Data types.** A text column is converted to numeric when 90% of its values are numbers after removing symbols (`" 125000 "` → 125000); date-like columns are converted to datetime. ID columns are never converted.
5. **Valid ranges.** Numeric columns that are mostly positive but contain negatives are suggested with min 0 and a max of 100 for age, 70 for years of experience, otherwise the real maximum without codes such as 999999999 (WorkExp \[0, 62\], YearsCode \[0, 68\], ConvertedCompYearly \[0, 31,919,350\]); 29 values become missing (34 invalid values in total, including the 5 Age entries). Reason: negative experience or a 999,999,999 salary is impossible.
6. **Duplicates.** Remove exact duplicates, then near duplicates: same answers and the same ResponseId after removing only a copy suffix such as _DUP or _COPY (`12544_DUP` = `12544`, while AB-123 and CD123 stay different). Reason: one person must count once. After all cleaning steps the app removes 48 exact and 27 near duplicates (75 rows: 10,080 → 10,005). Different respondents with identical answers are kept. The dataset notes list 80 injected duplicates; the other 5 copies differ by a missing or "Unknown" value, so they are kept.
7. **Outliers (IQR).** Bounds are Q1 − 1.5·IQR and Q3 + 1.5·IQR; the table shows how many fall outside. Default is detect only, because high salaries are real; the user can Cap, Remove rows or Set to NaN.
8. **Missing values.** Rules, all changeable per column:
   - Missing above the threshold (default 70%) → drop the column. We use 70%, not 50%, because survey questions are optional: a 50% rule would delete 12 of 24 columns, including 4 of the 5 AI questions and both language questions.
   - By default missing values are kept empty; ticking “Fill missing values with the suggested methods” applies these rules.
   - Numeric with ≤ 30% missing → Mean if |skew| < 0.5, otherwise Median (WorkExp skew 1.00 → Median).
   - Numeric with more missing → keep empty for analysis (filling 59% of salaries with one value would distort them); filled later in Preprocessing.
   - Text with ≤ 5% missing → Mode; more → a new `Unknown` category, which is excluded from frequency counts so it never becomes the “most common” answer.

## Analysis, visualization and preprocessing

The app picks the right statistic or chart from each column's type, so the same screens work on any dataset.

### Exploratory data analysis

- **Descriptive statistics:** count, mean, median, mode, std, min, max and skew for every numeric column.
- **Frequency distributions:** counts and percentages per value. Multi-select columns are split on `;` and the percentage is of respondents who answered, so `JavaScript 62%` means 62% of people who listed languages use it.
- **Group-by and aggregation:** any category × any number × count, mean, median, min, max, std or sum (for example median salary by country).
- **Correlation:** Pearson (linear) or Spearman (rank, robust to outliers) heatmap, plus the 10 strongest pairs described as strong, moderate or weak, positive or negative.
- **Relationship between two columns:** number × number → Pearson and Spearman; category × number → count, mean and median per group with a box plot; category × category → crosstab with Cramér's V and the chi-square p-value.

### Visualization

| Chart | Columns | Use it for |
| --- | --- | --- |
| Histogram | 1 numeric | Shape of the distribution; mean and median lines show skew |
| Bar chart | 1 category (+ 1 numeric) | Counts per category, or mean/median/sum of a number per category |
| Pie chart | 1 category | Share of the whole; small categories grouped into Other |
| Box plot | 1 numeric (+ 1 category) | Median, spread and outliers, per group |
| Scatter plot | 2 numeric | Relationship between two numbers, with a trend line |
| Line chart | ordered X + numeric Y | How a number changes along experience, years or dates |
| Correlation heatmap | many numeric | All pairwise correlations at once |

All charts are interactive Plotly figures (zoom, hover, PNG download) and can also be saved as interactive HTML.

### Preprocessing for modeling

- **Remaining missing values:** numeric → Median or Mean, text → Mode or `Unknown`, so the model receives no NaN.
- **Encoding (per column, suggested automatically):** One-Hot for ≤ 15 unordered categories (with `drop_first` to avoid the dummy variable trap); Label for many categories; Ordinal with a user-chosen order (known words such as Low < Medium < High are ordered automatically); Multi-hot for multi-select answers (one 0/1 column for each of the top N items); Drop for IDs.
- **Scaling:** StandardScaler (mean 0, std 1) or MinMaxScaler (0 to 1) on the columns the user picks; a before/after table shows the effect.

On the survey data the default preprocessing produces 10,005 rows × 124 columns with no text and no missing values.

Added features: a general Group by (text columns or numeric ranges, minimum rows per group, chart). Dataset-specific answers are not written in the application; they are in docs/Questions_Answers.docx. Also added: relationships between three or more columns, a filtered-data view in Data Explorer, KNN imputation, RobustScaler, and reports with missing values, charts and conclusions. No column is dropped unless the user chooses it. Suggested invalid values and valid ranges are applied only after the user reviews them and ticks "I reviewed the suggested invalid values and ranges: apply them". The cleaned figures in this document are with that box ticked. Optional train/test split in Data Preprocessing: imputation, encoding and scaling learn from the training rows only, and train and test files can be downloaded. Filling or outlier handling chosen in Data Cleaning uses all rows.

## Testing on a new dataset

The app analyzed an unseen employees dataset correctly with no code changes: it found every injected problem on its own and produced a clean, model-ready table.

The test file `data/test_dataset/employees_messy.csv` (1,525 rows × 11 columns) shares no columns with the survey and was never used during development. It has a different structure: an `E0001`-style ID, salaries written as `$45,200`, dates, a Low/Medium/High rating and a multi-select Skills column.

| What the app detected by itself | Result |
| --- | --- |
| ID column `EmpID` | Excluded from conversion and dropped before modeling |
| `Salary` stored as text (`$45,200`, `unknown`) | Converted to numeric |
| `JoinDate` stored as text | Converted to datetime |
| Department written 3 ways (`SALES`, `sales`, `Sales`) | Unified to `Sales` |
| City = `N/A` | Treated as missing, filled with `Unknown` |
| Age −2 and 150 | Valid range suggested \[0, 60\]; both set to missing |
| 25 exact duplicates | Removed (1,525 → 1,500 rows) |
| Missing (with filling switched on) Age (6%), Satisfaction (8%), Salary (4.7%) | Median, Mean, Mean (chosen from skew) |
| `PerformanceRating` Low/Medium/High | Ordinal encoding in the right order |
| `Skills` (`Excel;SQL`) | Recognized as multi-select, Multi-hot encoded |

Automated tests (`tests/test_app.py`, Streamlit `AppTest`) run all seven chart types and both scalers on both datasets, plus corrupted, empty and Arabic files. Run them with `python -m pytest`.

## Answers to the analysis questions

Developers have embraced AI but verify it, pay is driven by experience and country, and JavaScript, Python and SQL lead today while Python and Rust are the most wanted.

Q1–Q5 use the raw data; Q6–Q21 use the cleaned data (10,005 rows) before any imputation, so empty answers are not counted. Percentages for multi-select questions are of respondents who answered that question. All numbers are reproduced by `analysis/answer_questions.py`.

| # | Question | Answer |
| --- | --- | --- |
| Q1 | Responses and columns | 10,080 responses, 24 columns |
| Q2 | Missing values | 23 of 24 columns; highest WebFrameworkHaveWorkedWith 69.0%, AIDaily 66.8%, AIWorkCurrentlyUse 66.6%; lowest Age 4.0%, Employment 4.1%, Education 5.6%; ResponseId has none |
| Q3 | Duplicates | 43 exact + 20 near duplicates (`_DUP` IDs); 48 + 26 after fixing text case; 48 + 27 after all cleaning |
| Q4 | Inconsistent text | 14 columns, most in Country (105), Role (102), Industry (95) |
| Q5 | Invalid values | Age 5, 150, −3, 999, 42, `unknown`; WorkExp −4 to 999; YearsCode −5 to 999; ConvertedCompYearly −5,000, 888,888,888 and 999,999,999 |
| Q6 | Age and country | 25–34 (30.8%), 35–44 (26.9%), 18–24 (15.6%); USA (22.4%), Germany (9.4%), India (6.2%), UK (6.1%) |
| Q7 | Education and employment | Bachelor's 40.2%, Master's 25.6%; Employed 65.8%, freelancer 14.8%, student 10.2% |
| Q8 | Roles and industries | Full-stack developer 28.2%, back-end 13.2%; Software development 20.3%, IT services 15.9% |
| Q9 | Experience | Work experience median 11 years (mean 14.2, right-skewed); coding experience median 15; coding starts 3.6 years earlier on average; r = 0.86 (the 3.6-year gap uses only respondents who answered both) |
| Q10 | Organization size | 20–99 employees most common (17.2%), then 100–499 (16.7%) and under 20 (16.6%) |
| Q11 | Job satisfaction | Mean 6.93, median 7 of 10; 67% score 7 or more; most common score 8 |
| Q12 | Compensation | Median 79,610, mean 107,960 per year (4,087 answers); strongly right-skewed (extreme values remain, so the median is the better measure) |
| Q13 | Pay by country, role, experience | Median USA 150,000, Switzerland 146,591, India 13,579; Engineering manager 136,722; 0–2 years 25,692 → 21+ years 106,398 (Spearman 0.41) |
| Q14 | Languages | Used: JavaScript 62%, Python 60%, HTML/CSS 59%, SQL 58%; wanted: Python 44%, SQL 41%, HTML/CSS 38%, Rust 34% |
| Q15 | Tech stack | PostgreSQL 59%, Cloud Platforms & Development Tools: Docker 60%, Node.js 48%, React 43%, VS Code 72% |
| Q16 | AI tool usage | AI coding assistants 66.5%, AI chat tools 62.2%; 17.3% do not use AI tools |
| Q17 | Daily AI use | 4+ hours/day 30.7%, 1–2 h 25.8%, 2–4 h 24.0% |
| Q18 | AI sentiment and trust | 62.3% favorable, 20.1% unfavorable; 47.7% trust AI only when they can verify the output, 6.7% for important decisions |
| Q19 | AI at work | Generating code in a familiar area 76.7%, debugging 69.4%, technical questions 62.7%, tests 61.8% |
| Q20 | Job satisfaction relationships | Weak link to experience (Spearman 0.12); freelancers 7.24 > employed 6.90 > students 6.31 > not employed 5.06; Sweden 7.62 highest, Poland 6.54 lowest (≥ 50 answers) |
| Q21 | AI sentiment and trust by group | Favorable: retired 74%, freelancers 69%, employed 62%, students 47%; founders 78% and managers 76% vs students 49%. Trust: founders trust AI for important decisions most (17.6%); academic researchers distrust it most (18.5%), engineering managers least (3.7%). |

### Key insights (Q22)

1. **AI is mainstream but trusted with care.** 66.5% use AI coding assistants and 30.7% use AI 4+ hours a day, yet only 6.7% trust it for important decisions.
2. **Experience and location drive pay.** Median pay rises about 4× from 0–2 years (25,692) to 21+ years (106,398), and the US median is about 11× India's.
3. **Today's stack vs tomorrow's.** JavaScript, Python and SQL are used most, Python and Rust are the most wanted, and freelancers report the highest job satisfaction (7.24/10).

## Running the app, export and bonus features

The app runs locally with two commands and needs no configuration.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501 and upload a CSV or Excel file from the sidebar. On Windows, `run_app.bat` or the cell in `run_app.ipynb` does the same.

**Export & Download:** cleaned dataset (CSV, Excel), preprocessed dataset (CSV, Excel), analysis report (HTML, PDF), and every chart (PNG from the chart toolbar, or interactive HTML). Click Prepare to generate a file, then Download; if generation fails the app shows the reason.

| Bonus feature | Implemented as |
| --- | --- |
| Automatic data quality report | Dashboard table + score out of 100, before vs after cleaning |
| PDF report generation | Quality checks, cleaning steps, statistics table and charts |
| Advanced interactive filtering | Sidebar filters by any columns (value lists or numeric ranges) applied to EDA, charts and dashboard insights |
| Modular code architecture | `app.py` + nine modules |
| Automatic data type detection | Numbers stored as text, dates, IDs and multi-select columns |
| Improved error handling | Unreadable files, empty files and unsupported column pairs show a message instead of crashing |


## Application screenshots

**Figure 1. Start screen**

![Start screen](screenshots/00_start.png)

**Figure 2. Dashboard**

![Dashboard](screenshots/01_dashboard.png)

**Figure 3. Data Explorer**

![Data Explorer](screenshots/02_explorer.png)

**Figure 4. Data Cleaning**

![Data Cleaning](screenshots/03_cleaning.png)

**Figure 5. Exploratory Data Analysis**

![Exploratory Data Analysis](screenshots/04_eda.png)

**Figure 6. Histogram**

![Histogram](screenshots/05_hist.png)

**Figure 7. Bar chart**

![Bar chart](screenshots/06_bar.png)

**Figure 8. Pie chart**

![Pie chart](screenshots/07_pie.png)

**Figure 9. Box plot**

![Box plot](screenshots/08_box.png)

**Figure 10. Scatter plot**

![Scatter plot](screenshots/09_scatter.png)

**Figure 11. Line chart**

![Line chart](screenshots/10_line.png)

**Figure 12. Correlation heatmap**

![Correlation heatmap](screenshots/11_heat.png)

**Figure 13. Data Preprocessing**

![Data Preprocessing](screenshots/12_prep.png)

**Figure 14. Export & Download**

![Export & Download](screenshots/13_export.png)

**Figure 15. Unseen dataset: Dashboard**

![Unseen dataset: Dashboard](screenshots/14_unseen_dashboard.png)

**Figure 16. Unseen dataset: Cleaning**

![Unseen dataset: Cleaning](screenshots/15_unseen_cleaning.png)
