import pytest

from pipeline.config import SourceConfig
from pipeline.extract import ExtractError, fetch_raw, parse_csv


def test_parse_csv_returns_dicts():
    rows = parse_csv("a,b\n1,2\n3,4\n")
    assert rows == [{"a": "1", "b": "2"}, {"a": "3", "b": "4"}]


def test_fetch_from_file(source):
    text = fetch_raw(source)
    assert text.startswith("date,temp_c")


def test_missing_file_raises():
    with pytest.raises(ExtractError, match="not found"):
        fetch_raw(SourceConfig(local_file="/nope/missing.csv", url=""))
