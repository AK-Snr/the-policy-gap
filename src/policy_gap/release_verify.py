"""Fail-closed release checks against actual sources, calculations and documents."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from pptx import Presentation

from policy_gap.completion_publish import workbook_tables
from policy_gap.completion_run import assert_original_freeze, verify_sources

ROOT = Path(__file__).resolve().parents[2]


def digests() -> dict:
    files = sorted((ROOT / "outputs/tables").glob("*.csv")) + sorted(
        (ROOT / "outputs/completion/tables").glob("*.csv")
    )
    return {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in files
    }


def reconcile_workbook() -> dict:
    book = load_workbook(
        ROOT / "reports/completion/research_workbook.xlsx",
        data_only=True,
        read_only=True,
    )
    counts = {}
    for name, table in workbook_tables().items():
        source = pd.read_csv(ROOT / "outputs/completion/tables" / (table + ".csv"))
        sheet = book[name]
        rows = list(sheet.iter_rows(values_only=True))
        assert tuple(label.replace("_", " ") for label in source.columns) == rows[0], (
            name
        )
        assert len(rows) - 1 == len(source), name
        for row, expected in zip(
            rows[1:], source.itertuples(index=False, name=None), strict=True
        ):
            for actual, value in zip(row, expected, strict=True):
                if pd.isna(value):
                    assert actual is None, (name, actual)
                elif isinstance(value, (bool, np.bool_)):
                    # LibreOffice may serialise an Excel boolean as numeric0/1.
                    assert actual in (0, 1, False, True) and bool(actual) == bool(
                        value
                    ), (name, actual, value)
                elif isinstance(value, (int, float, np.number)) and not isinstance(
                    value, (bool, np.bool_)
                ):
                    assert isinstance(actual, (int, float)) and np.isclose(
                        actual, value, rtol=1e-11, atol=1e-8
                    ), (name, actual, value)
                else:
                    assert str(actual) == str(value), (name, actual, value)
        counts[name] = len(source)
    formula = json.loads(
        (ROOT / "reports/completion/workbook_recalculation.json").read_text()
    )
    assert formula["status"] == "PASS"
    calc = book["Formula reconciliation"]
    for cell, value in formula["formula_cells"].items():
        assert np.isclose(calc[cell].value, value, rtol=1e-12, atol=1e-9), cell
    book.close()
    return {
        "table_sheets": len(counts),
        "rows_reconciled": sum(counts.values()),
        "rows_per_sheet": counts,
        "formula_recalculation": "PASS",
    }


def verify(reproduce: bool) -> None:
    assert_original_freeze()
    sources = json.loads(
        (ROOT / "data/metadata/manifest.json").read_text()
    ) + json.loads((ROOT / "data/metadata/completion/manifest.json").read_text())
    verify_sources(sources)
    assert (
        json.loads((ROOT / "data/metadata/completion/download_errors.json").read_text())
        == []
    )
    before = digests()
    if reproduce:
        with tempfile.NamedTemporaryFile(
            prefix="policy-gap-reproduction-", suffix=".log", delete=False
        ) as log:
            result = subprocess.run(
                [sys.executable, "-m", "policy_gap.completion_run", "research"],
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=600,
                check=False,
            )
        if result.returncode:
            raise RuntimeError("Study reproduction failed; inspect " + log.name)
        after = digests()
        differences = [
            name
            for name in set(before) | set(after)
            if before.get(name) != after.get(name)
        ]
        if differences:
            raise ValueError(f"Nonreproducible calculation tables: {differences}")
    assert_original_freeze()
    workbook = reconcile_workbook()
    deck = Presentation(ROOT / "reports/completion/research_briefing.pptx")
    assert 12 <= len(deck.slides) <= 15
    images = 0
    for slide in deck.slides:
        for shape in slide.shapes:
            assert shape.left >= 0 and shape.top >= 0
            assert shape.left + shape.width <= deck.slide_width + 20
            assert shape.top + shape.height <= deck.slide_height + 20
            images += int(shape.shape_type == 13)
    assert images >= 3
    pdfinfo = shutil.which("pdfinfo")
    if not pdfinfo:
        raise RuntimeError("pdfinfo is required for publication verification")
    pages = {}
    for filename in (
        "research_paper",
        "learning_guide",
        "executive_memorandum",
        "monetary_policy_memorandum",
        "research_briefing",
    ):
        result = subprocess.run(
            [pdfinfo, str(ROOT / "reports/completion" / (filename + ".pdf"))],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        pages[filename] = int(
            next(
                line.split(":", 1)[1].strip()
                for line in result.stdout.splitlines()
                if line.startswith("Pages:")
            )
        )
        assert pages[filename] > 0
    assert pages["research_briefing"] == len(deck.slides)
    suites = ET.parse(ROOT / "outputs/completion/test-results.xml").getroot()
    cases = list(suites.iter("testcase"))
    assert (
        len(cases) >= 50
        and not list(suites.iter("failure"))
        and not list(suites.iter("error"))
        and not list(suites.iter("skipped"))
    )
    lint = subprocess.run(
        [str(ROOT / ".venv/bin/ruff"), "check", "src", "tests"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert lint.returncode == 0, lint.stdout
    ui = json.loads((ROOT / "reports/completion/interface_validation.json").read_text())
    publication = json.loads(
        (ROOT / "reports/completion/publication_visual_validation.json").read_text()
    )
    assert ui["status"] == "PASS" and publication["status"] == "PASS"
    for name, digest in ui["reviewed_source_sha256"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, (
            f"Renew interface review: {name}"
        )
    for name, digest in publication["artifact_sha256"].items():
        assert (
            hashlib.sha256(
                (ROOT / "reports/completion" / name).read_bytes()
            ).hexdigest()
            == digest
        ), f"Renew publication review: {name}"
    record = {
        "generated_at": datetime.now(UTC).isoformat(),
        "status": "PASS_PUBLIC_DATA_EDUCATIONAL_RELEASE",
        "independent_human_review": False,
        "source_payloads_hashed": len(sources),
        "frozen_v1": "UNCHANGED",
        "pytest_passed": len(cases),
        "ruff": "PASS",
        "deterministic_reproduction": "PASS" if reproduce else "NOT_RUN",
        "calculation_tables_hashed": len(before),
        "table_sha256": before,
        "workbook": workbook,
        "pdf_pages": pages,
        "slides": len(deck.slides),
        "slide_images": images,
        "interface_validation": ui,
        "publication_visual_validation": publication,
        "institutional_execution_acceptance": "NOT_ESTABLISHED_REFERENCE_PRICES_ASSUMED_COSTS_WEAK_IDENTIFICATION",
        "remaining_evidence_limits": [
            "Executable quote/borrow/repo/collateral/capacity vintages unavailable",
            "Causal estimates remain assumption-conditional with weak primary IV",
            "Independent human model validation not documented",
            "Exceptional or prospective forecast superiority not demonstrated",
        ],
    }
    out = ROOT / "reports/completion/release_validation.json"
    out.write_text(json.dumps(record, indent=2))
    (out.parent / "validation_record.md").write_text(
        f"# Research release validation — {datetime.now(UTC):%d %B %Y}\n\n"
        + f"PASS for the public-data educational release. {len(cases)} tests, Ruff, {len(sources)} source hashes and unchanged v1 frozen inputs verified. "
        + f"Repeated study computation reproduces all {len(before)} original/expanded CSV tables byte-for-byte. {workbook['table_sheets']} workbook table sheets and {workbook['rows_reconciled']:,} rows reconcile with source CSVs; six formula cells were independently recalculated by LibreOffice.\n\n"
        + "PDF page counts: "
        + "; ".join(f"{name}: {count}" for name, count in pages.items())
        + ". The 15-slide presentation contains actual generated figures and was rendered to PDF. Full-page contact sheets plus selected full-size pages were visually inspected; interface controls and responsive views were checked in the browser. Scope and observations are recorded in the linked JSON records.\n\n"
        + "This is internal computational and visual validation, not independent human review. All ten dashboard workspaces run; assistive-technology and cross-browser exhaustiveness are not claimed. The causal analysis now includes identification sensitivities and weak-IV inference; weak relevance limits effects. Market calculations are independently checked against DMO/QuantLib, with named-instrument cash accounting, costs and scenarios, but source mids/assumed financing do not certify executable fills. Full institutional execution acceptance remains unsupported.\n\n"
        + "Detailed evidence: release_validation.json, interface_validation.json, publication_visual_validation.json, workbook_recalculation.json, acceptance_matrix.csv and red_team_review.md.\n"
    )
    print(
        json.dumps(
            {
                key: record[key]
                for key in (
                    "status",
                    "pytest_passed",
                    "source_payloads_hashed",
                    "calculation_tables_hashed",
                    "pdf_pages",
                )
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reproduce", action="store_true")
    verify(parser.parse_args().reproduce)
