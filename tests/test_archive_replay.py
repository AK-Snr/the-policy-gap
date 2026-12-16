import pandas as pd
import pytest

from policy_gap.archive_replay import archive_panel, read_archive

HEADER = "contractName,date,open,high,low,lastPrice,volume\n"
ROW = "SO32022Z,20220901,97,98,96,97,4\n"


def test_named_contract_and_volume(tmp_path):
    (tmp_path / "z.csv").write_text(HEADER + ROW + "SO32022Z,20220902,97,98,96,97,0\n")
    bars, registry, manifest = read_archive(tmp_path)
    assert registry.contract_month.tolist() == ["202212"]
    assert bars.session_date.tolist() == ["2022-09-01", "2022-09-02"]
    assert bars.eligible_bar.tolist() == [True, False]
    assert manifest.rows.tolist() == [2]
    assert len(manifest.sha256.iloc[0]) == 64


def test_overlap_rejected_across_files(tmp_path):
    for name in ["first.csv", "second.csv"]:
        (tmp_path / name).write_text(HEADER + ROW)
    with pytest.raises(ValueError, match="duplicate"):
        read_archive(tmp_path)


def test_settlement_never_substituted_for_close(tmp_path):
    (tmp_path / "bars.csv").write_text(HEADER.replace("lastPrice", "settlement") + ROW)
    with pytest.raises(ValueError, match="close"):
        read_archive(tmp_path)


def test_missing_near_expiry_cannot_shift_to_next(tmp_path):
    (tmp_path / "bars.csv").write_text(HEADER + ROW)
    bars, registry, _ = read_archive(tmp_path)
    dates = pd.bdate_range("2022-06-01", "2022-10-01")
    with pytest.raises(ValueError, match="202209"):
        archive_panel(bars, registry, dates, None, first=dates[0], last=dates[-1])
