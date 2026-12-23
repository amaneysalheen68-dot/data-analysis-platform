## Q1 Dataset overview
10,080 responses and 24 columns.

## Q2 Missing values
23 of 24 columns have missing values:
- WebFrameworkHaveWorkedWith: 69.0%
- AIDaily: 66.77%
- AIWorkCurrentlyUse: 66.58%
- CloudPlatHaveWorkedWith: 66.49%
- LanguagesWantToWorkWith: 65.69%
- DatabasesHaveWorkedWith: 63.19%
- DevIDEHaveWorkedWith: 59.25%
- ConvertedCompYearly: 59.03%
- AITrust: 56.89%
- LanguagesHaveWorkedWith: 56.48%
- AISentiment: 55.95%
- Compensation: 55.74%
- AISelect: 46.32%
- JobSat: 43.16%
- Industry: 42.53%
- OrgSize: 34.9%
- Country: 32.97%
- WorkExp: 25.06%
- YearsCode: 22.42%
- Role: 21.42%
- Education: 5.59%
- Employment: 4.14%
- Age: 4.01%

## Q3 Duplicates
Exact duplicates: 43. Near duplicates (same answers, ID with a suffix like _DUP): 20. After fixing text formatting: 48 exact and 26 near duplicates (some copies differed only in letter case or spaces); 48 exact and 27 near after all cleaning steps (75 rows removed: 10,080 → 10,005).

## Q4 Inconsistent text
- Age: 1 values
- Country: 75 values
- Education: 75 values
- Employment: 75 values
- Role: 75 values
- WorkExp: 1 values
- YearsCode: 1 values
- Industry: 75 values
- OrgSize: 75 values
- JobSat: 75 values
- ConvertedCompYearly: 1 values
- AIDaily: 74 values
- AISentiment: 75 values
- AITrust: 73 values

## Q5 Invalid values
- WorkExp: min -4, max 999, negatives 1, zeros 0
- YearsCode: min -5, max 999, negatives 1, zeros 1
- ConvertedCompYearly: min -5,000, max 999,999,999, negatives 1, zeros 1
- Invalid category values set to missing: Age (42, 999, -3, 150, 5)
- Valid ranges: WorkExp [0, 62], YearsCode [0, 68], ConvertedCompYearly [0, 31,919,350]: 29 values set to missing. Total invalid values removed: 34.

## Cleaned dataset
10,005 rows x 24 columns.

## Q6 Age and country
Age:
- 25-34 years old: 2,953 (30.76%)
- 35-44 years old: 2,580 (26.88%)
- 18-24 years old: 1,494 (15.56%)
- 45-54 years old: 1,283 (13.37%)
- 55-64 years old: 583 (6.07%)

Country:
- United States of America: 1,500 (22.37%)
- Germany: 629 (9.38%)
- India: 417 (6.22%)
- United Kingdom of Great Britain and Northern Ireland: 410 (6.11%)
- Canada: 266 (3.97%)

## Q7 Education and employment
Education:
- Bachelor's degree (B.A., B.S., B.Eng., etc.): 3,789 (40.23%)
- Master's degree (M.A., M.S., M.Eng., MBA, etc.): 2,408 (25.57%)
- Some college/university study without earning a degree: 1,167 (12.39%)
- Secondary school (e.g. American high school, German Realschule or Gymnasium, etc.): 759 (8.06%)

Employment:
- Employed: 6,290 (65.76%)
- Independent contractor, freelancer, or self-employed: 1,415 (14.79%)
- Student: 974 (10.18%)
- Not employed: 521 (5.45%)

## Q8 Roles and industries
Role:
- Developer, full-stack: 2,216 (28.2%)
- Developer, back-end: 1,033 (13.15%)
- Student: 562 (7.15%)
- Architect, software or solutions: 537 (6.83%)
- Developer, desktop or enterprise applications: 304 (3.87%)

Industry:
- Software development: 1,164 (20.32%)
- IT services, consulting, systems integration, or managed services: 909 (15.87%)
- Other, please specify: 423 (7.38%)
- Banking/financial services: 349 (6.09%)
- Healthcare: 289 (5.04%)

## Q9 Experience
WorkExp: mean 14.2, median 11, skew 1.00.
YearsCode: mean 17.3, median 15.
Coding experience is on average 3.6 years longer than work experience; correlation r = 0.86.

## Q10 Organization size
- 20 to 99 employees: 1,113 (17.18%)
- 100 to 499 employees: 1,079 (16.65%)
- Less than 20 employees: 1,078 (16.64%)
- 10,000 or more employees: 913 (14.09%)
- 1,000 to 4,999 employees: 737 (11.38%)
- Just me - I am a freelancer, sole proprietor, etc.: 686 (10.59%)
- 500 to 999 employees: 397 (6.13%)
- 5,000 to 9,999 employees: 314 (4.85%)
- I don’t know: 162 (2.5%)

## Q11 Job satisfaction
Mean 6.93, median 7 (0-10 scale). Score 7 or more: 67.0% of answers.
- 0: 77
- 1: 64
- 2: 139
- 3: 237
- 4: 215
- 5: 441
- 6: 697
- 7: 1155
- 8: 1394
- 9: 703
- 10: 539

## Q12 Compensation
Median 79,610, mean 107,960 (from 4,087 answers). Mean > median → right-skewed (skew 57.83).

## Q13 Compensation by country, role, experience
Top countries (≥50 answers):
- United States of America: 150,000
- Switzerland: 146,591
- Australia: 105,247
- United Kingdom of Great Britain and Northern Ireland: 94,428
- Canada: 92,188
Lowest:
- Brazil: 38,901
- Ukraine: 24,000
- India: 13,579

Top roles (≥30 answers):
- Engineering manager: 136,722
- Senior executive (C-suite, VP, etc.): 130,000
- AI/ML engineer: 113,728
- Solutions engineer, implementation engineer, or forward-deployed engineer: 113,462
- Architect, software or solutions: 103,904

By work experience (median):
- 0-2 years: 25,692
- 3-5 years: 43,018
- 6-10 years: 71,734
- 11-20 years: 95,000
- 21+ years: 106,398
Spearman(WorkExp, compensation) = 0.41

## Q14 Languages
Used:
- JavaScript: 2,705 (62.16%)
- Python: 2,618 (60.16%)
- HTML/CSS: 2,567 (58.98%)
- SQL: 2,539 (58.34%)
- Bash/Shell (all shells): 2,240 (51.47%)
- TypeScript: 1,959 (45.01%)
- Java: 1,214 (27.9%)
- C#: 1,201 (27.6%)

Wanted:
- Python: 1,511 (44.05%)
- SQL: 1,403 (40.9%)
- HTML/CSS: 1,290 (37.61%)
- TypeScript: 1,246 (36.33%)
- JavaScript: 1,235 (36.01%)
- Rust: 1,166 (33.99%)
- Bash/Shell (all shells): 1,129 (32.92%)
- Go: 799 (23.29%)

## Q15 Technology stack
DatabasesHaveWorkedWith:
- PostgreSQL: 2,164 (58.85%)
- SQLite: 1,576 (42.86%)
- MySQL: 1,291 (35.11%)
- Redis: 1,041 (28.31%)
- Microsoft SQL Server: 1,005 (27.33%)

CloudPlatHaveWorkedWith:
- Docker / Docker Compose: 1,991 (59.56%)
- npm: 1,802 (53.9%)
- pip: 1,416 (42.36%)
- Amazon Web Services (AWS): 1,410 (42.18%)
- Vite: 952 (28.48%)

WebFrameworkHaveWorkedWith:
- Node.js: 1,490 (48.14%)
- React: 1,325 (42.81%)
- Next.js: 708 (22.88%)
- jQuery: 628 (20.29%)
- ASP.NET Core: 622 (20.1%)

DevIDEHaveWorkedWith:
- Visual Studio Code: 2,941 (72.14%)
- Notepad++: 1,131 (27.74%)
- Visual Studio: 1,106 (27.13%)
- Vim: 1,103 (27.05%)
- IntelliJ IDEA: 979 (24.01%)

## Q16 AI tool usage
- AI coding assistants or coding agents: 3,568 (66.51%)
- General-purpose AI chat tools: 3,339 (62.24%)
- AI agents or automated workflows: 1,401 (26.11%)
- I don’t use AI tools: 929 (17.32%)
- Internal AI tools built by my company: 928 (17.3%)

## Q17 Daily AI use
- 4+ hours/day: 1,012 (30.68%)
- 1-2 hours/day: 850 (25.77%)
- 2-4 hours/day: 791 (23.98%)
- <1 hour every day: 413 (12.52%)
- <1 hour and not every day: 233 (7.06%)

## Q18 AI sentiment and trust
Sentiment:
- Very favorable: 1,369 (31.32%)
- Somewhat favorable: 1,355 (31.0%)
- Neutral: 714 (16.33%)
- Somewhat unfavorable: 588 (13.45%)
- Very unfavorable: 291 (6.66%)
- Not sure: 54 (1.24%)

Trust:
- I trust it when I can easily verify the output: 2,043 (47.73%)
- I trust it for many tasks, but not important work decisions: 716 (16.73%)
- I trust it for low-risk work tasks only: 710 (16.59%)
- I do not trust it for most work tasks: 506 (11.82%)
- I trust it for many tasks, including important work decisions: 285 (6.66%)
- Not sure / I do not use AI tools: 20 (0.47%)

## Q19 AI at work
- Generating code in a familiar area: 2,562 (76.71%)
- Debugging, troubleshooting, or refactoring code: 2,317 (69.37%)
- Answering straightforward technical questions: 2,095 (62.72%)
- Writing or improving tests: 2,065 (61.83%)
- Generating code in an unfamiliar area: 2,023 (60.57%)
- Writing documentation, comments, or knowledge base content: 1,818 (54.43%)

## Q20 Job satisfaction relationships
Spearman(WorkExp, JobSat) = 0.12

By employment:
- Employed: 6.90 (n=4277)
- Independent contractor, freelancer, or self-employed: 7.24 (n=942)
- Student: 6.31 (n=143)
- Not employed: 5.06 (n=36)

By country (≥50 answers), highest:
- Sweden: 7.62
- Portugal: 7.49
- Belgium: 7.46
lowest:
- Austria: 6.71
- India: 6.56
- Poland: 6.54

## Q21 AI sentiment and trust by employment and role
Favorable % by employment:
- Retired: 74.1% (n=81)
- Independent contractor, freelancer, or self-employed: 68.9% (n=605)
- Employed: 62.2% (n=2938)
- Not employed: 60.9% (n=207)
- I prefer not to say: 58.3% (n=36)
- Student: 47.2% (n=322)

Favorable % by role (≥50), highest:
- Founder or entrepreneur: 78.0%
- Senior executive (C-suite, VP, etc.): 76.9%
- Engineering manager: 76.2%
lowest:
- Academic researcher: 56.4%
- Other: 51.8%
- Student: 49.4%

AI trust (% trusting it even for important decisions / % not trusting it for most work tasks)

By employment:
- Not employed: 7.8% / 9.8% (n=204)
- Retired: 10.5% / 10.5% (n=76)
- I prefer not to say: 8.3% / 11.1% (n=36)
- Independent contractor, freelancer, or self-employed: 11.4% / 11.2% (n=587)
- Employed: 5.8% / 12.4% (n=2875)
- Student: 3.6% / 12.8% (n=305)

By role (≥50 answers):
- Engineering manager: 4.6% / 3.7% (n=108)
- Data engineer: 6.2% / 4.7% (n=64)
- Developer, embedded applications or devices: 6.2% / 6.2% (n=113)
- AI/ML engineer: 10.2% / 6.8% (n=59)
- Developer, front-end: 5.7% / 7.8% (n=141)
- Founder or entrepreneur: 17.6% / 7.8% (n=51)
- DevOps engineer or professional: 7.6% / 8.9% (n=79)
- Senior executive (C-suite, VP, etc.): 10.9% / 10.9% (n=64)
- Student: 3.6% / 11.8% (n=220)
- Developer, back-end: 6.1% / 12.3% (n=595)
- Architect, software or solutions: 6.9% / 12.3% (n=317)
- Developer, full-stack: 7.0% / 12.6% (n=1178)
- Developer, mobile: 6.0% / 12.9% (n=116)
- Developer, desktop or enterprise applications: 4.0% / 13.2% (n=151)
- Data scientist: 7.3% / 14.5% (n=55)
- Other: 3.8% / 15.4% (n=52)
- Academic researcher: 2.2% / 18.5% (n=92)

## Q22 Three key insights
1. AI is mainstream but trusted with care: 66.5% use AI coding assistants and 30.7% use AI 4+ hours/day, yet 47.7% trust AI only when they can verify the output, and only 6.7% trust it for important decisions.
2. Experience and location drive pay: median pay rises from about 26k (0-2 years) to 106k (21+ years), and the USA median (150k) is about 11x India's (13.6k).
3. JavaScript, Python and SQL dominate today, while Python and Rust are the most wanted, and freelancers report the highest job satisfaction (7.24/10) while students are the least positive about AI.
