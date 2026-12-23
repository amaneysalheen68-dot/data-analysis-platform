import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd

from test_app import run, widget


def test_filter_reaches_dashboard_and_resets(tmp_path):
    path = tmp_path / "data.csv"
    pd.DataFrame({"EmployeeID": range(100), "city": ["a", "b"] * 50, "pay": range(100)}).to_csv(path, index=False)
    at = run(path)
    widget(at.multiselect, "Filter by").set_value(["city"]).run()
    widget(at.multiselect, "city").set_value(["a"]).run()
    assert not at.exception and any("50 of 100" in i.value for i in at.info)
    widget(at.button, "Reset filters").click().run()
    assert widget(at.multiselect, "Filter by").value == []
