"""Record the Linux test suites once and evaluate their current-run evidence."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import unittest
import uuid
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = Path(__file__).with_name("incfinder_test_contract.json")
SUITES = {"distribution": (ROOT, "distribution"), "engine": (ROOT / "NT_V3_650M_TSRF_SW", "tests")}
CONTEXT = ("source_sha", "tree", "overlay_sha256", "run_id", "run_attempt")
EXIT = {"PASS": 0, "BLOCKED": 1, "INCOMPLETE": 2}
DECISIVE = {"PASS", "FAIL", "UNEXPECTED_SUCCESS"}
FAIL = {"FAIL", "UNEXPECTED_SUCCESS"}


def identity(expected):
    def git(arg):
        return subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", arg], text=True
        ).strip()

    sha = git("HEAD")
    if sha != expected:
        raise ValueError(f"Expected checkout {expected}, got {sha}")

    def sources(*args):
        return subprocess.check_output(["git", "-C", str(ROOT), *args])

    digest = hashlib.sha256(sources("diff", "--binary", "--full-index", "HEAD"))
    for path in sources("ls-files", "--others", "--exclude-standard", "-z").split(b"\0"):
        if path:
            digest.update(
                path + b"\0" + hashlib.sha256((ROOT / os.fsdecode(path)).read_bytes()).digest()
            )
    return {
        "source_sha": sha,
        "tree": git("HEAD^{tree}"),
        "overlay_sha256": digest.hexdigest(),
        "run_id": os.environ.get("GITHUB_RUN_ID", "local"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT", "1"),
    }


def requirements():
    rows = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if (
        sum(row["weight"] for row in rows) != 100
        or len({row["id"] for row in rows}) != len(rows)
        or any(row["suite"] not in SUITES or not row["cases"] or row["weight"] <= 0 for row in rows)
    ):
        raise ValueError("Invalid Linux contract")
    return rows


def write_report(output, result):
    output.mkdir(parents=True, exist_ok=True)
    temporary = output / "receipt.json.tmp"
    temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(output / "receipt.json")


class Recorder(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.executed = []
        self.passed = set()

    def startTest(self, test):
        self.executed.append(test.id())
        super().startTest(test)

    def addSuccess(self, test):
        self.passed.add(test.id())
        super().addSuccess(test)


def test_ids(test):
    if isinstance(test, unittest.TestSuite):
        for case in test:
            yield from test_ids(case)
    else:
        yield test.id()


def run_suite(args):
    context = identity(args.sha)
    cwd, directory = SUITES[args.suite]
    os.chdir(cwd)
    sys.path.insert(0, str(cwd))
    loader = unittest.TestLoader()
    suite = loader.discover(directory, pattern="test_*.py")
    discovered = list(test_ids(suite))
    result = unittest.TextTestRunner(verbosity=2, resultclass=Recorder).run(suite)
    cases = {name: {"status": "NOT_RUN", "details": []} for name in discovered}
    for name in result.passed:
        cases[name]["status"] = "PASS"
    for status, records in (
        ("SKIP", result.skipped),
        ("EXPECTED_FAILURE", result.expectedFailures),
        ("ERROR", result.errors),
        ("UNEXPECTED_SUCCESS", [(t, "Unexpected success") for t in result.unexpectedSuccesses]),
        ("FAIL", result.failures),
    ):
        for test, message in records:
            name = getattr(test, "test_case", test).id()
            item = cases.setdefault(name, {"status": status, "details": []})
            item["status"] = status
            item["details"].append({"status": status, "id": test.id(), "message": message})
    report = {
        "schema": 1,
        "suite": args.suite,
        **context,
        "platform": platform.platform(),
        "python": sys.version,
        "discovered_ids": discovered,
        "executed_ids": result.executed,
        "cases": cases,
        "diagnostics": loader.errors,
    }
    write_report(args.output, report)
    return int(not result.wasSuccessful())


def read_receipts(root, context, transports):
    receipts = {}
    errors = {}
    for suite in SUITES:
        if transports.get(suite, "success") != "success":
            errors[suite] = f"Evidence download: {transports[suite]}"
            continue
        filename = root / f"linux-evidence-{suite}-{context['run_attempt']}" / "receipt.json"
        try:
            raw = filename.read_bytes()
            data = json.loads(raw)
            if (
                data["schema"] != 1
                or data["suite"] != suite
                or any(data[key] != context[key] for key in CONTEXT)
            ):
                raise ValueError(
                    "Receipt identity does not match the current checkout and workflow attempt"
                )
            if (
                not isinstance(data["cases"], dict)
                or not isinstance(data["diagnostics"], list)
                or not all(isinstance(data[key], str) for key in ("platform", "python"))
                or not all(
                    isinstance(data[key], list) and all(isinstance(name, str) for name in data[key])
                    for key in ("discovered_ids", "executed_ids")
                )
                or not all(
                    isinstance(case, dict) and isinstance(case.get("status"), str)
                    for case in data["cases"].values()
                )
            ):
                raise ValueError("Invalid receipt structure")
            receipts[suite] = (data, hashlib.sha256(raw).hexdigest())
        except (OSError, ValueError, TypeError, KeyError) as exc:
            errors[suite] = str(exc)
    return receipts, errors


def assess(root, context, jobs, transports=None):
    if set(jobs) != set(SUITES):
        raise ValueError("Expected both CI job results")
    rows = requirements()
    receipts, errors = read_receipts(root, context, transports or {})
    evidence = {}
    for suite, (receipt, digest) in receipts.items():
        evidence[suite] = {
            "sha256": digest,
            "platform": receipt["platform"],
            "python": receipt["python"],
            "cases": receipt["cases"],
            "executed_ids": receipt["executed_ids"],
            "discovered_ids": receipt["discovered_ids"],
            "diagnostics": receipt["diagnostics"],
        }
    coverage_file = root / f"linux-evidence-engine-{context['run_attempt']}" / "coverage.json"
    coverage = None
    if "engine" in evidence and coverage_file.is_file():
        try:
            raw = coverage_file.read_bytes()
            data = json.loads(raw)
            coverage = {
                "sha256": hashlib.sha256(raw).hexdigest(),
                "totals": data["totals"],
                "version": data["meta"]["version"],
                "branch_coverage": data["meta"]["branch_coverage"],
            }
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors["coverage"] = str(error)
    blocked = False
    incomplete = bool(errors)
    checks = []
    for row in rows:
        suite = row["suite"]
        receipt = evidence.get(suite, {})
        discovered = Counter(receipt.get("discovered_ids", []))
        executed = Counter(receipt.get("executed_ids", []))
        cases = []
        for name in row["cases"]:
            status = receipt.get("cases", {}).get(name, {}).get("status", "NOT_RUN")
            proven = discovered[name] == executed[name] == 1 and status in DECISIVE
            cases.append(
                {
                    "id": name,
                    "status": status,
                    "discovered": discovered[name],
                    "executed": executed[name],
                    "conclusive": proven,
                }
            )
        conclusive = all(case["conclusive"] for case in cases)
        passes = conclusive and all(case["status"] == "PASS" for case in cases)
        checks.append({**row, "cases": cases, "conclusive": conclusive, "passed": passes})

    for suite, receipt in evidence.items():
        status = {case["status"] for case in receipt["cases"].values()}
        blocked |= bool(status & FAIL)
        incomplete |= bool(
            receipt["diagnostics"]
            or "ERROR" in status
            or any(n > 1 for n in Counter(receipt["discovered_ids"]).values())
            or any(n > 1 for n in Counter(receipt["executed_ids"]).values())
        )
        if jobs[suite] != "success" and not (status & FAIL):
            incomplete = True
    incomplete |= not all(row["conclusive"] for row in checks)
    status = "BLOCKED" if blocked else "INCOMPLETE" if incomplete else "PASS"
    return {
        "schema": 1,
        **context,
        "status": status,
        "jobs": jobs,
        "receipt_errors": errors,
        "engineering_score": None
        if incomplete
        else sum(row["weight"] for row in checks if row["passed"]),
        "evidence_completeness": {
            "evidenced": sum(row["conclusive"] for row in checks),
            "applicable": len(rows),
        },
        "requirements": checks,
        "suites": evidence,
        "engine_coverage": coverage,
        "observed_utc": datetime.now(timezone.utc).isoformat(),
    }


def markdown(report):
    score = report["engineering_score"]
    counts = report["evidence_completeness"]
    lines = [
        "# IncFinder_Test Linux",
        "",
        f"- Result: {report['status']}",
        f"- Tested SHA: {report['source_sha']}",
        f"- Tree: {report['tree']}",
        f"- Engineering score: {'N/A' if score is None else f'{score}/100'}",
        f"- Evidence: {counts['evidenced']}/{counts['applicable']}",
        "",
        "| Requirement | Result | Points | Cases |",
        "| --- | --- | ---: | --- |",
    ]
    for row in report["requirements"]:
        states = ", ".join(f"{case['id']} = {case['status']}" for case in row["cases"])
        verdict = "PASS" if row["passed"] else "BLOCKED" if row["conclusive"] else "INCOMPLETE"
        lines.append(f"| {row['id']} | {verdict} | {row['weight']} | {states} |")
    lines += ["", "Job results: " + ", ".join(f"{k}={v}" for k, v in report["jobs"].items())]
    lines.extend(
        f"- Missing or invalid {key} receipt: {value}"
        for key, value in report["receipt_errors"].items()
    )
    return "\n".join(lines) + "\n"


def assess_and_display(args, report):
    write_report(args.output, report)
    # The lightweight suites may use stand-ins and frozen arrays. Only a separate
    # installation receipt can attest that the distributed model assets ran.
    verification = {
        key: report[key]
        for key in (
            *CONTEXT,
            "status",
            "jobs",
            "observed_utc",
            "engineering_score",
            "evidence_completeness",
            "receipt_errors",
            "engine_coverage",
        )
    }
    verification["schema"] = 1
    verification["release"] = json.loads((ROOT / "distribution/native_release.json").read_bytes())
    verification["production_model_loading"] = "not_attested_by_lightweight_ci"
    engine = SUITES["engine"][0]
    anchors = (
        "config/assets.json",
        "config/contract.json",
        "config/thresholds.tsv",
        "config/output_contract.json",
        "tests/fixtures/expected_rc2.npz",
        "tests/fixtures/expected_output_rc2.json",
    )
    verification["reference_sha256"] = {
        rel: hashlib.sha256((engine / rel).read_bytes()).hexdigest()
        if (engine / rel).is_file()
        else None
        for rel in anchors
    }
    verification["suites"] = {
        name: {
            "receipt_sha256": suite["sha256"],
            "platform": suite["platform"],
            "python": suite["python"],
            "executed": len(suite["executed_ids"]),
            "outcomes": dict(Counter(case["status"] for case in suite["cases"].values())),
        }
        for name, suite in report["suites"].items()
    }
    (args.output / "verification.json").write_text(
        json.dumps(verification, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = markdown(report)
    (args.output / "report.md").write_text(summary, encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as log:
            log.write(summary)
    print(f"IncFinder_Test Linux: {report['status']}")
    return EXIT[report["status"]]


def run_local(args):
    args.output.mkdir(parents=True)
    os.environ.update(GITHUB_RUN_ID=f"local-{uuid.uuid4().hex}", GITHUB_RUN_ATTEMPT="1")
    context = identity(args.sha)
    jobs = {}
    for suite in SUITES:
        directory = args.output / f"linux-evidence-{suite}-1"
        directory.mkdir()
        with (directory / "suite.log").open("w", encoding="utf-8") as log:
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(Path(__file__).resolve()),
                    "suite",
                    suite,
                    "--sha",
                    args.sha,
                    "--output",
                    str(directory),
                ],
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
            )
        jobs[suite] = "failure" if result.returncode else "success"
    with tempfile.TemporaryDirectory() as stage:
        commands = [
            ["bash", "-n", "launcher/incfinder-start"],
            ["bash", "launcher/incfinder-start", "--help"],
            [sys.executable, "-B", "distribution/pages.py", "--check"],
            [sys.executable, "-B", "distribution/pages.py", "--stage-pages", stage],
            [sys.executable, "-B", "distribution/pages.py", "--check", "--stage-pages", stage],
        ]
        with (args.output / "launcher-pages.log").open("w", encoding="utf-8") as log:
            for command in commands:
                if subprocess.run(
                    command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=False
                ).returncode:
                    jobs["distribution"] = "failure"
                    break
    if quality(args.output / "quality"):
        jobs["engine"] = "failure"
    return assess_and_display(args, assess(args.output, context, jobs))


def quality(output):
    """Run every check and retain its individual outcome, even after a failure."""
    output.mkdir(parents=True, exist_ok=True)
    checks = {}
    for group, directory in (
        ("distribution", ROOT / "distribution"),
        ("engine", SUITES["engine"][0]),
    ):
        for action, options in (("check", []), ("format", ["--check"])):
            checks[f"{group}-{action}"] = (directory, ["ruff", action, *options, "--no-cache", "."])
    checks["engine-types"] = (
        SUITES["engine"][0],
        ["mypy", "--cache-dir", str(output / "mypy-cache")],
    )
    results = {}
    for label, (directory, options) in checks.items():
        tool = options[0]
        command = [sys.executable, "-B", "-m", *options]
        with (output / f"{label}.log").open("w", encoding="utf-8") as log:
            if importlib.util.find_spec(tool) is None:
                status = "NOT_RUN"
                print(f"Missing tool: {tool}", file=log)
            else:
                result = subprocess.run(
                    command, cwd=directory, stdout=log, stderr=subprocess.STDOUT
                )
                status = "PASS" if result.returncode == 0 else "FAIL"
        print(label, status)
        results[label] = dict(status=status, command=command, cwd=str(directory))
    (output / "quality.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return 0 if all(item["status"] == "PASS" for item in results.values()) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    static = subs.add_parser("quality")
    static.add_argument("--output", type=lambda s: Path(s).resolve(), required=True)
    for action in ("suite", "assess", "local"):
        sub = subs.add_parser(action)
        sub.add_argument("--sha", required=True)
        sub.add_argument("--output", type=lambda s: Path(s).resolve(), required=True)
        if action == "suite":
            sub.add_argument("suite", choices=SUITES)
        elif action == "assess":
            sub.add_argument("--evidence", type=Path, required=True)
            for suite in SUITES:
                sub.add_argument(
                    f"--{suite}-transport",
                    choices=("success", "failure", "skipped", "cancelled"),
                    default="success",
                )
            sub.add_argument(
                "--distribution",
                choices=("success", "failure", "skipped", "cancelled"),
                default="success",
            )
            sub.add_argument(
                "--engine",
                choices=("success", "failure", "skipped", "cancelled"),
                default="success",
            )
    args = parser.parse_args()
    if args.output.is_relative_to(ROOT):
        parser.error("Write assessment output outside the checkout")
    if args.command == "quality":
        return quality(args.output)
    if args.command == "suite":
        return run_suite(args)
    if args.command == "local":
        return run_local(args)
    report = assess(
        args.evidence,
        identity(args.sha),
        {name: getattr(args, name) for name in SUITES},
        {name: getattr(args, f"{name}_transport") for name in SUITES},
    )
    return assess_and_display(args, report)


if __name__ == "__main__":
    raise SystemExit(main())
