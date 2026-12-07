# `v0.5.0rc2-linux.10` acceptance receipt

Tag `v0.5.0rc2-linux.10`, engine `0.5.0rc2.post11`, frozen models `0.5.0rc2`.
Tag commit/tree: `52173e32d02e62a66efb7f1e24e5bd4f708923c5` /
`1d8bd4e78a29e712953dcc1d5eb9dfe6e6f8283b`.

## Package identity

| Asset | Size | SHA-256 |
|---|---:|---|
| `incfinder-0.5.0rc2.post11-conda-linux-64.tar.gz` | 310,662 | `a48c29ff313b33400c3298422484a9997ddfdf09a16650dfd8af844723322bb9` |
| `release.json` | 12,829 | `1049d835be67b379afe40ef5c90798002e05f71cfa938a1f9b98dad4a288258b` |
| `SHA256SUMS` | 275 | `dfb2675cab6713f04bc784c040455404fb69e2a631a638b07f7d37fa716438b3` |
| `SHA256SUMS.sig` | 314 | `7dea3264821f4fdb560fa1c35c64f03f48e80625dcc571ce0a823eb7a0deec12` |
| `allowed_signers` | 130 | `25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b` |

## B2 — compare structure and final fields

Source and `.10` installer tests:

| Case | Exit | Output |
|---|---:|---|
| correct three-row mixed input | 0 | created, `PASS`, `mismatches=[]` |
| short row gets finite support | 1 | not created |
| swap two rows | 2 | not created |
| duplicate row | 2 | not created |
| reverse `gate_pass` | 1 | not created |
| wrong `Result` / `final_status` / `internal_status` | 1 | not created |
| missing compare CSV | 2 | not created |

The compare preflight checks row count, unique IDs and original order before
output creation; it checks `Result`, `final_status`, `gate_pass`,
`internal_status`, `predicted_label_count`, `predicted_labels` and all 21
support/NA positions. Logs: `b2/fields-order-package.log`; source tests in
`test_weighted_scripts.py`.

## B4 — actual identity files

| Case | Exit | Output |
|---|---:|---|
| original Run | 0 | created |
| `aggregation.json` changed after sealing | 2 | not created |
| features removed; fallback `inc_results.csv` changed | 2 | not created |
| `artifact_manifest.sha256` missing | 2 | not created |
| A/B and B/A without/with `--compare` | 2 | not created |

The tool now requires `artifact_manifest.sha256`, verifies the manifest, and
verifies the actual input source (`aggregation.json` or `prediction.json`) and
row source (`features/features.json` or fallback CSV) against it. Logs:
`b4/identity-package.log`, `b4/digest-partial.log`, `b4/digest-inf.log`.

## A1 — final classification and dtype

Real `.10` official example: `2/2 OK`, exit 0. Negative cases:
swap `Result` (1), swap `final_status` (1), integer `stage1` (1),
delete a row under `python3 -O` (1), swap class headers (1). The code derives
`Result`, `final_status`, `predicted_label_count`, `gate_pass` and
`internal_status` from the frozen reference and requires floating
`stage1`/`stage2` and integer/boolean `gate`/`labels`. Logs:
`a1/classification-dtype.log`.

## C1 — gate evidence

`c1/na.log` reaches the gate and exits 0; `c1/gate-partial.log` and
`c1/gate-inf.log` exit 2 with `gate-rejected fragment has a partial finite
Stage 2`. The older digest-mismatch logs are under `b4/digest-*.log`.

## A2 / boundaries

The Chinese/English `.8/post9` A2 receipts remain the accepted evidence
(`docs/acceptance/v0.5.0rc2-linux.8/a2-zh`, `a2-en`). `.6` is historical and was
not re-run continuously.

The 29,477 bp positive run is the signed linux.6 receipt and was not rerun.
linux.9 remains immutable; no linux.10 native package; last native is linux.4.
