"""Install or remove the current user's paper-only launch agent. No root required."""

from __future__ import annotations

import argparse
import hashlib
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

LABEL = "uk.thepolicygap.paper-monitor"
LIBRARY = Path.home() / "Library"
SUPPORT = LIBRARY / "Application Support/The Policy Gap"
PLIST = LIBRARY / "LaunchAgents" / (LABEL + ".plist")
SCRIPT = SUPPORT / "paper_monitor.py"
LOG = LIBRARY / "Logs/The Policy Gap/paper-monitor.log"
CONFIG = SUPPORT / "monitor.json"
LAST = SUPPORT / "last-success"
DOMAIN = f"gui/{os.getuid()}"


def due(now: datetime, last_success: str) -> bool:
    utc = now.astimezone(UTC)
    return (
        utc.weekday() < 5
        and (utc.hour, utc.minute) >= (18, 30)
        and last_success != utc.date().isoformat()
    )


def settings():
    # launchd uses local wall time. Wake for the half hour, gate network and
    # computation in UTC and catch up at login or wake on the same weekday.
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


def fingerprints(root):
    files = ["Makefile", "research/strengthening/sterling.html.j2"]
    files += [
        str(path.relative_to(root)) for path in (root / "src/policy_gap").glob("*.py")
    ]
    return {key: hashlib.sha256((root / key).read_bytes()).hexdigest() for key in files}


def uninstall():
    if PLIST.exists():
        if (
            plistlib.loads(PLIST.read_bytes()).get("ProgramArguments")
            != settings()["ProgramArguments"]
        ):
            raise RuntimeError("Refusing to replace an unrelated agent")
        target = f"{DOMAIN}/{LABEL}"
        if (
            subprocess.run(
                ["launchctl", "print", target], capture_output=True, check=False
            ).returncode
            == 0
        ):
            subprocess.run(["launchctl", "bootout", target], check=True)
        PLIST.unlink()


def stage(project, runtime):
    """Private copy with no access to Desktop, brokerage data or credentials."""
    if not (runtime / ".venv").exists():
        # APFS clones share disk blocks until either copy is changed.
        subprocess.run(
            ["/bin/cp", "-cR", str(project / ".venv"), str(runtime / ".venv")],
            check=True,
        )
        for pth in (runtime / ".venv/lib").glob(
            "python*/site-packages/__editable__.the_policy_gap-*.pth"
        ):
            if pth.is_symlink():
                raise RuntimeError("Unexpected linked package configuration")
            pth.write_text(str(runtime / "src") + "\n")
    files = [
        "Makefile",
        "data/metadata/ois.parquet",
        "outputs/term_models/forecasts.csv",
        "outputs/completion/tables/official_calendar.csv",
        "reports/strengthening/sterling.html",
        "reports/strengthening/sonia_monitor.md",
        "data/raw/sonia_signal/initial_rates.csv",
        "research/strengthening/sonia_signal_inputs.json",
        "research/strengthening/sonia_seed.sha256",
    ]
    for pattern in (
        "src/policy_gap/*.py",
        "research/strengthening/*.md",
        "research/strengthening/sterling.html.j2",
        "research/strengthening/mpc_inputs.json",
        "research/strengthening/sterling_inputs.json",
        "outputs/sterling/*.csv",
        "outputs/sterling/snapshot.json",
        "outputs/mpc/*.csv",
        "data/raw/sterling/2026-12-20/*",
        "data/raw/forecast_log/*/*",
    ):
        files.extend(
            str(x.relative_to(project)) for x in project.glob(pattern) if x.is_file()
        )
    for item in files:
        dest = runtime / item
        dest.parent.mkdir(exist_ok=True, parents=True)
        if dest.exists() and (item.startswith(("data/raw/", "reports/"))):
            continue
        shutil.copyfile(project / item, dest)
    for name in (
        "mpc_ledger",
        "sterling_ledger",
        "rate_forecast_ledger",
        "sonia_shadow",
        "sonia_cost_forward",
    ):
        key = "research/strengthening/" + name + ".jsonl"
        if not (runtime / key).exists():
            shutil.copyfile(project / key, runtime / key)


def install():
    project = Path(__file__).resolve().parents[1]
    root = SUPPORT / "paper"
    uninstall()
    for folder in (PLIST.parent, SUPPORT, LOG.parent, root):
        folder.mkdir(exist_ok=True, parents=True, mode=0o700)
    stage(project, root)
    config = {"project": str(root), "pinned": fingerprints(root)}
    shutil.copyfile(__file__, SCRIPT)
    CONFIG.write_text(json.dumps(config, indent=2))
    PLIST.write_bytes(plistlib.dumps(settings()))
    (SUPPORT / "probe").touch()
    subprocess.run(["launchctl", "bootstrap", DOMAIN, str(PLIST)], check=True)
    print(f"Loaded {LABEL}. Check startup verification in {LOG}")


def run():
    now = datetime.now(UTC)
    probe = SUPPORT / "probe"
    day = now.date().isoformat()
    if not probe.exists() and not due(
        now, LAST.read_text().strip() if LAST.exists() else ""
    ):
        return
    print(
        now.isoformat(),
        "startup verification" if probe.exists() else "paper update",
        flush=True,
    )
    config = json.loads(CONFIG.read_text())
    root = Path(config["project"])
    if fingerprints(root) != config["pinned"]:
        raise RuntimeError(
            "Research code has changed. Review it and reinstall the paper monitor."
        )
    if shutil.disk_usage(root).free < 1024**3:
        raise RuntimeError("Less than 1 GiB of free storage")
    env = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(Path.home()),
        "LANG": "en_US.UTF-8",
        "TZ": "UTC",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": str(root / "src"),
    }
    if probe.exists():
        subprocess.run(
            [
                "/usr/bin/make",
                "sterling-verify",
                "forecast-verify",
                "sonia-verify",
                "forecast-score",
                "sterling-view",
            ],
            cwd=root,
            env=env,
            timeout=120,
            check=True,
        )
        (root / "data/raw/sterling/2026-12-20/bank_rate.csv").stat()
        for dest in (
            "outputs/sterling",
            "data/raw/sterling",
            "research/strengthening",
            "reports/strengthening",
        ):
            if not os.access(root / dest, os.W_OK):
                raise PermissionError(dest)
        probe.unlink()
        print("Startup verification passed", flush=True)
    if due(now, LAST.read_text().strip() if LAST.exists() else ""):
        subprocess.run(
            ["/usr/bin/make", "paper-daily"],
            env=env,
            cwd=root,
            check=True,
            timeout=1800,
        )
        LAST.write_text(day + "\n")
        print("Completed paper update for", day, flush=True)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("action", choices=["install", "remove", "run", "status"])
    action = args.parse_args().action
    os.umask(0o077)
    if sys.platform != "darwin":
        raise SystemExit("Requires a macOS login session")
    if action == "install":
        install()
    elif action == "remove":
        uninstall()
    elif action == "status":
        print(
            "Last successful scheduled capture:",
            LAST.read_text().strip() if LAST.exists() else "none yet",
        )
        print("Log:", LOG)
        subprocess.run(["launchctl", "print", f"{DOMAIN}/{LABEL}"], check=True)
    else:
        run()
