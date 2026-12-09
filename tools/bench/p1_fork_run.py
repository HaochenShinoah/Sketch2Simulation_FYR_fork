"""R-S1 part P1: the one fork re-run of the pipeline on a drawing, under the light gate.

Starts ``python -m sketch2sim.pipeline <image> --output-dir <run>/fork/outputs --log-dir
<run>/fork/logs`` from the main checkout (its own code), with a process census before and
after, a wall deadline that ends only the pipeline's own process tree, the protected
hashes before and after, the marker file, and the run's record. Then it writes
``fork/fork_input.json`` (written_by "hand") from that record, and the SHA-256 of every file
of the run folder. It never ends an AspenHysys.exe: a HYSYS left behind keeps the marker.

Order: the marker is made first (exclusively), then the other markers are looked for again,
then the census; so no other stream can pass its own marker check while this run starts.

Exit codes: 0 pipeline exit 0 and clean; 1 pipeline exit not 0; 2 refused before the start;
5 a protected hash changed; 9 a HYSYS left behind or an error after the start (marker kept);
11 the wall deadline.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

PINNED = {"S2S_HYSYS_KEEP_OPEN": "0", "S2S_STRICT_CONNECTIONS": "1"}
SETTLE_S, SETTLE_POLL_S = 180.0, 10.0


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def census_now() -> dict:
    from sketch2sim.optim.hysys.processes import WindowsProcessTable, census

    c = census(WindowsProcessTable())
    return {
        "time_utc": utc(),
        "listed": sorted(c.listed),
        "running": sorted(c.running),
        "ended": sorted(c.ended),
        "unreadable": sorted(c.unreadable),
        "error": c.error,
        "started": {str(k): v for k, v in c.started.items()},
    }


def git(root: Path, *args: str) -> tuple[int, str]:
    out = subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args], capture_output=True, text=True, errors="replace")
    return out.returncode, out.stdout.strip()


def tail(path: Path, lines: int = 40) -> list[str]:
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def listing(folder: Path) -> dict:
    if not folder.is_dir():
        return {}
    return {p.name: [p.stat().st_size, int(p.stat().st_mtime)] for p in sorted(folder.iterdir()) if p.is_file()}


def new_hysys(census: dict, before: dict) -> list[int]:
    """An AspenHysys.exe that the census lists as running (or cannot read) and that the
    first census did not list; another stream's HYSYS listed before is never counted."""
    return sorted((set(census["running"]) | set(census["unreadable"])) - set(before["listed"]))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--run-folder", type=Path, required=True)
    ap.add_argument("--marker", type=Path, required=True)
    ap.add_argument("--image", type=Path, required=True)
    ap.add_argument("--deadline-min", type=float, required=True)
    ap.add_argument("--account", default="machine A, first account")
    ap.add_argument("--protected", nargs="*", default=[], help="PATH=SHA256 pairs")
    ap.add_argument("--stand-in-child", default=None, help="stand-in tests only: python -c code run instead of the pipeline")
    ap.add_argument("--settle-s", type=float, default=SETTLE_S)
    args = ap.parse_args(argv)

    root = args.root.resolve()
    run = args.run_folder.resolve()
    image = args.image.resolve()
    marker = args.marker.resolve()
    record: dict = {"format": "r-s1-p1-record-2", "wrapper": {"path": str(Path(__file__).resolve()), "sha256": sha256(Path(__file__))}}
    record["stand_in"] = args.stand_in_child is not None
    if run.exists():
        print(json.dumps({"refused": [f"the run folder exists: {run}"]}))
        return 2
    # 1. the marker first, exclusively; then the other markers again
    marker.parent.mkdir(parents=True, exist_ok=True)
    command_text = "python -m sketch2sim.pipeline <image> --output-dir <run>/fork/outputs --log-dir <run>/fork/logs"
    try:
        with open(marker, "x", encoding="utf-8") as handle:
            handle.write(
                f"stream: R-S1\naccount: {args.account}\ncommand: {command_text}\nrun folder: {run}\n"
                f"written: {utc()}\ndeadline: {args.deadline_min} min after the start\n"
                "start no HYSYS on this machine, by hand included, while this file stands\n"
            )
    except FileExistsError:
        print(json.dumps({"refused": [f"the marker exists: {marker}"]}))
        return 2
    problems = []
    others = sorted(p.name for p in marker.parent.glob("HYSYS_IN_USE_*.md") if p.resolve() != marker)
    if others:
        problems.append(f"marker files stand: {others}")
    if not image.is_file():
        problems.append(f"no image at {image}")
    before = census_now()
    if before["error"] or before["running"] or before["unreadable"]:
        text = f"census before: {before}"
        if args.stand_in_child is None:
            problems.append(text)
        else:
            record["stand_in_census_not_enforced"] = text
    protected = {}
    for pair in args.protected:
        path, _, expected = pair.partition("=")
        got = sha256(Path(path)) if Path(path).is_file() else None
        protected[path] = {"expected": expected, "before": got}
        if got != expected:
            problems.append(f"protected hash before differs: {path}")
    code_rc, commit = git(root, "rev-parse", "HEAD")
    status_rc, status = git(root, "status", "--porcelain")
    diff_rc, diff = git(root, "diff", "--stat", "HEAD", "--", "sketch2sim", ":(exclude)sketch2sim/optim")
    if code_rc or not re.fullmatch(r"[0-9a-f]{40}", commit):
        problems.append(f"the main checkout's commit cannot be read: {commit!r}")
    if diff_rc or diff:
        problems.append(f"the fork's pipeline files differ from the commit: {diff!r}")
    if problems:
        marker.unlink()
        print(json.dumps({"refused": problems}, indent=2))
        return 2
    # 2. the run folder and the record of the start, before the child starts
    out_dir, log_dir = run / "fork" / "outputs", run / "fork" / "logs"
    out_dir.mkdir(parents=True)
    log_dir.mkdir(parents=True)
    shutil.copy2(__file__, run / "p1_fork_run.py")
    env = dict(os.environ)
    env.update(PINNED)
    env["S2S_HSC_DIR"] = str(out_dir)
    env["PYTHONPATH"] = str(root)
    env["PYTHONUNBUFFERED"] = "1"
    probe = subprocess.run([sys.executable, "-c", "import sketch2sim; print(sketch2sim.__file__)"], cwd=str(root), env=env, capture_output=True, text=True, errors="replace")
    s2s_file = probe.stdout.strip()
    if args.stand_in_child is None:
        command = [sys.executable, "-m", "sketch2sim.pipeline", str(image), "--output-dir", str(out_dir), "--log-dir", str(log_dir)]
    else:
        command = [sys.executable, "-c", args.stand_in_child]
    shell_s2s = {k: v for k, v in os.environ.items() if k.startswith("S2S_") and not any(w in k for w in ("KEY", "TOKEN", "SECRET"))}
    record.update(
        root=str(root), python=sys.executable, sketch2sim_file=s2s_file, code_commit=commit,
        git_status=status.splitlines(), fork_code_diff=diff, image={"path": str(image), "sha256": sha256(image)},
        command=command, cwd=str(root), shell_s2s_variables=shell_s2s,
        env={k: env[k] for k in ("S2S_HYSYS_KEEP_OPEN", "S2S_STRICT_CONNECTIONS", "S2S_HSC_DIR", "PYTHONPATH", "PYTHONUNBUFFERED")},
        deadline_s=args.deadline_min * 60.0, census_before=before, protected=protected, marker=str(marker),
        rag_cache_before=listing(root / "sketch2sim" / "RAG" / "cache"),
    )
    if not s2s_file.startswith(str(root / "sketch2sim")):
        record["refused"] = f"sketch2sim resolves to {s2s_file}, not under {root}"
        write_json(run / "p1_record.json", record)
        marker.unlink()
        print(record["refused"])
        return 2
    record["start_utc"] = utc()
    write_json(run / "p1_record.json", record)
    # 3. the child, its deadline, the census until settled, the hashes; marker kept on any error
    outcome, code = "error", None
    try:
        with open(run / "pipeline.out.txt", "wb") as so, open(run / "pipeline.err.txt", "wb") as se:
            child = subprocess.Popen(command, cwd=str(root), env=env, stdout=so, stderr=se)
            record["child_pid"] = child.pid
            try:
                code = child.wait(timeout=args.deadline_min * 60.0)
                outcome = "exit"
            except subprocess.TimeoutExpired:
                outcome = "deadline"
                try:
                    kill = subprocess.run(["taskkill", "/T", "/F", "/PID", str(child.pid)], capture_output=True, text=True, errors="replace", timeout=60)
                    record["taskkill"] = {"code": kill.returncode, "stdout": kill.stdout.strip(), "stderr": kill.stderr.strip()}
                except subprocess.TimeoutExpired:
                    record["taskkill"] = {"timeout": True}
                try:
                    code = child.wait(timeout=60)
                except subprocess.TimeoutExpired:
                    code = None
        record.update(end_utc=utc(), exit_code=code, outcome=outcome)
        settle_until = time.monotonic() + args.settle_s
        censuses = [census_now()]
        while (new_hysys(censuses[-1], before) or censuses[-1]["error"]) and time.monotonic() < settle_until:
            time.sleep(SETTLE_POLL_S)
            censuses.append(census_now())
        after = censuses[-1]
        record.update(census_after=censuses, hysys_new_after=sorted(set(after["listed"]) - set(before["listed"])),
                      hysys_running_after=new_hysys(after, before))
        for path, entry in protected.items():
            entry["after"] = sha256(Path(path)) if Path(path).is_file() else None
        record["protected_equal"] = all(e["after"] == e["expected"] for e in protected.values())
        record["stdout_tail"], record["stderr_tail"] = tail(run / "pipeline.out.txt"), tail(run / "pipeline.err.txt")
        record["rag_cache_after"] = listing(root / "sketch2sim" / "RAG" / "cache")
        clean = not record["hysys_running_after"] and not after["error"] and record["protected_equal"]
        record["marker_removed"] = clean
        write_json(run / "p1_record.json", record)
        write_json(run / "fork" / "fork_input.json", {
            "format": "s2s-fork-input-1",
            "image": record["image"],
            "command": command,
            "code_commit": record["code_commit"],
            "start_utc": record["start_utc"],
            "end_utc": record["end_utc"],
            "exit_code": code if outcome == "exit" else None,
            "written_by": "hand",
        })
        files = {str(p.relative_to(run)).replace("\\", "/"): sha256(p) for p in sorted(run.rglob("*")) if p.is_file()}
        write_json(run / "files_sha256.json", files)
        if clean:
            marker.unlink()
    except Exception as error:  # noqa: BLE001 - keep the marker, keep what is known, ask
        record["wrapper_error"] = f"{type(error).__name__}: {error}"
        record["marker_removed"] = False
        try:
            write_json(run / "p1_record.json", record)
        except Exception:  # noqa: BLE001
            pass
        print(json.dumps({"wrapper_error": record["wrapper_error"], "marker_kept": str(marker)}))
        return 9
    print(json.dumps({k: record.get(k) for k in ("outcome", "exit_code", "start_utc", "end_utc", "hysys_new_after", "hysys_running_after", "protected_equal", "marker_removed", "sketch2sim_file", "code_commit")}, indent=2))
    if not record["protected_equal"]:
        return 5
    if record["hysys_running_after"] or after["error"]:
        return 9
    if outcome == "deadline":
        return 11
    return 0 if code == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
