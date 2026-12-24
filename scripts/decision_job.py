"""Install, check or remove the weekday job that records decision forecasts.

It runs for the current user only, needs no password, and works in its own copy
of the code because background jobs cannot read the Desktop. It downloads public
rates and writes to its own log. It sends, publishes and trades nothing.
"""

from __future__ import annotations

import argparse
import json
import os
import plistlib
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# The Mac system Python 3.9 lacks datetime.UTC.
UTC = timezone.utc  # noqa: UP017
START = (18, 30)

LABEL = "uk.thepolicygap.decision-forecast"
LIBRARY = Path.home() / "Library"
HOME = LIBRARY / "Application Support/The Policy Gap/decisions"
PLIST = LIBRARY / "LaunchAgents" / (LABEL + ".plist")
LOG = LIBRARY / "Logs/The Policy Gap/decision-forecast.log"
SCRIPT = HOME / "decision_job.py"
LAST = HOME / "last-success"
PROBE = HOME / "probe"
LEDGER = "research/strengthening/decision_ledger.jsonl"
TARGET = f"gui/{os.getuid()}/{LABEL}"


def due(now: datetime, last_success: str) -> bool:
    utc = now.astimezone(UTC)
    return (
        utc.weekday() < 5
        and (utc.hour, utc.minute) >= START
        and last_success != utc.date().isoformat()
    )


def settings() -> dict:
    # launchd uses local time, so wake at every half hour and check UTC here. A
    # failed try is repeated an hour later, and a sleeping Mac catches up on waking.
    return {
        "Label": LABEL,
        "RunAtLoad": True,
        "ProcessType": "Background",
        "ProgramArguments": ["/usr/bin/python3", "-I", str(SCRIPT), "run"],
        "StartCalendarInterval": {"Minute": 30},
        "StandardOutPath": str(LOG),
        "StandardErrorPath": str(LOG),
        "Umask": 0o077,
    }


def loaded() -> bool:
    found = subprocess.run(
        ["launchctl", "print", TARGET], capture_output=True, check=False
    )
    return found.returncode == 0


def remove() -> None:
    """Stop the job. Its log, forecasts and downloads stay where they are."""
    if not PLIST.exists():
        return
    if (
        plistlib.loads(PLIST.read_bytes()).get("ProgramArguments")
        != settings()["ProgramArguments"]
    ):
        raise RuntimeError("Refusing to remove an unrelated job")
    if loaded():
        subprocess.run(["launchctl", "bootout", TARGET], check=True)
    PLIST.unlink()


def ledger_lines(root: Path) -> list[str]:
    path = root / LEDGER
    return path.read_text().splitlines() if path.exists() else []


def newer(first: list[str], second: list[str]) -> list[str]:
    """The longer of two logs, if the shorter one is its beginning."""
    short, long = sorted((first, second), key=len)
    if long[: len(short)] != short:
        raise RuntimeError("The two forecast logs disagree. Nothing was changed.")
    return long


def write_ledger(root: Path, lines: list[str]) -> None:
    path = root / LEDGER
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_suffix(".tmp")
    draft.write_text("".join(line + "\n" for line in lines))
    draft.replace(path)


def stage(project: Path, root: Path) -> None:
    if not (root / ".venv").exists():
        # APFS clones share disk blocks until either copy is changed.
        subprocess.run(
            ["/bin/cp", "-cR", str(project / ".venv"), str(root / ".venv")], check=True
        )
        # The copied environment points at the Desktop, which the job may not read.
        for link in (root / ".venv/lib").glob("python*/site-packages/*policy_gap*.pth"):
            if link.is_symlink():
                raise RuntimeError("Unexpected linked package configuration")
            link.write_text(str(root / "src") + "\n")
    for pattern in (
        "src/policy_gap/*.py",
        "research/strengthening/decision_calendar.csv",
        "data/raw/decisions/*",
        "data/raw/sterling/2026-12-20/*",
    ):
        for path in project.glob(pattern):
            if path.is_file():
                copy = root / path.relative_to(project)
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, copy)
    write_ledger(root, newer(ledger_lines(project), ledger_lines(root)))


def install() -> None:
    project = Path(__file__).resolve().parents[1]
    remove()
    for folder in (PLIST.parent, LOG.parent, HOME):
        folder.mkdir(exist_ok=True, parents=True, mode=0o700)
    stage(project, HOME)
    shutil.copyfile(__file__, SCRIPT)
    PLIST.write_bytes(plistlib.dumps(settings()))
    PROBE.touch()
    subprocess.run(
        ["launchctl", "bootstrap", f"gui/{os.getuid()}", str(PLIST)], check=True
    )
    print(f"Loaded {LABEL}. It is making a trial run now. Log: {LOG}")


def forecast(action: str) -> None:
    env = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(Path.home()),
        "LANG": "en_US.UTF-8",
        "TZ": "UTC",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": str(HOME / "src"),
    }
    command = [".venv/bin/python", "-m", "policy_gap.decision_forecast", action]
    subprocess.run(command, cwd=HOME, env=env, timeout=1200, check=True)


def run() -> None:
    now = datetime.now(UTC)
    last = LAST.read_text().strip() if LAST.exists() else ""
    if not PROBE.exists() and not due(now, last):
        return
    if shutil.disk_usage(HOME).free < 1024**3:
        raise RuntimeError("Less than 1 GiB of free storage")
    if PROBE.exists():
        print(now.isoformat(), "trial run, nothing recorded", flush=True)
        forecast("check")
        PROBE.unlink()
        print("Trial run passed", flush=True)
    if due(now, last):
        print(now.isoformat(), "recording", flush=True)
        forecast("record")
        LAST.write_text(now.date().isoformat() + "\n")
        print("Finished", now.date().isoformat(), flush=True)


def status() -> None:
    lines = [json.loads(line) for line in ledger_lines(HOME)]
    print("Job:", "on" if loaded() else "off")
    print("Last finished day:", LAST.read_text().strip() if LAST.exists() else "none")
    print("Trial run still to pass:", "yes" if PROBE.exists() else "no")
    print("Forecasts:", len(lines), "of which count:", sum(x["counts"] for x in lines))
    if lines:
        print("Latest:", lines[-1]["signal"])
    print("Log:", LOG)


def sync() -> None:
    """Bring the job's forecasts into this project folder."""
    project = Path(__file__).resolve().parents[1]
    if project == HOME.parent:
        raise RuntimeError("Run this from the project folder")
    lines = newer(ledger_lines(project), ledger_lines(HOME))
    write_ledger(project, lines)
    print(f"{len(lines)} forecasts in {project / LEDGER}")


if __name__ == "__main__":
    os.umask(0o077)
    actions = {f.__name__: f for f in (install, remove, run, status, sync)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=actions)
    chosen = parser.parse_args().action
    if sys.platform != "darwin":
        raise SystemExit("Requires a macOS login session")
    actions[chosen]()
