# Keep and reproduce a research run / 保存与复算科研结果

Use the Bash session from the compatible Conda installation guide. Start in the directory containing the extracted installer, with `incfinder` and `python` from the same activated environment. The examples use the packaged FASTA and the verified CPU model directory. Set `INCFINDER_PROJECT` to the project directory for persistent results and `INCFINDER_MODEL_DIR` to your verified models. Check each command's exit status before continuing.

使用与当前 Conda 安装指南相同的 Bash 环境，在含已解压安装包的目录开始。确认 `incfinder` 和 `python` 都来自当前环境。本例使用包内 FASTA 和已核验的 CPU 模型。通过 `INCFINDER_PROJECT` 指定持久化项目目录，通过 `INCFINDER_MODEL_DIR` 指向模型目录。每一步成功后再继续。

## Predict and record the source / 生成结果并记录身份

<!-- step:project needs:setup expect:unique study directory -->

```bash
set -o pipefail
project="${INCFINDER_PROJECT:-$HOME/IncFinder/research}"
models="${INCFINDER_MODEL_DIR:-$HOME/IncFinder/models/0.5.0rc2}"
input=$(realpath -e -- "incfinder-0.5.0rc2.post21/examples/sample.fasta")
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
  --device cpu
python - "$study" <<'PY'
import hashlib, json, sys
from pathlib import Path

study = Path(sys.argv[1])
output = study / "source"
summary = json.loads((output / "details/07_provenance/run_summary.json").read_bytes())
receipt = {"run_id": summary["run_id"], "output": str(output),
           "manifest_sha256": hashlib.sha256((output / "details/07_provenance/artifact_manifest.json").read_bytes()).hexdigest()}
with (study / "source-receipt.json").open("x", encoding="utf-8") as stream:
    json.dump(receipt, stream, indent=2)
print(json.dumps(receipt, indent=2))
PY
```

Open the current `source/sequence_results.csv` or `source/inc_predictions.xlsx`. Keep `source-receipt.json` outside the result directory. It records the Run ID, absolute path and source manifest SHA-256. From a new terminal, reactivate this environment, set `study` to the printed path, set `project` to its parent and export `INCFINDER_RUN_DIR="$project/run-records"` again.

打开本次 `source/sequence_results.csv` 或 `source/inc_predictions.xlsx`。`source-receipt.json` 在源结果目录之外，记录运行 ID、绝对路径及清单摘要。打开新终端时重新激活环境，将 `study` 设为打印的路径，`project` 设为其父目录，再执行 `export INCFINDER_RUN_DIR="$project/run-records"`，并恢复 `models` 的设置。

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

The replay gets its own Run ID. Read `comparison/comparison.json` and `comparison/comparison.md` for probabilities, gates, missing-value masks, labels and export comparisons. Exit code 1 signals a difference or incomparable inputs. Preserve the report when investigating a difference. A replay alone does not establish release repeatability, historical equivalence or predictive accuracy.

复算产生新的运行 ID。在 `comparison/comparison.json` 和 `comparison/comparison.md` 中核对概率、门控、缺失掩码、标签及导出结果。退出码 1 表示有差异或无法比较，保留报告以便调查。复算结果不能单独证明发布验收通过、历史等价或预测性能。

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
    summary_path = output / "details/07_provenance/run_summary.json"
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
        path = output / summary["result_paths"][name]
        if path.resolve() != path or not path.is_relative_to(output) or path.name != name:
            raise SystemExit(f"Invalid published path for {name}")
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

<a id="measured"></a>

## 固定示例的对照记录 / Matched example runs

[中文解读](operating.zh-CN.md#timings) · [Interpretation](operating.en.md#timings)

2026-12-15 · Linux x86-64 · Python 3.12.15 · Xeon Platinum 8173M · shared Tesla V100-SXM2-16GB · V4.

本节给出软件测试样本的实测数据。读者只需查看，运行程序不依赖这些测试记录。共享用户组的 CPU 配额折合 38.4 个逻辑核，用户组内存上限 490014244864 B。每次从同一已核缓存启动独立进程，离线校验全部文件。示例只检查执行与数据交付。

Read-only software measurements. The shared user limits were 38.4 logical CPU equivalents and 490014244864 B RAM. Each run used a new process, the same verified caches and full offline checks. These results cover software execution and delivery only.

| 身份 / Identity | Git or SHA-256 |
|---|---|
| [测试提交 / Source](https://github.com/chrisjack007/IncFinder_showcase/commit/dfc1305cdcee20125733ea51055a240994d33286) | `dfc1305cdcee20125733ea51055a240994d33286` |
| Engine | `b335c94db80fceae4187cfa11c220358b96966b4ec89aa4d32d5c5edc6241827` |
| Model inventory | `e45f15f534f6a16c0dca9f2197b174e0eb872ff5026c3d6e043ba066a79e75aa` |
| B · examples/sample.fasta | `60711fabe9ad3911a43637e0a8a6b8fb074996a7507f2dfa3007866786b1d956` |
| W · examples/tutorial/02_lengths.fasta | `cef99a9a0252b70e86c2a027a1668f5a8ce52875dc4eb71b2c7a039cd6b40d48` |

| 组 / Set | Mode | Device | Threads | Jobs | Batch size | Formats |
|---|---|---|---|---|---|---|
| B | direct | cpu | 4 | 1 | 1 | csv,npz,xlsx |
| T | direct | cpu | 2 | 1 | 1 | csv,npz,xlsx |
| J | direct | cpu | 4 | 2 | 1 | csv,npz,xlsx |
| G | direct | cuda | 4 | 1 | 1 | csv,npz,xlsx |
| F | direct | cpu | 4 | 1 | 1 | csv,npz |
| W | weighted | cuda | 4 | 1 | 1 | csv,npz,xlsx |
| S | weighted | cuda | 4 | 1 | 2 | csv,npz,xlsx |

预热依次为 B G W，单独保存，不参与统计。正式运行依次为 BTJGFWS、SWFGJTB、JGBFTWS。数字为轮次，B 在同轮共享。每次用独立目录、完整性校验和新计算。按下表在同一轮配对，依次给出 3 次实测值。时间为秒。相对变化按两组中位数相减再除以基准中位数计算。

Warm-ups B G W are excluded. Timed orders were BTJGFWS, SWFGJTB and JGBFTWS. Digits denote rounds. Each condition uses its own output. Pair within a round and reuse the B observation across comparisons. Times are seconds. Relative change uses the difference of group medians divided by the baseline median.

进程树 CPU 为用户加系统时间除以总时间。每秒观察进程树常驻内存、临时文件与系统负载。每两秒观察共享 GPU。合计常驻内存可能重复计算共享页。临时文件是采样下界。RSS KiB 取 GNU time 的最大常驻集，Allocated B 取编码框架报告的已分配显存峰值。整卡数据含其他进程。未采集和未执行的项目标为 —。

CPU is user plus system time divided by elapsed time. Tree RSS, temporary files and load were sampled about once per second. GPU observations cover the whole board about every two seconds. Summed RSS may count shared pages more than once. Scratch peaks are sampled lower bounds. RSS KiB is the maximum resident set from GNU time. Allocated B is peak device allocation during encoding. Board values include other processes. A dash means unavailable or inapplicable.

| 轮次 / Trial | Wall s | Check s | Encode s | Score s | Aggregate s | Report s | CPU % | Batches | Exit |
|---|---|---|---|---|---|---|---|---|---|
| 1B | 145.46 | 85.191 | 13.742 | 41.77 | — | 0.737 | 105.91 | 2 | 0 |
| 1T | 152.57 | 84.738 | 16.475 | 48.138 | — | 0.735 | 102.5 | 2 | 0 |
| 1J | 145.09 | 84.842 | 13.808 | 43.638 | — | 0.734 | 105.75 | 2 | 0 |
| 1G | 142.12 | 84.327 | 12.881 | 35.02 | — | 0.743 | 95.19 | 2 | 0 |
| 1F | 152.04 | 84.797 | 13.784 | 48.028 | — | — | 97.51 | 2 | 0 |
| 1W | 144.1 | 84.82 | 14.2 | 34.549 | 0.0067 | 0.739 | 93.53 | 3 | 0 |
| 1S | 144.94 | 85.304 | 14.777 | 36.984 | 0.0073 | 0.743 | 95.58 | 2 | 0 |
| 2S | 145.35 | 84.882 | 12.563 | 41.886 | 0.0067 | 0.766 | 98.08 | 2 | 0 |
| 2W | 141.84 | 85.512 | 13.171 | 35.081 | 0.0065 | 0.74 | 95.7 | 3 | 0 |
| 2F | 140.13 | 84.858 | 12.553 | 40.885 | — | — | 106.64 | 2 | 0 |
| 2G | 146.93 | 85.98 | 11.036 | 34.482 | — | 0.698 | 91.57 | 2 | 0 |
| 2J | 145.07 | 84.5 | 12.646 | 41.932 | — | 0.699 | 104.47 | 2 | 0 |
| 2T | 139.01 | 85.832 | 15.802 | 34.935 | — | 0.732 | 102.98 | 2 | 0 |
| 2B | 138.01 | 84.98 | 12.906 | 36.986 | — | 0.734 | 106.56 | 2 | 0 |
| 3J | 138.15 | 84.64 | 13.552 | 34.77 | — | 0.732 | 105.21 | 2 | 0 |
| 3G | 140.9 | 85.136 | 11.538 | 35.554 | — | 0.736 | 95.25 | 2 | 0 |
| 3B | 145.69 | 85.433 | 13.341 | 34.236 | — | 0.733 | 99.66 | 2 | 0 |
| 3F | 140.95 | 84.623 | 14.762 | 38.986 | — | — | 105.96 | 2 | 0 |
| 3T | 146.28 | 85.067 | 16.904 | 41.684 | — | 0.701 | 101.85 | 2 | 0 |
| 3W | 148.13 | 85.057 | 12.027 | 42.687 | 0.0065 | 0.89 | 95.4 | 3 | 0 |
| 3S | 140.86 | 84.973 | 12.085 | 35.134 | 0.0067 | 0.743 | 96.02 | 2 | 0 |

| 轮次 / Trial | RSS KiB | GPU board % | GPU MiB | Allocated B | Scratch B | Files | Bytes | Load |
|---|---|---|---|---|---|---|---|---|
| 1B | 44829828 | 91 | 471 | — | 67584 | 24 | 69771 | 11.94 |
| 1T | 44829052 | 88 | 471 | — | 67584 | 24 | 69769 | 12.7 |
| 1J | 44833668 | 94 | 939 | — | 67584 | 24 | 69771 | 13.75 |
| 1G | 44828732 | 99 | 3997 | 2724150272 | 67584 | 25 | 70798 | 16.36 |
| 1F | 44829136 | 99 | 939 | — | 67584 | 20 | 54051 | 18.5 |
| 1W | 44828640 | 97 | 4097 | 3163099136 | 83968 | 31 | 113733 | 19.57 |
| 1S | 44829928 | 94 | 4177 | 3162322944 | 83968 | 31 | 113735 | 19.6 |
| 2S | 44829796 | 90 | 4177 | 3162322944 | 83968 | 31 | 113734 | 19.15 |
| 2W | 44829036 | 97 | 4097 | 3163099136 | 83968 | 31 | 113731 | 18.69 |
| 2F | 44827436 | 89 | 471 | — | 67584 | 20 | 54052 | 18.38 |
| 2G | 44829112 | 88.5 | 3529 | 2724150272 | 67584 | 25 | 70797 | 18.57 |
| 2J | 44840140 | 94 | 471 | — | 67584 | 24 | 69772 | 18.53 |
| 2T | 44829424 | 85 | 471 | — | 67584 | 24 | 69771 | 19.25 |
| 2B | 44829000 | 86 | 471 | — | 67584 | 24 | 69770 | 18.54 |
| 3J | 44841632 | 85 | 471 | — | 67584 | 24 | 69771 | 18.71 |
| 3G | 44829356 | 94 | 3433 | 2724150272 | 67584 | 25 | 70797 | 20.2 |
| 3B | 44828672 | 91 | 471 | — | 67584 | 24 | 69771 | 21.1 |
| 3F | 44828344 | 94 | 471 | — | 67584 | 20 | 54052 | 19.64 |
| 3T | 44829196 | 88 | 471 | — | 67584 | 24 | 69769 | 21.54 |
| 3W | 44825652 | 96 | 3953 | 3163099136 | 83968 | 31 | 113733 | 19.84 |
| 3S | 44827252 | 89 | 4177 | 3162322944 | 83968 | 31 | 113733 | 20.85 |

CSV 按原序核对字段、缺失位置和数值。逐元素比较 NPZ 和中间特征，不另加容差。以下数值依次为中位数及 [最小值–最大值]。结果清单用于定位本节的软件实测版本。每次另算都会得到新编号和清单。

The comparison checks CSV order, fields, missing positions and numbers, then compares each NPZ element and intermediate feature without an added tolerance. Read each summary as median [minimum–maximum]. A new run produces its own ID and manifest.

<a id="meas-t"></a>

### T71 · `--threads` · 4 → 2

B 145.46 [138.01–145.69] s → T 146.28 [139.01–152.57] s. Δ +0.82 s (+0.6%).

三轮总用时都增加，两组范围有重叠。三对最终判定和缺失位置一致。5 张 CSV 逐字节一致，NPZ 各数组值相同。编码特征有差异，最大绝对差 0.00006103515625。

Wall time rose in all three rounds, with overlapping ranges. Decisions and missing values matched in all pairs. All five CSVs matched byte for byte. NPZ array values matched. Encoder features differed by up to 0.00006103515625 in absolute value.

<a id="meas-j"></a>

### T72 · `--jobs` · 1 → 2

B 145.46 [138.01–145.69] s → J 145.07 [138.15–145.09] s. Δ -0.39 s (-0.3%).

三轮总用时变化方向不一致，两组范围有重叠。三对最终判定和缺失位置一致。5 张 CSV 逐字节一致，NPZ 各数组值相同。编码特征逐值相同。

Wall-time changes varied in direction, with overlapping ranges. Decisions and missing values matched in all pairs. All five CSVs matched byte for byte. NPZ array values matched. Encoder features matched.

<a id="meas-s"></a>

### T73 · `--batch-size` · 1 → 2

W 144.1 [141.84–148.13] s → S 144.94 [140.86–145.35] s. Δ +0.84 s (+0.6%).

三轮总用时变化方向不一致，两组范围有重叠。三对最终判定和缺失位置一致。5 张 CSV 逐字节一致，NPZ 各数组值相同。编码特征有差异，最大绝对差 0.0000762939453125。

Wall-time changes varied in direction, with overlapping ranges. Decisions and missing values matched in all pairs. All five CSVs matched byte for byte. NPZ array values matched. Encoder features differed by up to 0.0000762939453125 in absolute value.

<a id="meas-g"></a>

### T74-A · `--device` · cpu → cuda

B 145.46 [138.01–145.69] s → G 142.12 [140.9–146.93] s. Δ -3.34 s (-2.3%).

三轮总用时变化方向不一致，两组范围有重叠。三对最终判定和缺失位置一致。5 张 CSV 逐字节一致，NPZ 各数组值相同。编码特征有差异，最大绝对差 0.00006103515625。

Wall-time changes varied in direction, with overlapping ranges. Decisions and missing values matched in all pairs. All five CSVs matched byte for byte. NPZ array values matched. Encoder features differed by up to 0.00006103515625 in absolute value.

<a id="meas-f"></a>

### T74-B · `--output-formats` · csv,npz,xlsx → csv,npz

B 145.46 [138.01–145.69] s → F 140.95 [140.13–152.04] s. Δ -4.51 s (-3.1%).

三轮总用时变化方向不一致，两组范围有重叠。三对最终判定和缺失位置一致。5 张 CSV 逐字节一致，NPZ 各数组值相同。编码特征逐值相同。

Wall-time changes varied in direction, with overlapping ranges. Decisions and missing values matched in all pairs. All five CSVs matched byte for byte. NPZ array values matched. Encoder features matched.

### 复测条件 / Repeating the check

在解压的发行包目录内按[操作说明](operating.zh-CN.md#timings)选择表中输入和一行配置。每次使用新的目录，保留完整核验。以 GNU time 的 %e、%U、%S、%M、%x 记录总用时、用户与系统 CPU 时间、最大常驻内存和退出码。按相同顺序另跑三轮。

From the extracted distribution, use the input and settings for a single row above. Choose a fresh directory every time and retain integrity checks. Collect elapsed, user, system, maximum RSS and exit code with GNU time (%e %U %S %M %x). Repeat the three rounds in order. See [operating instructions](operating.en.md#timings).

### 软件样本索引 / Run lookup

| Trial | Manifest SHA-256 |
|---|---|
| 1B | `afd5ac98457e3ac64fa674586b54bd5526df45e077fa39fe1aa55e0adaa6dea7` |
| 1T | `2de120ff1d4eca711a51d2a083968be29717d000cb724c20b0f3f3668ce25e0c` |
| 1J | `caa32ac0656f946a47993176fd480ecd98d67fd7d2cdc141a0e5b63fe87e0194` |
| 1G | `3d280d64754f9550dd2e40b46cc5c206dc1b8d35aab09b67a828148917205797` |
| 1F | `37bece4df28eafee5f544bbc0a1aa39d1dcde2c023e6d0046eca457083c97f6c` |
| 1W | `44b1a4fc803ae49a934afe60847d285092280f76b6cfd2796540bafa66bb2f08` |
| 1S | `e04d5cf0859a2e9aef1bba91e1e1ec28eb7314461be7e46d0b49ef98893a2d98` |
| 2S | `43ec8571cda017775bc13383217913ee44f570b40411ebbbda5ef518feec1c09` |
| 2W | `f86abb596663f3660c300b92bd353753206797a40f4353a754ca40c6a72af149` |
| 2F | `a265fc2c664d0c4a4a9154499e9022b7cf2ec375a7d0b9242461f31fb7bdf0c8` |
| 2G | `8db7f1cc717a038d1107fe8383587725fc53e86833606ddfa531b770e678790a` |
| 2J | `6b531fffa54bd7d0c818a0d85f0017cdf82724ed7c380a6250f850f15b7f725f` |
| 2T | `62c0ca769f195e6a53506ad9b8509a97bd4dc13eb7b7bcb8cbf26d36f91241f0` |
| 2B | `5402810a9dd1a3cc3eb09b3b8d5bf4e8c4ba7c49742a55614e3a09dc54f9fbee` |
| 3J | `4005ec1835bd1158c42d048a6f2438d52d6317f9c79cc0b0506bdda51ad13224` |
| 3G | `e584acbf8fc899dac36e223591ac3eedc1912fbf9d85c243cb01323769d75a1c` |
| 3B | `1521a5a2e12659522e63ffa2f2a3fa6fd50df817e62815a20df6b94d25d814e0` |
| 3F | `a07962b5fd2012518c1f664771195e662ed795a348e49de168772e1f9c94c7fd` |
| 3T | `6be5f2d6bb388493e73bf6cfafda30a556ee39af805dae2c496e45aad1736010` |
| 3W | `e753da42468ee94907b51086ea7a56ba3f21f26e64bc359508c96c73550cf23d` |
| 3S | `e1e0cf43641d2ed71c6ae8e01facbdf594e4069142327de61551a2061224bdf0` |
