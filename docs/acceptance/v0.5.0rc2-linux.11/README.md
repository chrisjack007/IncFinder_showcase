# `v0.5.0rc2-linux.11` acceptance receipt

Tag `v0.5.0rc2-linux.11`, engine `0.5.0rc2.post12`, frozen models `0.5.0rc2`.
Tag commit/tree: `7e7ee22dd7ce9874370b30172511c1c469870580` /
`ef802723c145844c3183375823debdd5a3d5b232`.

## Package identity

| Asset | Size | SHA-256 |
|---|---:|---|
| `incfinder-0.5.0rc2.post12-conda-linux-64.tar.gz` | 311,017 | `33c65a82f7b3ba802f9234668bd1d6ab4a8a2eac233eb97320a6345f6240019d` |
| `release.json` | 12,829 | `e86e1d28c3ca6f9d578875133843c0185290cadbb906f32bb1f5dde3d80c6c37` |
| `SHA256SUMS` | 275 | `396b90d6a1b9e518db691a9ce610603f211e7dee56a79f309c5c559a3839e7a2` |
| `SHA256SUMS.sig` | 314 | `f5f831dabd5092b3fb3247a305f2d8023e1c2356caba718dd17b60715a06c12f` |
| `allowed_signers` | 130 | `25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b` |

## B2 — threshold calls, finite/NA, counts

| Case | Exit | Output |
|---|---:|---|
| correct mixed three-row input | 0 | created, `PASS`, `mismatches=[]` |
| support `t+1e-9` vs `t-5e-8` (opposite calls) | 1 | not created |
| scored `stage1_weighted=NaN` | 1 | not created |
| scored `scored_length_ratio=NaN` | 1 | not created |
| skipped row with finite `stage1_weighted`/ratio | 1 | not created |
| short row finite support | 1 | not created |
| swap/duplicate/missing compare | 2 | not created |
| Result/final/internal/gate wrong | 1 | not created |

The comparison now requires `abs_diff <= 1e-7` **and** equal
`software_call`/`independent_call`; scored fields must be finite, skipped
fields must be `NA`. The command receipt and `aggregation.json` share
`counts`: `predicted_records` counts original records including duplicates,
`unique_predicted_records` is separate, `duplicates` is separate. Source test:
two records + one duplicate → 3 predicted, 1 duplicate, 2 unique.

Logs: `b2/fields-order-package.log`, `b2/threshold-boundary.log`.

## A1 — dtype

Real `.11` official example: `2/2 OK`. Negative: wrong `Result`/`final_status`,
int `stage1`, complex `gate`, complex `labels`, complex `stage1`, delete under
`-O`, swap class headers — all exit 1 with the array/field named. Log:
`a1/classification-dtype.log`.

## B4 / C1

B4 identity evidence from `.10` is unchanged by `.11` and is copied under
`b4/`; C1 gate logs are copied under `c1/` (`na` 0, partial/inf 2). `.11`
package contains the same identity/gate code.

## Documentation

The `.6` bilingual verification steps now use `BUNDLE_ROOT` (extracted
installer root) for the tool and `config`, a fresh `OUT` directory, and compare
`"$OUT/aggregation.json"` with `long-positive/independent/aggregation.json`.
`SHA256SUMS.current` matches both current READMEs. Short-sample command
rehearsal exits 0 and produces 21 rows.

## A2 / boundaries

`.8/post9` Chinese/English A2 receipts remain accepted; `.6` is historical and
was not re-run continuously. The 29,477 bp positive run is the signed linux.6
receipt and was not rerun. linux.10 remains immutable; no linux.11 native
package; last native is linux.4.
