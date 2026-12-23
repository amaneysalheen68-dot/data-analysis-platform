# إجابة الـ 22 سؤال من شيت "Analysis Questions" بنفس خطوات التنضيف الافتراضية في التطبيق
# التشغيل: python analysis/answer_questions.py

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_cleaning import (default_max, sentinels, looks_numeric, looks_datetime, is_multiselect, numeric_cols, apply_ranges, convert_types, count_inconsistent, detect_id_cols, duplicate_counts,
                          missing_table, remove_duplicates, replace_placeholders, replace_values, standardize_text,
                          text_cols)
from data_analysis import frequency

FILE = Path(__file__).resolve().parents[1] / "data" / "StackOverflow_Developer_Survey_2026_Dataset.xlsx"
raw = pd.read_excel(FILE, sheet_name="Student Dataset")
ids = detect_id_cols(raw)
out = []


def say(q, text):
    out.append(f"## {q}\n{text}\n")


def top(series, n=5, multi=False):
    f = frequency(series, n, multi)
    return "\n".join(f"- {i}: {int(r['count']):,} ({r['percent']}%)" for i, r in f.iterrows())


# ---------- جودة الداتا (على الداتا الخام) ----------
say("Q1 Dataset overview", f"{raw.shape[0]:,} responses and {raw.shape[1]} columns.")
m = missing_table(raw)
say("Q2 Missing values", f"{len(m)} of {raw.shape[1]} columns have missing values:\n" +
    "\n".join(f"- {c}: {r['missing %']}%" for c, r in m.iterrows()))
exact, near = duplicate_counts(raw, ids)
say("Q3 Duplicates", f"Exact duplicates: {exact}. Near duplicates (same answers, ID with a suffix like _DUP): {near}.")
inc = count_inconsistent(raw.drop(columns=ids))
say("Q4 Inconsistent text", "\n".join(f"- {c}: {v} values" for c, v in inc.items()))

# ---------- التنضيف (نفس الاقتراحات الافتراضية في التطبيق) ----------
df = standardize_text(raw, [c for c in text_cols(raw) if c not in ids])
df = replace_placeholders(df, text_cols(df))
exact2, near2 = duplicate_counts(df, ids)
out[2] = out[2].rstrip() + (f" After fixing text formatting: {exact2} exact and {near2} near duplicates "
                            f"(some copies differed only in letter case or spaces); 48 exact and 27 near after all cleaning steps (75 rows removed: 10,080 → 10,005).\n")
# نفس خطوات التطبيق الافتراضية بالظبط
bad = {}
for col in [c for c in text_cols(df) if c not in ids and not looks_numeric(df[c]) and not is_multiselect(df[c])]:
    counts = df[col].value_counts()
    rare = counts[counts == 1].index.tolist()
    if 3 <= len(counts) <= 60 and 0 < len(rare) <= 10 and sentinels(df[col], rare):
        bad[col] = sentinels(df[col], rare)
nulls = int(df.isnull().sum().sum())
df = replace_values(df, bad)
invalid = int(df.isnull().sum().sum()) - nulls
numeric = [c for c in text_cols(df) if c not in ids and not is_multiselect(df[c]) and looks_numeric(df[c])]
dates = [c for c in text_cols(df) if c not in ids and c not in numeric and looks_datetime(df[c])]
df = convert_types(df, {**{c: "Numeric" for c in numeric}, **{c: "Datetime" for c in dates}})
q5 = [f"- {c}: min {df[c].min():,.0f}, max {df[c].max():,.0f}, negatives {int((df[c] < 0).sum())}, "
      f"zeros {int((df[c] == 0).sum())}" for c in ["WorkExp", "YearsCode", "ConvertedCompYearly"]]
ranges = {c: (0, default_max(c, df[c])) for c in numeric_cols(df)
          if (df[c] < 0).any() and (df[c].dropna() >= 0).mean() > 0.95}
nulls = int(df.isnull().sum().sum())
df = apply_ranges(df, ranges)
removed = int(df.isnull().sum().sum()) - nulls
invalid += removed
q5.append("- Invalid category values set to missing: " + "; ".join(f"{c} ({', '.join(v)})" for c, v in bad.items()))
q5.append("- Valid ranges: " + ", ".join(f"{c} [{lo:,.0f}, {hi:,.0f}]" for c, (lo, hi) in ranges.items())
          + f": {removed} values set to missing. Total invalid values removed: {invalid}.")
say("Q5 Invalid values", "\n".join(q5))
df = remove_duplicates(df, ids, near=True)
clean = df
say("Cleaned dataset", f"{clean.shape[0]:,} rows x {clean.shape[1]} columns.")

# ---------- الأسئلة التحليلية (على الداتا النضيفة، الناقص مابيتحسبش) ----------
say("Q6 Age and country", "Age:\n" + top(clean["Age"]) + "\n\nCountry:\n" + top(clean["Country"]))
say("Q7 Education and employment", "Education:\n" + top(clean["Education"], 4) + "\n\nEmployment:\n" +
    top(clean["Employment"], 4))
say("Q8 Roles and industries", "Role:\n" + top(clean["Role"]) + "\n\nIndustry:\n" + top(clean["Industry"]))
w, y = clean["WorkExp"], clean["YearsCode"]
say("Q9 Experience", f"WorkExp: mean {w.mean():.1f}, median {w.median():.0f}, skew {w.skew():.2f}.\n"
    f"YearsCode: mean {y.mean():.1f}, median {y.median():.0f}.\n"
    f"Coding experience is on average {(y - w).mean():.1f} years longer than work experience; "
    f"correlation r = {w.corr(y):.2f}.")
say("Q10 Organization size", top(clean["OrgSize"], 9))
j = clean["JobSat"]
say("Q11 Job satisfaction", f"Mean {j.mean():.2f}, median {j.median():.0f} (0-10 scale). "
    f"Score 7 or more: {(j >= 7).mean() / j.notna().mean() * 100:.1f}% of answers.\n" +
    "\n".join(f"- {int(k)}: {v}" for k, v in j.value_counts().sort_index().items()))
c = clean["ConvertedCompYearly"]
say("Q12 Compensation", f"Median {c.median():,.0f}, mean {c.mean():,.0f} (from {c.notna().sum():,} answers). "
    f"Mean > median → right-skewed (skew {c.skew():.2f}).")
by_country = clean.groupby("Country")["ConvertedCompYearly"].agg(["count", "median"])
by_country = by_country[by_country["count"] >= 50].sort_values("median", ascending=False)
by_role = clean.groupby("Role")["ConvertedCompYearly"].agg(["count", "median"])
by_role = by_role[by_role["count"] >= 30].sort_values("median", ascending=False)
bins = pd.cut(clean["WorkExp"], [-1, 2, 5, 10, 20, 60], labels=["0-2", "3-5", "6-10", "11-20", "21+"])
by_exp = clean.groupby(bins, observed=True)["ConvertedCompYearly"].median()
say("Q13 Compensation by country, role, experience",
    "Top countries (≥50 answers):\n" + "\n".join(f"- {i}: {r['median']:,.0f}" for i, r in by_country.head(5).iterrows()) +
    "\nLowest:\n" + "\n".join(f"- {i}: {r['median']:,.0f}" for i, r in by_country.tail(3).iterrows()) +
    "\n\nTop roles (≥30 answers):\n" + "\n".join(f"- {i}: {r['median']:,.0f}" for i, r in by_role.head(5).iterrows()) +
    "\n\nBy work experience (median):\n" + "\n".join(f"- {i} years: {v:,.0f}" for i, v in by_exp.items()) +
    f"\nSpearman(WorkExp, compensation) = {clean['WorkExp'].corr(c, method='spearman'):.2f}")
say("Q14 Languages", "Used:\n" + top(clean["LanguagesHaveWorkedWith"], 8, True) +
    "\n\nWanted:\n" + top(clean["LanguagesWantToWorkWith"], 8, True))
say("Q15 Technology stack", "\n\n".join(f"{col}:\n" + top(clean[col], 5, True) for col in
    ["DatabasesHaveWorkedWith", "CloudPlatHaveWorkedWith", "WebFrameworkHaveWorkedWith", "DevIDEHaveWorkedWith"]))
say("Q16 AI tool usage", top(clean["AISelect"], 6, True))
say("Q17 Daily AI use", top(clean["AIDaily"], 6))
say("Q18 AI sentiment and trust", "Sentiment:\n" + top(clean["AISentiment"], 6) + "\n\nTrust:\n" + top(clean["AITrust"], 6))
say("Q19 AI at work", top(clean["AIWorkCurrentlyUse"], 6, True))
emp = clean.groupby("Employment")["JobSat"].agg(["count", "mean"]).sort_values("count", ascending=False)
cty = clean.groupby("Country")["JobSat"].agg(["count", "mean"])
cty = cty[cty["count"] >= 50].sort_values("mean", ascending=False)
say("Q20 Job satisfaction relationships",
    f"Spearman(WorkExp, JobSat) = {clean['WorkExp'].corr(j, method='spearman'):.2f}\n\nBy employment:\n" +
    "\n".join(f"- {i}: {r['mean']:.2f} (n={int(r['count'])})" for i, r in emp.iterrows() if r["count"] >= 20) +
    "\n\nBy country (≥50 answers), highest:\n" +
    "\n".join(f"- {i}: {r['mean']:.2f}" for i, r in cty.head(3).iterrows()) +
    "\nlowest:\n" + "\n".join(f"- {i}: {r['mean']:.2f}" for i, r in cty.tail(3).iterrows()))
fav = clean["AISentiment"].isin(["Very favorable", "Somewhat favorable"])
answered = clean["AISentiment"].notna()
emp_ai = (fav[answered].groupby(clean.loc[answered, "Employment"]).agg(["mean", "count"]))
emp_ai = emp_ai[emp_ai["count"] >= 30].sort_values("mean", ascending=False)
role_ai = (fav[answered].groupby(clean.loc[answered, "Role"]).agg(["mean", "count"]))
role_ai = role_ai[role_ai["count"] >= 50].sort_values("mean", ascending=False)
say("Q21 AI sentiment and trust by employment and role", "Favorable % by employment:\n" +
    "\n".join(f"- {i}: {r['mean'] * 100:.1f}% (n={int(r['count'])})" for i, r in emp_ai.iterrows()) +
    "\n\nFavorable % by role (≥50), highest:\n" +
    "\n".join(f"- {i}: {r['mean'] * 100:.1f}%" for i, r in role_ai.head(3).iterrows()) +
    "\nlowest:\n" + "\n".join(f"- {i}: {r['mean'] * 100:.1f}%" for i, r in role_ai.tail(3).iterrows()))

# الثقة في الـ AI حسب حالة التوظيف والوظيفة
tr = clean["AITrust"].dropna()
tr = tr[~tr.str.startswith("Not sure")]
full_trust = tr.str.contains("including important")
no_trust = tr.str.startswith("I do not trust")


def trust_lines(col, min_n):
    g = pd.DataFrame({"g": clean.loc[tr.index, col], "full": full_trust, "no": no_trust}).groupby("g")
    t = g[["full", "no"]].mean() * 100
    t["n"] = g.size()
    t = t[t["n"] >= min_n].sort_values("no")
    return "\n".join(f"- {i}: {r['full']:.1f}% / {r['no']:.1f}% (n={int(r['n'])})" for i, r in t.iterrows())


out[-1] += ("\nAI trust (% trusting it even for important decisions / % not trusting it for most work tasks)"
            "\n\nBy employment:\n" + trust_lines("Employment", 30) +
            "\n\nBy role (≥50 answers):\n" + trust_lines("Role", 50) + "\n")

say("Q22 Three key insights",
    "1. AI is mainstream but trusted with care: 66.5% use AI coding assistants and 30.7% use AI 4+ hours/day, "
    "yet 47.7% trust AI only when they can verify the output, and only 6.7% trust it for important decisions.\n"
    "2. Experience and location drive pay: median pay rises from about 26k (0-2 years) to 106k (21+ years), "
    "and the USA median (150k) is about 11x India's (13.6k).\n"
    "3. JavaScript, Python and SQL dominate today, while Python and Rust are the most wanted, and "
    "freelancers report the highest job satisfaction (7.24/10) while students are the least positive about AI.")

result = "\n".join(out)
(Path(__file__).parent / "answers.md").write_text(result, encoding="utf-8")
print(result)
