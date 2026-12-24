import importlib.util
import json
import urllib.error
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from policy_gap import decision_data as dd
from policy_gap import decision_forecast as df

SPEC = importlib.util.spec_from_file_location(
    "decision_job", Path(__file__).parents[1] / "scripts/decision_job.py"
)
job = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(job)
TODAY = pd.Timestamp("2026-12-24")


def test_runs_once_on_weekday_evenings():
    evening = datetime(2026, 12, 24, 18, 30, tzinfo=UTC)
    assert job.due(evening, "2026-12-23")
    assert not job.due(evening, "2026-12-24")
    assert not job.due(evening.replace(hour=17), "")
    assert not job.due(evening.replace(day=26), "")
    assert job.due(evening.replace(hour=23), "")


def test_logs_are_joined_only_when_one_continues_the_other(tmp_path):
    assert job.newer(["a"], ["a", "b"]) == ["a", "b"]
    assert job.newer([], ["a"]) == ["a"]
    with pytest.raises(RuntimeError, match="disagree"):
        job.newer(["a", "c"], ["a", "b"])
    job.write_ledger(tmp_path, ["a", "b"])
    assert job.ledger_lines(tmp_path) == ["a", "b"]


@pytest.fixture
def sites(tmp_path, monkeypatch):
    """Made-up websites. Each file holds one number, and some can be down."""
    down, answers = set(), {}

    def download(url):
        name = next(n for n, u in dd.live_sources(TODAY).items() if u == url)
        if name in down:
            raise urllib.error.HTTPError(url, 503, "down", None, None)
        return answers.get(name, b"2")

    raw, sterling = tmp_path / "raw", tmp_path / "sterling"
    for folder in (raw, sterling):
        folder.mkdir()
    for name in dd.live_sources(TODAY):
        (raw / name).write_text("1")
    monkeypatch.setattr(dd, "RAW", raw)
    monkeypatch.setattr(dd, "STERLING", sterling)
    monkeypatch.setattr(dd, "download", download)

    def reader(bank):
        def read(folder):
            names = [n for n in dd.live_sources(TODAY) if dd.bank_of(n) == bank]
            values = [float((folder / n).read_text()) for n in names]
            return (pd.Series(min(values), [TODAY]),) * 3

        return read

    monkeypatch.setattr(dd, "READERS", {b: reader(b) for b in dd.BANKS})
    return tmp_path / "live", down, answers


def test_every_file_belongs_to_the_right_bank():
    owners = {dd.bank_of(n) for n in dd.live_sources(TODAY)}
    assert owners == set(dd.BANKS)
    assert dd.bank_of("rba_f1.csv") == "AU" and dd.bank_of("rb_1m.json") == "SE"
    assert {"ust_2026.csv", "ust_2027.csv"} <= set(
        dd.live_sources(pd.Timestamp("2027-02-01"))
    )


def test_a_failed_site_only_affects_its_own_bank_and_is_tried_again(sites):
    live, down, answers = sites
    down.add("rba_f1.csv")
    answers["effr.json"] = b"<html>busy</html>"
    rates, _, failed = dd.live_rates(TODAY, live)
    assert {dd.bank_of(n) for n in failed} == {"AU", "US"}
    # Old copies stand in for the two failures, and the rest are today's.
    level = {b: r.policy.iloc[-1] for b, r in rates.items()}
    assert level["AU"] == 1 and level["US"] == 1 and level["EA"] == 2
    down.clear()
    answers.clear()
    rates, _, failed = dd.live_rates(TODAY, live)
    assert not failed and all(r.policy.iloc[-1] == 2 for r in rates.values())


def test_new_year_files_may_be_missing_in_january(monkeypatch, tmp_path):
    def download(url):
        if "2027/all" in url:
            raise urllib.error.HTTPError(url, 404, "none yet", None, None)
        return b"2"

    monkeypatch.setattr(dd, "download", download)
    assert dd.fetch(pd.Timestamp("2027-01-04"), tmp_path) == set()
    assert dd.fetch(pd.Timestamp("2027-02-04"), tmp_path) == {"ust_2027.csv"}


def test_old_downloads_go_unless_they_count(tmp_path):
    for name in ("2026-10-01", "2026-10-02", "2026-12-20", "view"):
        (tmp_path / name).mkdir()
    dd.prune(TODAY, {"2026-10-02"}, tmp_path)
    left = {p.name for p in tmp_path.iterdir()}
    assert left == {"2026-10-02", "2026-12-20", "view"}


@pytest.fixture
def recording(tmp_path, monkeypatch):
    state = {"failed": {"rba_f1.csv"}}
    item = {"target": "2027-01-21", "days_ahead": 28, "model": "four_weeks"}
    p = {"cut": 0.1, "hold": 0.7, "rise": 0.2}
    item |= {"counts": True, "call": "hold", "forecast": p, "market": p}
    monkeypatch.setattr(df, "LEDGER", tmp_path / "ledger.jsonl")
    monkeypatch.setattr(df, "OUT", tmp_path)
    monkeypatch.setattr(dd, "prune", lambda *a: None)
    monkeypatch.setattr(dd, "live_rates", lambda t: ({}, tmp_path, state["failed"]))
    monkeypatch.setattr(dd, "complete_calendar", lambda c, r, t: c)
    monkeypatch.setattr(
        df, "next_forecasts", lambda *a: [{"bank": b, **item} for b in ("NO", "AU")]
    )
    return state


def banks():
    return [(r["bank"], r["older_files"]) for r in df.ledger_records(df.LEDGER)]


def test_recording_waits_for_a_failed_bank_then_uses_the_old_copy(recording):
    first = pd.Timestamp("2026-12-24 18:30", tz="UTC")
    assert not df.record_forecasts(first, write=False)
    assert not df.LEDGER.exists()
    assert not df.record_forecasts(first)
    assert banks() == [("NO", [])]
    assert not df.record_forecasts(first.replace(hour=22))
    assert banks() == [("NO", []), ("AU", ["rba_f1.csv"])]
    recording["failed"] = set()
    assert df.record_forecasts(first.replace(hour=23))
    assert len(banks()) == 2 and df.verify_chain(df.LEDGER) == 2


def test_live_score_uses_only_forecasts_that_count(recording):
    recording["failed"] = set()
    df.record_forecasts(pd.Timestamp("2026-12-24 18:30", tz="UTC"))
    entries = [json.loads(x) for x in df.LEDGER.read_text().splitlines()]
    practice = [entries[0] | {"counts": False}]
    calendar = pd.DataFrame(
        {
            "bank": ["NO", "AU"],
            "date": pd.to_datetime(["2027-01-21", "2027-02-09"]),
            "change_bp": [25.0, np.nan],
        }
    )
    out = df.live_score(entries + practice, calendar)
    assert len(out) == 1 and out.actual.iloc[0] == "rise" and not out.correct.iloc[0]
    late = [entries[0] | {"recorded_at": "2027-01-20T18:30:00+00:00"}]
    with pytest.raises(ValueError, match="own day"):
        df.live_score(late, calendar)
