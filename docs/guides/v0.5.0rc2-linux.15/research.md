# Keep and reproduce a research run / 保存与复算科研结果

Use the Bash session from the compatible Conda installation guide. Start in the directory containing the extracted installer, with `incfinder` and `python` from the same activated environment. The examples use the packaged FASTA and the verified CPU model directory. Set `INCFINDER_PROJECT` to the project directory for persistent results and `INCFINDER_MODEL_DIR` to your verified models. Check each command's exit status before continuing.

使用与当前 Conda 安装指南相同的 Bash 环境，在含已解压安装包的目录开始。确认 `incfinder` 和 `python` 都来自当前环境。本例使用包内 FASTA 和已核验的 CPU 模型。通过 `INCFINDER_PROJECT` 指定持久化项目目录，通过 `INCFINDER_MODEL_DIR` 指向模型目录。每一步成功后再继续。


External receipts bind a Run ID to the production manifest digest. The built-in weighted replay uses the package aggregator. The standalone arithmetic tool reads the sealed coordinates, ordered matrix and contract and checks each class. A successful execution can retain scientific_equivalence=NOT_ESTABLISHED when the encoder processed raw inputs. The frozen-feature path validates its own reference identity.

生产回执在结果目录外绑定 Run ID 和清单摘要。内置重放调用包内聚合实现。独立算术工具读取封存坐标、有序矩阵和评分合同，逐类核对分数与调用。现场编码的成功运行可以同时记录 execution_status=PASS 和 scientific_equivalence=NOT_ESTABLISHED。冻结特征另有参考身份校验。

## Predict and record the source / 生成结果并记录身份

<!-- step:project needs:setup expect:unique study directory -->

```bash
set -o pipefail
project="${INCFINDER_PROJECT:-$HOME/IncFinder/research}"
models="${INCFINDER_MODEL_DIR:-$HOME/IncFinder/models/0.5.0rc2}"
input=$(realpath -e -- "incfinder-0.5.0rc2.post16/examples/sample.fasta")
mkdir -p -- "$project"
project=$(realpath -e -- "$project")
study=$(mktemp -d -- "$project/study-XXXXXXXX")
export INCFINDER_RUN_DIR="$project/run-records"
printf '%s\n' "$study"
```

The printed study directory collects this prediction, replay, comparison and receipts. Each invocation of the first block creates a different directory. Keep the original input at its recorded path until creating a copy-mode archive. Keep the Run journal under `run-records` and manage the model cache separately.

记下打印的绝对路径。每次重新执行第一段都会获得一个新目录。创建含输入副本的归档前，请保留原路径和文件。项目的 `run-records` 保存运行事件，模型保存在单独的模型目录。

<!-- step:predict needs:project expect:run_summary.json and source-receipt.json -->

```bash
incfinder predict "$input" \
  --model-dir "$models" \
  --output "$study/source" \
  --device cpu \
  --allow-encoder-drift
python - "$study" <<'PY'
import hashlib, json, sys
from pathlib import Path

study = Path(sys.argv[1])
output = study / "source"
summary = json.loads((output / "run_summary.json").read_bytes())
receipt = {"run_id": summary["run_id"], "output": str(output),
           "manifest_sha256": hashlib.sha256((output / "artifact_manifest.json").read_bytes()).hexdigest()}
with (study / "source-receipt.json").open("x", encoding="utf-8") as stream:
    json.dump(receipt, stream, indent=2)
print(json.dumps(receipt, indent=2))
PY
```

Open the current `source/inc_results.csv` or `source/inc_predictions.xlsx`. Keep `source-receipt.json` outside the result directory. It records the Run ID, absolute path and source manifest SHA-256. From a new terminal, reactivate this environment, set `study` to the printed path, set `project` to its parent and export `INCFINDER_RUN_DIR="$project/run-records"` again.

打开本次 `source/inc_results.csv` 或 `source/inc_predictions.xlsx`。`source-receipt.json` 在源结果目录之外，记录运行 ID、绝对路径及清单摘要。打开新终端时重新激活环境，将 `study` 设为打印的路径，`project` 设为其父目录，再执行 `export INCFINDER_RUN_DIR="$project/run-records"`，并恢复 `models` 的设置。

## Inspect one row, replay and compare / 核对逐行血缘并复算

<!-- step:lineage needs:predict expect:row 0 lineage and preserved source digest -->

```bash
run_id=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["run_id"])' "$study/source-receipt.json")
digest=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["manifest_sha256"])' "$study/source-receipt.json")
incfinder lineage "$study/source" \
  --row 0 \
  --manifest-sha256 "$digest" | tee "$study/row-0.json"
```

<!-- step:replay-plan needs:lineage expect:READY -->

```bash
incfinder reproduce "$run_id" \
  --output "$study/replay" \
  --model-dir "$models" \
  --manifest-sha256 "$digest" \
  --dry-run | tee "$study/replay-plan.json"
```

Expect `READY`. The preflight verifies the retained input, recorded software/environment and frozen models. A missing external input, a model checksum mismatch or a dependency-version mismatch must stop the replay. Restore the recorded dependency and retry with a new output path if one already exists.

预检应返回 `READY`。外部输入缺失、模型摘要不符或运行环境版本不同都会阻止复算。先恢复与记录一致的依赖；如果目标路径已存在，重试时使用新的路径。

<!-- step:replay needs:replay-plan expect:new Run ID -->

```bash
incfinder reproduce "$run_id" \
  --output "$study/replay" \
  --model-dir "$models" \
  --manifest-sha256 "$digest"
```

<!-- step:compare needs:replay expect:comparison.json and comparison.md -->

```bash
incfinder compare "$study/source" "$study/replay" \
  --baseline-manifest-sha256 "$digest" \
  --output "$study/comparison"
```

The replay gets its own Run ID. Read `comparison/comparison.json` and `comparison/comparison.md` for probabilities, gates, missing-value masks, labels and export comparisons. Exit code 1 signals a difference or incomparable inputs. Preserve the report when investigating a difference. Raw-sequence predictions retain research-preview status.

复算产生新的运行 ID。在 `comparison/comparison.json` 和 `comparison/comparison.md` 中核对概率、门控、缺失掩码、标签及导出结果。退出码 1 表示有差异或无法比较，保留报告以便调查。原始序列预测继续使用研究预览状态。

## Verify a portable research archive / 验证科研归档

<!-- step:archive-create needs:lineage expect:archive_manifest.sha256 -->

```bash
incfinder archive create "$study/source" \
  --output "$study/archive" \
  --external-mode copy \
  --manifest-sha256 "$digest" | tee "$study/archive-receipt.json"
```

<!-- step:archive-verify needs:archive-create expect:verified model_status -->

```bash
archive_digest=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["manifest_sha256"])' "$study/archive-receipt.json")
incfinder archive verify "$study/archive" \
  --manifest-sha256 "$archive_digest" \
  --model-dir "$models"
incfinder reproduce "$study/archive" \
  --output "$study/archive-replay" \
  --model-dir "$models" \
  --manifest-sha256 "$archive_digest" \
  --dry-run
```

Archive creation copies the source input and any external feature files when requested. Archive verification checks the crate, while archive replay also requires an explicit local model directory and the original runtime. After moving or copying the archive, repeat verification with its new path and the separately retained archive receipt. `status=verified`, `model_status=verified` and replay preflight `READY` cover different checks. Store the private archive according to your research data policy.

复制模式将原始输入及外部特征写入归档。移动或复制整个归档后，将命令中的归档路径改为新位置，使用单独保管的归档回执复验。`status=verified` 表示归档核验通过，`model_status=verified` 表示模型摘要通过。归档复算还需要显式模型目录及原运行环境，预检成功时返回 `READY`。科研归档可能含原始数据，应按项目的数据约定保存。

## Optional local sharing and retention preview / 可选的本地分享与保留计划

After checking the original manifest, create an allowlisted local view for review. Open `share/share_manifest.json` to inspect its fields before choosing a recipient. The separate retention preview lists the effects of the standard policy on the original Run. Save the plan outside its result directory.

核对源清单后，可生成一份只含获准字段的本地视图。打开 `share/share_manifest.json` 检查字段，再决定是否分享。保留计划会列出 standard 策略对原运行文件的影响。将计划保存在结果目录外。

<!-- step:share needs:lineage expect:share_manifest.json -->

```bash
incfinder export-share "$study/source" \
  --output "$study/share" \
  --manifest-sha256 "$digest" \
  --replay-from features
```

<!-- step:retention-preview needs:lineage expect:retention-plan.json -->

```bash
incfinder retention plan "$study/source" \
  --policy standard > "$study/retention-plan.json"
```

## Read a Run and recover after interruption / 查询状态与中断恢复

<!-- step:query needs:lineage expect:recorded state, verified output paths and event types -->

```bash
python - "$run_id" <<'PY'
import hashlib, json, sys
from pathlib import Path
from incfinder import load_run_events, load_run_record

state = load_run_record(sys.argv[1])
view = {"run_id": state["run_id"], "status": state["status"], "stage": state["stage"],
        "events": [event["event_type"] for event in load_run_events(sys.argv[1])],
        "publication_status": "no_verified_publication", "available_outputs": []}
publication = state.get("publication") or {}
published = {"succeeded", "publication_completed", "publication_recovered"}.intersection(view["events"])
if state["status"] != "running" and published and publication.get("summary_sha256"):
    output = Path(state["parameters"]["output"]["value"])
    if not output.is_absolute() or output.resolve() != output:
        raise SystemExit("Recorded output location is unavailable or contains a link")
    summary_path = output / "run_summary.json"
    if summary_path.is_symlink():
        raise SystemExit("Linked run summary")
    raw = summary_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != publication["summary_sha256"]:
        raise SystemExit("Published run summary SHA-256 mismatch")
    summary = json.loads(raw)
    if summary["run_id"] != state["run_id"]:
        raise SystemExit("Published run ID mismatch")
    view["publication_status"] = "verified"
    delivery = summary.get("delivery")
    if delivery:
        view.update(report_status=delivery["report_status"],
                    missing_formats=sorted(set(delivery["requested_formats"]) - set(delivery["produced_formats"])))
    for name, digest in summary["outputs"].items():
        if Path(name).suffix not in {".csv", ".npz", ".xlsx", ".tsv"}:
            continue
        path = output / name
        if Path(name).name != name or path.is_symlink() or not path.is_file():
            raise SystemExit(f"Missing or invalid published output: {name}")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise SystemExit(f"Published output SHA-256 mismatch: {name}")
        view["available_outputs"].append(str(path))
print(json.dumps(view, indent=2))
PY
```

This read-only query lists verified result files at the output path recorded by the Run. A running or unpublished Run shows `no_verified_publication` and an empty list. After an interrupted report, open a file in `available_outputs` and check `missing_formats` for any requested format that was never delivered. After a writer exits, `rebuild_run_state(run_id)` can rebuild the SQLite projection and `run.json` from committed events. `reconcile_run(run_id)` can recover verified sealed computation or publication and record the terminal state. Both operations may write state. A prediction or replay starts a new computation.

这个只读查询按 Run 记录的输出路径核验已交付文件。仍在运行或尚未发布结果时，输出 `no_verified_publication` 和空列表。报告中断后可打开 `available_outputs` 中的文件，`missing_formats` 列出请求但尚未交付的格式。写进程退出后，`rebuild_run_state(run_id)` 可从已提交事件重建 SQLite 状态和 `run.json`。`reconcile_run(run_id)` 可核验封存计算或发布证据，必要时恢复结果并记录终态。两种操作都可能写入运行状态。重新预测或执行 `reproduce` 会产生新的计算。恢复时保留已有目标和其他运行的占用文件。
