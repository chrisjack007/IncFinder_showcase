# Compare two-stage thresholds

Use the local `0.5.0rc2+research.1` build for a side-by-side comparison on the same DNA encodings and frozen forests. Each input file receives an rc2-default result (gate 0.5, per-class ct) and a research result with your settings.

[Research kit for Linux](candidate/incfinder-research-kit.zip) · [Installation and first-time setup](downloads.en.md#research-install)

<a id="tune-both"></a>
## Set both thresholds for one file

```bash
incfinder research input/reads.fasta -o results/trial --stage1 0.3 --stage2 0.5  # Set the first-stage gate to 0.3 and all 21 second-stage cutoffs to 0.5.
```

| Record | Stage1 probability | Gate: rc2 → research | rc2 call | Research call |
| --- | --- | --- | --- | --- |
| test_frag_000000001 | 0.516 | Pass → Pass | IncFIA;IncFIB;IncFII | Inc Unclassified |
| test_frag_000000002 | 0.346 | Reject → Pass | Inc Unclassified | Inc Unclassified |

Probabilities are rounded to three decimals here. In the second row, all 21 default second-stage values are missing. Lowering the gate sends its verified features through the actual second forest. All 21 scores are then present, and none reaches 0.5. In the first row the gate stays open and only the label cutoffs change the call.

Open `results/trial/file-0001/research/comparison.tsv` or `comparison.xlsx`. The workbook sheets Comparison and Thresholds show record decisions and the effective per-class cutoffs.

[Measured comparison TSV](examples/research/comparison.tsv) · [Measured Excel workbook](examples/research/comparison.xlsx) · [All 21 paired probabilities](data/research-probabilities.tsv)

<details markdown="1"><summary>View the actual comparison and threshold worksheets</summary>

[![Comparison worksheet](media/research-workbook-comparison.png)](media/research-workbook-comparison.png)

Comparison, cell G3. A value of 1 in stage2_newly_scored means the second record received a new evaluation by the second forest. Its two final labels are shown in H3 and I3.

[![Thresholds worksheet](media/research-workbook-thresholds.png)](media/research-workbook-thresholds.png)

Thresholds, row 5. In the uniform-cutoff example, D5 contains the frozen IncFIB cutoff of 0.43 and E5 the research cutoff of 0.5. All 21 research cutoffs in this workbook are 0.5.

</details>

<a id="file-batch"></a>
## Default input, named input and directory batches

```bash
incfinder research  # Read ./input/ and create ./results/run-… in the current directory.
```

```bash
incfinder research mixed -o results/mixed-run  # Run a directory of separate FASTA and FASTQ files in one named study.
```

The kit contains two copies of the same example records in mixed/: one FASTA and one compressed FASTQ. This tests file-format compatibility. Each file is processed separately. The index restarts within each file. More than one record of the same format may share a file. Concatenating FASTA and FASTQ inside one file fails validation.

<a id="project-policy"></a>
## Read one configuration for every file

Save the following lines in study.toml beside the input directory. Relative configuration paths start at this file. A positional input or an explicit output path on the command line starts at the current working directory.

```toml
input_dir = "mixed"  # Read each input file in this directory.
results_dir = "project-results"  # Create a new run directory under this root.
stage1 = 0.3  # Admit records with first-stage probability at least 0.3.
stage2_file = "thresholds.tsv"  # Read the 21 cutoffs in frozen label order.
```

[study.toml](examples/research/study.toml) · [Starting threshold table](examples/research/thresholds.tsv) · [Edited threshold table](examples/research/thresholds-edited.tsv)

The four table columns are model_key, label_order (0–20), label_name and threshold. Modify only the last column. In the demonstration IncFIB changes from 0.43 to 0.50. All other class cutoffs keep their ct values. For a single shared cutoff replace the stage2_file line with `stage2 = 0.5`. For the release vector use `stage2 = "ct"`.

```bash
incfinder research --config study.toml  # Run both input files with the same gate and threshold table.
```

Command-line cutoffs override the corresponding TOML values. An explicit `--stage2` replaces the configured vector. A study accepts exactly one second-stage rule in its TOML. Both stages use an inclusive cutoff (≥). A run with neither cutoff supplied uses 0.5 and ct on both sides.

<a id="study-output"></a>
## Find the input, policy and reports

| Path in the study | What it records |
| --- | --- |
| `batch_summary.json` | The status, input path and hash for each file, the file-0001 mapping, run IDs and progress. A failed batch identifies the file that stopped it. |
| `policy.json` | The effective stage1 gate, stage2 mode and ordered vector for this study. |
| `file-0001/reference/` | Sealed default-mode CSV, Excel, probabilities, DNA feature matrix and run_summary.json. |
| `file-0001/research/` | comparison.tsv / .xlsx, thresholds.tsv, probabilities.npz and summary.json. Newly admitted rows have fresh forest probabilities. Rejected rows have NaN. |

Example input files in each measured mixed-directory batch　`reads.fasta`, `reads.fastq.gz`.

[See installation, trees and configuration changes](tutorial.en.md#research-gallery) · [Run IDs and verification](data/research-validation.json) · [Per-file run receipts](data/research-runs.tsv)

The signed public rc2 was run independently on the public FASTA. The research build reproduced its two-stage probabilities, missing values, gates and final calls at the default settings. These records check implementation behavior. They do not establish accuracy for any changed threshold.


[Native Linux paired runs and report checks](data/linux-candidate-runs.json)
