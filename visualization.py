# الرسومات التفاعلية بـ Plotly (المستخدم يقدر يقرّب ويحمّل الرسمة PNG)

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio

from data_analysis import frequency

# Streamlit بيحط ألوان مؤقتة (شبه الأسود) بيبدلها جوه التطبيق بس، فالرسمة المتحمّلة كانت بتطلع سودا
pio.templates.default = "plotly"

# متى نستخدم كل رسمة
USES = {
    "Histogram": "Distribution of one numeric column: is it symmetric or skewed?",
    "Bar Chart": "Compare categories: how many rows in each, or the average of a number per category.",
    "Pie Chart": "Share of each category in the total (best with few categories).",
    "Box Plot": "Spread, median and outliers of a number, optionally per category.",
    "Scatter Plot": "Relationship between two numeric columns.",
    "Line Chart": "How a number changes along an ordered axis (time, years, experience).",
    "Correlation Heatmap": "Correlation between many numeric columns at once.",
}


def short(labels, n=35):
    # تقصير الأسماء الطويلة عشان الرسمة تتقري
    # لو اسمين بقوا شبه بعض بعد التقصير بنرقّمهم، وإلا Plotly بيجمعهم في عمود واحد
    result = []
    for x in map(str, labels):
        base = x if len(x) <= n else x[:n] + "..."
        label, i = base, 2
        while label in result:
            label, i = f"{base} ({i})", i + 1
        result.append(label)
    return result


def histogram(df, col, bins=30, color=None):
    fig = px.histogram(df, x=col, nbins=bins, color=color, marginal="box")
    mean, median = df[col].mean(), df[col].median()
    if pd.isna(mean):                      # العمود كله فاضي
        return fig
    fig.add_vline(x=mean, line_dash="dash", line_color="red")
    fig.add_vline(x=median, line_dash="dot", line_color="black")
    # مفتاح واحد في الركن بدل كلمتين فوق بعض
    fig.add_annotation(x=0.99, y=0.72, xref="paper", yref="paper", xanchor="right", yanchor="top",
                       showarrow=False, align="right", bgcolor="white", font={"color": "black"},
                       text=f"<span style='color:red'>- - mean: {mean:,.1f}</span><br>··· median: {median:,.1f}")
    return fig


def bar(df, x, y=None, agg="mean", top=15, multiselect=False, min_count=1):
    if y is None:
        # عدد الصفوف في كل فئة
        table = frequency(df[x], top, multiselect).reset_index()
        label = table.columns[0]
        table.columns = [label, "count", "percent"]
        fig = px.bar(table, x="count", y=short(table[label]), orientation="h", text="percent",
                     labels={"y": x})
        fig.update_traces(texttemplate="%{text}%")
    else:
        # متوسط (أو مجموع...) رقم لكل فئة
        groups = df.groupby(x, observed=True)[y]
        table = groups.agg(agg)[groups.count() >= min_count].dropna().sort_values(ascending=False).head(top).reset_index()
        fig = px.bar(table, x=y, y=short(table[x]), orientation="h", labels={"y": x, y: f"{agg} of {y}"})
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=max(400, len(table) * 28))
    return fig


def group_bar(table, func, value):
    # رسمة لنتيجة الـ group by (نفس ترتيب الجدول)
    labels = short(table.index)
    fig = px.bar(x=table[func], y=labels, orientation="h", text=table[func],
                 labels={"x": f"{func} of {value}", "y": str(table.index.name)})
    fig.update_layout(yaxis={"autorange": "reversed"}, height=max(350, len(table) * 28))
    return fig


def pie(df, col, top=8, multiselect=False):
    table = frequency(df[col], 1000, multiselect)
    counts = table["count"]
    # الفئات الصغيرة بتتجمع في "Other"
    if len(counts) > top:
        rest = counts.iloc[top:].sum()
        counts = counts.head(top).copy()
        # لو الداتا فيها فئة اسمها Other أصلاً بنضيف عليها
        counts.loc["Other"] = counts.get("Other", 0) + rest
    return px.pie(names=short(counts.index), values=counts.values, hole=0.3)


def box(df, y, x=None, top=10):
    data = df
    if x:
        data = df[df[x].isin(df[x].value_counts().index[:top])]
    return px.box(data, x=x, y=y, points="outliers")


def scatter(df, x, y, color=None, sample=3000):
    data = df.dropna(subset=[x, y])
    data = data.sample(min(sample, len(data)), random_state=42)
    fig = px.scatter(data, x=x, y=y, color=color, opacity=0.6)
    # خط الاتجاه (Linear regression) بـ numpy
    if len(data) > 2 and data[x].nunique() > 1:
        slope, intercept = np.polyfit(data[x], data[y], 1)
        xs = np.linspace(data[x].min(), data[x].max(), 50)
        fig.add_trace(go.Scatter(x=xs, y=slope * xs + intercept, mode="lines", name="trend",
                                 line={"color": "red"}))
    return fig


def line(df, x, y, agg="mean", min_count=5):
    # المتوسط عند كل قيمة من X، مترتب (النقط اللي فيها صفوف قليلة بتتشال عشان الخط مايبقاش متلخبط)
    groups = df.groupby(x)[y]
    table = groups.agg(agg)[groups.count() >= min_count].reset_index().sort_values(x)
    fig = px.line(table, x=x, y=y, markers=True, labels={y: f"{agg} of {y}"})
    if table.empty:
        fig.add_annotation(x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                           text=f"No point has {min_count} rows or more. Lower the minimum.")
    return fig


def heatmap(corr):
    # مع أعمدة كتير الأرقام بتدخل في بعض، فبتظهر بالـ hover بس
    fig = px.imshow(corr, text_auto=".2f" if len(corr) <= 15 else False, color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
    fig.update_layout(height=max(450, len(corr) * 40))
    return fig


def missing_bar(table):
    data = table.reset_index().rename(columns={"index": "column"})
    fig = px.bar(data, x="missing %", y="column", orientation="h")
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=max(300, len(data) * 22))
    return fig
