# تجهيز الداتا للموديل: تعويض الناقص، Encoding، و Scaling

import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import LabelEncoder, MinMaxScaler, RobustScaler, StandardScaler

from data_cleaning import numeric_cols, text_cols


def fill_remaining(df, num_method, text_method, fit_rows=None):
    # الموديل مايقبلش NaN، فبنعوّض أي حاجة لسه ناقصة
    df = df.copy()
    fit = df if fit_rows is None else df.loc[fit_rows]
    for col in numeric_cols(df):
        if df[col].isnull().any() and num_method != "Keep":
            imputer = SimpleImputer(strategy=num_method.lower())
            df[col] = imputer.fit(fit[[col]].astype(float)).transform(df[[col]].astype(float)).ravel()
    for col in text_cols(df):
        if isinstance(df[col].dtype, pd.CategoricalDtype):
            df[col] = df[col].astype(object)
        if df[col].isnull().any() and text_method != "Keep":
            if text_method == "Mode" and fit[col].notna().sum() == 0:
                continue
            df[col] = df[col].fillna(fit[col].mode()[0] if text_method == "Mode" else "Unknown")
    return df


# كلمات ليها ترتيب معروف: لو كل قيم العمود منها نقترح Ordinal ونرتبها أوتوماتيك
ORDER_WORDS = {
    "very low": 0, "low": 1, "lower-middle": 2, "medium": 3, "middle": 3, "moderate": 3, "average": 3,
    "upper-middle": 4, "high": 5, "very high": 6,
    "poor": 1, "fair": 2, "good": 3, "very good": 4, "excellent": 5,
    "never": 0, "rarely": 1, "sometimes": 2, "often": 3, "always": 4,
    "very unfavorable": 1, "somewhat unfavorable": 2, "neutral": 3, "somewhat favorable": 4, "very favorable": 5,
    "strongly disagree": 1, "disagree": 2, "agree": 4, "strongly agree": 5,
}


def is_ordered(values):
    values = [str(v).lower() for v in values if str(v) != "Unknown"]
    return len(values) >= 3 and all(v in ORDER_WORDS for v in values)


def order_values(values):
    # "Unknown" (لو موجودة) في الأول، وبعدين حسب الترتيب المعروف
    return sorted(values, key=lambda v: -1 if v == "Unknown" else ORDER_WORDS.get(str(v).lower(), 99))


def suggest_encoding(series, n_rows):
    unique = series.nunique()
    if is_ordered(series.dropna().unique()):
        return "Ordinal"              # Low / Medium / High
    if unique > 0.9 * n_rows:
        return "Drop"                 # ID: كل قيمة مختلفة
    if series.dropna().astype(str).str.contains(";").mean() >= 0.2:
        return "Multi-hot"            # كذا إجابة في نفس الخانة
    if unique <= 15:
        return "One-Hot"              # فئات قليلة ومالهاش ترتيب
    return "Label"                    # فئات كتير: One-Hot هيعمل أعمدة كتير جدًا


def encode(df, methods, orders, drop_first=True, top_items=10, fit_rows=None):
    # مع الـ split الفئات بتتعلم من صفوف التدريب بس عشان مايحصلش data leakage
    df = df.copy()
    fit = df if fit_rows is None else df.loc[fit_rows]
    mappings = {}
    one_hot = []
    for col, method in methods.items():
        if method == "Drop":
            df = df.drop(columns=[col])
        elif method == "Label":
            # LabelEncoder بيدي كل فئة رقم بالترتيب الأبجدي
            encoder = LabelEncoder()
            # الناقص بيفضل NaN ومايتحولش لفئة اسمها "nan"
            known = df[col].notna()
            codes = pd.Series(float("nan"), index=df.index)
            encoder.fit(fit[col].dropna().astype(str))
            # فئة مش موجودة في التدريب بتاخد -1
            numbers = {cls: i for i, cls in enumerate(encoder.classes_)}
            codes[known] = df.loc[known, col].astype(str).map(numbers).fillna(-1)
            df[col] = codes.astype(int) if known.all() else codes
            mappings[col] = {cls: i for i, cls in enumerate(encoder.classes_)}
        elif method == "Ordinal":
            # الترتيب اللي المستخدم اختاره: أول قيمة = 0
            mapping = {value: i for i, value in enumerate(orders[col])}
            df[col] = df[col].astype(str).map(mapping)
            mappings[col] = mapping
        elif method == "One-Hot":
            # فئة جديدة في الـ test بتبقى كلها أصفار
            df[col] = pd.Categorical(df[col], categories=pd.Categorical(fit[col].dropna()).categories)
            one_hot.append(col)
        elif method == "Multi-hot":
            # عمود 0/1 لأشهر الإجابات: "Python;SQL" → Python=1, SQL=1
            items = fit[col].dropna().astype(str).str.split(";").explode().str.strip()
            items = items[items != "Unknown"]          # "Unknown" مش إجابة، مانعملهاش عمود
            for item in items.value_counts().index[:top_items]:
                name = f"{col}_{item}"
                df[name] = df[col].fillna("").astype(str).str.split(";").apply(
                    lambda parts: int(item in [p.strip() for p in parts]))
            df = df.drop(columns=[col])
    if one_hot:
        df = pd.get_dummies(df, columns=one_hot, drop_first=drop_first, dtype=int)
    return df, mappings


def scale(df, cols, method, fit_rows=None):
    # StandardScaler: المتوسط 0 والانحراف 1 — MinMaxScaler: كل القيم بين 0 و 1
    if not cols or method == "None":
        return df
    df = df.copy()
    scaler = {"StandardScaler": StandardScaler, "MinMaxScaler": MinMaxScaler, "RobustScaler": RobustScaler}[method]()
    scaler.fit(df[cols] if fit_rows is None else df.loc[fit_rows, cols])
    df[cols] = scaler.transform(df[cols])
    return df
