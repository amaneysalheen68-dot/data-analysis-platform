# Exploratory Data Analysis: إحصائيات، تكرارات، group by، correlation، وعلاقات بين الأعمدة

import warnings

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency


def safe_name(name, taken):
    # لو اسم العمود زي اسم عمود في جدول النتيجة (count أو percent) نغيّره عشان مايحصلش تعارض
    return f"{name} (value)" if name in taken else name


def stats_table(df, cols):
    # Mean و Median و Mode و Std و Min و Max لكل عمود رقمي
    rows = []
    for col in cols:
        s = df[col].dropna()
        if s.empty:
            continue
        rows.append([col, int(s.count()), s.mean(), s.median(), s.mode()[0], s.std(), s.min(), s.max(), s.skew()])
    table = pd.DataFrame(rows, columns=["column", "count", "mean", "median", "mode", "std", "min", "max", "skew"])
    return table.set_index("column").round(2)


def frequency(series, top=15, multiselect=False):
    # عدد مرات كل قيمة، ونسبتها ("Unknown" اللي احنا حاطينها مكان الناقص مابتتعدش)
    series = series[series.astype(str) != "Unknown"]
    s = series.dropna().astype(str)
    if multiselect:
        # "Python;SQL;Java" تتقسم وكل لغة تتعد لوحدها
        s = s.str.split(";").explode().str.strip()
        s = s[s != ""]                            # "Python;" مابتعملش قيمة فاضية
        # نفس الاختيار مكرر في نفس الإجابة يتعد مرة واحدة
        s = s[~pd.MultiIndex.from_arrays([s.index, s]).duplicated()]
        base = series.notna().sum()               # النسبة من عدد اللي جاوبوا
    else:
        base = len(s)
    counts = s.value_counts().head(top)
    counts.index.name = safe_name(series.name, ["count", "percent"])
    return pd.DataFrame({"count": counts, "percent": (counts / max(base, 1) * 100).round(2)})


def to_ranges(series, limits=""):
    # نقسم عمود رقمي لفترات: بحدود المستخدم، أو أوتوماتيك
    edges = sorted({float(x) for x in limits.split(",") if x.strip()})
    if edges:
        return pd.cut(series, [-np.inf, *edges, np.inf])
    if series.nunique() <= 12:
        return series
    return pd.qcut(series, 5, duplicates="drop")


def groupby_agg(df, group_col, value_col, funcs, top=20, min_count=1, keep_order=False):
    # مثال: متوسط المرتب لكل دولة
    groups = df.groupby(group_col, observed=True)[value_col]
    table = groups.agg(funcs)[groups.count() >= min_count]
    if keep_order:
        # الفترات بتفضل بترتيبها الطبيعي
        table.index = table.index.astype(str)
    else:
        table = table.sort_values(funcs[0], ascending=False)
    table.index.name = safe_name(group_col, list(table.columns))
    return table.head(top).round(2)


def correlation(df, cols, method="pearson"):
    # العمود الثابت ملوش correlation (النتيجة NaN) فبنسكّت التحذير بس
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return df[cols].corr(method=method).round(2)


def strength(r):
    # وصف قوة الـ correlation بالكلام
    a = abs(r)
    level = "strong" if a >= 0.7 else "moderate" if a >= 0.3 else "weak" if a >= 0.1 else "no"
    direction = "positive" if r > 0 else "negative"
    return f"{level} {direction}" if level != "no" else "no clear"


def relationship(df, a, b):
    # بيختار طريقة التحليل حسب نوع العمودين
    num_a = pd.api.types.is_numeric_dtype(df[a])
    num_b = pd.api.types.is_numeric_dtype(df[b])
    data = df[[a, b]].dropna()
    if len(data) < 2:
        raise ValueError(f"Not enough rows where both {a} and {b} have a value.")

    if num_a and num_b:
        # رقمي ورقمي → correlation
        if data[a].nunique() < 2 or data[b].nunique() < 2:
            return "numeric-numeric", "One column has a single value, so correlation is not defined.", None
        r = data[a].corr(data[b])
        rho = data[a].corr(data[b], method="spearman")
        text = (f"Pearson r = {r:.2f} → {strength(r)} linear relationship. "
                f"Spearman = {rho:.2f} → {strength(rho)} monotonic relationship (Spearman is robust to outliers).")
        return "numeric-numeric", text, None

    if num_a != num_b:
        # نصي ورقمي → نقارن الرقم بين الفئات
        cat, num = (b, a) if num_a else (a, b)
        table = data.groupby(cat)[num].agg(["count", "mean", "median"]).sort_values("count", ascending=False).head(20)
        table.index.name = safe_name(cat, list(table.columns))
        spread = table["median"].max() - table["median"].min()
        text = f"Median {num} ranges from {table['median'].min():.2f} to {table['median'].max():.2f} " \
               f"across {cat} groups (difference {spread:.2f})."
        return "categorical-numeric", text, table.round(2)

    # نصي ونصي → جدول تقاطع + Cramér's V
    top_a = data[a].value_counts().index[:10]
    top_b = data[b].value_counts().index[:10]
    data = data[data[a].isin(top_a) & data[b].isin(top_b)]
    table = pd.crosstab(data[a], data[b])
    percents = (pd.crosstab(data[a], data[b], normalize="index") * 100).round(1)
    if min(table.shape) < 2:
        return "categorical-categorical", "Each column needs at least two categories to measure association.", percents
    p = chi2_contingency(table)[1]
    # من غير Yates correction، وإلا العلاقة التامة في جدول 2×2 ماتطلعش 1
    chi2 = chi2_contingency(table, correction=False)[0]
    v = np.sqrt(chi2 / (table.values.sum() * (min(table.shape) - 1)))
    p_text = "p-value < 0.0001" if p < 0.0001 else f"p-value = {p:.4f}"
    text = f"Cramér's V = {v:.2f} (0 = no association, 1 = perfect), {p_text}."
    return "categorical-categorical", text, percents
