import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import pytest

from data_analysis import groupby_agg, to_ranges
from test_app import DATASETS, run, widget


@pytest.mark.parametrize("path", DATASETS, ids=["survey", "unseen"])
def test_new_options(path):
    at = run(path)
    widget(at.radio, "Scaler").set_value("RobustScaler").run()
    assert not at.exception
    knn = [w for w in at.selectbox if "missing" in w.label and "KNN" in w.options]
    if knn:
        knn[0].set_value("KNN").run()
        assert not at.exception
    pick = widget(at.multiselect, "Choose 3 or more columns")
    pick.set_value(pick.options[:3]).run()
    assert not at.exception


def test_text_only_file(tmp_path):
    path = tmp_path / "text.csv"
    pd.DataFrame({"city": ["a", "b"] * 20, "job": ["x", "y"] * 20}).to_csv(path, index=False)
    assert not run(path).exception


def test_group_by_numeric_ranges():
    df = pd.DataFrame({"years": range(30), "pay": range(30)})
    df["years"] = to_ranges(df["years"], "10, 20")
    table = groupby_agg(df, "years", "pay", ["median"], keep_order=True)
    assert table["median"].tolist() == [5, 15.5, 25]


def test_review_and_split():
    at = run(DATASETS[1])
    widget(at.checkbox, "I reviewed the suggested invalid values and ranges: apply them").check().run()
    widget(at.checkbox, "Split the data").check().run()
    widget(at.radio, "Scaler").set_value("StandardScaler").run()
    assert not at.exception and not at.error
