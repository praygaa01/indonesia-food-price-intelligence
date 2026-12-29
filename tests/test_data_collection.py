"""Tests use SYNTHETIC prices. They check the code, not the real market."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import data_collection as dc

RECORD = {
    "commodity_id": "cat_8", "year": 2025, "retrieved_at": "2026-01-01T00:00:00+00:00",
    "payload": {"data": [
        {"no": "I", "name": "Semua Provinsi", "level": 0, "03/02/2025": "9,999"},
        {"no": "II", "name": "Aceh", "level": 1, "03/02/2025": "1,000", "04/02/2025": "-"},
    ]},
}


class FakeSession:
    def __init__(self, status, text, payload=None):
        self.status_code, self.text, self.payload = status, text, payload

    def get(self, *args, **kwargs):
        return self

    def json(self):
        if self.payload is None:
            raise ValueError("not JSON")
        return self.payload


def test_to_long_reads_dates_day_first_and_keeps_gaps():
    table = dc.to_long(RECORD)
    assert list(table["province"].unique()) == ["Aceh"]
    assert table["date"].dt.strftime("%Y-%m-%d").tolist() == ["2025-02-03", "2025-02-04"]
    assert table["price"].iloc[0] == 1000
    assert table["price"].isna().tolist() == [False, True]


def test_block_page_is_reported_not_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(dc.config, "RAW_DIR", tmp_path)
    with pytest.raises(dc.AccessBlocked):
        dc.collect("cat_8", 2025, session=FakeSession(200, "<html>rejected</html>"))
    assert list(tmp_path.iterdir()) == []


def test_saved_year_is_reused(tmp_path, monkeypatch):
    monkeypatch.setattr(dc.config, "RAW_DIR", tmp_path)
    first = dc.collect("cat_8", 2025, session=FakeSession(200, "", RECORD["payload"]))
    again = dc.collect("cat_8", 2025, session=FakeSession(500, "must not be called"))
    assert first == again
