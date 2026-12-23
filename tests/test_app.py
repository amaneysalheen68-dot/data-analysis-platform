import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# اختبارات أوتوماتيك: python -m pytest
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from reports import pdf_report

ROOT = Path(__file__).resolve().parents[1]
DATASETS = [ROOT / "data" / "StackOverflow_Developer_Survey_2026_Dataset.xlsx",
            ROOT / "data" / "test_dataset" / "employees_messy.csv"]


def run(path):
    # AppTest مابيرفعش ملفات، فبنبدّل أداة الرفع بملف من الجهاز
    script = f'''
import io, sys, streamlit as st
sys.path.insert(0, {str(ROOT)!r})
class Upload(io.BytesIO):
    name = {str(path)!r}
st.sidebar.file_uploader = lambda *a, **k: Upload(open({str(path)!r}, "rb").read())
exec(open({str(ROOT / "app.py")!r}, encoding="utf-8").read(), {{"__name__": "app"}})
'''
    return AppTest.from_string(script, default_timeout=240).run()


def widget(items, label):
    return next(w for w in items if w.label == label)


@pytest.mark.parametrize("path", DATASETS, ids=["survey", "unseen"])
def test_charts_and_scalers(path):
    at = run(path)
    assert not at.exception and not at.error
    for chart in widget(at.selectbox, "Chart type").options:
        widget(at.selectbox, "Chart type").set_value(chart).run()
        assert not at.exception, chart
    for scaler in ["StandardScaler", "MinMaxScaler"]:
        widget(at.radio, "Scaler").set_value(scaler).run()
        assert not at.exception, scaler


@pytest.mark.parametrize("name, content", [("broken.xlsx", b"not excel"), ("empty.csv", b"")])
def test_bad_file_shows_message(tmp_path, name, content):
    path = tmp_path / name
    path.write_bytes(content)
    at = run(path)
    assert not at.exception
    assert "Could not read the file" in at.error[0].value


def test_arabic_data(tmp_path):
    df = pd.DataFrame({"المدينة": ["أسيوط", "القاهرة"] * 20, "السن": range(40)})
    path = tmp_path / "arabic.csv"
    df.to_csv(path, index=False)
    assert not run(path).exception
    assert pdf_report(df, df, ["تنضيف"], "بيانات.csv").startswith(b"%PDF")
