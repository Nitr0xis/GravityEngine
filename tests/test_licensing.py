import os
import sys
from datetime import datetime, timezone

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from core import licensing


def test_expiration_date_is_valid_through_the_configured_day(monkeypatch):
    monkeypatch.setattr(licensing, "LICENSE_EXPIRATION_DATE", "2030-06-15")
    monkeypatch.setattr(licensing, "LICENSE_DURATION_DAYS", None)

    assert licensing.check_license(datetime(2030, 6, 15, 12, tzinfo=timezone.utc))
    assert not licensing.check_license(datetime(2030, 6, 16, tzinfo=timezone.utc))


def test_duration_starts_on_first_launch_and_persists(tmp_path, monkeypatch):
    start_file = tmp_path / "licensing" / "first_use.txt"
    monkeypatch.setattr(licensing, "_start_file_path", lambda: start_file)
    monkeypatch.setattr(licensing, "LICENSE_EXPIRATION_DATE", None)
    monkeypatch.setattr(licensing, "LICENSE_DURATION_DAYS", 2)

    first_launch = datetime(2030, 6, 1, tzinfo=timezone.utc)
    assert licensing.check_license(first_launch)
    assert licensing.check_license(datetime(2030, 6, 2, tzinfo=timezone.utc))
    assert not licensing.check_license(datetime(2030, 6, 3, tzinfo=timezone.utc))

    assert datetime.fromisoformat(start_file.read_text(encoding="utf-8")) == first_launch


def test_license_rejects_multiple_limits(monkeypatch):
    monkeypatch.setattr(licensing, "LICENSE_EXPIRATION_DATE", "2030-06-15")
    monkeypatch.setattr(licensing, "LICENSE_DURATION_DAYS", 2)

    with pytest.raises(ValueError, match="either"):
        licensing.check_license()


def test_license_is_unlimited_when_no_limit_is_configured(monkeypatch):
    monkeypatch.setattr(licensing, "LICENSE_EXPIRATION_DATE", None)
    monkeypatch.setattr(licensing, "LICENSE_DURATION_DAYS", None)

    assert licensing.check_license()
