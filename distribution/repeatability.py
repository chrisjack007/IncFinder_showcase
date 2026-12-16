"""Publisher check. Verify the installed candidate, run it twice, then compare sealed outputs."""

import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
from uuid import UUID

HERE = Path(__file__).resolve().parent
RULES = HERE / "repeatability.json"
RULE = json.loads(RULES.read_bytes())
RELEASE = json.loads((HERE / "native_release.json").read_bytes())
VERSION, TAG = RELEASE["engine_version"], RELEASE["tag"]
CHECKS = (
    "features",
    "stage1",
    "stage2",
    "stage2_missing",
    "gate",
    "labels",
    "sequence_gate",
    "sequence_labels",
)


REQUIRED_OUTPUTS = [
    "details/02_features/features.npy",
    "details/02_features/features.json",
    "details/01_input/prepared/records.tsv",
    "details/01_input/prepared/fragments.tsv",
    "details/03_prediction/probabilities.npz",
    "scoring/inc_results.csv",
    "sequence_results.csv",
    "details/07_provenance/run_summary.json",
    "details/07_provenance/artifact_manifest.json",
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def table(data, delimiter=","):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")), delimiter=delimiter)
    require(
        reader.fieldnames and len(reader.fieldnames) == len(set(reader.fieldnames)),
        "invalid header",
    )
    return list(reader)


def member(archive, name):
    (item,) = [m for m in archive.getmembers() if m.name == name and m.isfile()]
    return archive.extractfile(item).read()


def prepare(bundle, output):
    prefix = f"incfinder-{VERSION}/"
    guide = f"docs/guides/{TAG}/"
    selected, guides = [], {}
    with tarfile.open(bundle, "r:gz") as archive:
        engine = digest(
            member(archive, prefix + f"dist/channel/noarch/incfinder-{VERSION}-py_0.conda")
        )
        for name in [
            "README.md",
            "README.zh-CN.md",
            "examples/predict_example.py",
            "examples/run_example.sh",
            "share/incfinder-launcher/tools/weighted_batch.py",
            "docs/usage.md",
            "tutorial.sh",
            "tutorial.py",
            *(
                guide + f
                for f in (
                    "cli.md",
                    "README.md",
                    "README.zh-CN.md",
                    "01_native.md",
                    "01_原生命令.md",
                    "02_setup.md",
                    "02_内置脚本.md",
                    "03_results.md",
                    "03_结果与追溯.md",
                    "04_batch.md",
                    "04_批量处理.md",
                    "06_details.md",
                    "06_details追溯附录.md",
                    "prepare-release.sh",
                    "run-batches.sh",
                    "configs/thresholds_stage1.json",
                    "configs/thresholds_IncC.json",
                    "configs/thresholds_001.json",
                )
            ),
        ]:
            data = member(archive, prefix + name)
            require(
                all(
                    x not in data
                    for x in (b"allow-encoder-drift", b"allow_encoder_drift", b"RESEARCH_PREVIEW")
                ),
                "obsolete policy in " + name,
            )
            guides[name] = digest(data)
        for source in RULE["sources"]:
            name = source["member"]
            data = member(
                archive, prefix + (guide if name.startswith("examples/tutorial/") else "") + name
            )
            require(digest(data) == source["sha256"], "source changed: " + name)
            for block in data.decode("ascii").split(">")[1:]:
                header, *lines = block.splitlines()
                key = header.split()[0]
                if key in source["ids"]:
                    selected.append((key, "".join(lines).upper()))
    for (key, seq), spec in zip(selected, RULE["records"], strict=True):
        require(
            (key, len(seq), digest(seq.encode())) == (spec["id"], spec["length"], spec["sha256"]),
            "demo identity or order",
        )
    data = "".join(f">{k}\n{seq}\n" for k, seq in selected).encode("ascii")
    require(digest(data) == RULE["fasta_sha256"], "combined FASTA")
    (output / "acceptance.fasta").write_bytes(data)
    return engine, guides


def gpu():
    return subprocess.check_output(
        ["nvidia-smi", "--query-gpu=index,uuid,name,driver_version", "--format=csv,noheader"],
        text=True,
    ).strip()


def verify_runtime(bundle, minor, deps):
    """Bind the installed prefix to the matching shipped explicit lock, including Python."""
    locks = RELEASE["runtime_locks"]
    require(minor in locks, "unsupported Python version")
    with tarfile.open(bundle, "r:gz") as archive:
        for name, entry in locks.items():
            content = member(archive, f"incfinder-{VERSION}/environments/{entry['filename']}")
            require(digest(content) == entry["sha256"], f"wrong dependency lock for Python {name}")
            if name == minor:
                expected = [
                    line.rsplit("#", 1)[-1]
                    for line in content.decode().splitlines()
                    if line.startswith("https://") and "#" in line
                ]
    versions = [item["version"] for item in deps if item["name"] == "python"]
    require(len(versions) == 1 and versions[0].startswith(minor + "."), "Python/lock mismatch")
    actual = [item["sha256"] for item in deps if item["name"] != "incfinder"]
    require(
        expected and sorted(expected) == sorted(actual),
        "installed dependencies differ from Linux lock",
    )
    return locks[minor]


def register(bundle, models, output):
    from ntv3_tsrf import __version__
    from ntv3_tsrf.common import ROOT, verify_package, verify_assets, load_thresholds

    require(platform.system() == "Linux" and __version__ == VERSION, "wrong OS or engine")
    require(RULE["policy"] == "linux-cuda-exact-v1" and RULE["atol"] == RULE["rtol"] == 0, "policy")
    inner, guides = prepare(bundle, output)
    prefix = Path(sys.prefix)
    deps = [
        {k: read(p)[k] for k in ("name", "version", "build", "sha256")}
        for p in sorted((prefix / "conda-meta").glob("*.json"))
    ]
    (engine,) = [item for item in deps if item["name"] == "incfinder"]
    require(
        (engine["version"], engine["build"], engine["sha256"]) == (VERSION, "py_0", inner)
        and ROOT.is_relative_to(prefix),
        "installed engine differs from bundle",
    )
    package = verify_package(model_dir=models)
    assets = verify_assets(model_dir=models)
    contract = read(ROOT / "config/contract.json")
    require(
        package["kind"] == "installed"
        and contract["dtype"] == RULE["precision"]
        and contract["feature_dim"] == RULE["width"],
        "installed contract",
    )
    executable = prefix / "bin/incfinder"
    version = subprocess.check_output([executable, "version"], text=True).strip()
    help_text = subprocess.check_output([executable, "predict", "--help"])
    require(
        version == "incfinder " + VERSION and b"--allow-encoder-drift" not in help_text,
        "CLI identity",
    )
    (output / "predict-help.txt").write_bytes(help_text)
    save(output / "dependencies.json", deps)
    source = HERE.parent / "NT_V3_650M_TSRF_SW"
    minor = f"{sys.version_info.major}.{sys.version_info.minor}"
    lock = verify_runtime(bundle, minor, deps)
    command = [
        str(executable),
        "predict",
        "--input",
        str(output / "acceptance.fasta"),
        "--model",
        "NT_V3",
        "--model-dir",
        str(models),
    ]
    for key, value in RULE["settings"].items():
        command.extend(["--" + key.replace("_", "-"), str(value)])
    reg = {
        "policy": RULE,
        "rules_sha256": sha(RULES),
        "checker_sha256": sha(Path(__file__)),
        "tag": TAG,
        "version": VERSION,
        "build": engine["build"],
        "model": RELEASE["model_version"],
        "source_manifest_sha256": sha(source / "package_manifest.json"),
        "software_manifest_sha256": sha(ROOT / "software_manifest.json"),
        "bundle_sha256": sha(bundle),
        "conda_sha256": inner,
        "guide_sha256": guides,
        "python_minor": minor,
        "linux_lock_sha256": lock["sha256"],
        "dependencies_sha256": sha(output / "dependencies.json"),
        "assets": assets,
        "asset_sha256": {
            f["path"]: f["sha256"] for f in read(ROOT / "config/assets.json")["files"]
        },
        "contract_sha256": sha(ROOT / "config/contract.json"),
        "platform": platform.platform(),
        "encoder_revision": contract["checkpoint_revision"],
        "model_code_revision": contract["model_code_revision"],
        "label_order": contract["labels"],
        "stage1_threshold": contract["rf"]["stage1_threshold"],
        "stage2_thresholds": load_thresholds(contract),
        "gpu": gpu(),
        "commands": [command + ["--output", str(output / name)] for name in ("run1", "run2")],
    }
    save(output / "registration.json", reg)
    return reg


def decision(row, labels):
    values = row["predicted_labels"].split(";") if row["predicted_labels"] else []
    require(
        row["gate_pass"] in ("0", "1")
        and len(set(values)) == len(values) == int(row["predicted_label_count"])
        and set(values) <= set(labels)
        and (not values or row["gate_pass"] == "1"),
        "invalid gate or labels",
    )
    return {"gate": int(row["gate_pass"]), "labels": sorted(values)}


def identities(records, fragments, features):
    expected = []
    for i, (row, spec) in enumerate(zip(records, RULE["records"], strict=True)):
        require(
            (
                row["record_id"],
                int(row["row_index"]),
                int(row["length_bp"]),
                row["sequence_sha256"],
                row["status"],
                int(row["fragment_count"]),
            )
            == (
                spec["id"],
                i,
                spec["length"],
                spec["sha256"],
                "predicted",
                len(spec["coordinates"]),
            ),
            f"original identity at row {i}",
        )
        for j, ((start, stop), value) in enumerate(
            zip(spec["coordinates"], spec["fragment_sha256"], strict=True)
        ):
            expected.append((spec["id"], j + 1, start, stop, value))
    require(len(expected) == len(fragments) == len(features) == 4, "scored fragment count")
    ids = []
    for i, (frag, feature, (key, segment, start, stop, value)) in enumerate(
        zip(fragments, features, expected)
    ):
        name = f"{key}:{start}-{stop}"
        require(
            (
                frag["record_id"],
                frag["fragment_id"],
                int(frag["segment_index"]),
                int(frag["start_bp"]),
                int(frag["stop_bp"]),
                int(frag["length_bp"]),
                frag["predicted"],
            )
            == (key, name, segment, start, stop, stop - start + 1, "1"),
            f"fragment mapping at row {i}",
        )
        require(
            (
                feature["row_index"],
                feature["header"],
                feature["length_bp"],
                feature["sequence_sha256"],
            )
            == (i, name, stop - start + 1, value),
            f"feature mapping at row {i}",
        )
        ids.append(name)
    return ids


def inspect_run(output, name, reg):
    import numpy as np

    root = output / name
    summary = read(root / "details/07_provenance/run_summary.json")
    pred = summary["prediction"]
    meta = read(root / "details/02_features/features.json")
    hw = summary["encoder_hardware"]
    run_id = str(UUID(summary["run_id"]))
    state = read(output / "state" / run_id / "run.json")
    manifest = sha(root / "details/07_provenance/artifact_manifest.json")
    require(
        state["status"] == "succeeded"
        and state["run_id"] == run_id
        and state["publication"]["artifact_manifest_sha256"] == manifest
        and state["features"]["external"] is False
        and state["interpreters"]["embedding"]["invoked"]
        and not state["parameters"].get("resume_run_id", {}).get("value")
        and "allow_encoder_drift" not in state["parameters"],
        "missing fresh encoding evidence",
    )
    for key, value in RULE["settings"].items():
        require(state["parameters"][key]["value"] == value, f"Run parameter differs: {key}")
    require(
        summary["execution_status"] == summary["status"] == "PASS"
        and summary["version"] == reg["version"]
        and summary["output_schema_version"] == pred["output_schema_version"] == 4
        and summary["input"]["sha256"] == RULE["fasta_sha256"]
        and summary["input"]["record_count"] == 3
        and summary["weighted"]["method"] == RULE["method"]
        and summary["length_mode"] == "weighted"
        and summary["fragment_count"] == pred["record_count"] == 4
        and pred["threshold_mode"] == "ct"
        and summary["assets"]["manifest_sha256"]
        == meta["assets_sha256"]
        == reg["assets"]["manifest_sha256"]
        and summary["contract_sha256"] == meta["contract_sha256"] == reg["contract_sha256"],
        "build, prediction or asset identity",
    )
    labels = reg["label_order"]
    require(
        len(set(labels)) == len(labels) == 21
        and all(
            pred[k] == reg[k] for k in ("stage1_threshold", "stage2_thresholds", "label_order")
        ),
        "threshold policy",
    )
    require(
        summary["embedding_device"] == meta["device"] == "cuda"
        and meta["platform_system"] == "Linux"
        and all(
            hw[k].split(":")[0] == "cuda" for k in ("model_device", "input_device", "output_device")
        )
        and hw["gpu"] == meta["gpu_name"]
        and hw["cuda_runtime"] == meta["cuda_runtime"]
        and hw["torch_build"] == meta["torch_build"]
        and hw["peak_allocated_bytes"] > 0
        and meta["batch_size"] == 1
        and meta["threads"] == 4
        and meta["cuda_matmul_allow_tf32"] is False
        and meta["environment"] == summary["embedding_environment"],
        "missing or conflicting CUDA evidence",
    )
    forced = state["parameters"]["reference_gpu_fp32"]["value"]
    require(
        type(forced) is bool
        and meta["reference_gpu_fp32"] is forced
        and summary["reference_gpu_fp32"] is forced
        and (hw["nvidia_tf32_override"] == "0") == forced
        and hw["cudnn_allow_tf32"] is meta["cudnn_allow_tf32"] is (not forced),
        "CUDA precision does not match the registered worker",
    )
    hashes = {key: sha(root / key) for key in REQUIRED_OUTPUTS}
    require(
        hashes["details/02_features/features.npy"]
        == meta["features_sha256"]
        == summary["features_sha256"],
        "encoding digest mismatch",
    )
    records = table((root / "details/01_input/prepared/records.tsv").read_bytes(), "\t")
    fragments = table((root / "details/01_input/prepared/fragments.tsv").read_bytes(), "\t")
    ids = identities(records, fragments, meta["records"])
    features = np.load(root / "details/02_features/features.npy", allow_pickle=False)
    require(
        features.shape == (4, RULE["width"])
        and features.dtype == RULE["precision"]
        and np.isfinite(features).all(),
        "missing or invalid feature values",
    )
    with np.load(root / "details/03_prediction/probabilities.npz", allow_pickle=False) as z:
        p1, p2, gate, calls = (z[k] for k in ("stage1", "stage2", "gate", "labels"))
    require(
        p1.shape == gate.shape == (4,)
        and p2.shape == calls.shape == (4, 21)
        and p1.dtype.kind == p2.dtype.kind == "f"
        and np.isfinite(p1).all()
        and np.isin(gate, [0, 1]).all()
        and np.isin(calls, [0, 1]).all(),
        "missing probability rows",
    )
    active = gate.astype(bool)
    require(
        np.isfinite(p2[active]).all()
        and np.isnan(p2[~active]).all()
        and all(((v >= 0) & (v <= 1)).all() for v in (p1, p2[active])),
        "invalid probabilities or NA positions",
    )
    fragments_csv = table((root / "scoring/inc_results.csv").read_bytes())
    rows = table((root / "sequence_results.csv").read_bytes())
    require(len(fragments_csv) == 4 and len(rows) == 3, "missing decision rows")
    for i, row in enumerate(fragments_csv):
        require(
            row["Header"] == ids[i]
            and int(row["row_index"]) == i
            and len(row) == 8
            and decision(row, labels)
            == {
                "gate": int(gate[i]),
                "labels": sorted(k for k, hit in zip(labels, calls[i]) if hit),
            },
            f"fragment decision mapping at row {i}",
        )
    sequences = []
    for i, (row, record) in enumerate(zip(rows, records)):
        require(
            all(
                row[k] == record[k]
                for k in ("record_id", "row_index", "length_bp", "fragment_count")
            )
            and row["length_mode"] == "weighted"
            and row["status"] == "predicted",
            f"sequence decision mapping at row {i}",
        )
        sequences.append(
            {"id": row["record_id"], "sha256": record["sequence_sha256"], **decision(row, labels)}
        )
    env = {
        "encoder": meta["environment"],
        "rf": pred["environment"],
        "launcher": summary["launcher_environment"],
        "hardware": {k: v for k, v in hw.items() if k != "peak_allocated_bytes"},
    }
    return {
        "run_id": run_id,
        "manifest_sha256": manifest,
        "files": hashes,
        "fragments": ids,
        "sequences": sequences,
        "environment": env,
        "valid_stage2": int(np.isfinite(p2).sum()),
        "started_utc": summary["started_utc"],
        "completed_utc": summary["completed_utc"],
    }


def evaluate(raw, runs):
    require(
        not raw["incomparable_reasons"]
        and raw["length_mode"] == ["weighted"] * 2
        and raw["weighted_method"] == [RULE["method"]] * 2,
        "not comparable: Run metadata",
    )
    left, right = runs
    require(
        left["run_id"] != right["run_id"]
        and left["environment"] == right["environment"]
        and left["fragments"] == right["fragments"]
        and len(left["fragments"]) == 4,
        "non-independent Runs, execution environment or mapping mismatch",
    )
    emb = raw["embedding"]
    require(
        emb["status"] in ("identical", "different")
        and emb["shape"] == [4, RULE["width"]]
        and emb["tolerance"] is None
        and emb["dtype"] == RULE["precision"],
        "features unavailable",
    )
    checks = {
        "features": {
            "equal": emb["status"] == "identical" and emb["different_elements"] == 0,
            "elements": 4 * RULE["width"],
            "different_elements": emb["different_elements"],
            "rows": emb["outside_tolerance_rows"],
            "max_abs": emb["max_abs_difference"],
        }
    }
    for key, shape in (("stage1", [4]), ("stage2", [4, 21]), ("gate", [4]), ("labels", [4, 21])):
        item = raw["arrays"][key]
        require(
            item["structure_equal"] and item["baseline_shape"] == item["candidate_shape"] == shape,
            "incompatible " + key,
        )
        checks[key] = {
            "equal": item["equal"] and item["different_elements"] == 0,
            "rows": item["different_rows"],
            "different_elements": item["different_elements"],
            "shape": shape,
        }
        if key.startswith("stage"):
            checks[key]["max_abs"] = item["max_abs_difference"]
    stage2 = raw["arrays"]["stage2"]
    checks["stage2"]["valid_elements"] = [run["valid_stage2"] for run in runs]
    checks["stage2_missing"] = {"equal": stage2["nan_mask_equal"], "rows": stage2["nan_mask_rows"]}
    for field in ("gate", "labels"):
        require(len(left["sequences"]) == len(right["sequences"]) == 3, "missing sequence rows")
        different = []
        for i, (a, b) in enumerate(zip(left["sequences"], right["sequences"])):
            require((a["id"], a["sha256"]) == (b["id"], b["sha256"]), "sequence mapping")
            if a[field] != b[field]:
                different.append(i)
        checks["sequence_" + field] = {"equal": not different, "rows": different}
    return checks


def check_pair(output, reg):
    from ntv3_tsrf.comparison import compare_results

    runs = [inspect_run(output, name, reg) for name in ("run1", "run2")]
    require(sha(output / "acceptance.fasta") == RULE["fasta_sha256"], "input changed")
    raw = compare_results(
        output / "run1",
        output / "run2",
        baseline_manifest_sha256=runs[0]["manifest_sha256"],
        candidate_manifest_sha256=runs[1]["manifest_sha256"],
    )
    save(output / "comparison.json", raw)
    checks = evaluate(raw, runs)
    return {
        "status": "PASS" if all(checks[key]["equal"] for key in CHECKS) else "DIFFERENT",
        "registration_sha256": sha(output / "registration.json"),
        "comparison_sha256": sha(output / "comparison.json"),
        "fragment_count": len(runs[0]["fragments"]),
        "sequence_count": len(runs[0]["sequences"]),
        "runs": runs,
        "checks": checks,
        "predictive_performance": "NOT_EVALUATED",
    }


def run(bundle, models, output):
    output.mkdir(parents=True, exist_ok=False)
    phase = "registration"
    try:
        reg = register(bundle, models, output)
        env = dict(os.environ, INCFINDER_RUN_DIR=str(output / "state"))
        for i, command in enumerate(reg["commands"], 1):
            phase = "run" + str(i)
            require(
                gpu() == reg["gpu"] and sha(output / "acceptance.fasta") == RULE["fasta_sha256"],
                "environment or input changed",
            )
            print(phase, flush=True)
            with (
                (output / f"{phase}.stdout").open("wb") as out,
                (output / f"{phase}.log").open("wb") as err,
            ):
                subprocess.run(command, check=True, env=env, cwd=output, stdout=out, stderr=err)
        phase = "comparison"
        report = check_pair(output, reg)
    except Exception as exc:
        save(
            output / "repeatability.json",
            {
                "status": "NOT_COMPARABLE" if phase == "comparison" else "INCOMPLETE",
                "phase": phase,
                "error": str(exc),
            },
        )
        raise
    save(output / "repeatability.json", report)
    print(report["status"], flush=True)
    return report["status"] == "PASS"


def verify_receipt(output, bundle):
    """Require a complete receipt tied to these exact bytes before signing."""
    reg = read(output / "registration.json")
    receipt = read(output / "repeatability.json")
    require(
        reg["version"] == VERSION
        and reg["tag"] == TAG
        and reg["bundle_sha256"] == sha(bundle)
        and reg["rules_sha256"] == sha(RULES)
        and reg["policy"] == RULE
        and reg["checker_sha256"] == sha(Path(__file__))
        and receipt["registration_sha256"] == sha(output / "registration.json")
        and receipt["comparison_sha256"] == sha(output / "comparison.json")
        and reg["dependencies_sha256"] == sha(output / "dependencies.json")
        and sha(output / "acceptance.fasta") == RULE["fasta_sha256"],
        "evidence or build mismatch",
    )
    with tarfile.open(bundle, "r:gz") as archive:
        package = f"incfinder-{VERSION}/dist/channel/noarch/incfinder-{VERSION}-py_0.conda"
        require(reg["conda_sha256"] == digest(member(archive, package)), "inner package mismatch")
    deps = read(output / "dependencies.json")
    lock = verify_runtime(bundle, reg["python_minor"], deps)
    require(lock["sha256"] == reg["linux_lock_sha256"], "registration lock mismatch")
    installed = [row["sha256"] for row in deps if row["name"] == "incfinder"]
    require(installed == [reg["conda_sha256"]], "installed package mismatch")
    checks = evaluate(read(output / "comparison.json"), receipt["runs"])
    require(
        receipt["status"] == "PASS"
        and receipt["checks"] == checks
        and (receipt["fragment_count"], receipt["sequence_count"]) == (4, 3)
        and all(checks[k]["equal"] is True for k in CHECKS),
        "no passing exact repeatability evidence",
    )
    for i, result in enumerate(receipt["runs"], 1):
        folder = output / f"run{i}"
        require(set(result["files"]) == set(REQUIRED_OUTPUTS), "missing required retained output")
        require(
            all(sha(folder / name) == value for name, value in result["files"].items()),
            "retained outputs changed",
        )
    return reg, receipt


def verify_environments(root, bundle):
    """Accept one pair of independent Runs per supported Python installation."""
    summaries = {}
    seen = set()
    for minor in ("3.11", "3.12"):
        directory = root / ("py" + minor.replace(".", ""))
        reg, receipt = verify_receipt(directory, bundle)
        require(reg["python_minor"] == minor, "receipt assigned to wrong Python version")
        ids = [run["run_id"] for run in receipt["runs"]]
        require(len(ids) == len(set(ids)) == 2 and not seen.intersection(ids), "duplicate Run")
        seen.update(ids)
        summaries[minor] = {
            "status": receipt["status"],
            "lock": reg["linux_lock_sha256"],
            "run_ids": ids,
            "receipt_sha256": sha(directory / "repeatability.json"),
        }
    return {"status": "PASS", "bundle_sha256": sha(bundle), "environments": summaries}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--models", type=Path)
    group.add_argument("--verify-environments", type=Path, metavar="ROOT")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.verify_environments:
        summary = verify_environments(args.verify_environments.resolve(), args.bundle.resolve())
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(summary, stream, indent=2)
            stream.write("\n")
        print("Both Python environments passed the exact double-run check.")
        sys.exit(0)
    ok = run(args.bundle.resolve(), args.models.resolve(), args.output.resolve())
    if ok:
        verify_receipt(args.output, args.bundle)
    sys.exit(0 if ok else 1)
