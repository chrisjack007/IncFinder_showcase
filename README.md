# IncFinder

**English** · [简体中文](README.zh-CN.md)

**We recommend installing `v0.5.0rc2-dist.1`, which includes engine `0.5.0rc2`.**

IncFinder assigns candidate plasmid incompatibility (Inc) labels to individual sequenced records. Give it a FASTA or FASTQ file. Open **inc_results.csv** for one row per record, then inspect the probabilities and run provenance as needed.

**Research preview** · [First run](#quick-start) · [Model card](docs/MODEL_CARD.en.md) · [Package table guide](docs/PACKAGE-TABLES.en.md) · [Input and output examples](#sample-results) · [Architecture](#rc2-architecture)

<a id="quick-start"></a>

## First run

<!-- platform-guides -->

- [Windows](docs/guides/v0.5.0rc2-dist.1/windows.en.md)
- [Native Linux · first run with the official launcher](docs/guides/v0.5.0rc2-dist.1/linux.en.md#first-install)
- [Native Linux · install incfinder in your active Conda environment](docs/guides/v0.5.0rc2-dist.1/linux.en.md#conda-install)
- [Docker on a Windows host](docs/guides/v0.5.0rc2-dist.1/docker-windows.en.md)
- [Docker on a Linux host](docs/guides/v0.5.0rc2-dist.1/docker-linux.en.md)

<!-- /platform-guides -->

The example runs on **CPU**. Official model files total **27.36 GB**. Allow **60 GB** of free space on the model drive for initial setup. Your Hugging Face account needs access to both the NTv3 weights and the base implementation for the first download. If you already have verified weights, choose **4 · Config → models** and select that directory. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model)

<!-- dist-table-en -->
| Platform (x86-64) | Download the launcher | Open the menu |
| --- | --- | --- |
| Windows | [incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe) | Double-click the downloaded program. Press Enter for native. |
| Native Linux | [incfinder-start-0.5.0rc2-dist.1-linux-amd64](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) | Run `chmod +x incfinder-start-0.5.0rc2-dist.1-linux-amd64`, then `./incfinder-start-0.5.0rc2-dist.1-linux-amd64`. |
| Docker | [Windows host](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe) · [Linux host](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) | Start the Linux container engine. Run the host launcher and choose runtime 2. |
<!-- /dist-table-en -->

1. After choosing the runtime, select **2 · Install + demo**. The launcher verifies the software and models, then runs the bundled `sample.fasta` using CPU, `ct` thresholds, batch size 1, four threads and one RF job.
2. Look for **Official example verified: 2/2** beside your platform and `ct`. Both records, their order, the two probability stages, missing values, gate, 21 class decisions and displayed CSV must match the signed platform reference. The first record reads `IncFIA;IncFIB;IncFII`, the second `Inc Unclassified` with 21 missing stage-two probabilities. Open the full `inc_results.csv` path printed on this screen.
3. Choose **3 · Run** and enter your own FASTA or FASTQ. The launcher prints a new CSV path for this run. The example verification applies only to the two bundled records. Raw-sequence predictions retain `RESEARCH_PREVIEW / NOT_ESTABLISHED`.

Each row is one action you can choose. **Menu** gives its number and name, **Short command** gives the equivalent argument after the launcher filename, and **Action** describes the outcome.

| Menu | Short command | Action |
| --- | --- | --- |
| 1 · Download | `download` | Verify and unpack the selected software. Use this to prepare the package in advance. |
| 2 · Install + demo | `install` | Run and verify the two official `ct` records and print the full CSV path. |
| 3 · Run | `run` | Enter a FASTA/FASTQ path, including gzip input. On Windows, press Enter to choose a file. Each run gets a new folder. |
| 4 · Config | `config` | Edit settings, choose a verified model directory, or review an existing run with different thresholds. |

From the directory containing your downloaded script, use one short command for your own file. For Docker, add `--docker` before `run`.

```powershell
.\incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe run reads.fasta
```

```bash
./incfinder-start-0.5.0rc2-dist.1-linux-amd64 run reads.fasta
```

**Offline use.** After setup, inference and threshold review work offline. Enter your access token only at the official login prompt.

**Thresholds and reports.** Menu 4 saves settings for this release and platform or applies them to the next run only. `ct` uses the 21 official class thresholds. `0.5` is the official `u05` mode. To use custom thresholds, enter a number in [0, 1], edit a named class, or export and re-import the 21-row UTF-8 TSV. Choose **Review** and give it a completed rc2 results directory to reapply thresholds without rerunning the models. A new `review-…` directory holds the summary CSV, 21-class decisions CSV, actual thresholds, a three-sheet Excel workbook and `review.json` with the source run ID and hashes. Stage 1 still requires a probability of at least 0.5. [Official threshold table](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/config/thresholds.tsv)

For offline use, set `INCFINDER_START_ASSETS` to the directory containing the downloaded runtime archive. The launcher verifies the runtime, RF index and example reference. [Release checksums](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS) · [Signature](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS.sig) · [Evidence index](docs/distribution-evidence.md)

Release signing key fingerprint `SHA256:MoIhr1BXeQBxbBFtycnWNica1CWnm/uguMkVGUnJGXY`. [OpenSSH allowed signers](https://github.com/chrisjack007/IncFinder_showcase/blob/2c459af6795eac200a4ccbf45b9537bd2ff792bd/launcher/trust/allowed_signers)

<details>
<summary>Short configuration commands and offline preparation</summary>

Find the configuration or review task in the left column. Append the arguments from the same row to the launcher filename, or choose the corresponding menu item.

| Task | Arguments |
| --- | --- |
| Show current settings | `config show` |
| Use the official 0.5 mode for the next run | `config --once threshold 0.5` |
| Export or import all 21 thresholds | `config export thresholds.tsv` or `config import thresholds.tsv` |
| Restore defaults | `config reset` |
| Review existing results with current thresholds | `review "results directory"` |

By default, results go under `IncFinder/results/<release tag>/<platform>/` in your home directory. For offline extraction, point `INCFINDER_START_ASSETS` to the directory holding your downloaded release archive. The original edition also needs the locked Conda environment or its cached dependencies. Docker uses the `incfinder-rc2-model-store` model volume by default. Set `INCFINDER_START_MODEL_VOLUME` to use another volume containing `models/`.

</details>

**Where the 21 Inc labels come from**

The study used skani to dereplicate complete plasmids and MOB-suite to type their representatives. It grouped 39 original subtypes into 21 positive labels. After splitting the parents by date, it sampled fragments with MetaSim. Every training or holdout record inherits its parent’s reference labels. Look up a fragment ID to find its versioned GenBank record, or a label to see its members, rationale and counts. [Provenance guide](provenance/README.md) · [39 subtype decisions](provenance/subtype-policy.tsv) · [How to read the eight mapping fields](provenance/FIELDS.md#subtype-policy) · [Row-level data and replay results](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-provenance.1)

<details>
<summary>Show the four stages and counts from GenBank to model records</summary>

Read down the rows in execution order. The first column names the stage and the second gives its inputs, selection rules and outputs. ANI is average nucleotide identity over aligned regions. Each AF is the fraction of one sequence covered by the alignment. Counts change from plasmids to clusters to model records, so adding stages would count the same material more than once.

| Stage | Data and decisions |
|---|---|
| Source records and dereplication | GenBank yielded 97,904 plasmid records. Six belonged to assemblies absent from the date catalog. All 97,898 dated records became graph nodes, of which 97,750 met the 500 bp search cutoff. ANI ≥80% with both alignment fractions ≥90% yielded 45,911 clusters. Representatives were chosen by earliest assembly release date, then greatest length, then historical path in lexical order. |
| Typing complete plasmids | MOB-suite typed all 45,911 representatives. Each distinct Inc subtype was counted once per parent. Of 10,664 Inc-positive parents, 5,046 retained multiple final labels. The other 35,247 parents supply the stage-one No_Inc class. |
| Grouping subtypes | Counts of distinct parents, a threshold of 100 and the branch decisions of 7 May 2026 determined the classes. IncHI1A and IncHI1B together covered 715 distinct IncHI1 parents. Seven low-count IncX subtypes together covered 116 IncX_other parents. |
| Splitting and sampling | By assembly release date, 36,527 parents through 2024 entered training and the later 9,384 entered the holdout. MetaSim supplied 800,000 and 200,000 fragments respectively. Adding 265 and 95 complete plasmids shorter than 1,000 bp brought the total to 1,000,360 model records. |

</details>

<a id="release-history"></a>
<a id="rc2-workflow"></a>
<a id="manual-installation-and-use"></a>
<a id="windows"></a>
<a id="linux"></a>
<a id="docker"></a>
<a id="before-installing"></a>
<a id="from-download-to-results"></a>

## [Historical releases and reproduction](docs/history/README.md)

<a id="sample-results"></a>

## What goes in and what comes out

The two linked files contain the same two records, **889 bp** and **901 bp** long. One row compares the first 20 bases of the first record across formats. In FASTA (left), `>` introduces the header. In FASTQ (right), `@` introduces the header and `+` precedes the per-base quality characters. Download the complete files from the column headings. The CLI also accepts gzipped files.

| [sample.fasta](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/examples/sample.fasta) | [sample.fastq](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/examples/sample.fastq) |
| --- | --- |
| `>test_frag_000000001`<br>`TGCTTCTTCATTACGCCGGT…` | `@test_frag_000000001`<br>`TGCTTCTTCATTACGCCGGT…`<br>`+`<br>`IIIIIIIIIIIIIIIIIIII…` |

**Selected columns of `inc_results.csv` for `sample.fasta`, default `ct`**

Each row is one input. `row_index` gives its zero-based input position and `Header` its sequence header. `Result` lists the labels that meet their thresholds or reads `Inc Unclassified`. `final_status` indicates whether any label was called, and `predicted_label_count` counts the calls in that row. `gate_pass` is 1 when the stage-one probability is ≥ 0.5 and 0 otherwise. `internal_status` distinguishes rejection (`Unclassified`), passing the gate with no call (`Inc_no_call`) and at least one call (`Inc_called`).

| row_index | Header | Result | final_status | predicted_label_count | gate_pass | internal_status |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | test_frag_000000001 | `IncFIA;IncFIB;IncFII` | Inc_classified | 3 | 1 | Inc_called |
| 1 | test_frag_000000002 | Inc Unclassified | Inc_unclassified | 0 | 0 | Unclassified |

Row 0 passes stage 1. With `u05`, it still passes, but none of the 21 probabilities reaches 0.5. Its `Result` then becomes `Inc Unclassified` and its `internal_status` becomes `Inc_no_call`. Row 1 fails stage 1 in both modes. All 21 stage-2 probabilities for that row are `NA` in CSV/XLSX and `NaN` in NPZ. `row_index` starts at zero and follows input order. [Two-record CPU references by platform](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/examples/expected_outputs/raw_cpu.json)

The `ct/` and `u05/` directories under `expected_outputs` contain a separate eleven-record frozen-feature regression. For the two raw sequence examples above, use the per-platform values in `raw_cpu.json`.

Each row names a file or a group of related files from one run and describes what to read there. CSV, Excel and NPZ can describe the same records. In the array shapes, `N` is the number of inputs and `21` is the number of stage-two labels.

| Output file | What to look for |
| --- | --- |
| `inc_results.csv` | Final labels, label count, gate and native status per input record. |
| `layer1_decisions.csv` / `layer2_probabilities.csv` | Stage-1 score and decision, and 21 stage-2 probabilities in the published label order. |
| `inc_label_predictions.csv` | One binary call per Inc label with the selected threshold mode. |
| `inc_predictions.xlsx` | Four worksheets named `Stage1`, `Stage2_probability`, `Inc_prediction`, `Inc_result`. |
| `probabilities.npz` | Array data for analysis, including stage 1 `(N,)`, stage 2 `(N,21)`, the gate and final label indicators. |
| `run_summary.json` / `prediction.json` | The run summary records the input digest, execution status and model provenance. The prediction record gives thresholds and counts. |

For your own input, change the sequence filename and select a new output directory. With Docker, mount the directory containing your input read-only at `/inputs` and pass its container path. Keep the input available at the same path when inspecting lineage.

<a id="rc2-architecture"></a>

## How rc2 assigns labels

```mermaid
flowchart TD
  A["One FASTA / FASTQ record"] --> B["NTv3 650M pools both strands"]
  B --> C["1536 float32 features"]
  C --> D{"Stage-1 RF probability ≥ 0.5?"}
  D -->|No| E["Unclassified with 21 missing probabilities"]
  D -->|Yes| F["Stage-2 RF returns 21 probabilities"]
  F --> G{"Any label reaches its ct or u05 threshold?"}
  G -->|Yes| H["One or more candidate labels"]
  G -->|No| I["Unclassified with valid probabilities"]
```

The encoder averages the last hidden state over original bases and averages the forward and reverse-complement representations. Stage 1 uses a 0.5 gate. Stage 2 is a multi-output random forest. The default `ct` uses 21 label-specific thresholds selected from out-of-fold training predictions. `u05` uses 0.5 for every label. Both comparisons include equality. [Encoding and RF contract](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/config/contract.json) · [Output contract](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/config/output_contract.json)

The training length range was **200–10,000 bp**. On 200,095 previously evaluated holdout records from 9,236 plasmid groups, micro-/macro-F1 were **0.579 / 0.445** for `ct` and **0.521 / 0.351** for `u05`. Both modes detected only **1 of 326** Inc18 reference positives. An uncalled Inc18 label cannot exclude that type. [Per-class results and model card](docs/MODEL_CARD.en.md#per-label)

## Installation and run issues

- **Model verification failed.** Check the model directory named in the message. Select a complete verified directory in menu 4 or restore the default model location and retry menu 2.
- **Official example mismatch.** Save the printed results directory and first differing field. Check the platform, software version and signed reference, then rerun menu 2 from the verified package. Keep the two run IDs if the difference recurs.

- **Model access.** A Hugging Face 401/403 requires access to the official checkpoint and login with the same approved account. The Docker model-install container uses the network. The prediction containers run offline. [Official access page](https://huggingface.co/InstaDeepAI/NTv3_650M_pre)
- **GitHub download or rate limit.** If the public RF download is interrupted, rerun the model installer. If the anonymous API quota is exhausted, download `stage1.joblib` and `stage2.joblib.part-001` through `part-022` from the same signed release into `rf-parts`. From the extracted directory, use `incfinder models install --model-dir ./models --parts-dir ./rf-parts --download-ntv3`. The installer verifies the volumes and both reconstructed RFs. [Release assets](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2)
- **Paths.** `predict` needs a new output directory for every run. Use a short writable path on Windows. On Docker Desktop, write to a Linux volume and use `docker cp` to retrieve results.
- **Wheel installation.** In a fresh platform-locked environment, the signed archive also supports `python -m pip install --no-deps ./dist/wheels/incfinder_ntv3_tsrf-0.5.0rc2-py3-none-any.whl`.

[Research licence](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/LICENSE) · [Third-party notices](https://chrisjack007.github.io/IncFinder_showcase/notices.html)
