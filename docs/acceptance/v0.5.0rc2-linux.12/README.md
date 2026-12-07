# `v0.5.0rc2-linux.12` acceptance receipt

Tag `v0.5.0rc2-linux.12`, engine `0.5.0rc2.post13`, frozen models `0.5.0rc2`.
Tag commit/tree: `efdbf728e9e23268f9ccb4cab60b66031314609b` /
`6027dab952b7e38f5596beb62cb0a6d1db0a9910`.

## Package identity

| Asset | Size | SHA-256 |
|---|---:|---|
| `incfinder-0.5.0rc2.post13-conda-linux-64.tar.gz` | 311,215 | `6589ef58861413cb54ebd149a42c6c213d498ccece7b5f9ae56bd2f63ae1a87d` |
| `release.json` | 12,829 | `4bd24078921689b9f90042ba32caeb88ea866b12c533ee385f16e90392730917` |
| `SHA256SUMS` | 275 | `a216732d83fe35630376f8cf6ec83772de6ba5c638de1bd1645bcea88c81912b` |
| `SHA256SUMS.sig` | 314 | `1d635f5058bf6423af78f4f842ca354913eda8aa20e5821d25a3d22d86a80ce9` |
| `allowed_signers` | 130 | `25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b` |

## B2 — sign-off boundaries

| Case | Exit | Output |
|---|---:|---|
| original mixed three-row input | 0 | created |
| Stage 1 published `0.49999995` with `gate_pass=1` | 1 | not created |
| support at threshold sides (`t+1e-9` vs `t-5e-8`) | 1 | not created |
| scored `stage1_weighted`/`scored_length_ratio=NaN` | 1 | not created |
| skipped row finite stage1/ratio | 1 | not created |
| fragment `weight=NaN` / `stage1=NaN` | 1 | not created |
| missing/extra/duplicate fragment row | 1 | not created |
| missing `aggregation.json` | 2 | not created |
| aggregation count changed | 2 | not created |

Logs: `b2/fields-order-package.log`, `b2/threshold-boundary.log`,
`b2/stage1-fragment-aggregation.log`.

## A1 / B4 / C1

A1 dtype evidence is the `.11/post12` package log `a1/classification-dtype.log`
(the `.12` change is only the independent comparison). B4 identity and C1 gate
logs are unchanged from `.10` and copied under `b4/`, `c1/`.

## B2/B3 command

The `.6` bilingual steps now:

- `export BUNDLE_ROOT="$PWD"` in the extracted installer directory;
- `cd` to the receipt directory;
- use `"$BUNDLE_ROOT/share/incfinder-launcher/tools/aggregate_inc_scores.py"` and
  `"$BUNDLE_ROOT/config"`;
- use a fresh `OUT_ROOT/result`;
- compare `"$OUT/aggregation.json"` with
  `long-positive/independent/aggregation.json`.

No `/path/to/...post11` placeholder remains.

## A2 / MVP boundaries

CPU official A2 evidence is `.8/post9`; GPU path evidence is the `.7` default-GPU
29,477 bp positive run `a0703915-9d94-4b35-b762-461986f8c0ca` and the `.6`
Tesla V100 environment record. `.6` A2 remains historical and was not re-run
continuously. The 29,477 bp run is the signed linux.6 receipt and was not rerun.
linux.11 remains immutable; no linux.12 native package; last native is linux.4.
