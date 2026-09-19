import pytest

from pipeline.config import SourceConfig


@pytest.fixture
def source(tmp_path):
    """A source pointing at a small fixture CSV written into a temp dir."""
    csv = (
        "date,temp_c,humidity,wind_kph,precip_mm\n"
        "2024-01-01,5.0,60,10,0.5\n"
        "2024-01-02,6.0,62,12,0.0\n"
        "2024-01-03,7.0,58,8,2.0\n"
        "2024-01-04,,59,9,1.0\n"          # empty temp -> rejected
        "2024-01-05,9.0,n/a,7,0.0\n"      # non-numeric humidity -> rejected
        "2024-01-06,10.0,64,11,3.0\n"
    )
    path = tmp_path / "weather.csv"
    path.write_text(csv)
    return SourceConfig(local_file=str(path), url="")


@pytest.fixture
def warehouse(tmp_path):
    return tmp_path / "wh.db"
