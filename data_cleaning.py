# كل عمليات تنضيف الداتا: النصوص، الأنواع، المكرر، القيم الغلط، الـ Outliers، والقيم الناقصة

import re

import numpy as np
import pandas as pd
from sklearn.impute import KNNImputer

# قيم نصية معناها "مفيش إجابة"
PLACEHOLDERS = ["unknown", "not specified", "n/a", "na", "?", "none", "null", "nan", "-", "", "missing",
                "not available", "n.a.", "#n/a", "no data"]


# ------------------------------------------------------------
# معرفة نوع الأعمدة
# ------------------------------------------------------------
def numeric_cols(df):
    """Return the names of the numeric columns."""
    return df.select_dtypes(include="number").columns.tolist()


def text_cols(df):
    """Return the names of the non-numeric (text / category / date) columns."""
    return df.select_dtypes(exclude="number").columns.tolist()


def is_multiselect(series):
    """True if at least 20% of the values hold several answers split by ';' (e.g. languages)."""
    # عمود فيه أكتر من إجابة في نفس الخانة مفصولين بـ ; (زي اللغات)
    values = series.dropna().astype(str)
    if len(values) == 0:
        return False
    return values.str.contains(";").mean() >= 0.2


def looks_numeric(series):
    """True if a text column is really numbers: 90% or more of its values convert with to_number()."""
    # عمود نصي بس أغلب قيمه أرقام ("12" أو " 125000 " أو "Less than 1 year")
    values = series.dropna().astype(str).str.strip()
    values = values[~values.str.lower().isin(PLACEHOLDERS)]
    if len(values) == 0:
        return False
    return to_number(values).notna().mean() >= 0.9


def looks_datetime(series):
    """True if 90% or more of a text column looks like dates and pandas can parse them."""
    # عمود نصي أغلبه تواريخ ("2021-05-03" أو "03/05/2021")
    values = series.dropna().astype(str).str.strip()
    if len(values) == 0 or not values.str.contains(r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}").mean() >= 0.9:
        return False
    return pd.to_datetime(values, errors="coerce", format="mixed").notnull().mean() >= 0.9


def detect_id_cols(df):
    """Find ID columns: the name ends with 'id' and more than 95% of the values are unique."""
    # الـ ID بيتحدد من اسم العمود + إن قيمه تقريبًا مختلفة
    ids = []
    for col in df.columns:
        named = re.search(r"(?i:(^|[_\s])id$)|Id$|ID$", str(col))
        if named and df[col].nunique() / max(len(df), 1) > 0.95:
            ids.append(col)
    return ids


def column_summary(df):
    """One row per column: dtype, kind, unique count, missing count and %, and an example value."""
    # جدول بكل عمود: نوعه، عدد القيم المختلفة، الناقص، ومثال
    return pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "kind": ["Numerical" if pd.api.types.is_numeric_dtype(df[c]) else
                 ("Multi-select" if is_multiselect(df[c]) else "Categorical") for c in df.columns],
        "unique": df.nunique(),
        "missing": df.isnull().sum(),
        "missing %": (df.isnull().mean() * 100).round(2),
        "example": [str(df[c].dropna().iloc[0]) if df[c].notna().any() else "" for c in df.columns],
    })


# ------------------------------------------------------------
# تنضيف النصوص
# ------------------------------------------------------------
def standardize_text(df, cols):
    """Strip extra spaces and unify letter case; every spelling becomes the most frequent one.
    Example: ' EMPLOYED ' and 'employed' -> 'Employed'."""
    # شيل المسافات الزيادة، ووحّد الحروف: كل الأشكال (" EMPLOYED ", "employed")
    # بتبقى الشكل الأكتر تكرارًا ("Employed")
    df = df.copy()
    for col in cols:
        # strip = شيل المسافات من الأول والآخر، و \s+ = أي مسافات ورا بعض تبقى مسافة واحدة
        s = df[col].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
        key = s.str.lower()
        # لكل شكل بالحروف الصغيرة، نختار الكتابة الأكتر تكرارًا
        values = s.value_counts().index                  # مترتبة من الأكتر للأقل
        most_common = pd.Series(values, index=values.str.lower())
        most_common = most_common[~most_common.index.duplicated()]
        # كل قيمة بتتبدل بالكتابة الأكتر تكرارًا للكلمة دي
        s = key.map(most_common)
        df[col] = s.astype(object).where(s.notna(), np.nan)
    return df


def count_inconsistent(df):
    """Count, per text column, how many values change after standardize_text()."""
    # كام قيمة في كل عمود مكتوبة بشكل مختلف (حروف أو مسافات)
    result = {}
    for col in text_cols(df):
        s = df[col].dropna().astype(str)
        fixed = standardize_text(df[[col]], [col])[col].loc[s.index]
        bad = int((s != fixed.astype(str)).sum())
        if bad:
            result[col] = bad
    return pd.Series(result, name="inconsistent values", dtype=int)


def replace_placeholders(df, cols):
    """Turn placeholder words (see PLACEHOLDERS) into real NaN so pandas counts them as missing."""
    # "Unknown" و "N/A" و "?" تبقى NaN حقيقية
    df = df.copy()
    for col in cols:
        s = df[col].astype("string").str.strip()
        # mask = أي خانة الشرط فيها True تبقى NaN (يعني لو الكلمة موجودة في PLACEHOLDERS)
        df[col] = df[col].mask(s.str.lower().isin(PLACEHOLDERS).fillna(False))
    return df


# ------------------------------------------------------------
# تحويل الأنواع
# ------------------------------------------------------------
def to_number(series):
    """Convert text to numbers: '$1,200' -> 1200, '5 years' -> 5, 'Less than 1 year' -> 0.5,
    'More than 50 years' -> 50. Anything unclear (e.g. '10 to 20') becomes NaN."""
    # بنقبل الرقم ومعاه عملة أو % أو وحدة سنين بس. أي وصف تاني ("10 to 20") يبقى NaN
    # القاعدتين الواضحتين: "Less than N" = N/2 و "More than N" = N
    s = series.astype("string").str.strip().str.lower().str.replace(",", "", regex=False)
    # errors="coerce" = أي قيمة مش رقم تبقى NaN بدل ما يطلع Error
    direct = pd.to_numeric(s, errors="coerce").astype(float)
    unit = r"(?:\s*(?:years?|yrs?))?"
    money = r"(?:\$|€|£|egp|usd|eur)?"
    plain = s.str.extract(rf"^{money}\s*(-?\d+(?:\.\d+)?)\s*(?:%|\$|€|£|egp|usd|eur)?{unit}$")[0]
    # "Less than 1 year" بتبقى نص الرقم = 0.5، و "More than 50 years" بتبقى 50
    # "Less than 1 year" -> half of the number (0.5)
    less = s.str.extract(rf"^less than\s+(\d+(?:\.\d+)?){unit}$")[0]
    more = s.str.extract(rf"^more than\s+(\d+(?:\.\d+)?){unit}$")[0]
    result = direct.fillna(pd.to_numeric(plain, errors="coerce"))
    result = result.fillna(pd.to_numeric(less, errors="coerce") / 2)
    return result.fillna(pd.to_numeric(more, errors="coerce")).astype(float)


def convert_types(df, conversions):
    """Apply the chosen conversion per column: Numeric, Text, Category or Datetime."""
    df = df.copy()
    for col, new_type in conversions.items():
        if new_type == "Numeric":
            df[col] = to_number(df[col])
        elif new_type == "Text":
            df[col] = df[col].astype("string").astype(object).where(df[col].notna(), np.nan)
        elif new_type == "Category":
            df[col] = df[col].astype("category")
        elif new_type == "Datetime":
            df[col] = pd.to_datetime(df[col], errors="coerce", format="mixed")
    return df


# ------------------------------------------------------------
# القيم الغلط والـ Outliers
# ------------------------------------------------------------
def apply_ranges(df, ranges):
    """Set values outside the valid range [low, high] to NaN. ranges = {column: (low, high)}."""
    # أي رقم برّه المدى المنطقي يبقى NaN (زي سن 150 أو مرتب بالسالب)
    df = df.copy()
    for col, (low, high) in ranges.items():
        # الصفوف اللي القيمة فيها أقل من الحد الأدنى "أو" (|) أكبر من الأعلى تبقى NaN
        df.loc[(df[col] < low) | (df[col] > high), col] = np.nan
    return df


def replace_values(df, replacements):
    """Set the values the user picked as invalid (e.g. '999') to NaN. replacements = {column: [values]}."""
    # قيم معينة المستخدم اختارها تبقى NaN (زي "999" في عمود السن)
    df = df.copy()
    for col, values in replacements.items():
        df[col] = df[col].mask(df[col].astype(str).isin(values))
    return df


def iqr_bounds(series, k=1.5):
    """Return (lower, upper) outlier limits with the IQR rule:
    IQR = Q3 - Q1, lower = Q1 - k*IQR, upper = Q3 + k*IQR (k = 1.5 by default)."""
    # قاعدة الـ IQR: أي قيمة أقل من Q1 - 1.5*IQR أو أكبر من Q3 + 1.5*IQR تبقى outlier
    # Q1 = القيمة اللي 25% من الداتا أقل منها، و Q3 = اللي 75% أقل منها
    q1, q3 = series.quantile(0.25), series.quantile(0.75)
    iqr = q3 - q1
    # بترجع الحدين: أي قيمة برّه المدى ده تبقى outlier
    return q1 - k * iqr, q3 + k * iqr


def outlier_table(df, cols, k=1.5):
    """Table of IQR bounds, outlier count and outlier % for each numeric column."""
    rows = []
    for col in cols:
        s = df[col].dropna()
        if s.empty:
            continue
        low, high = iqr_bounds(s, k)
        count = int(((s < low) | (s > high)).sum())
        rows.append([col, round(low, 2), round(high, 2), count, round(count / len(s) * 100, 2)])
    return pd.DataFrame(rows, columns=["column", "lower bound", "upper bound", "outliers", "outliers %"])


def handle_outliers(df, methods, k=1.5):
    """Treat outliers per column: 'Cap' to the bound, 'Remove rows', 'Set to NaN', or 'Keep'."""
    # methods = {عمود: "Remove rows" أو "Cap" أو "Set to NaN" أو "Keep"}
    df = df.copy()
    for col, method in methods.items():
        if method == "Keep":
            continue
        low, high = iqr_bounds(df[col].dropna(), k)
        # mask = True للصفوف اللي فيها outlier
        mask = (df[col] < low) | (df[col] > high)
        if method == "Remove rows":
            # ~ معناها "عكس": بنسيب الصفوف اللي مش outlier بس
            df = df[~mask]
        elif method == "Cap":
            df[col] = df[col].clip(low, high)        # القيمة الكبيرة تبقى الحد الأعلى
        elif method == "Set to NaN":
            df.loc[mask, col] = np.nan
    return df


# ------------------------------------------------------------
# المكرر
# ------------------------------------------------------------
def near_key(df, id_cols):
    """Build a comparison copy where ID suffixes like _DUP / _COPY are removed,
    so '12544_DUP' matches '12544' when looking for near duplicates."""
    # near duplicate: نفس الإجابات + نفس الـ ID بعد ما نشيل أي حروف زيادة ("12544_DUP" = "12544")
    others = [c for c in df.columns if c not in id_cols]
    key = df[others].copy()
    for col in id_cols:
        # بنشيل لاحقة النسخ المعروفة بس (_DUP / _COPY)، فـ "AB-123" و "CD123" يفضلوا مختلفين
        ids = df[col].astype(str).str.strip().str.upper()
        # remove copy suffixes so "12544_DUP" becomes "12544"
        key["_id_" + col] = ids.str.replace(r"[\s_\-]*(?:DUPLICATE|DUP|COPY)[\s_\-]*\d*$", "", regex=True)
    return key


def duplicate_counts(df, id_cols):
    """Return (exact duplicates, near duplicates). Near duplicates do not include exact ones."""
    # duplicated() = True لأي صف متطابق مع صف قبله في كل الأعمدة
    exact = int(df.duplicated().sum())
    # بنطرح الـ exact عشان مانعدّش نفس الصف مرتين
    near = int(near_key(df, id_cols).duplicated().sum()) - exact if id_cols else 0
    return exact, max(near, 0)


def remove_duplicates(df, id_cols, near, exact=True):
    """Drop exact and/or near duplicate rows, only the kinds the user selected."""
    # كل نوع بيتمسح بس لو المستخدم اختاره
    is_exact = df.duplicated()
    keep = ~is_exact if exact else pd.Series(True, index=df.index)
    if near and id_cols:
        # بنشيل الـ near duplicates اللي مش exact (الـ exact اتشالت فوق)
        keep &= ~(near_key(df, id_cols).duplicated() & ~is_exact)
    return df[keep]


# ------------------------------------------------------------
# القيم الناقصة
# ------------------------------------------------------------
def missing_table(df):
    """Missing count and missing % for every column that has missing values, largest first."""
    # isnull() = True للخانات الفاضية، و sum() بتعدّهم في كل عمود
    counts = df.isnull().sum()
    counts = counts[counts > 0].sort_values(ascending=False)
    return pd.DataFrame({"missing": counts, "missing %": (counts / len(df) * 100).round(2)})


def suggest_missing(series, drop_threshold):
    """Suggest a missing-value method: Drop column if above the threshold; numeric -> Mean (symmetric)
    or Median (skewed) up to 30%, else Keep empty; text -> Mode up to 5%, else Fill 'Unknown'."""
    # القواعد:
    # - الناقص أكتر من الحد → نحذف العمود
    # - رقمي: ناقص قليل (≤ 30%) → Mean لو متماثل، Median لو مايل. كتير → نسيبه فاضي
    # - نصي: ناقص قليل (≤ 5%) → Mode. كتير → فئة جديدة "Unknown" عشان مانغيّرش التوزيع
    # نسبة الناقص في العمود = عدد الفاضي ÷ عدد الصفوف × 100
    ratio = series.isnull().mean() * 100
    if ratio > drop_threshold:
        return "Drop column"
    if pd.api.types.is_numeric_dtype(series):
        if ratio > 30:
            return "Keep empty"
        # skew قريب من 0 = الداتا متماثلة فنستخدم Mean، ولو مايلة نستخدم Median لأنه مش بيتأثر بالقيم الكبيرة
        return "Mean" if abs(series.skew()) < 0.5 else "Median"
    return "Mode" if ratio <= 5 else "Fill 'Unknown'"


def knn_values(df, col):
    """Estimate missing values of one column from the 5 most similar rows (KNNImputer),
    after scaling the numeric columns so no column dominates the distance."""
    # KNNImputer: بيعوض من أقرب 5 صفوف شبهها في الأعمدة الرقمية (بعد توحيد المقياس)
    nums = [c for c in numeric_cols(df) if df[c].notna().any() and not str(c).lower().endswith("id")]
    # بنوحد المقياس الأول، عشان عمود زي المرتب (أرقام كبيرة) مايتحكمش في حساب المسافة
    scaled = (df[nums] - df[nums].mean()) / df[nums].std().replace(0, 1)
    filled = KNNImputer(n_neighbors=5).fit_transform(scaled)
    # بنرجّع القيم لمقياسها الأصلي (عكس التوحيد اللي عملناه فوق)
    values = filled[:, nums.index(col)] * (df[col].std() or 1) + df[col].mean()
    return pd.Series(values, index=df.index).round(2)


def fill_missing(df, methods):
    """Apply the chosen method to each column and return (new DataFrame, log table of what was filled)."""
    df = df.copy()
    log = []
    for col, method in methods.items():
        count = int(df[col].isnull().sum())
        value = "-"
        if isinstance(df[col].dtype, pd.CategoricalDtype):
            df[col] = df[col].astype(object)
        # عمود فاضي بالكامل: مفيش Mean أو Median أو Mode نحسبه
        if method in ("Mean", "Median", "Mode", "KNN") and df[col].notna().sum() == 0:
            method = "Keep empty"
        if method == "Drop column":
            df = df.drop(columns=[col])
        elif method == "Drop rows":
            df = df.dropna(subset=[col])
        elif method == "Mean":
            value = round(df[col].mean(), 2)
        elif method == "Median":
            value = round(df[col].median(), 2)
        elif method == "Mode":
            value = df[col].mode()[0]
        elif method == "Fill 'Unknown'":
            value = "Unknown"
        elif method == "Fill 0":
            value = 0
        elif method == "KNN":
            df[col] = df[col].fillna(knn_values(df, col))
            value = "-"
        # fillna = بنحط القيمة اللي اخترناها مكان كل خانة فاضية
        if value != "-":
            df[col] = df[col].fillna(value)
        log.append([col, count, method, str(value)])
    return df, pd.DataFrame(log, columns=["column", "missing", "method", "filled with"])


def sentinels(series, rare):
    """Pick rare values that are pure numbers (e.g. 999, -3) inside a mostly-text column as invalid."""
    # نختار تلقائيًا بس الأرقام الغريبة (999 أو -3) جوه عمود أغلبه نصوص، مش الفئات النادرة الحقيقية
    numeric = r"-?\d+(\.\d+)?"
    if series.dropna().astype(str).str.fullmatch(numeric).mean() >= 0.5:
        return []
    return [str(v) for v in rare if pd.Series([str(v)]).str.fullmatch(numeric)[0]]


def default_max(name, series):
    """Suggested maximum for a valid range: 100 for age, 70 for years of experience,
    otherwise the largest real value (ignoring codes like 999999999)."""
    # حد منطقي للسن وسنين الخبرة، وغير كده أكبر قيمة حقيقية (من غير أكواد زي 999999999)
    s = series.dropna()
    text = name.lower()
    if re.search(r"(^|[_\s])age($|[_\s])", text):
        s = s[s <= 100]
    elif "years" in text or "exp" in text:
        s = s[s <= 70]
    else:
        codes = s.astype(str).str.fullmatch(r"(9{3,}|8{3,})(\.0)?") & (s > 10 * s.quantile(0.99))
        s = s[~codes]
    return float(s.max() if len(s) else series.max())
