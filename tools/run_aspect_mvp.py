#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Run or resume the complete aspect MVP workflow locally on Windows."""

import argparse
from contextlib import contextmanager
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

from verify_aspect_mvp_dataset import FIRST_YEAR, FULL_RANGES, LAST_YEAR, Dataset, STATUS, TICKS

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
DEFAULT_KERNEL = Path(r"D:\GitHub\virgo-stars\database\effemeridi\astrodienst\de441.eph")
DEFAULT_BACKEND = Path(r"D:\GitHub\virgo-stars\backend\package.json")
DEFAULT_REFERENCE = Path(r"D:\GitHub\VirgoStars-Ephemeris\bindings\node\index.js")
DEFAULT_KERNEL_SHA = "476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da"
SHA = re.compile(r"[a-f0-9]{64}\Z")
YEAR_FILE = re.compile(r"(-?\d{4})\.vst\Z", re.ASCII)
REVIEW_DEPENDENCIES = ("pyerfa==2.0.1.5", "wheel==0.45.1", "maturin==1.10.2")


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def default_root(first_year, extended):
    name = "AspectMVP10000" if first_year < 0 else "AspectMVP5000" if extended else "AspectMVP"
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "VirgoStars" / name


def reuse_arguments(root, name):
    if root is None:
        return []
    source = root / name
    return ["--reuse-dir", source, "--reuse-sha256", digest(source / "manifest.json")]


def read_json(path, limit=8 * 1024 * 1024):
    with path.open("rb") as file:
        raw = file.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f"Oversized JSON: {path}")
    return json.loads(raw)


def write_json(path, payload):
    # A receipt is visible only once its complete JSON has reached disk.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                     dir=path.parent, prefix=path.stem + "-", suffix=".tmp",
                                     delete=False) as file:
        json.dump(payload, file, indent=2, allow_nan=False)
        file.write("\n")
        file.flush()
        os.fsync(file.fileno())
    os.replace(file.name, path)


def progress(directory, first, last, now):
    stamps = []
    if directory.is_dir():
        for file in directory.iterdir():
            match = YEAR_FILE.fullmatch(file.name)
            if match and first <= int(match[1]) <= last:
                try:
                    stamps.append(file.stat().st_mtime)
                except FileNotFoundError:
                    continue
    expected = last - first + 1
    written = len(stamps)
    complete = written == expected and (directory / "manifest.json").is_file()
    remaining = None
    stamps.sort()
    if 1 < written < expected and now - stamps[-1] < 30:
        span = stamps[-1] - stamps[max(0, written - 101)]
        if span > 0:
            remaining = round((expected - written) * span / min(100, written - 1))
    return written, expected, complete, remaining


def display_progress(directory, first, last, log=print):
    written, total, complete, remaining = progress(directory, first, last, time.time())
    label = "manifest complete" if complete else "manifest pending"
    eta = f", approximately {remaining}s left at the recent rate" if remaining is not None else ""
    log(f"{directory.name}: {written}/{total} years, {label}{eta}")


def status(root, first, last):
    for name in ("tt-3h", "tt-90min"):
        display_progress(root / name, first, last)
    log = root / "workflow" / "run.log"
    if log.is_file():
        with log.open("rb") as file:
            file.seek(max(0, log.stat().st_size - 4096))
            lines = file.read().decode("utf-8", errors="replace").splitlines()
        if lines:
            print(f"Last workflow update: {lines[-1]}")


@contextmanager
def workflow_lock(root):
    # An OS lock is released on exit, including interruption. A leftover lock
    # file is harmless and does not need to be deleted to resume.
    import msvcrt

    with (root / "workflow.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise RuntimeError(f"Another workflow owns {root}. Use --status to check it.") from error
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


class Runner:
    def __init__(self, path):
        self.path = path

    def log(self, message):
        print(message, flush=True)
        with self.path.open("a", encoding="utf-8") as file:
            file.write(f"{datetime.now().astimezone().isoformat(timespec='seconds')} {message}\n")

    def command(self, label, *arguments, allowed=(0,), env=None):
        self.log(f"Starting {label}")
        start = time.monotonic()
        environment = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONUTF8="1")
        if env:
            environment.update(env)
        with subprocess.Popen([str(arg) for arg in arguments], cwd=REPO, env=environment,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf-8", errors="replace") as process:
            for line in process.stdout:
                self.log(line.rstrip())
            code = process.wait()
        self.log(f"{label} finished in {time.monotonic() - start:.1f}s (exit {code})")
        if code not in allowed:
            raise RuntimeError(f"{label} failed. Details: {self.path}")
        return code


def powershell():
    command = shutil.which("pwsh") or shutil.which("powershell.exe")
    if command is None:
        raise RuntimeError("PowerShell is required for the Windows package integration test")
    return command


def active_scan(directory):
    # Discover an earlier direct launch, including the command documented in
    # the runbook. Skip the worker processes, which have no output argument.
    script = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
Get-CimInstance -ClassName Win32_Process -Filter "Name='node.exe'" |
    Where-Object { $_.CommandLine -match 'generate_aspect_mvp\.cjs' -and $_.CommandLine -match '--output-dir' } |
    ForEach-Object { $_.CommandLine }
"""
    proc = subprocess.run([powershell(), "-NoProfile", "-NonInteractive", "-Command", script],
                          capture_output=True, encoding="utf-8", errors="replace", timeout=20)
    if proc.returncode:
        return None
    for line in proc.stdout.splitlines():
        match = re.search(r'(?:^|\s)--output-dir(?:=|\s+)(?:"([^"]+)"|(\S+))', line)
        if match and Path(match[1] or match[2]).resolve() == directory:
            return True
    return False


def scan(args, root, name, hours, runner):
    directory = root / name
    manifest = directory / "manifest.json"
    while not manifest.is_file():
        running = active_scan(directory)
        if not running:
            # With no process listing, confirm that annual output is not
            # advancing before resuming the existing run.
            if running is None:
                before = progress(directory, args.start_year, args.end_year, time.time())[0]
                if before:
                    time.sleep(3)
                    after = progress(directory, args.start_year, args.end_year, time.time())[0]
                    if before != after:
                        display_progress(directory, args.start_year, args.end_year, runner.log)
                        continue
            if manifest.is_file():
                break
            runner.command(name, "node", TOOLS / "generate_aspect_mvp.cjs",
                           "--backend", args.backend, "--kernel", args.kernel,
                           "--kernel-sha256", args.kernel_sha256, "--output-dir", directory,
                           f"--start-year={args.start_year}", f"--end-year={args.end_year}",
                           "--step-hours", hours, "--jobs", args.jobs,
                           *reuse_arguments(args.reuse_root, name))
            break
        runner.log(f"Waiting for the generator already writing {directory}")
        display_progress(directory, args.start_year, args.end_year, runner.log)
        time.sleep(15)

    dataset = Dataset.open(directory, digest(manifest), allow_partial=True)
    step = TICKS // (8 if hours == "3" else 16)
    if (dataset.run["start_year"], dataset.run["end_year"], dataset.run["step_centiseconds"],
            dataset.run["provider"]["kernel_sha256"]) != (args.start_year, args.end_year, step, args.kernel_sha256):
        raise ValueError(f"Existing scan does not match the requested years, cadence or kernel: {directory}")
    for entry in dataset.manifest["years"]:
        dataset.shard_bytes(entry)
    runner.log(f"Authenticated {len(dataset.manifest['years'])} years in {name}. Manifest SHA-256 {dataset.digest}")
    return dataset


def checkpoint(job, name, produce, runner):
    receipt = job / f"{name}.json"
    if receipt.is_file():
        entries = read_json(receipt, 16 * 1024)
        if not isinstance(entries, dict) or not entries:
            raise ValueError(f"Invalid checkpoint: {receipt}")
        outputs = {}
        for key, entry in entries.items():
            if (not isinstance(entry, dict) or not isinstance(entry.get("path"), str)
                    or not isinstance(entry.get("sha256"), str) or not SHA.fullmatch(entry["sha256"])):
                raise ValueError(f"Invalid checkpoint entry: {receipt}")
            path = (job / entry["path"]).resolve()
            if not path.is_relative_to(job) or digest(path) != entry["sha256"]:
                raise ValueError(f"Checkpoint changed: {path}")
            outputs[key] = path
        runner.log(f"Reused verified {name}")
        return outputs

    # Each retry has its own output directory. Previously produced files
    # survive if this attempt ends before the receipt is written.
    attempt = Path(tempfile.mkdtemp(prefix=f"{name}-", dir=job))
    outputs = produce(attempt)
    write_json(receipt, {
        key: {"path": path.relative_to(job).as_posix(), "sha256": digest(path)}
        for key, path in outputs.items()
    })
    return outputs


def verify_report(path, expected, get_findings, exit_code=None):
    report = read_json(path)
    if (any(report.get(key) != value for key, value in expected.items())
            or any(report.get(key) is not value for key, value in STATUS.items())):
        raise ValueError(f"Unexpected report identity: {path}")
    counts = get_findings(report)
    if any(type(count) is not int or count < 0 for count in counts):
        raise ValueError(f"Invalid report findings: {path}")
    if exit_code is not None and exit_code != int(any(counts)):
        raise RuntimeError(f"Report and tool exit status disagree: {path}")
    return report


def prepare_python(work, supplied, runner):
    if supplied is not None:
        python = supplied
    else:
        env = work / "review-env"
        python = env / "Scripts" / "python.exe"
        if not python.is_file():
            runner.command("Python review environment", sys.executable, "-m", "venv", env)
    # Import the real modules as well as checking distribution metadata.
    check = ("from importlib.metadata import version; import erfa, wheel, maturin; "
             "print('|'.join(version(n) for n in ('pyerfa','wheel','maturin','numpy')))")

    def check_versions():
        return subprocess.run([str(python), "-c", check], capture_output=True, text=True, check=False)

    result = check_versions()
    pins = "|".join(item.split("==")[1] for item in REVIEW_DEPENDENCIES) + "|"
    if supplied is None and (result.returncode or not result.stdout.strip().startswith(pins)):
        # Venv creation can be interrupted after writing python.exe and before
        # finishing pip. Repair that environment in place on the next launch.
        pip = subprocess.run([str(python), "-m", "pip", "--version"],
                             capture_output=True, check=False)
        if pip.returncode:
            runner.command("Python pip bootstrap", python, "-m", "ensurepip", "--upgrade")
        runner.command("Python review dependencies", python, "-m", "pip", "install",
                       "--disable-pip-version-check", "--index-url", "https://pypi.org/simple",
                       "--only-binary=:all:", *REVIEW_DEPENDENCIES)
        result = check_versions()
    if result.returncode or not result.stdout.strip().startswith(pins):
        raise RuntimeError(f"Review Python requires {', '.join(REVIEW_DEPENDENCIES)}: {python}")
    return python, result.stdout.strip()


def make_bundles(attempt, dataset, python, target, allow_partial, runner, event_catalog=None):
    environment = {"CARGO_TARGET_DIR": str(target)}
    wheel_base = attempt / "wheel-base"
    runner.command("base Python wheel", python, "-m", "maturin", "build",
                   "--release", "--locked", "--out", wheel_base, env=environment)
    wheels = list(wheel_base.glob("vs_event_ephemeris-*.whl"))
    if len(wheels) != 1:
        raise ValueError("Expected one freshly built vs-event-ephemeris wheel")

    runner.command("Node addon", "cargo", "build", "--release", "--locked",
                   "--manifest-path", REPO / "bindings/event-node/Cargo.toml", env=environment)
    node_root = attempt / "node-source"
    binding = node_root / "bindings" / "event-node"
    (binding / "native").mkdir(parents=True)
    for name in ("LICENSE", "NOTICE"):
        shutil.copyfile(REPO / name, node_root / name)
    for name in ("assemble-package.mjs", "index.js", "index.d.ts", "package.json", "README.md", "THIRD_PARTY_RUST.txt"):
        shutil.copyfile(REPO / "bindings" / "event-node" / name, binding / name)
    shutil.copyfile(target / "release" / "virgostars_events_node_native.dll",
                    binding / "native" / "virgostars_events.node")

    bundles = attempt / "bundles"
    event_options = [] if event_catalog is None else [
        "-EventDataset", event_catalog[0], "-EventManifestSha256", event_catalog[1],
    ]
    runner.command("installed Python and npm bundles", powershell(), "-NoProfile", "-NonInteractive",
                   "-File", TOOLS / "Test-AspectMvpPackages.ps1",
                   "-Dataset", dataset.directory, "-ManifestSha256", dataset.digest, "-Wheel", wheels[0],
                   "-Python", python, "-NodeBinding", binding, "-OutputDirectory", bundles,
                   *(["-AllowPartial"] if allow_partial else []), *event_options,
                   env={"npm_config_loglevel": "warn"})
    python_bundle, = (bundles / "wheel").glob("*.whl")
    npm_bundle, = (bundles / "npm").glob("*.tgz")
    result = {"wheel": python_bundle, "npm": npm_bundle, "audit": bundles / "integration-audit.json"}
    if event_catalog is not None:
        result["event_audit"] = bundles / "event-integration-audit.json"
    return result


def checkout_identity():
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO).strip().decode("ascii")
    changes = subprocess.check_output(["git", "diff", "--binary", "HEAD", "--"], cwd=REPO)
    return {"git_head": head, "tracked_changes_sha256": hashlib.sha256(changes).hexdigest(),
            "runner_sha256": digest(Path(__file__))}


def review_aspects(args, job, runner, primary, fine, python, reference_hashes):
    partial_args = [] if (args.start_year, args.end_year) in FULL_RANGES else ["--allow-partial"]
    audit_expected = {"kind": "VSE-TT01_STRUCTURAL_AUDIT", "manifest_sha256": primary.digest,
                      "kernel_sha256": args.kernel_sha256, "time_scale": "TT"}
    def audit_findings(report):
        return (report["grid_comparison"]["mismatches"],)

    def audit_step(attempt):
        path = attempt / "audit.json"
        code = runner.command("dataset and fine grid audit", python, TOOLS / "verify_aspect_mvp_dataset.py",
                              "--dataset", primary.directory, "--sha256", primary.digest,
                              "--fine-dataset", fine.directory, "--fine-sha256", fine.digest,
                              "--report", path, *partial_args, allowed=(0, 1))
        verify_report(path, audit_expected, audit_findings, code)
        return {"report": path}

    audit_path = checkpoint(job, "audit-checkpoint", audit_step, runner)["report"]
    audit = verify_report(audit_path, audit_expected, audit_findings)
    if audit["grid_comparison"]["fine_manifest_sha256"] != fine.digest:
        raise ValueError("Audit used a different fine grid manifest")

    reference_expected = {"kind": "VSE-TT01_INDEPENDENT_IMPLEMENTATION_SAMPLE",
                          "manifest_sha256": primary.digest, "audit_sha256": digest(audit_path),
                          "kernel_sha256": args.kernel_sha256, "time_scale": "TT", **reference_hashes}
    def reference_findings(report):
        return report["outside_limits"], report["solar_review"]

    def reference_step(attempt):
        path = attempt / "reference.json"
        matched_frame = args.start_year < 0 or args.end_year > 2200 or getattr(args, "extended", False)
        frame_args = ["--direct-obliquity"] if matched_frame else []
        code = runner.command("independent reference samples", python, TOOLS / "check_aspect_mvp_reference.py",
                              "--audit", audit_path, "--audit-sha256", reference_expected["audit_sha256"],
                              "--reference-module", args.reference_module, "--kernel", args.kernel,
                              "--kernel-sha256", args.kernel_sha256, "--report", path, *frame_args, allowed=(0, 1))
        verify_report(path, reference_expected, reference_findings, code)
        return {"report": path}

    reference_path = checkpoint(job, "reference-checkpoint", reference_step, runner)["report"]
    reference = verify_report(reference_path, reference_expected, reference_findings)
    findings = {"grid_differences": audit_findings(audit)[0],
                "independent_reference_differences": reference["outside_limits"],
                "independent_solar_reviews": reference["solar_review"],
                "recorded_solar_reviews": audit["solar_review"], "near_tangencies": audit["near_tangency"]}
    return {"records": audit["records"], "reference_samples": reference["sample_count"], "findings": findings,
            "audit_report": str(audit_path), "reference_report": str(reference_path)}


def run(args, work, runner):
    primary = scan(args, args.root, "tt-3h", "3", runner)
    fine = scan(args, args.root, "tt-90min", "1.5", runner)
    reference_native = args.reference_module.parent / "native" / "virgostars_ephemeris.node"
    if not args.reference_module.is_file() or not reference_native.is_file():
        raise ValueError(f"Build the existing VirgoStars-Ephemeris reference addon at {reference_native}")
    python, packages = prepare_python(work, args.review_python, runner)
    reference_hashes = {"reference_module_sha256": digest(args.reference_module),
                        "reference_native_sha256": digest(reference_native)}
    identity = {"primary": primary.digest, "fine": fine.digest, "python": str(python),
                "review_versions": packages, **reference_hashes, **checkout_identity()}
    job = work / hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:20]
    job.mkdir(exist_ok=True)

    review = review_aspects(args, job, runner, primary, fine, python, reference_hashes)
    bundles = checkpoint(job, "bundles-checkpoint",
                         lambda attempt: make_bundles(attempt, primary, python, work / "cargo-target",
                                                      (args.start_year, args.end_year) not in FULL_RANGES, runner),
                         runner)
    pending = any(review["findings"].values())
    result = {
        "state": "review_required" if pending else "checks_passed", **STATUS,
        "start_year": args.start_year, "end_year": args.end_year, **review, "inputs": identity,
        "local_bundles": {key: str(path) for key, path in bundles.items()},
    }
    summary = job / "summary.json"
    write_json(summary, result)
    runner.log(f"Finished {args.end_year - args.start_year + 1} years with {review['records']} records. {result['state']}")
    runner.log(f"Summary and artifact paths: {summary}")
    return 2 if pending else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="directory containing tt-3h and tt-90min")
    parser.add_argument("--reuse-root", type=Path, help="root of an existing compatible scan")
    parser.add_argument("--backend", type=Path, default=DEFAULT_BACKEND)
    parser.add_argument("--kernel", type=Path, default=DEFAULT_KERNEL)
    parser.add_argument("--kernel-sha256", default=DEFAULT_KERNEL_SHA)
    parser.add_argument("--reference-module", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--review-python", type=Path, help="optional preconfigured review environment")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--start-year", type=int, default=0)
    parser.add_argument("--end-year", type=int, default=2200)
    parser.add_argument("--status", action="store_true", help="read checkpoint progress only")
    args = parser.parse_args(argv)
    if not FIRST_YEAR <= args.start_year <= args.end_year <= LAST_YEAR or not 1 <= args.jobs <= 16:
        parser.error("invalid year range or worker count")
    if args.root is None:
        args.root = default_root(args.start_year, args.end_year > 2200)
    args.root = args.root.resolve()
    if args.status:
        status(args.root, args.start_year, args.end_year)
        return 0
    if os.name != "nt" or sys.version_info < (3, 12) or not SHA.fullmatch(args.kernel_sha256):
        parser.error("the workflow requires Windows, Python 3.12+ and a lowercase kernel SHA-256")
    for name in ("backend", "kernel", "reference_module", "review_python", "reuse_root"):
        path = getattr(args, name)
        if path is not None:
            setattr(args, name, path.resolve())
    work = args.root / "workflow"
    work.mkdir(parents=True, exist_ok=True)
    runner = Runner(work / "run.log")
    with workflow_lock(work):
        return run(args, work, runner)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit("Interrupted. Run the same command to reuse completed work.")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Workflow stopped: {error}")
