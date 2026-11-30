# Run native commands

[Native Linux · Native CLI · New device](tutorial.en.md#linux-cli-fresh) · [Native Linux · Native CLI · Reuse](tutorial.en.md#linux-cli-reuse) · [Docker · Native CLI · New device](tutorial.en.md#docker-cli-fresh) · [Docker · Native CLI · Reuse](tutorial.en.md#docker-cli-reuse)

Activate an environment with IncFinder installed and verified models available. Put reads.fasta in the current directory. [Download reads.fasta](examples/reads.fasta)

<a id="native-a"></a>
## A · Specify the result directory

Available in v0.5.0rc2 and the local candidate. Choose a new output directory.

```bash
incfinder predict reads.fasta -o run-01 --allow-encoder-drift  # Accept research-preview encoding for this run and save it to run-01.
```

| Record | Length | Stage1 | Inc call |
| --- | --- | --- | --- |
| `test_frag_000000001` | 889 bp | Pass | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 901 bp | Reject | `Inc Unclassified` |

Open `run-01/inc_results.csv` or `run-01/inc_predictions.xlsx`. The default cutoff mode is `ct`.

Measured directory　`run-01`　[See A in the terminal](tutorial.en.md#live-a) · [Run IDs and report hashes](data/linux-candidate-runs.json)

<a id="native-b"></a>
## B · Reuse first-time setup

Requires local build `0.5.0rc2+cli.1` and a completed `incfinder setup`.

```bash
incfinder predict reads.fasta  # Create a separate run under the saved results root.
```

| Record | Length | Stage1 | Inc call |
| --- | --- | --- | --- |
| `test_frag_000000001` | 889 bp | Pass | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 901 bp | Reject | `Inc Unclassified` |

Read the directory printed after `Result directory`. It contains `inc_results.csv` and `inc_predictions.xlsx`. Both runs below used `ct`.

| Run | Actual output directory |
| --- | --- |
| First | `~/IncFinder/results/0.5.0rc2+cli.1/native/run-20261126-074619-0f99e1eeed1343cdaec0ccaffb8a5e1d` |
| Repeat | `~/IncFinder/results/0.5.0rc2+cli.1/native/run-20261126-074857-e9add7ab88474e9fa584ffa68f2c578b` |

[See two B runs](tutorial.en.md#live-b) · [First-time setup](#native-setup) · [Run IDs and report hashes](data/linux-candidate-runs.json)

<a id="native-setup"></a>
## Set up the short command

Install the candidate in its own environment, activate it, then confirm the model directory, results root and version-specific research-preview choice. The default answer to preview consent is no. [Install the candidate](downloads.en.md#candidate)

```bash
incfinder setup  # Record paths and the raw-sequence preview choice for this build.
```

Setup checks model sizes and prints the path to native.json. Each prediction verifies the frozen file hashes. On Linux it is under $XDG_CONFIG_HOME/incfinder or ~/.config/incfinder. On Windows it is under %APPDATA%\incfinder. Rerun setup to change it. Raw input without a current consent requires a new confirmation.

<a id="audit"></a>
## Check the research record

Both forms default to CPU, FP32, batch size 1, four threads, one RF job and ct. Native commands can select u05 for one run. The launcher stores its own settings. Standard output is JSON. In the candidate, standard error also prints the paths of the reports actually generated and the effective cutoff mode.

[Commands and results](usage.en.md) · [Native A and B screenshots](tutorial.en.md#native-captures) · [Numerical comparison](data/native-cli-comparisons.tsv)

<a id="project-runs"></a>
## Project inputs and two-stage threshold settings

The local research candidate adds a project input directory, directory batches and paired thresholds. Each input has an rc2-default result and a research comparison.

[Input, output and cutoff templates](usage.en.md#input-paths) · [Compare both thresholds](research.en.md#tune-both)

<a id="cli-sample-files"></a>
## Four result files from the native A sample run

Both guides use the same English native A run. Version `0.5.0rc2+cli.1`, cutoff mode `ct`, run ID `d7ec94b4-e003-4e6f-b261-5db06e98ec12`. Select a filename to download it. The full run directory also contains logs, metadata and intermediate files.

| Download file | What to check |
| --- | --- |
| [`inc_results.csv`](examples/reports/inc_results.csv) | Two records, nine columns. `Header` identifies each input, `gate_pass` records entry to stage two, and `Result` gives the final Inc call. |
| [`inc_predictions.xlsx`](examples/reports/inc_predictions.xlsx) | Read `Stage1` for the gate, `Stage2_probability` for per-class probabilities, and `Inc_prediction` for per-class calls. `Inc_result` matches the CSV row for row. |
| [`probabilities.npz`](examples/reports/probabilities.npz) | Arrays follow input order. `stage1` and `gate` give the first-stage score and decision. `stage2` and `labels` each have 2 × 21 entries. The second record failed the gate, so all 21 of its probabilities are `NaN` (shown as `NA` in Excel). |
| [`run_summary.json`](examples/reports/run_summary.json) | Check `run_id`, `version`, `input.sha256`, the model manifest (`assets.manifest_sha256`) and `scientific_equivalence`. Under `prediction`, `stage1_threshold` is 0.5 and `threshold_mode` is `ct`. The 21 `stage2_thresholds` follow `label_order`. |
