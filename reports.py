# تقرير جودة الداتا + تقرير التحليل (HTML و PDF)

import base64
import io
import re
from datetime import datetime
from pathlib import Path

import arabic_reshaper
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from bidi.algorithm import get_display
from fpdf import FPDF

from data_cleaning import (PLACEHOLDERS, count_inconsistent, detect_id_cols, duplicate_counts,
                          looks_numeric, missing_table, numeric_cols, outlier_table, sentinels, standardize_text,
                          text_cols, to_number)
from data_analysis import stats_table


ARABIC = re.compile("[\u0600-\u06FF]")


AGE = re.compile(r"(^|[_\s])age($|[_\s])|السن|العمر", re.I)
NON_NEGATIVE = re.compile(r"salary|price|income|experience|years|المرتب|الراتب|السعر", re.I)


def quality_scores(df):
    # أربع أجزاء من 100، وكل جزء ليه وزن 25%
    cells = max(df.size, 1)
    text = text_cols(df)
    hidden = sum(int(df[c].dropna().astype(str).str.strip().str.lower().isin(PLACEHOLDERS).sum()) for c in text)
    completeness = 1 - (int(df.isnull().sum().sum()) + hidden) / cells

    ids = detect_id_cols(df)
    uniqueness = 1 - sum(duplicate_counts(df, ids)) / max(len(df), 1)

    # الصلاحية: أعمدة ليها قاعدة معروفة (سن، مرتب، خبرة) أو أرقام متخزنة كنص
    checked = invalid = 0
    for col in df.columns:
        is_num = pd.api.types.is_numeric_dtype(df[col])
        if col in ids:
            continue
        if not (is_num or looks_numeric(df[col])):
            # أرقام غريبة جوه عمود نصوص (999 أو -3 في عمود الفئات العمرية)
            counts = df[col].astype(str).str.strip()[df[col].notna()].value_counts()
            odd = sentinels(df[col], counts[counts == 1].index.tolist()) if 3 <= len(counts) <= 60 else []
            if odd:
                checked += int(counts.sum())
                invalid += len(odd)
            continue
        s = df[col].dropna()
        s = s[~s.astype(str).str.strip().str.lower().isin(PLACEHOLDERS)]
        numbers = s.astype(float) if is_num else to_number(s)
        bad = numbers.isna() | numbers.isin([float("inf"), float("-inf")])
        if AGE.search(col):
            bad |= (numbers < 0) | (numbers > 120)
        elif NON_NEGATIVE.search(col):
            bad |= numbers < 0
            if re.search(r"years|exp", col, re.I):
                bad |= numbers > 70
            # أكواد زي 999999999
            codes = numbers.astype(str).str.fullmatch(r"(9{3,}|8{3,})([.]0)?")
            bad |= codes & (numbers > 10 * numbers.quantile(0.99))
        checked += len(s)
        invalid += int(bad.sum())
    validity = 1 - invalid / checked if checked else 1

    # الاتساق: خلايا مكتوبة بشكل مختلف عن الشكل الأكثر تكرارًا
    different = total = 0
    if text:
        fixed = standardize_text(df, text)
        for col in text:
            mask = df[col].notna()
            different += int((df.loc[mask, col].astype(str) != fixed.loc[mask, col].astype(str)).sum())
            total += int(mask.sum())
    consistency = 1 - different / total if total else 1

    values = {"Completeness": completeness, "Uniqueness": uniqueness,
              "Validity": validity, "Consistency": consistency}
    # بنقرّب لتحت عشان 99.97% ماتظهرش 100%
    return {name: int(max(0, v) * 1000) / 10 for name, v in values.items()}


def quality_report(df):
    # كل مشاكل الداتا في جدول واحد + درجة من 100
    ids = detect_id_cols(df)
    exact, near = duplicate_counts(df, ids)
    missing_pct = df.isnull().mean().mean() * 100
    placeholders = {}
    for col in text_cols(df):
        n = int(df[col].dropna().astype(str).str.strip().str.lower().isin(PLACEHOLDERS).sum())
        if n > 0:
            placeholders[col] = n
    inconsistent = count_inconsistent(df)

    issues = [
        ["Missing cells", f"{int(df.isnull().sum().sum()):,} ({missing_pct:.1f}% of all cells)"],
        ["Columns with missing values", f"{int((df.isnull().sum() > 0).sum())} of {df.shape[1]}"],
        ["Exact duplicate rows", exact],
        ["Near duplicates (same row, different ID)", near],
        ["Columns with inconsistent text", len(inconsistent)],
        ["Hidden missing ('Unknown', 'N/A', ...)", int(sum(placeholders.values()))],
        ["ID columns detected", ", ".join(ids) or "-"],
    ]
    parts = quality_scores(df)
    issues += [[f"{name} score (25%)", f"{value}/100"] for name, value in parts.items()]
    score = sum(parts.values()) / len(parts)
    table = pd.DataFrame(issues, columns=["check", "result"]).astype(str)
    return table, max(0, round(score)), inconsistent, placeholders


def conclusions(raw, cleaned):
    # استنتاجات عامة تنفع لأي داتا
    lines = [f"Cleaning changed the data from {len(raw):,} rows to {len(cleaned):,} rows."]
    miss = missing_table(raw)
    if not miss.empty:
        lines.append(f"Most incomplete column: {miss.index[0]} ({miss['missing %'].iloc[0]}% missing).")
    nums = [c for c in numeric_cols(cleaned) if c not in detect_id_cols(cleaned)]
    if len(nums) >= 2:
        corr = cleaned[nums].corr().stack().dropna()
        corr = corr[[x < y for x, y in corr.index]]
        if len(corr):
            x, y = corr.abs().idxmax()
            lines.append(f"Strongest correlation: {x} and {y} (r = {corr[(x, y)]:.2f}).")
    return lines


def report_charts(cleaned):
    figures = []
    cats = [c for c in text_cols(cleaned) if 2 <= cleaned[c].nunique() <= 15]
    for col in cats[:3]:
        fig, ax = plt.subplots(figsize=(7, 3))
        top = cleaned[col].value_counts().head(10).sort_values()
        ax.barh([chart_text(v) for v in top.index], top.values, color="#0e4d92")
        ax.set_title(chart_text(col) + ": most common values")
        figures.append(fig)
    for col in numeric_cols(cleaned)[:2]:
        fig, ax = plt.subplots(figsize=(7, 3))
        cleaned[col].dropna().clip(upper=cleaned[col].quantile(0.99)).plot.hist(bins=30, ax=ax, color="#2a9d8f")
        ax.set_title(chart_text(col) + ": distribution")
        figures.append(fig)
    images = []
    for fig in figures:
        fig.tight_layout()
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", dpi=110)
        plt.close(fig)
        buffer.seek(0)
        images.append(buffer)
    return images


def html_report(raw, cleaned, steps, file_name):
    # تقرير HTML بسيط فيه كل الأرقام المهمة
    issues, score, _, _ = quality_report(raw)
    nums = numeric_cols(cleaned)
    parts = [
        "<html><head><meta charset='utf-8'><title>Analysis Report</title>",
        "<style>body{font-family:Arial;margin:40px;color:#222} table{border-collapse:collapse;margin:10px 0}"
        "td,th{border:1px solid #ccc;padding:5px 9px;font-size:13px} th{background:#f0f2f6}"
        "h1{color:#0e4d92} h2{border-bottom:2px solid #0e4d92;padding-bottom:4px}</style></head><body>",
        f"<h1>Data Analysis Report</h1><p>File: <b>{file_name}</b><br>Generated: {datetime.now():%Y-%m-%d %H:%M}</p>",
        "<h2>1. Dataset overview</h2>",
        f"<p>Raw data: {raw.shape[0]:,} rows x {raw.shape[1]} columns. "
        f"Cleaned data: {cleaned.shape[0]:,} rows x {cleaned.shape[1]} columns.</p>",
        f"<h2>2. Data quality (score {score}/100 before cleaning)</h2>", issues.to_html(index=False),
        "<h2>3. Cleaning steps applied</h2><ol>" + "".join(f"<li>{s}</li>" for s in steps) + "</ol>",
    ]
    if nums:
        parts += ["<h2>4. Descriptive statistics</h2>", stats_table(cleaned, nums).to_html()]
    cats = [c for c in text_cols(cleaned) if cleaned[c].nunique() <= 30]
    if cats:
        parts.append("<h2>5. Most common values</h2>")
        for col in cats[:8]:
            top = cleaned[col].value_counts().head(5)
            parts.append(f"<b>{col}</b>: " + ", ".join(f"{k} ({v})" for k, v in top.items()) + "<br>")
    if len(nums) >= 2:
        parts += ["<h2>6. Correlation</h2>", cleaned[nums].corr().round(2).to_html()]
    miss = missing_table(raw)
    if not miss.empty:
        parts += ["<h2>Missing values per column (raw)</h2>", miss.to_html()]
    charts = report_charts(cleaned)
    if charts:
        parts.append("<h2>Charts</h2>" + "".join(
            f"<img style='max-width:100%' src='data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}'>"
            for b in charts))
    parts.append("<h2>Conclusions</h2><ul>" + "".join(f"<li>{c}</li>" for c in conclusions(raw, cleaned)) + "</ul>")
    parts.append("</body></html>")
    return "\n".join(parts).encode("utf-8")


FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"


def clean_text(text):
    # DejaVu (بييجي مع matplotlib) بيدعم العربي وأغلب اللغات الأوروبية
    return str(text)


def chart_text(text):
    # matplotlib القديم مابيوصلش الحروف العربي ببعض، فبنجهزها بنفسنا
    text = str(text)
    if ARABIC.search(text) and matplotlib.__version_info__ < (3, 11):
        return get_display(arabic_reshaper.reshape(text))
    return text


def pdf_report(raw, cleaned, steps, file_name):
    issues, score, _, _ = quality_report(raw)
    pdf = FPDF()
    pdf.set_auto_page_break(True, 15)
    pdf.add_font("DejaVu", "", FONTS / "DejaVuSans.ttf")
    pdf.add_font("DejaVu", "B", FONTS / "DejaVuSans-Bold.ttf")
    pdf.set_text_shaping(True)
    pdf.add_page()
    pdf.set_font("DejaVu", "B", 18)
    pdf.cell(0, 12, "Data Analysis Report", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("DejaVu", "", 10)
    pdf.cell(0, 6, clean_text(f"File: {file_name}   |   Generated: {datetime.now():%Y-%m-%d %H:%M}"),
             new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Raw: {raw.shape[0]:,} x {raw.shape[1]}   |   Cleaned: {cleaned.shape[0]:,} x {cleaned.shape[1]}",
             new_x="LMARGIN", new_y="NEXT")

    def heading(text):
        pdf.ln(4)
        pdf.set_font("DejaVu", "B", 13)
        pdf.cell(0, 9, text, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("DejaVu", "", 9)

    def table(data, widths):
        with pdf.table(col_widths=widths, text_align="LEFT", line_height=5) as t:
            for row in data:
                r = t.row()
                for value in row:
                    r.cell(clean_text(value))

    heading(f"Data quality (score {score}/100 before cleaning)")
    table([["Check", "Result"]] + issues.astype(str).values.tolist(), (60, 120))

    heading("Cleaning steps")
    for i, step in enumerate(steps, 1):
        pdf.multi_cell(0, 5, clean_text(f"{i}. {step}"), new_x="LMARGIN", new_y="NEXT")

    nums = numeric_cols(cleaned)
    if nums:
        heading("Descriptive statistics")
        stats = stats_table(cleaned, nums[:12]).reset_index()
        rows = [stats.columns.tolist()] + [[f"{v:,.2f}" if isinstance(v, float) else v for v in r]
                                          for r in stats.values.tolist()]
        pdf.set_font("DejaVu", "", 6.5)      # خط أصغر عشان الأرقام الكبيرة ماتتكسرش
        table(rows, (40,) + (17,) * (len(stats.columns) - 1))

    miss = missing_table(raw)
    if not miss.empty:
        heading("Missing values per column (raw)")
        table([["Column", "Missing", "Missing %"]] +
              [[i, int(r["missing"]), r["missing %"]] for i, r in miss.iterrows()], (90, 45, 45))

    # رسومات بـ matplotlib جوه الـ PDF
    charts = report_charts(cleaned)
    if charts:
        heading("Charts")
        for image in charts:
            pdf.image(image, w=170)
            pdf.ln(2)

    heading("Conclusions")
    for line in conclusions(raw, cleaned):
        pdf.multi_cell(0, 5, clean_text("- " + line), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def to_excel(df):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False, sheet_name="data")
    return buffer.getvalue()
