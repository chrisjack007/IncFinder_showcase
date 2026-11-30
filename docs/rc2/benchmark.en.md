# Hardware and benchmarks

<a id="inputs"></a>
## Inputs

| Dataset | Records | bp | Length min / median / max (bp) |
| --- | --- | --- | --- |
| example2 | 2 | 1790 | 889 / 895.0 / 901 |
| fixture11 | 11 | 28087 | 212 / 912 / 10000 |
| stratified1024 | 1024 | 5001942 | 822 / 4502.5 / 9974 |

[Input hashes and length bins](data/input-profiles.tsv) · [Source rows for the 1,024 records](data/cohort-1024.tsv)

<a id="hardware"></a>
## Hardware requirements and tested configurations

| Confirmed requirement | Configuration tested here | Lower limit or boundary still unknown |
|---|---|---|
| Native Linux uses x86-64 and the locked rc2 Conda environment. The output filesystem must support the program's atomic writes. | native Linux, Ubuntu 22.04.5 LTS. The VM reports an Intel Xeon Platinum 8173M, one virtual socket with 96 cores and 96 logical CPUs, 912.72 GiB total RAM and 524.65 GiB available at observation. Temporary output uses ext4 on a virtual device marked non-rotational. | Minimum core count and RAM, and timing on other media. The VM does not identify the underlying physical storage medium. |
| WSL2 x86-64 uses its Linux filesystem for output. | Windows 11 build 26200, Core Ultra 9 275HX, 24 host cores and 24 threads, 95.43 GiB total RAM and 70.85 GiB available. Ubuntu 24.04.1 on WSL2 exposes 24 logical CPUs and 46.77 GiB total and 45.74 GiB available RAM. Results were written to ext4. | Minimum WSL memory allocation and headroom for other input sizes or output formats. |
| Docker requires a linux/amd64 engine, readable host input and a writable destination. | Docker Desktop engine 29.9.3, Ubuntu 24.04.5 LTS container, 24 logical CPUs and 46.77 GiB total and 44.74 GiB available RAM. The Windows system disk is a Samsung NVMe drive. Models were mounted read-only and outputs were exported from a Linux volume. | Minimum container memory allocation and throughput for other mounts. |
| Official model access is required. Model files occupy about 27.36 GB. Allow 60 GB free for initial model setup and extra space for the environment, archives and results. | The walkthroughs use complete licensed model caches and check the file contents. The assembled stage-two forest is 22,864,832,025 bytes. | Setup headroom depends on the cache and outputs. |
| The release script runs on CPU. The CUDA experiment uses the lower-level CLI, the same models, FP32, batch size 1, four threads and one RF job. | native Linux exposes one Tesla V100-SXM2 with 16 GiB and driver 550.144.03. The experimental venv uses PyTorch 2.11.0+cu126 and CUDA 12.6. The Windows host also reports an RTX 5070 Ti Laptop with 12,227 MiB. The CUDA comparison uses the V100. | Minimum VRAM, maximum batch size and maximum runnable sequence length. The training length range is 200–10,000 bp. The 1,024-record workload spans 822–9,974 bp. |

Total RAM is the capacity visible to the OS. The hardware file records available memory at observation time and container limits. The performance table gives process-tree PSS during each run. [Measured hardware table](data/hardware.tsv)

<a id="protocol"></a>
## Measurement protocol

The official Linux environment uses CPU. A separate CUDA-compatible environment runs both devices on the same physical host. Each condition uses one verified cold run and three fresh processes with a warm page cache. External elapsed time covers process birth to exit. Process-tree PSS is sampled every 250 ms. CUDA allocated and reserved peaks come from the encoding worker.

![Hot median wall time and range for completed conditions](media/benchmark-en.png)

Dots mark the median of three warm runs and lines span their minimum and maximum. The horizontal axis shows minutes on a logarithmic scale. [Group values and run IDs](data/benchmark-summary.tsv)

<a id="performance"></a>
## Stage timings and optimization priorities

The two-record timing table uses the original published rc2 launcher. The new language-specific screenshots have their own run IDs and validated outputs. Public paths use aliases for private machine locations. [Runs shown in the screenshots](data/tutorial-runs.tsv)

### Two bundled records

All six runs processed 2 records totaling 1,790 bp, with 1 passing stage one. Menu 2 used dependencies and models already present and repeated the full checks. The user-file command used the saved u05 threshold. Elapsed times extend from submitting the choice or command to the return of the menu or shell, including the launcher and Docker export. Stage times come from each prediction summary.

| Platform | Action | Elapsed s | Verify s | Encode s | RF s | Report s |
|---|---|---|---|---|---|---|
| WSL2 | Menu 2 · ct | 55.75 | 8.71 | 5.88 | 19.08 | 0.33 |
| WSL2 | run · u05 | 35.90 | 8.98 | 5.13 | 20.68 | 0.20 |
| native Linux | Menu 2 · ct | 799.22 | 165.80 | 124.90 | 79.02 | 1.77 |
| native Linux | run · u05 | 152.83 | 86.84 | 14.80 | 47.34 | 0.77 |
| Docker Desktop | Menu 2 · ct | 312.23 | 79.52 | 9.58 | 106.02 | 0.25 |
| Docker Desktop | run · u05 | 197.31 | 82.68 | 7.98 | 104.56 | 0.20 |

Each row identifies its run ID, actual threshold, input digest, result path and report digests. [Launcher measurements](data/launcher-runs.tsv)

### Inputs and measurement method

The 11 frozen records contain 28,087 bp and span 212–10,000 bp. For the scale test we allocated 1,024 places across length strata in proportion to 200,095 holdout records using largest remainders. We selected the lowest fixed SHA-256 keys in each stratum and restored source row order. The sample contains 5,001,942 bp, with median 4,502.5 bp and range 822–9,974 bp. The 513–2,048, 2,049–8,192 and 8,193–10,000 bp bins contain 192, 668 and 164 records. The source had 31 records in the 129–512 bp bin, which rounded to zero places. FASTA and 1,536-dimensional features use the same rows. [Input profiles and digests](data/input-profiles.tsv) · [Source rows](data/cohort-1024.tsv) · [Selection and hashes](data/cohort.json)

The native Linux release baseline uses the rc2 Linux CPU lock with PYTHONNOUSERSITE=1. The imported NumPy is 2.4.6, and all 95 locked package digests were checked. Within each input size, the matched CPU/GPU runs share one isolated Python 3.12 environment with PyTorch 2.11.0+cu126, one V100 host, and one model copy. The signed rc2 wheel is installed inside the venv, with validated CUDA and compatible dependency libraries reused read-only from existing prefixes. Both devices use the same interpreter. Raw-input runs use FP32, ct, batch size 1, four threads, one RF job and CSV, NPZ and XLSX output. The release disables TF32 for matrix multiplication and sets the cuDNN TF32 flag on. The precomputed path reads frozen features and skips NTv3 encoding. The cuda device in the 1,024-row feature metadata describes upstream preparation. The measured precomputed run uses CPU.

Conditions run serially on a shared VM. CPU and GPU use separate groups, and background host load can change between them. Each condition uses four new processes. Before a cold run we evict only the private model copy. Before a hot run we read those files into the page cache. mincore checks zero or full residency immediately before launch. Other OS and program caches retain their normal state. A separate clock covers prediction process launch through exit. Every 250 ms we sum process-tree PSS for that observation and report the largest sum. Shorter peaks can fall between samples. Inside the actual GPU encoding child we record peak bytes allocated to tensors and peak bytes reserved by the PyTorch caching allocator.

For the 11 precomputed records, expected_rc2.npz is the version-matched fixture and its ct gate passes 4 records. The older expected.npz in the same directory passes 6, the count printed in the bundled fixture README. Each frozen run is checked against the rc2-specific file. [Fixture digests and gates](data/frozen-references.json)

The original two-record native baseline read models from the data volume. Controlled cold and hot measurements used hash-verified copies on the native ext4 system volume. The model replica and the isolated CUDA environment were recreated on that volume after the temporary directory became unavailable. CPU and GPU runs within each input size used the same interpreter and model bytes.

The 1,024-record precomputed outputs are also matched by source row against the qualified full-holdout ct run of 200,095 records. Across 4 completed comparisons, the largest gate difference is 0 rows and the largest final-label difference is 0 rows.

<details markdown="1">
<summary>Reproduce one prediction with the lower-level CLI</summary>

Activate the environment to be tested and enter the paths to the FASTA and licensed models. To replay archived features, supply their directory containing features.json and features.npy. Each invocation creates a separate output parent. Use cpu with the release lock. In the independent CUDA environment, run the same input with cpu and cuda.

```bash
read -r -p "FASTA: " input_file  # Read a path or selection from the terminal.
read -r -p "Model directory: " model_dir  # Read a path or selection from the terminal.
read -r -p "Device (cpu/cuda): " device  # Read a path or selection from the terminal.
read -r -p "Feature directory (Enter for raw): " feature_dir  # Read a path or selection from the terminal.
output_parent=$(mktemp -d "$PWD/incfinder-bench-XXXXXXXX")  # Create a new output parent.
feature_args=()  # Start with raw-sequence input.
if [[ -n "$feature_dir" ]]; then feature_args=(--features-dir "$feature_dir"); fi  # Select archived features if supplied.
PYTHONNOUSERSITE=1 python -B -m incfinder predict "$input_file" --model-dir "$model_dir" --output "$output_parent/result" --device "$device" --threshold-mode ct --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --output-formats csv,npz,xlsx "${feature_args[@]}"  # Run the selected device and write CSV, NPZ and XLSX reports.
```

</details>

The run table contains 32 successful predictions across eight conditions, each with one cold and three hot runs, identified by run ID.

[Per-run times, cache checks, memory peaks and exit codes](data/benchmark-runs.tsv)

Stage times are medians of the three hot runs. PSS is the largest sampled peak across all four runs. External elapsed time also includes startup, checks and output publication. Medians of separate stages do not add to the total median.

| Records | Input | Build / device | Cold s | Hot median [min–max] s | Hot verify / encode / RF / report s | Peak PSS GiB | Stage-one passes |
|---|---|---|---|---|---|---|---|
| 11 | features | release / cpu | 1,369.51 | 170.55 [168.02–176.72] | 85.16 / skipped / 81.61 / 0.78 | 42.34 | 4/11 (36.4%) |
| 11 | raw | cuda-build / cpu | 1,532.62 | 239.55 [232.46–241.25] | 85.30 / 59.24 / 90.52 / 0.83 | 42.33 | 4/11 (36.4%) |
| 11 | raw | cuda-build / cuda | 1,569.74 | 197.15 [191.13–198.11] | 85.98 / 14.51 / 89.05 / 0.88 | 42.18 | 4/11 (36.4%) |
| 11 | raw | release / cpu | 1,530.97 | 238.74 [231.23–242.89] | 86.20 / 56.80 / 93.27 / 0.79 | 42.25 | 4/11 (36.4%) |
| 1024 | features | release / cpu | 1,501.35 | 191.86 [190.83–196.22] | 86.18 / skipped / 95.08 / 6.54 | 42.34 | 209/1024 (20.4%) |
| 1024 | raw | cuda-build / cpu | 10,078.99 | 8,521.65 [8,170.21–8,680.43] | 85.54 / 8,314.65 / 101.07 / 6.57 | 42.10 | 209/1024 (20.4%) |
| 1024 | raw | cuda-build / cuda | 1,936.71 | 519.50 [518.98–567.55] | 85.83 / 333.85 / 97.53 / 6.70 | 42.17 | 209/1024 (20.4%) |
| 1024 | raw | release / cpu | 9,909.47 | 9,402.41 [8,818.87–9,454.88] | 86.72 / 9,195.61 / 111.13 / 7.74 | 42.00 | 209/1024 (20.4%) |

[Group summaries and run IDs](data/benchmark-summary.tsv)

The table shows the largest observed encoding-child peak across completed CUDA runs. Per-run byte counts are in the measurement file.

| Records | Completed CUDA runs | Peak allocated GiB | Peak reserved GiB |
|---|---|---|---|
| 11 | 4 | 2.943 | 3.289 |
| 1024 | 4 | 2.937 | 4.012 |

Probability differences use cells finite on both sides. Stage-two NA-mask differences are counted separately. Label-row differences count records with at least one changed Inc call.

| Comparison | Records | Pairs | Max absolute probability difference, S1 / S2 | Largest S2 NA-mask change | Largest gate / label-row differences |
|---|---|---|---|---|---|
| Matched CPU / GPU | 11 | 4 | 0 / 0 | 0 | 0 / 0 |
| Matched CPU / GPU | 1024 | 4 | 0.0020000041 / 0.0020000339 | 0 | 0 / 0 |
| Release CPU raw / precomputed | 11 | 4 | 0.0020000041 / 0.0040000081 | 0 | 0 / 0 |
| Release CPU raw / precomputed | 1024 | 4 | 0.0020000041 / 0.0020000339 | 0 | 0 / 0 |

Each repeat is compared with the first run in its condition. Probabilities, NA positions, gates and final labels match exactly in 24 of 24 completed repeat pairs.

[Probability, gate, label and frozen-reference comparisons](data/numeric-comparisons.tsv)

Across device and raw-versus-precomputed comparisons, 32 run-pair/row combinations differ. The row table gives zero-based input positions, affected labels and both run IDs. An input row can appear in multiple comparisons. [Row-level differences](data/numeric-differences-by-row.tsv)

### What to optimize first

For the two-record user-file run, the largest timed stage on each platform was WSL2 RF 20.68 s, native Linux verification 86.84 s, Docker Desktop RF 104.56 s. These single-run rankings apply to the machines, paths and cache states shown here.

For 11 raw records in the release build, hot median phase times in descending order are RF 93.27 s > model verification 86.20 s > encoding 56.80 s > reporting 0.79 s.

The 11-record release raw-input hot median is 238.74 s, including 56.80 s of encoding (23.8% of elapsed time).

For 11 records in the matched environment, hot medians are 197.15 s on GPU and 239.55 s on CPU. CPU minus GPU is 42.40 s (1.22×). CPU and GPU throughput are 0.046 and 0.056 records/s, respectively. Median hot encoding-child peaks are 2.94 GiB allocated and 3.29 GiB reserved.

Of the 11 precomputed records, 4 passed stage one and entered the second forest. Loading reads the complete forest into the process. Probability-call timing covers the rows actually submitted.

With 11 precomputed records, hot stage-two loading takes 67.68 s and its first probability call takes 0.12 s. Time from main-process creation to the Python site hook is 0.050 s. The run table records first-call row counts, faults and physical bytes read.

For 1,024 raw records in the release build, hot median phase times in descending order are encoding 9,195.61 s > RF 111.13 s > model verification 86.72 s > reporting 7.74 s.

The 1,024-record release raw-input hot median is 9,402.41 s, including 9,195.61 s of encoding (97.8% of elapsed time).

For 1,024 records in the matched environment, hot medians are 519.50 s on GPU and 8,521.65 s on CPU. CPU minus GPU is 8,002.14 s (16.40×). CPU and GPU throughput are 0.120 and 1.971 records/s, respectively. Median hot encoding-child peaks are 2.94 GiB allocated and 4.01 GiB reserved.

Of the 1,024 precomputed records, 209 passed stage one and entered the second forest. Loading reads the complete forest into the process. Probability-call timing covers the rows actually submitted.

With 1,024 precomputed records, hot stage-two loading takes 79.23 s and its first probability call takes 0.43 s. Time from main-process creation to the Python site hook is 0.047 s. The run table records first-call row counts, faults and physical bytes read.

Initial setup is measured separately. The original native Linux qualification recorded 114.23 s for installing from the public Conda lock, 4,465.02 s for the download batch of 23 files covering both RF stages, and 816.03 s for the subsequent model assembly and verification. These times depend on that network and storage configuration.

The first native Linux public installation started with empty model, model-cache, Hugging Face cache and environment directories. From that start to verified models it took 7,464.02 s (about 2 h 4 min), including authorized retrieval, failed connection attempts, retries and waits between steps. The upstream receipt pins both revisions and does not time the NTv3 transfer separately.

On Windows, reading the 22 stage-two parts from a WD Game Drive over USB (G:), verifying individual and combined hashes, then writing and flushing to a Samsung NVMe drive (C:) took 362.51 s. A full readback with a new hash accumulator took 12.18 s with the OS file cache retained. Reusing a verified cache avoids this setup step.

[Setup, download and reassembly measurements](data/setup-times.tsv) · [rc2 timing implementation](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/ntv3_tsrf/api.py)

For 11 records, options ordered by the difference between hot-run medians are reuse matching archived features +68.19 s, switch to GPU in the same CUDA environment +42.40 s. Positive values mean less elapsed time. The options have different prerequisites and their differences cannot be added.

For 1,024 records, options ordered by the difference between hot-run medians are reuse matching archived features +9210.56 s, switch to GPU in the same CUDA environment +8002.14 s. Positive values mean less elapsed time. The options have different prerequisites and their differences cannot be added.

[Elapsed differences, rankings and source run IDs](data/optimization-priorities.tsv)

For 11 records, release raw encoding and archived features produced the same gates and labels. Analyses that use probabilities should account for observed maximum absolute differences of 0.002 (stage one) and 0.00400001 (stage two).

For 1,024 records, matched CPU and GPU produced the same gates and labels. Analyses that use probabilities should account for observed maximum absolute differences of 0.002 (stage one) and 0.00200003 (stage two).

For 1,024 records, release raw encoding and archived features produced the same gates and labels. Analyses that use probabilities should account for observed maximum absolute differences of 0.002 (stage one) and 0.00200003 (stage two).

The launcher arguments, Linux CPU lock and encoder precision settings are available at their versioned sources. [Launcher arguments](https://github.com/chrisjack007/IncFinder_showcase/blob/2c459af6795eac200a4ccbf45b9537bd2ff792bd/launcher/run.go) · [Linux environment lock](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/environments/linux-64.lock) · [Encoder precision](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/ntv3_tsrf/embedding.py)
