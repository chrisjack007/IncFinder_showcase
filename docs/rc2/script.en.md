# Run with a launcher

[Native Linux · Launcher · New device](tutorial.en.md#linux-script-fresh) · [Native Linux · Launcher · Reuse](tutorial.en.md#linux-script-reuse) · [Docker · Launcher · New device](tutorial.en.md#docker-script-fresh) · [Docker · Launcher · Reuse](tutorial.en.md#docker-script-reuse)

With the environment and verified models ready, put the launcher and reads.fasta in the current directory. This example uses the saved ct threshold. [Download reads.fasta](examples/reads.fasta)

```bash
bash incfinder-start.sh run reads.fasta  # Type both records using the saved settings.
```

| Record | Length | Stage1 | Inc call |
| --- | --- | --- | --- |
| `test_frag_000000001` | 889 bp | Pass | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 901 bp | Reject | `Inc Unclassified` |

`RESULT_DIR` is the new run directory. Open `inc_results.csv` or `inc_predictions.xlsx` there. The measured run used `ct`.

In the native Linux session, the reports were written under `results/run-20261126-143910-834d672ce6c6`. [Run ID and checksums](data/device-runs.json)

[Input, output and cutoff templates](usage.en.md#input-paths) · [Compare both thresholds](research.en.md#tune-both)

<a id="first-install"></a>
## First installation

[incfinder-start.sh](launchers/incfinder-start.sh) · [Other platforms and model access](downloads.en.md#install-command)

```bash
bash incfinder-start.sh install  # Install the signed release, check the models and run the demo.
```

With only the script name, the interactive menus offer the same installation as action 2. [Installation screenshots](tutorial.en.md#linux)

<a id="docker-host"></a>
## Docker on a Windows host

```powershell
.\IncFinder-Start.cmd --docker run .\reads.fasta  # Read the host FASTA and return the reports to the host.
```

Set the host results root with the same launcher. The final RESULT_DIR points to the exported host directory. [Host input and exported reports](tutorial.en.md#docker)

<a id="settings"></a>
## Use a different cutoff

```bash
bash incfinder-start.sh config show  # Read the settings path and current Mode.
```

```bash
bash incfinder-start.sh config threshold 0.5  # Use 0.5 for all 21 stage-two cutoffs in subsequent launcher runs.
```

Run the same file again. The first record still passes the gate and now reads Inc Unclassified. The second remains unclassified. Menu action 2 always uses release prediction defaults.

```bash
bash incfinder-start.sh config threshold ct  # Restore the frozen per-class cutoffs.
```

[Commands and results](usage.en.md) · [Terminal screenshots](tutorial.en.md)

<a id="script-sample-files"></a>
## Four result files from the native A sample run

Both guides use the same English native A run. Version `0.5.0rc2+cli.1`, cutoff mode `ct`, run ID `d7ec94b4-e003-4e6f-b261-5db06e98ec12`. Select a filename to download it. The full run directory also contains logs, metadata and intermediate files.

| Download file | What to check |
| --- | --- |
| [`inc_results.csv`](examples/reports/inc_results.csv) | Two records, nine columns. `Header` identifies each input, `gate_pass` records entry to stage two, and `Result` gives the final Inc call. |
| [`inc_predictions.xlsx`](examples/reports/inc_predictions.xlsx) | Read `Stage1` for the gate, `Stage2_probability` for per-class probabilities, and `Inc_prediction` for per-class calls. `Inc_result` matches the CSV row for row. |
| [`probabilities.npz`](examples/reports/probabilities.npz) | Arrays follow input order. `stage1` and `gate` give the first-stage score and decision. `stage2` and `labels` each have 2 × 21 entries. The second record failed the gate, so all 21 of its probabilities are `NaN` (shown as `NA` in Excel). |
| [`run_summary.json`](examples/reports/run_summary.json) | Check `run_id`, `version`, `input.sha256`, the model manifest (`assets.manifest_sha256`) and `scientific_equivalence`. Under `prediction`, `stage1_threshold` is 0.5 and `threshold_mode` is `ct`. The 21 `stage2_thresholds` follow `label_order`. |
