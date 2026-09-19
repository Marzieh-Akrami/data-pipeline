from pipeline.config import SourceConfig
from pipeline.extract import parse_csv
from pipeline.transform import to_frame, enrich
from pipeline.validate import validate_rows

CSV = (
    "date,temp_c,humidity,wind_kph,precip_mm\n"
    + "".join(f"2024-01-{d:02d},{d}.0,60,10,0.5\n" for d in range(1, 11))
)


def test_to_frame_types_and_sorting(source):
    rows, _ = validate_rows(parse_csv(CSV), source)
    df = to_frame(rows, source)
    assert str(df["date"].dtype).startswith("datetime64")
    assert df["temp_c"].dtype.kind == "f"
    assert df["date"].is_monotonic_increasing


def test_enrich_adds_derived_columns(source):
    rows, _ = validate_rows(parse_csv(CSV), source)
    df = enrich(to_frame(rows, source), source)
    for col in ["year", "month", "dow", "week", "temp_c_ma7", "temp_c_delta", "temp_c_anomaly"]:
        assert col in df.columns
    # The 7-day moving average of the first row equals the value itself.
    assert df["temp_c_ma7"].iloc[0] == df["temp_c"].iloc[0]


def test_empty_frame_is_handled(source):
    df = enrich(to_frame([], source), source)
    assert df.empty
