import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd

from data_cleaning import duplicate_counts, fill_missing, looks_numeric, to_number
from export import safe_download
from preprocessing import encode, fill_remaining


def test_different_ids_are_not_merged():
    df = pd.DataFrame({"id": ["AB-123", "CD123", "AB-123_DUP"], "v": [1, 1, 1]})
    assert duplicate_counts(df, ["id"]) == (0, 1)


def test_descriptive_text_is_not_a_number():
    assert to_number(pd.Series(["Less than 1 year", "$1,200", "5 years"])).tolist() == [0.5, 1200, 5]
    assert not looks_numeric(pd.Series(["10 to 20", "2 or 3"]))


def test_label_encoding_keeps_missing():
    out, mapping = encode(pd.DataFrame({"c": ["a", np.nan, "b"]}), {"c": "Label"}, {})
    assert out["c"].isna().tolist() == [False, True, False] and list(mapping["c"]) == ["a", "b"]


def test_multi_hot_with_missing():
    out, _ = encode(pd.DataFrame({"c": ["a;b", np.nan]}), {"c": "Multi-hot"}, {})
    assert out["c_a"].tolist() == [1, 0]


def test_all_empty_column():
    df = pd.DataFrame({"c": pd.Series([None, None], dtype=object)})
    for method in ["Mode", "Mean", "Median"]:
        assert fill_missing(df, {"c": method})[0]["c"].isna().all()
    assert fill_remaining(df, "Median", "Mode")["c"].isna().all()


def test_export_error_is_shown():
    class Area:
        message = None

        def button(self, *args, **kwargs):
            return True

        def error(self, text):
            self.message = text

    area = Area()
    safe_download(area, "PDF", lambda: 1 / 0, "a.pdf", "application/pdf", "k")
    assert "Could not create the PDF file" in area.message
