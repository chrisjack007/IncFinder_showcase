# Frozen RF references / 冻结 RF 参考

## Identity and source / 身份与来源

Use `expected_rc2.npz` and `expected_output_rc2.json` to check the frozen RF model release `0.5.0rc2`. These references apply to `v0.5.0rc2-linux.2` and subsequent packages with the identical model manifests. These independent expectations were archived for rc1 and retained for the same models and features in rc2. The historical V2 RF used `expected.npz` and `expected_output_v2.json`. Both generations use the same 11 selected records and features.

原始五个普通文件共 102,462 字节。另有三份参考文件，共 23,476 字节。以下八个文件共 125,938 字节，均不含本 README。样本取自固定 embedding benchmark，输入 ID 为 `dce1d70ee87ecdd593f67d43d71984fd6ee0e5df1cdb6a52ab5d4f48b93328ac`。上游特征 SHA-256 为 `0d9b59a317f5f27555e6353a5d3bedbf898481e23877b92de0ee0fdf0dd11a38`。

| Original payload | Bytes | SHA-256 |
|---|---:|---|
| expected.npz | 2204 | d0bbb31faf9b7a6fee8c13e9b271a0a75dc01bae08853580e5f0c792f68fb03d |
| features.json | 3572 | 7c55087a8cef6083a55c70fbf03dcb8020f5ee41f5afa4bdad6f6afdf478dbbc |
| features.npy | 67712 | 5f8bc5a7a46f6167c3e1e3db20808ed2572cfe84a786a32691879c43df69e96f |
| reference.fasta | 28357 | d77da8445d8ea189b9b64cc827e601ca6e29ba22401711a55b215ca97c29b336 |
| source_rows.json | 617 | 4f8f256dc34761d0b1cda442b23c06ca09d8da76ced2085ddc11a7d7fc7fcb13 |

| Additional reference | Bytes | SHA-256 |
|---|---:|---|
| expected_output_v2.json | 10983 | 06fe97c8fa60f6326abfc5123701d4d805d1732ce0cda6b0a20ebf439dc6962c |
| expected_rc2.npz | 2204 | d3fd1bf91fd96c25456aa910db3b835a42d6aeee93b16a618e52344a4ee7eb71 |
| expected_output_rc2.json | 10289 | b81728d33f008e91efe096794cd1a8baa6968dba678e78f585fd94581dd1fb92 |

## Files and data flow / 文件与上下游

- `reference.fasta` fixes the 11 sequences and their order (28,087 bases in total, lengths 212–10,000 bp). The FASTA and FASTQ example files under [examples](../../examples/) contain the first two sequences.
- `source_rows.json` records zero-based rows from the parent benchmark and the historical V2 selection counts. `features.json` binds row IDs, sequence hashes, dtype and dimensions to `features.npy`, an (11, 1536) float32 matrix. [Contract](../../config/contract.json) · [model identities](../../config/assets.json)
- Each NPZ reference stores `stage1` as 11 float32 probabilities, `gate` as 11 Boolean decisions (stage 1 ≥ 0.5), `stage2` as (11, 21) float32 probabilities, and `labels` as (11, 21) uint8 calls under `ct`. Rejected rows have 21 NaNs in `stage2`. Label columns follow the contract order.
- Each generation's output JSON gives independent decisions for `ct` (per-label thresholds) and `u05` (uniform 0.5). External unclassified combines gate rejection and gate-passing rows with no called label.

| Reference | Mode | Gate passed | Gate rejected | Passed, no call | Called | External unclassified |
|---|---|---:|---:|---:|---:|---:|
| Current rc2 RF | ct | 4 | 7 | 0 | 4 | 7 |
| Current rc2 RF | u05 | 4 | 7 | 3 | 1 | 10 |
| Historical V2 RF | ct | 6 | 5 | 1 | 5 | 6 |
| Historical V2 RF | u05 | 6 | 5 | 3 | 3 | 8 |

## Modification rules / 修改规范

Preserve record order, payload bytes, full probabilities and NaN masks. No data field is intended for routine editing. A change to the scientific data requires a separately reviewed contract, provenance, expected outputs and identities. Use a separate fixture for new inputs.

## Executable acceptance / 可执行验收

From the engine source directory `NT_V3_650M_TSRF_SW/`, activate its supported Linux environment. Set `INCFINDER_MODEL_DIR` to the absolute path of the verified `0.5.0rc2` model directory containing `rf/` and `ntv3/`. The commands below use the source CLI and write run state and predictions to a new temporary directory. The original 11 sequences were selected for engineering regression. Frozen-feature agreement tests the RF stage and does not estimate population accuracy or validate a fresh encoding.

```bash
(
  set -eu
  : "${INCFINDER_MODEL_DIR:?Set the path to the verified rc2 models}"
  work=$(mktemp -d)
  export INCFINDER_RUN_DIR="$work/runs"
  echo "Results: $work"

  python -B -m unittest discover \
    -s tests \
    -p test_output_policy.py \
    -k test_both_threshold_modes_match_independent_reference

  for mode in ct u05; do
    python -B -m incfinder predict tests/fixtures/reference.fasta \
      --features-dir tests/fixtures \
      --model-dir "$INCFINDER_MODEL_DIR" \
      --threshold-mode "$mode" \
      --device cpu \
      --threads 4 \
      --jobs 1 \
      --output-formats csv,npz \
      --output "$work/$mode"
    python -B tests/check_frozen_rf.py "$work/$mode" \
      --threshold-mode "$mode"
  done
)
```

Expect `Frozen RF reference (ct): PASS` and `Frozen RF reference (u05): PASS`. The check verifies input and feature identities, mode, probability values, array shapes and dtypes, NaN positions, gate, 21 labels, internal statuses and both external classification flags.
