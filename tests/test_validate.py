from pipeline.config import SourceConfig
from pipeline.extract import parse_csv
from pipeline.validate import validate_rows


def test_valid_and_rejected_split(source):
    rows = parse_csv(
        "date,temp_c,humidity,wind_kph,precip_mm\n"
        "2024-01-01,5,60,10,0.5\n"
        ",6,60,10,0.5\n"          # missing date
        "2024-13-01,6,60,10,0.5\n"  # bad date
        "2024-01-02,6,60,10,\n"     # empty value
        "2024-01-03,6,abc,10,0.5\n" # non-numeric
    )
    clean, report = validate_rows(rows, source)
    assert report.total == 5
    assert report.valid == 1
    assert report.rejected == 4
    assert not report.ok
    assert {i["field"] for i in report.issues} == {"date", "precip_mm", "humidity"}


def test_all_clean_reports_ok(source):
    rows = parse_csv("date,temp_c,humidity,wind_kph,precip_mm\n2024-01-01,5,60,10,0.5\n")
    clean, report = validate_rows(rows, source)
    assert report.ok
    assert len(clean) == 1
