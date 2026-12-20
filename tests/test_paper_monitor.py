from datetime import datetime
from pathlib import Path
from runpy import run_path
from zoneinfo import ZoneInfo

import pytest

monitor = run_path(
    str(Path(__file__).resolve().parents[1] / "scripts/paper_monitor.py")
)


@pytest.mark.parametrize(
    ("local", "expected"),
    [
        ("2026-12-21T18:29", False),
        ("2026-12-21T18:30", True),
        ("2027-06-21T18:30", False),
        ("2027-06-21T19:30", True),
        ("2027-06-21T22:35", True),
        ("2027-06-22T00:30", True),
        ("2026-12-20T18:30", False),
        ("2026-12-19T23:30", False),
    ],
)
def test_weekday_cutoff_and_late_wake(local, expected):
    now = datetime.fromisoformat(local).replace(tzinfo=ZoneInfo("Europe/London"))
    assert monitor["due"](now, "") is expected
    assert not monitor["due"](now, now.astimezone(ZoneInfo("UTC")).date().isoformat())


def test_launchd_half_hour_and_isolated_python():
    settings = monitor["settings"]()
    assert settings["StartCalendarInterval"] == {"Minute": 30}
    assert settings["ProgramArguments"][:2] == ["/usr/bin/python3", "-I"]
    assert settings["RunAtLoad"] and settings["Umask"] == 0o077
