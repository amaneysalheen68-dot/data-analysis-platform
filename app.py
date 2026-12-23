# Automated Data Analysis & Visualization Platform
# التطبيق بيشتغل على أي داتا سيت (CSV أو Excel) من غير ما نغيّر الكود
# التشغيل: streamlit run app.py


import pandas as pd
import streamlit as st
from sklearn.model_selection import train_test_split

import dashboard
import visualization as charts
from data_cleaning import (default_max, sentinels, apply_ranges, looks_datetime, column_summary, convert_types, count_inconsistent, detect_id_cols,
                          duplicate_counts, fill_missing, handle_outliers, is_multiselect, looks_numeric,
                          missing_table, numeric_cols, outlier_table, remove_duplicates, replace_placeholders,
                          replace_values, standardize_text, suggest_missing, text_cols)
from export import safe_download
from data_analysis import correlation, frequency, groupby_agg, relationship, stats_table, strength, to_ranges
from data_loader import list_sheets, read_file
from preprocessing import encode, fill_remaining, is_ordered, order_values, scale, suggest_encoding
from reports import html_report, pdf_report, to_excel

st.set_page_config(page_title="Data Analysis Platform", layout="wide")


@st.cache_data(show_spinner="Reading file...")
def load(file, sheet):
    return read_file(file, sheet)


# ============================================================
# Sidebar: رفع الملف
# ============================================================
st.sidebar.title("Data Analysis Platform")
uploaded = st.sidebar.file_uploader("Upload a dataset", type=["csv", "xlsx", "xls"])

st.title("Automated Data Analysis & Visualization Platform")
st.caption("Upload → Clean → Explore → Visualize → Preprocess → Export")

if uploaded is None:
    st.info("Upload any CSV or Excel file from the sidebar to start. "
            "The app detects the columns and their types automatically.")
    st.stop()

sheet = None
try:
    if uploaded.name.lower().endswith((".xlsx", ".xls")):
        sheet = st.sidebar.selectbox("Sheet", list_sheets(uploaded))
    raw = load(uploaded, sheet)
except Exception as error:
    st.error(f"Could not read the file: {error}")
    st.stop()

if raw.empty:
    st.error("The file has no rows.")
    st.stop()
if raw.isna().all().all():
    st.error("All cells in this file are empty. Upload a file that contains data.")
    st.stop()

# اسم مميز للملف: لما الملف يتغيّر كل الاختيارات ترجع لاقتراحاتها
fid = f"{uploaded.name}_{sheet}"
st.sidebar.success(f"{raw.shape[0]:,} rows x {raw.shape[1]} columns")

tabs = st.tabs(["Dashboard", "Data Explorer", "Data Cleaning", "Exploratory Analysis",
                "Visualization", "Data Preprocessing", "Export & Download"])
tab_dash, tab_explore, tab_clean, tab_eda, tab_viz, tab_prep, tab_export = tabs


# ============================================================
# Data Explorer: شكل الداتا الخام
# ============================================================
with tab_explore:
    nums_raw, cats_raw = numeric_cols(raw), text_cols(raw)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows", f"{raw.shape[0]:,}")
    c2.metric("Columns", raw.shape[1])
    c3.metric("Numerical columns", len(nums_raw))
    c4.metric("Categorical columns", len(cats_raw))

    st.subheader("Columns and data types")
    st.dataframe(column_summary(raw), width="stretch")

    n = st.slider("Rows to show", 5, 50, 10)
    st.subheader("First rows")
    st.dataframe(raw.head(n))
    st.subheader("Last rows")
    st.dataframe(raw.tail(n))

    c1, c2 = st.columns(2)
    c1.write("**Numerical columns:** " + (", ".join(nums_raw) or "-"))
    c2.write("**Categorical columns:** " + (", ".join(cats_raw) or "-"))

    st.subheader("Descriptive statistics")
    if nums_raw:
        st.dataframe(raw.describe().T)
    if cats_raw:
        st.dataframe(raw[cats_raw].astype(str).describe().T)


# ============================================================
# Data Cleaning: كل خطوة المستخدم يختار يعملها ولا لأ
# ============================================================
with tab_clean:
    st.info("Text cleanup, placeholder handling, duplicate removal are applied by default; "
            "missing values are filled only if you choose to. Untick or change any step below.")
    steps = []          # سجل بالخطوات اللي اتعملت (بيدخل في التقرير)
    df = raw.copy()
    raw_ids = detect_id_cols(raw)      # أعمدة الـ ID مابنغيرش فيها حاجة

    # ---------- 1) النصوص ----------
    st.subheader("1. Text formatting")
    inconsistent = count_inconsistent(raw)
    if not inconsistent.empty:
        st.write("Columns with inconsistent case or extra spaces:")
        st.dataframe(inconsistent.to_frame().T)
    fix_text = st.checkbox("Strip extra spaces and unify letter case", value=True, key=f"txt_{fid}")
    fix_hidden = st.checkbox("Treat 'Unknown' / 'N/A' / 'Not Specified' / '?' as missing", value=True,
                             key=f"ph_{fid}")
    if fix_text:
        df = standardize_text(df, [c for c in text_cols(df) if c not in raw_ids])
        steps.append("Stripped extra spaces and unified text case (most common spelling kept).")
    if fix_hidden:
        before = int(df.isnull().sum().sum())
        df = replace_placeholders(df, text_cols(df))
        steps.append(f"Turned {int(df.isnull().sum().sum()) - before:,} placeholder values "
                     f"('Unknown', 'N/A', ...) into real missing values.")

    # ---------- 2) القيم الغلط في الأعمدة النصية ----------
    st.subheader("2. Invalid values in categorical columns")
    st.caption("Review rare values before removing them. Only odd numbers in text columns "
               "(such as 999 or -3 in an age-group column) are preselected.")
    suggested_bad = {}
    # بنستثني الـ ID، والأعمدة اللي هتتحول لأرقام، والأعمدة متعددة الإجابات
    for col in [c for c in text_cols(df) if c not in raw_ids and not looks_numeric(df[c])
                and not is_multiselect(df[c])]:
        counts = df[col].value_counts()
        if 3 <= len(counts) <= 60:
            rare = counts[counts == 1].index.tolist()
            if 0 < len(rare) <= 10:
                suggested_bad[col] = rare
    approved = st.checkbox("I reviewed the suggested invalid values and ranges: apply them",
                           value=False, key=f"ok_{fid}")
    if not approved:
        st.warning("Suggestions in steps 2 and 4 are not applied yet. Review them, then tick the box above.")
    bad_cols = st.multiselect("Columns to fix", text_cols(df), default=list(suggested_bad), key=f"badc_{fid}")
    replacements = {}
    for col in bad_cols:
        options = df[col].value_counts().sort_values().index.astype(str).tolist()     # النادر الأول
        replacements[col] = st.multiselect(f"Values in {col} to set as missing", options,
                                           default=sentinels(df[col], suggested_bad.get(col, [])),
                                           key=f"badv_{fid}_{col}")
    replacements = {c: v for c, v in replacements.items() if v}
    invalid = 0          # عدد القيم الغلط اللي اتمسحت
    if replacements and approved:
        nulls = int(df.isnull().sum().sum())
        df = replace_values(df, replacements)
        invalid += int(df.isnull().sum().sum()) - nulls
        steps.append("Set invalid values to missing: " +
                     "; ".join(f"{c} ({', '.join(v)})" for c, v in replacements.items()) + ".")

    # ---------- 3) الأنواع ----------
    st.subheader("3. Data types")
    detected = [c for c in text_cols(df) if c not in raw_ids and not is_multiselect(df[c]) and looks_numeric(df[c])]
    c1, c2 = st.columns(2)
    to_num = c1.multiselect("Convert to Numeric (auto-detected)", text_cols(df), default=detected, key=f"num_{fid}")
    to_text = c2.multiselect("Convert to Text", [c for c in numeric_cols(df)], key=f"tx_{fid}")
    c1, c2 = st.columns(2)
    dates = [c for c in text_cols(df) if c not in raw_ids and c not in detected and looks_datetime(df[c])]
    to_date = c1.multiselect("Convert to Datetime (auto-detected)", text_cols(df), default=dates, key=f"dt_{fid}")
    to_cat = c2.multiselect("Convert to Category", text_cols(df), key=f"cat_{fid}")
    conversions = {**{c: "Numeric" for c in to_num}, **{c: "Text" for c in to_text},
                   **{c: "Datetime" for c in to_date}, **{c: "Category" for c in to_cat}}
    if conversions:
        df = convert_types(df, conversions)
        steps.append("Converted types: " + ", ".join(f"{c} → {t}" for c, t in conversions.items()) + ".")

    # ---------- 4) المدى المنطقي ----------
    st.subheader("4. Valid ranges for numbers")
    # اقتراح: أعمدة فيها أرقام بالسالب مع إن أغلبها موجب (زي سنين خبرة -4)
    suggest_range = [c for c in numeric_cols(df)
                     if ((df[c] < 0).any() and (df[c].dropna() >= 0).mean() > 0.95)
                     or (c.lower() == "age" and (df[c] > 120).any())]
    range_cols = st.multiselect("Columns with a valid range (outside → missing)", numeric_cols(df),
                                default=suggest_range, key=f"rng_{fid}")
    ranges = {}
    for col in range_cols:
        r1, r2 = st.columns(2)
        low_default = 0.0 if col in suggest_range else float(df[col].min())
        low = r1.number_input(f"{col}: min", value=low_default, key=f"lo_{fid}_{col}")
        high = r2.number_input(f"{col}: max", value=default_max(col, df[col]), key=f"hi_{fid}_{col}")
        ranges[col] = (low, high)
    if ranges and approved:
        before = int(df.isnull().sum().sum())
        df = apply_ranges(df, ranges)
        invalid += int(df.isnull().sum().sum()) - before
        steps.append(f"Values outside valid ranges set to missing ({int(df.isnull().sum().sum()) - before}): " +
                     ", ".join(f"{c} [{lo:g}, {hi:g}]" for c, (lo, hi) in ranges.items()) + ".")

    # ---------- 5) المكرر ----------
    st.subheader("5. Duplicate rows")
    id_cols = st.multiselect("ID columns (ignored when looking for near duplicates)", df.columns.tolist(),
                             default=raw_ids, key=f"id_{fid}")
    exact, near = duplicate_counts(df, id_cols)
    c1, c2 = st.columns(2)
    c1.metric("Exact duplicates", exact)
    c2.metric("Near duplicates (same row, different ID)", near)
    drop_exact = c1.checkbox("Remove exact duplicates", value=True, key=f"de_{fid}")
    drop_near = c2.checkbox("Remove near duplicates", value=True, key=f"dn_{fid}")
    if drop_exact or drop_near:
        rows_before = len(df)
        df = remove_duplicates(df, id_cols, near=drop_near, exact=drop_exact)
        steps.append(f"Removed {rows_before - len(df)} duplicate rows.")

    # ---------- 6) الـ Outliers بطريقة IQR ----------
    st.subheader("6. Outliers (IQR method)")
    k = st.slider("IQR multiplier (1.5 is standard)", 1.0, 3.0, 1.5, 0.5, key=f"k_{fid}")
    out_table = outlier_table(df, numeric_cols(df), k)
    st.dataframe(out_table, hide_index=True)
    c1, c2 = st.columns(2)
    out_cols = c1.multiselect("Handle outliers in", numeric_cols(df), key=f"oc_{fid}")
    out_method = c2.selectbox("Method", ["Cap", "Remove rows", "Set to NaN"], key=f"om_{fid}",
                              help="Cap: replace with the IQR limit. Remove rows: delete them. "
                                   "Set to NaN: handle them with missing values.")
    if out_cols:
        df = handle_outliers(df, {c: out_method for c in out_cols}, k)
        steps.append(f"Outliers (IQR x {k}) in {', '.join(out_cols)}: {out_method}.")

    # ---------- 7) القيم الناقصة ----------
    st.subheader("7. Missing values")
    table = missing_table(df)
    miss_methods = {}
    if table.empty:
        st.success("No missing values.")
    else:
        c1, c2 = st.columns([1, 1])
        c1.dataframe(table)
        c2.plotly_chart(charts.missing_bar(table), width="stretch", key="chart7")
        threshold = st.slider("Drop a column when its missing % is above", 30, 100, 70, 5, key=f"thr_{fid}",
                              help="Columns that are mostly empty carry little information.")
        st.caption("Suggestions (used only when filling is ticked): above the threshold → drop column. Numeric: up to 30% → Mean if |skew| < 0.5 "
                   "else Median, more → keep empty. Text: up to 5% → Mode, more → new 'Unknown' category.")
        # الافتراضي: نسيب الناقص فاضي عشان التحليل يبقى على الإجابات الحقيقية بس
        use_fill = st.checkbox("Fill missing values with the suggested methods", value=False, key=f"fill_{fid}")
        with st.expander("Method for each column (change any one)", expanded=False):
            for col in table.index:
                numeric = pd.api.types.is_numeric_dtype(df[col])
                options = ["Mean", "Median", "Mode", "KNN", "Fill 0", "Drop rows", "Drop column", "Keep empty"] if numeric \
                    else ["Mode", "Fill 'Unknown'", "Drop rows", "Drop column", "Keep empty"]
                suggestion = suggest_missing(df[col], threshold)
                if not use_fill:
                    suggestion = "Keep empty"
                label = f"{col} ({table.loc[col, 'missing %']}% missing" + \
                        (f", skew {df[col].skew():.2f})" if numeric else ")")
                miss_methods[col] = st.selectbox(label, options, index=options.index(suggestion),
                                                 key=f"m_{fid}_{col}_{threshold}_{use_fill}")
    df, miss_log = fill_missing(df, miss_methods)
    if not miss_log.empty:
        st.dataframe(miss_log, hide_index=True)
        steps.append("Missing values: " + "; ".join(f"{r.column} → {r.method}" for r in miss_log.itertuples()) + ".")

    cleaned = df
    if cleaned.empty or cleaned.shape[1] == 0:
        st.error("These cleaning options remove all the data. Raise the drop threshold or change the methods.")
        st.stop()
    st.success(f"Cleaned data: {cleaned.shape[0]:,} rows x {cleaned.shape[1]} columns   |   "
               f"missing cells left: {int(cleaned.isnull().sum().sum()):,}")

    # قبل وبعد لأي عمود
    with st.expander("Before / After for one column"):
        col = st.selectbox("Column", [c for c in raw.columns if c in cleaned.columns], key=f"ba_{fid}")
        b1, b2 = st.columns(2)
        b1.write("Before")
        b1.dataframe(raw[col].value_counts(dropna=False).head(15))
        b2.write("After")
        b2.dataframe(cleaned[col].value_counts(dropna=False).head(15))


# ============================================================
# Sidebar: فلتر تفاعلي بيأثر على التحليل والرسومات
# ============================================================
st.sidebar.header("Filter rows")


def reset_filters():
    for key in list(st.session_state):
        if key.startswith((f"f_{fid}", f"fs_{fid}_", f"fv_{fid}_")):
            del st.session_state[key]


filtered = cleaned
filter_cols = st.sidebar.multiselect("Filter by", cleaned.columns.tolist(), key=f"f_{fid}")
for col in filter_cols:
    if pd.api.types.is_numeric_dtype(cleaned[col]):
        low, high = float(cleaned[col].min()), float(cleaned[col].max())
        if not low < high:
            st.sidebar.caption(f"{col} has one value, nothing to filter.")
            continue
        chosen = st.sidebar.slider(col, low, high, (low, high), key=f"fs_{fid}_{col}")
        filtered = filtered[filtered[col].between(*chosen) | filtered[col].isna()]
    else:
        values = cleaned[col].dropna().astype(str).value_counts().index[:100].tolist()
        chosen = st.sidebar.multiselect(col, values, key=f"fv_{fid}_{col}")
        if chosen:
            filtered = filtered[filtered[col].astype(str).isin(chosen)]
if filter_cols:
    st.sidebar.write(f"Rows after filter: {len(filtered):,}")
    st.sidebar.button("Reset filters", on_click=reset_filters)
if filtered.empty:
    st.sidebar.warning("No rows match these filters, so they are not applied.")
    filtered = cleaned

nums = [c for c in numeric_cols(filtered) if c not in id_cols]
cats = [c for c in text_cols(filtered) if c not in id_cols]
multi = [c for c in cats if is_multiselect(filtered[c])]


# ============================================================
# Exploratory Data Analysis
# ============================================================
with tab_eda:
    st.subheader("Descriptive statistics")
    if nums:
        st.dataframe(stats_table(filtered, nums))
    else:
        st.info("No numerical columns.")

    st.subheader("Frequency distribution")
    if cats:
        c1, c2 = st.columns([2, 1])
        col = c1.selectbox("Column", cats, key=f"fr_{fid}")
        top = c2.slider("Top values", 5, 30, 10, key=f"frt_{fid}")
        is_multi = col in multi
        if is_multi:
            st.caption("Multi-select column: answers separated by ';' are counted one by one. "
                       "Percent = share of respondents who answered.")
        freq = frequency(filtered[col], top, is_multi)
        c1, c2 = st.columns([1, 2])
        c1.dataframe(freq)
        c2.plotly_chart(charts.bar(filtered, col, top=top, multiselect=is_multi), width="stretch", key="chart8")

    st.subheader("Group by and aggregation")
    # التجميع بعمود نصي، أو بعمود رقمي بعد ما نقسمه لفترات
    group_options = [c for c in cats if c not in multi] + nums
    if nums and group_options:
        c1, c2, c3 = st.columns(3)
        group_col = c1.selectbox("Group by", group_options, key=f"g_{fid}")
        value_col = c2.selectbox("Value", [c for c in nums if c != group_col], key=f"gv_{fid}")
        funcs = c3.multiselect("Aggregations (the first one sorts the table)",
                               ["count", "mean", "median", "min", "max", "std", "sum"],
                               default=["median", "mean", "count"], key=f"gf_{fid}")
        data = filtered
        c1, c2 = st.columns(2)
        min_rows = c1.number_input("Minimum rows per group", 1, 100000, 1, key=f"gm_{fid}")
        numeric_group = group_col in nums
        if numeric_group:
            text = c2.text_input("Range limits, e.g. 10, 20, 30 (empty = automatic)", key=f"gb_{fid}_{group_col}")
            try:
                data = data.assign(**{group_col: to_ranges(data[group_col], text)})
            except ValueError:
                st.warning("Write the range limits as numbers separated by commas.")
        if funcs and value_col:
            table = groupby_agg(data, group_col, value_col, funcs, min_count=min_rows, keep_order=numeric_group)
            if table.empty:
                st.info("No group has that many rows.")
            else:
                c1, c2 = st.columns(2)
                c1.dataframe(table, width="stretch")
                c2.plotly_chart(charts.group_bar(table, funcs[0], value_col), width="stretch", key="chart10")
    else:
        st.info("Group by needs at least one numerical column.")

    st.subheader("Correlation analysis")
    if len(nums) >= 2:
        method = st.radio("Method", ["pearson", "spearman"], horizontal=True, key=f"cm_{fid}")
        corr = correlation(filtered, nums, method)
        st.plotly_chart(charts.heatmap(corr), width="stretch", key="chart1")
        # أقوى العلاقات
        pairs = corr.where(~pd.DataFrame(
            [[i >= j for j in range(len(corr))] for i in range(len(corr))], index=corr.index, columns=corr.columns))
        pairs = pairs.stack().rename("r").reset_index()
        pairs["abs"] = pairs["r"].abs()
        pairs = pairs.sort_values("abs", ascending=False).head(10)
        pairs["meaning"] = pairs["r"].apply(strength)
        st.dataframe(pairs.drop(columns="abs").rename(columns={"level_0": "column A", "level_1": "column B"}),
                     hide_index=True)
    else:
        st.info("Need at least two numerical columns.")

    st.subheader("Relationship between two columns")
    choices = [c for c in filtered.columns if c not in id_cols and c not in multi]
    if len(choices) >= 2:
        c1, c2 = st.columns(2)
        a = c1.selectbox("Column A", choices, key=f"ra_{fid}")
        b = c2.selectbox("Column B", [c for c in choices if c != a], key=f"rb_{fid}")
        try:
            kind, text, result = relationship(filtered, a, b)
            st.info(f"{kind}: {text}")
            if result is not None:
                st.dataframe(result)
            if kind == "numeric-numeric":
                st.plotly_chart(charts.scatter(filtered, a, b), width="stretch", key="chart2")
            elif kind == "categorical-numeric":
                num, cat = (a, b) if pd.api.types.is_numeric_dtype(filtered[a]) else (b, a)
                st.plotly_chart(charts.box(filtered, num, cat), width="stretch", key="chart3")
        except Exception as error:
            st.warning(f"Could not analyze this pair: {error}")

    st.subheader("Relationships between several columns")
    many = st.multiselect("Choose 3 or more columns", choices, key=f"rm_{fid}")
    if len(many) >= 3:
        many_nums = [c for c in many if c in nums]
        many_cats = [c for c in many if c not in nums]
        if not many_cats:
            st.plotly_chart(charts.heatmap(correlation(filtered, many_nums)), width="stretch", key="chart9")
        elif many_nums:
            st.caption("Median of each numeric column for every combination of the categories.")
            st.dataframe(filtered.groupby(many_cats)[many_nums].median().round(2).head(100))
        else:
            st.caption("Number of rows for every combination of the categories (top 100).")
            st.dataframe(filtered[many_cats].value_counts().head(100).rename("count").reset_index(), hide_index=True)


# ============================================================
# Visualization: المستخدم يختار نوع الرسمة والأعمدة
# ============================================================
with tab_viz:
    chart = st.selectbox("Chart type", list(charts.USES), key=f"ct_{fid}")
    st.info(f"Use it for: {charts.USES[chart]}")
    fig = None
    single_cats = [c for c in cats if c not in multi]
    small_cats = [c for c in single_cats if filtered[c].nunique() <= 15]

    if chart == "Histogram" and nums:
        c1, c2, c3 = st.columns(3)
        col = c1.selectbox("Column", nums, key=f"vh_{fid}")
        bins = c2.slider("Bins", 10, 100, 30, key=f"vhb_{fid}")
        color = c3.selectbox("Color by", ["None"] + small_cats, key=f"vhc_{fid}")
        fig = charts.histogram(filtered, col, bins, None if color == "None" else color)
    elif chart == "Bar Chart" and cats:
        c1, c2, c3 = st.columns(3)
        x = c1.selectbox("Category", cats, key=f"vb_{fid}")
        y = c2.selectbox("Value", ["Count"] + nums, key=f"vby_{fid}")
        agg = c3.selectbox("Aggregation", ["mean", "median", "sum", "max", "min"], key=f"vba_{fid}",
                           disabled=y == "Count")
        if y != "Count" and x in multi:
            st.warning("Averages per item are not available for multi-select columns; showing counts.")
            y = "Count"
        min_rows = st.number_input("Minimum rows per category", 1, 100000, 1, key=f"vbm_{fid}", disabled=y == "Count")
        fig = charts.bar(filtered, x, None if y == "Count" else y, agg, multiselect=x in multi, min_count=min_rows)
    elif chart == "Pie Chart" and cats:
        c1, c2 = st.columns(2)
        col = c1.selectbox("Column", cats, key=f"vp_{fid}")
        top = c2.slider("Categories shown (rest → Other)", 3, 15, 7, key=f"vpt_{fid}")
        fig = charts.pie(filtered, col, top, col in multi)
    elif chart == "Box Plot" and nums:
        c1, c2 = st.columns(2)
        y = c1.selectbox("Numeric", nums, key=f"vx_{fid}")
        x = c2.selectbox("Group by (optional)", ["None"] + single_cats, key=f"vxg_{fid}")
        fig = charts.box(filtered, y, None if x == "None" else x)
    elif chart == "Scatter Plot" and len(nums) >= 2:
        c1, c2, c3 = st.columns(3)
        x = c1.selectbox("X", nums, key=f"vs_{fid}")
        y = c2.selectbox("Y", [c for c in nums if c != x], key=f"vsy_{fid}")
        color = c3.selectbox("Color by", ["None"] + small_cats, key=f"vsc_{fid}")
        fig = charts.scatter(filtered, x, y, None if color == "None" else color)
        st.write(f"correlation = {filtered[x].corr(filtered[y]):.2f}")
    elif chart == "Line Chart" and nums:
        c1, c2, c3 = st.columns(3)
        x = c1.selectbox("X (ordered)", nums + single_cats, key=f"vl_{fid}")
        y = c2.selectbox("Y", [c for c in nums if c != x], key=f"vly_{fid}")
        agg = c3.selectbox("Aggregation", ["mean", "median", "sum", "count"], key=f"vla_{fid}")
        min_count = st.slider("Minimum rows per point", 1, 50, 5, key=f"vlm_{fid}")
        if y:
            fig = charts.line(filtered, x, y, agg, min_count)
    elif chart == "Correlation Heatmap" and len(nums) >= 2:
        chosen = st.multiselect("Columns", nums, default=nums[:12], key=f"vc_{fid}")
        if len(chosen) >= 2:
            fig = charts.heatmap(correlation(filtered, chosen))

    if fig is None:
        st.warning("This dataset doesn't have the columns this chart needs.")
    else:
        st.plotly_chart(fig, width="stretch", key="chart4")
        st.caption("Tip: use the camera icon on the chart to download it as PNG.")
        st.download_button("Download chart (HTML, interactive)", lambda: fig.to_html(include_plotlyjs="cdn").encode("utf-8"),
                           f"{chart.replace(' ', '_').lower()}.html", "text/html")


# ============================================================
# Data Preprocessing: تجهيز الداتا للموديل
# ============================================================
with tab_prep:
    st.subheader("Train / Test split (optional)")
    s1, s2 = st.columns(2)
    do_split = s1.checkbox("Split the data", key=f"split_{fid}")
    test_size = s2.slider("Test share %", 10, 40, 20, 5, key=f"ts_{fid}", disabled=not do_split)
    train_rows = None
    if do_split and len(cleaned) >= 5:
        train_rows, test_rows = train_test_split(cleaned.index, test_size=test_size / 100, random_state=42)
        st.caption(f"Train: {len(train_rows):,} rows, test: {len(test_rows):,} rows. Imputation, encoding and scaling "
                   "in this section learn from the training rows only. Filling or outlier handling chosen in Data "
                   "Cleaning uses all rows. A category seen only in test becomes -1 (Label) or all zeros (One-Hot).")

    st.subheader("1. Remaining missing values")
    c1, c2 = st.columns(2)
    num_fill = c1.selectbox("Numeric columns", ["Median", "Mean", "Keep"], key=f"pn_{fid}")
    text_fill = c2.selectbox("Categorical columns", ["Mode", "Unknown", "Keep"], key=f"pt_{fid}")
    prep = fill_remaining(cleaned, num_fill, text_fill, train_rows)

    st.subheader("2. Encoding")
    st.caption("One-Hot: few categories without order. Label: many categories (each gets a number). "
               "Ordinal: categories with an order you choose. Multi-hot: multi-select answers. Drop: IDs.")
    enc_methods, orders = {}, {}
    options = ["One-Hot", "Label", "Ordinal", "Multi-hot", "Drop", "Keep"]
    c1, c2 = st.columns(2)
    drop_first = c1.checkbox("drop_first for One-Hot (avoid dummy variable trap)", value=True, key=f"df_{fid}")
    top_items = c2.slider("Multi-hot: top items per column", 3, 30, 10, key=f"mh_{fid}")
    with st.expander("Encoding method for each column", expanded=False):
        for col in text_cols(prep):
            suggestion = "Drop" if col in id_cols else suggest_encoding(prep[col], len(prep))
            e1, e2 = st.columns([1, 2])
            enc_methods[col] = e1.selectbox(f"{col} ({prep[col].nunique()} values)", options,
                                            index=options.index(suggestion), key=f"e_{fid}_{col}")
            if enc_methods[col] == "Ordinal":
                values = sorted(prep[col].dropna().astype(str).unique().tolist())[:50]
                if is_ordered(values):
                    values = order_values(values)
                orders[col] = e2.multiselect(f"Order for {col} (low → high)", values, default=values,
                                             key=f"o_{fid}_{col}")
                if len(orders[col]) != len(values):
                    e2.warning("Select all values to set the order.")
                    orders[col] = values
    encoded, mappings = encode(prep, enc_methods, orders, drop_first, top_items, train_rows)
    chosen = list(enc_methods.values())
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("One-Hot", chosen.count("One-Hot"))
    m2.metric("Label", chosen.count("Label"))
    m3.metric("Ordinal", chosen.count("Ordinal"))
    m4.metric("Multi-hot", chosen.count("Multi-hot"))
    m5.metric("Columns after encoding", encoded.shape[1])
    if mappings:
        with st.expander("Label / Ordinal mappings"):
            for col, mapping in mappings.items():
                st.write(f"**{col}**")
                st.json(mapping, expanded=False)

    st.subheader("3. Scaling")
    # الأعمدة الرقمية الأصلية بس (مش أعمدة الـ 0/1)
    scalable = [c for c in numeric_cols(encoded) if encoded[c].nunique() > 2]
    c1, c2 = st.columns([1, 2])
    scaler = c1.radio("Scaler", ["None", "StandardScaler", "MinMaxScaler", "RobustScaler"], key=f"sc_{fid}",
                      help="StandardScaler: mean 0, std 1. MinMaxScaler: values between 0 and 1. "
                           "RobustScaler: uses median and IQR, less affected by outliers.")
    # الافتراضي: الأعمدة الرقمية الأصلية بس (مش الأعمدة اللي اتعملها Label)
    scale_default = [c for c in scalable if c in numeric_cols(cleaned) and c not in id_cols]
    scale_cols = c2.multiselect("Columns to scale", scalable, default=scale_default,
                                key=f"scc_{fid}")
    final = scale(encoded, scale_cols, scaler, train_rows)
    if scaler != "None" and scale_cols:
        b1, b2 = st.columns(2)
        b1.write("Before scaling")
        b1.dataframe(encoded[scale_cols].describe().T[["mean", "std", "min", "max"]].round(2))
        b2.write("After scaling")
        b2.dataframe(final[scale_cols].describe().T[["mean", "std", "min", "max"]].round(2))

    st.success(f"Ready for modeling: {final.shape[0]:,} rows x {final.shape[1]} columns   |   "
               f"text columns left: {len(text_cols(final))}   |   missing: {int(final.isnull().sum().sum())}")
    st.dataframe(final.head())
    if train_rows is not None:
        c1, c2 = st.columns(2)
        safe_download(c1, "train CSV", lambda: final.loc[train_rows].to_csv(index=False).encode("utf-8"),
                      "train.csv", "text/csv", "tr")
        safe_download(c2, "test CSV", lambda: final.loc[test_rows].to_csv(index=False).encode("utf-8"),
                      "test.csv", "text/csv", "te")


# ============================================================
# Export & Download
# ============================================================
with tab_export:
    base = uploaded.name.rsplit(".", 1)[0]
    st.subheader("Cleaned dataset")
    c1, c2 = st.columns(2)
    xlsx = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    safe_download(c1, "CSV", lambda: cleaned.to_csv(index=False).encode("utf-8"), f"{base}_cleaned.csv", "text/csv", "d1")
    safe_download(c2, "Excel", lambda: to_excel(cleaned), f"{base}_cleaned.xlsx", xlsx, "d2")

    st.subheader("Preprocessed dataset (encoded and scaled)")
    c1, c2 = st.columns(2)
    safe_download(c1, "CSV", lambda: final.to_csv(index=False).encode("utf-8"), f"{base}_preprocessed.csv", "text/csv", "d3")
    safe_download(c2, "Excel", lambda: to_excel(final), f"{base}_preprocessed.xlsx", xlsx, "d4")

    st.subheader("Analysis report")
    c1, c2 = st.columns(2)
    safe_download(c1, "HTML report", lambda: html_report(raw, cleaned, steps, uploaded.name),
                  f"{base}_report.html", "text/html", "d5")
    safe_download(c2, "PDF report", lambda: pdf_report(raw, cleaned, steps, uploaded.name),
                  f"{base}_report.pdf", "application/pdf", "d6")
    st.caption("Charts: download any chart from the Visualization tab (PNG with the camera icon, or HTML).")


with tab_explore:
    st.subheader("Filtered data")
    st.caption("Uses the cleaned data and the filters in the sidebar.")
    st.write(f"{len(filtered):,} of {len(cleaned):,} rows")
    st.dataframe(filtered.head(500))

# Dashboard (بيتحسب في الآخر عشان يعرف نتيجة التنضيف)
with tab_dash:
    dashboard.render(raw, cleaned, id_cols, invalid, steps, uploaded.name, filtered)
