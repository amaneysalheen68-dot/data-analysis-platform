import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd

from data_cleaning import remove_duplicates, to_number
from reports import quality_report, quality_scores
from test_app import run, widget


def open_app(tmp_path, df):
    path = tmp_path / "data.csv"
    df.to_csv(path, index=False)
    return run(path)


def test_near_only_keeps_exact_duplicates():
    df = pd.DataFrame({"id": ["1", "1", "1_DUP"], "v": [5, 5, 5]})
    assert remove_duplicates(df, ["id"], near=True, exact=False)["id"].tolist() == ["1", "1"]


def test_rare_categories_are_not_preselected(tmp_path):
    df = pd.DataFrame({"country": ["Egypt"] * 100 + ["Jordan"] * 98 + ["Oman", "Qatar"], "v": range(200)})
    at = open_app(tmp_path, df)
    assert widget(at.multiselect, "Values in country to set as missing").value == []


def test_range_keeps_real_maximum(tmp_path):
    at = open_app(tmp_path, pd.DataFrame({"salary": list(range(1, 1000)) + [-1]}))
    assert widget(at.number_input, "salary: max").value == 999


def test_constant_columns_do_not_crash(tmp_path):
    at = open_app(tmp_path, pd.DataFrame({"a": range(50), "b": [1] * 50, "c": [2] * 50}))
    assert not at.exception


def test_empty_cells_show_message(tmp_path):
    at = open_app(tmp_path, pd.DataFrame({"a": [None] * 5, "b": [None] * 5}))
    assert not at.exception and "empty" in at.error[0].value


def test_score_counts_invalid_values():
    df = pd.DataFrame({"age": [-5, 999, -70, 500] * 25, "id": range(100)})
    assert quality_scores(df)["Validity"] == 0 and quality_report(df)[1] == 75


def test_to_number_does_not_join_numbers():
    result = to_number(pd.Series(["10 to 20", "$1,200", "Less than 1 year"]))
    assert result.isna().tolist() == [True, False, False] and result[1:].tolist() == [1200, 0.5]


def test_encoding_learns_from_training_rows_only():
    from preprocessing import encode

    df = pd.DataFrame({"a": ["x", "y", "z"], "b": ["x", "y", "z"], "c": ["p", "q", "r;s"]})
    out, mapping = encode(df, {"a": "Label", "b": "One-Hot", "c": "Multi-hot"}, {}, False, fit_rows=[0, 1])
    assert out["a"].tolist() == [0, 1, -1] and list(mapping["a"]) == ["x", "y"]
    assert "b_z" not in out and out.loc[2, ["b_x", "b_y"]].sum() == 0
    assert "c_r" not in out
