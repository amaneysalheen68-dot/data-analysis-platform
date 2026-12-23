# صفحة الـ Dashboard: ملخص، قبل وبعد التنضيف، رسومات، و insights
from datetime import datetime

import plotly.express as px
import streamlit as st

import visualization as charts
from data_cleaning import (count_inconsistent, duplicate_counts, is_multiselect, missing_table,
                          numeric_cols, outlier_table, text_cols)
from export import safe_download
from data_analysis import correlation, frequency, strength
from reports import pdf_report, quality_report, quality_scores


def show(column, fig, key, height=330):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10))
    column.plotly_chart(fig, width="stretch", key=key)


def render(raw, cleaned, id_cols, invalid, steps, name, view):
    nums = [c for c in numeric_cols(cleaned) if c not in id_cols]
    cats = [c for c in text_cols(cleaned) if c not in id_cols]
    multi = [c for c in cats if is_multiselect(cleaned[c])]
    single = [c for c in cats if c not in multi and 2 <= cleaned[c].nunique() <= 50]

    # ---------- Header ----------
    st.header("Data overview")
    kind = "CSV" if name.lower().endswith(".csv") else "Excel"
    st.markdown(f":green-background[Analysis ready]  **{name}**")
    st.caption(f"{kind} dataset, {len(raw):,} raw rows, {raw.shape[1]} columns. "
               f"Analyzed {datetime.now():%Y-%m-%d %H:%M}. Sidebar filters change the insights and key findings; quality scores describe the whole file.")
    if len(view) != len(cleaned):
        st.info(f"Filter active: insights below use {len(view):,} of {len(cleaned):,} rows.")

    # ---------- Quality report card ----------
    score_raw, score = quality_report(raw)[1], quality_report(cleaned)[1]
    before, after = quality_scores(raw), quality_scores(cleaned)
    left, right = st.columns([1, 2], border=True)
    left.metric("Data quality score", f"{score}/100", f"{score - score_raw} pts after cleaning")
    left.progress(score / 100)
    left.caption("Average of four equal parts. Validity checks ages (0 to 120), negative salary or price, "
                 "experience outside 0 to 70, placeholder codes like 999999999, and non-numbers in numeric columns.")
    for part, value in after.items():
        right.progress(value / 100, text=f"{part}: {value}% (was {before[part]}%)")

    miss_raw = raw.isnull().mean().mean() * 100
    miss = cleaned.isnull().mean().mean() * 100
    exact_raw, near_raw = duplicate_counts(raw, id_cols)
    exact, near = duplicate_counts(cleaned, [c for c in id_cols if c in cleaned.columns])
    k = st.columns(4)
    k[0].metric("Rows", f"{len(cleaned):,}", f"{len(cleaned) - len(raw):,}", delta_color="off", border=True)
    k[1].metric("Columns", cleaned.shape[1], cleaned.shape[1] - raw.shape[1], delta_color="off", border=True)
    k[2].metric("Missing cells", f"{miss:.1f}%", f"{miss - miss_raw:.1f} pts", delta_color="inverse",
                border=True)
    k[3].metric("Invalid values removed", f"{invalid:,}", border=True)

    k = st.columns(2)
    k[0].metric("Numerical columns", len(nums), border=True)
    k[1].metric("Categorical columns", len(cats), border=True)

    # ---------- Before / After ----------
    st.subheader("Before and after cleaning")
    left, right = st.columns([3, 2])
    data = {"Check": list(before) * 2, "Score": list(before.values()) + list(after.values()),
            "Stage": ["Before"] * 4 + ["After"] * 4}
    fig = px.bar(data, x="Check", y="Score", color="Stage", barmode="group", range_y=[0, 105],
                 color_discrete_map={"Before": "#b8c2cc", "After": "#0e4d92"})
    show(left, fig, "d_quality")
    kinds = ["Numerical" if c in numeric_cols(cleaned) else "Multi-select" if c in multi else "Categorical"
             for c in cleaned.columns]
    right.markdown("**Column types**")
    show(right, px.pie(names=kinds, hole=0.6), "d_types", 290)

    # ---------- Issue details ----------
    st.subheader("Explore the issues found")
    issue = st.radio("Issue", ["Missing values", "Duplicates", "Inconsistent text", "Outliers"],
                     horizontal=True, key=f"d_issue_{name}")
    if issue == "Missing values":
        st.dataframe(missing_table(raw))
    elif issue == "Duplicates":
        st.write(f"Exact: {exact_raw} before, {exact} after. Near: {near_raw} before, {near} after.")
        st.dataframe(raw[raw.duplicated(keep=False)].head(100))
    elif issue == "Inconsistent text":
        st.dataframe(count_inconsistent(raw))
    else:
        st.caption("IQR outliers in the cleaned data. They are not always errors.")
        st.dataframe(outlier_table(cleaned, nums), hide_index=True)
    table = missing_table(raw).head(8)

    # ---------- Charts ----------
    st.subheader("Data insights")
    a, b = st.columns(2)
    table = missing_table(raw).head(8)
    a.markdown("**Which columns were most incomplete?**")
    if table.empty:
        a.success("No missing values.")
    else:
        fig = charts.missing_bar(table)
        fig.update_traces(texttemplate="%{x:.1f}%")
        show(a, fig, "d_missing")
    b.markdown("**Which numbers move together?**")
    if len(nums) >= 2:
        show(b, charts.heatmap(correlation(view, nums[:8])), "d_corr")
    else:
        b.info("Needs at least two numeric columns.")
    a, b = st.columns(2)
    a.markdown("**What are the most common categories?**")
    if single or multi:
        col = a.selectbox("Category column", single + multi, key=f"d_cat_{name}")
        show(a, charts.bar(view, col, top=8, multiselect=col in multi), "d_bar")
    else:
        a.info("No categorical columns.")
    b.markdown("**How are the numbers distributed?**")
    if nums:
        col = b.selectbox("Numeric column", nums, key=f"d_num_{name}")
        show(b, charts.histogram(view, col), "d_hist")
    else:
        b.info("No numeric columns.")

    # ---------- Insight cards (بتتغير حسب الداتا) ----------
    st.subheader("Key findings")
    cards = []
    if not table.empty:
        high = table["missing %"].iloc[0] > 30
        cards.append(("Missing data", f"{table.index[0]} was {table['missing %'].iloc[0]:.1f}% empty "
                      "before cleaning.", ":orange-background[Needs attention]" if high
                      else ":blue-background[Minor]"))
    if len(nums) >= 2:
        corr = view[nums].corr().stack().dropna()
        corr = corr[[x < y for x, y in corr.index]]
        if len(corr):
            x, y = corr.abs().idxmax()
            r = corr[(x, y)]
            cards.append(("Strongest correlation", f"{x} and {y}: r = {r:.2f}.",
                          f":blue-background[{strength(r).capitalize()}]"))
    for col in (multi[:1] + single[:1]):
        s = view[col][view[col].astype(str) != "Unknown"]
        top = frequency(s, 1, col in multi)
        if len(top):
            cards.append((f"Top value in {col}", f"{top.index[0]} ({top['percent'].iloc[0]:.1f}%).",
                          ":green-background[Most common]"))
    for column, (title, text, tag) in zip(st.columns(max(len(cards), 1)), cards):
        with column.container(border=True):
            st.markdown(f"**{title}**")
            st.write(text)
            st.markdown(tag)

    # ---------- Quick actions ----------
    st.subheader("Quick actions")
    q1, q2 = st.columns(2)
    safe_download(q1, "analysis report (PDF)", lambda: pdf_report(raw, cleaned, steps, name),
                  "analysis_report.pdf", "application/pdf", "d_pdf")
    safe_download(q2, "cleaned data (CSV)", lambda: cleaned.to_csv(index=False).encode("utf-8"),
                  "cleaned_data.csv", "text/csv", "d_csv")
