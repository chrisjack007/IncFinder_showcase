# `v0.5.0rc2-linux.9` acceptance receipt

Tag `v0.5.0rc2-linux.9`, engine `0.5.0rc2.post10`, frozen models `0.5.0rc2`.
Conda-only repair release. Tag commit/tree:
`8204a291d26887fa9c89f7fc1d8bfdb4f325f0e6` /
`d2e46f8e41b33294e5edca98e8f4d061ed6190e4`.

## Package identity

| Asset | Size | SHA-256 |
|---|---:|---|
| `incfinder-0.5.0rc2.post10-conda-linux-64.tar.gz` | 309,159 | `e397f0cc5636c3edbffcb25e6945f95ebfe24fb709a4aa0e0946e3bbbe33b338` |
| `release.json` | 12,828 | `7f818a830a0e94ff60a6d49ab380098cbcdd0a98d169a213db485fdcb008ad2d` |
| `SHA256SUMS` | 275 | `c494d29a299ac83f67be9d2a526cffee980877e112a85e116888ac05794a2215` |
| `SHA256SUMS.sig` | 314 | `8a9b4f4f68a7826c17c810b74850a9bd8bf78c61807da3d532e940e8968b1145` |
| `allowed_signers` | 130 | `25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b` |

The installer root carries `config/contract.json` and `config/thresholds.tsv`;
both independent tools are in `share/incfinder-launcher/tools/`.

## B4 — sealed matrix and frozen contract

A = `.6` 29,477 bp prepared/run; B = `.6` 25,000 bp gate-rejected prepared/run.
Both have three fragments and different input digests.

| Case | Exit |
|---|---:|
| A/A, B/B without `--compare` | 0 |
| A/B, B/A without `--compare` | 2 |
| A/B, B/A with `--compare` | 2 |
| conflicting Run digests | 2 |
| replaced `probabilities.npz` without reseal | 2 |
| swapped label order | 2 |
| changed Stage 2 threshold | 2 |
| missing `artifact_manifest.json` | 2 |

Source tests additionally cover a removed Run digest, swapped feature row order,
and a correctly shaped matrix without a seal. The negative cases above were run
against the `.9` installer tool, not only the source tree. Logs under `b4/`. The tool
verifies the `artifact_manifest.json` SHA-256 for `probabilities.npz`,
`prediction.json` and `features/features.json`, all declared fragment input
digests, the feature row order and the 21-label/threshold contract **before**
creating output.

## C1 — normal gate rejection

All-21-NA normal rejection is accepted; one finite + 20 NA and `Inf` are both
rejected with exit 2. **Correction:** the two files originally under `c1/` were
`probabilities.npz` digest mismatches, not gate evidence; they are archived as
`v0.5.0rc2-linux.10/b4/digest-*.log`. The gate-reaching logs are
`v0.5.0rc2-linux.10/c1/na.log`, `gate-partial.log` and `gate-inf.log`.

## B2 — mixed below-minimum record

3 records: `long1` 25,000 bp, `long2` 20,000 bp, `short` 148 bp. Prepared
fragments are only the two long records. `sequence_results.csv` has exactly
three rows in input order; `short` is `skipped_below_minimum`, all 21 classes
`NA`, reason `below_minimum_length`; the two long rows match a separate
normal-only run. With `--compare`, exit 0 and `mismatches: []`. Logs `b2/`.

## A1 — official example self-check

Real `.9` official run: `2/2 OK`, exit 0. Deleting the last row of either table
exits 1, including under `python3 -O`; swapping two class headers exits 1 with
`class order differs from the frozen contract`. The code reads the frozen
contract labels and uses explicit `SystemExit` instead of `assert`. Logs `a1/`.

## A2 — status

The Chinese and English `.8/post9` runs are the accepted A2 evidence:
`docs/acceptance/v0.5.0rc2-linux.8/a2-zh` and `a2-en`, both `2/2 OK` and
recompute `PASS`, `mismatches=[]`.

`.6/post7` was **not** re-run continuously in this round. Per the reviewer's
allowed historical-status option, the `.6` page remains historical and is
recorded as “`.6` 未连续复验，`.8` 已通过”; no `.6` A2 receipt is claimed.

## Boundaries

The 29,477 bp positive run is the signed linux.6 receipt and was not rerun.
No linux.9 native package; last native launcher is linux.4. linux.8 remains
immutable and has the old B4/B2 behavior.
