# Reading the package tables

[简体中文](PACKAGE-TABLES.zh-CN.md) · [Repository guide](../README.md)

This page describes prediction options for engine 0.5.0rc2. For rc2 results on the independent holdout, read the model card's [overall performance](MODEL_CARD.en.md#aggregate) and [per-label results](MODEL_CARD.en.md#per-label). Both packaged model cards contain those two tables. [Packaged English card](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/MODEL_CARD.en.md) · [Packaged Chinese card](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/MODEL_CARD.zh-CN.md)

<a id="install"></a>

## Installation commands

The recommended distribution `v0.5.0rc2-dist.1` includes engine `0.5.0rc2`. On native Linux, use the official launcher or install the CLI in your own active compatible Conda environment. Each route shows how to analyze your file and open that run’s CSV and Excel workbook.

[Use the official launcher](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.md#user-content-route-en-linux-launcher) · [Install in your active Conda environment](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.md#user-content-route-en-linux-conda) · [Windows and Docker guides](https://chrisjack007.github.io/IncFinder_showcase/?lang=en&view=start#platform-guides) · [Original rc2 installation table and reproduction commands](history/v0.5.0rc2/install.en.md)

<a id="options"></a>

## Prediction options

[Original package table](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/usage.md?plain=1#L44)

Each row is an input or option for `incfinder predict`. The left column preserves the command-line spelling. The right gives its meaning and default where applicable. `--threads` counts encoder threads, `--jobs` counts RF jobs and `--batch-size` counts records per encoder batch.

| Parameter | Meaning and default |
|---|---|
| Positional input or `-i / --i / --input` | Supply one file, optionally gzip-compressed. Choose either the positional form or a named input option. |
| `-o / --o / --output` | Choose a new results directory. |
| `--model-dir` | Model directory containing `ntv3/` and `rf/`. |
| `--device` | Defaults to `cpu`. Select `cuda` explicitly in an environment with the necessary GPU dependencies. The archived parameter table records CPU validation. |
| `--threads` | Encoder threads, default 4. |
| `--jobs` | Random forest jobs, default 1. |
| `--batch-size` | Records per encoder batch, default 1. |
| `--threshold-mode` | Defaults to `ct`. Select `u05` for the other frozen threshold mode. |
| `--features-dir` | Directory containing `features.npy` and its `features.json`. IDs, order, format, sequence digests and the model contract must match. |
| `--allow-encoder-drift` | Required preview opt-in for raw sequences because encoder equivalence remains unestablished. |
| `--max-length` | Length limit in bp, default 10000. Overlong inputs are never silently truncated. |
| `--allow-out-of-domain` | Explicitly accepts extrapolation outside the training length range. Performance there remains unvalidated. |
| `--parent-run-id` | Optional ID of a completed parent run in the same run-record directory. |

## V2 / 0.4.0 historical tables

[Public historical index](history/README.md#v2-0-4-0)

<a id="conditions"></a>

- [V2 output states](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#conditions)

<a id="calls"></a>

- [V2 calls on the 11-record test set](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#calls)

<a id="platforms"></a>

- [V2 platform comparisons](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#platforms)

<a id="checks"></a>

- [V2 release checks](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#checks)

<a id="files"></a>

- [Five frozen test files](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#files)

<a id="arrays"></a>

- [Arrays for the 11 test records](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#arrays)
