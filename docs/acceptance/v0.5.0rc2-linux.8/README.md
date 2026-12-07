# `v0.5.0rc2-linux.8` acceptance receipt

Tag `v0.5.0rc2-linux.8`, engine `0.5.0rc2.post9`, frozen models `0.5.0rc2`.
Conda-only release. Tag commit/tree:
`2f7577d2dfd41c42f21a1317511d9f21baae606d` /
`65cb276ecb456cef097f098223c50c9ca838b813`.

## Package identity

| Asset | Size | SHA-256 |
|---|---:|---|
| `incfinder-0.5.0rc2.post9-conda-linux-64.tar.gz` | 306,436 | `9262040a79030512decddbb0a72d7ee5e02f03555a025bfe8d8938a9554d9644` |
| `release.json` | 12,823 | `8a6b7c664cb4246be7d80edff3d64aa11a86d32c7c97f6bade366e3aca1d7f68` |
| `SHA256SUMS` | 274 | `70487bfa49b5927ce72f30f3c69ff1c1c61554be9c58224b7b2d8ced965c30bf` |
| `SHA256SUMS.sig` | 314 | `4cbad9dcacdf1c43cef5fb755a5cd2190dfe2c3c68975f720b025931cfc31d63` |
| `allowed_signers` | 130 | `25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b` |

Installed `.conda` SHA-256 is recorded in `release.json`; both
`prepare_inc_fragments.py` and `aggregate_inc_scores.py` are in the installer
`share/incfinder-launcher/tools/`.

## B4 — mandatory input binding

A = `.6` positive 29,477 bp prepared/run; B = `.6` 25,000 bp gate-rejected
prepared/run. Both have three fragments and different input digests.

| Case | Exit | Result |
|---|---:|---|
| A/A | 0 | three results |
| B/B | 0 | three results |
| A/B, no `--compare` | 2 | rejected before output |
| B/A, no `--compare` | 2 | rejected before output |
| A/B, with `--compare` | 2 | rejected |
| B/A, with `--compare` | 2 | rejected |

The source tests additionally cover a removed trusted Run digest, swapped
`features.json` row order, and a correct-shape matrix with no digest. Logs:
`b4/AA.log`, `b4/BB.log`, `b4/AB.log`, `b4/BA.log`, `b4/ABc.log`, `b4/BAc.log`.

## C1 — normal gate rejection is exactly 21 NA

| Case | Exit |
|---|---:|
| B/B all-NA normal rejection | 0 |
| one finite + 20 NaN | 2 |
| `Inf` in the rejection row | 2 |
| A/A normal gate-pass | 0 |

Logs: `c1/partial-c1.log`, `c1/inf-c1.log`; engine tests
`test_gate_rejected_requires_all_21_na` pass.

## A1 — official example two-table check

- Real `.8` official run: `2/2 OK`, exit 0.
- Delete last row from `inc_label_predictions.csv`: exit 1.
- Delete last row from `inc_results.csv`: exit 1.

Logs under `a1/`.

## A2 — Chinese empty-directory run

One Bash, one fresh `work_dir`/prefix/result directory, fixed links, proxy.
Run IDs: official `06fcf4bb-ec6e-40e0-9025-260093f45243`;
weighted and recompute `16c77384-87df-491a-a686-f24040001d27`; recompute
`status=PASS`, `mismatches=[]`. Full command trace and outputs under `a2-zh/`.
The `work_dir` was `/tmp/incfinder-zh-CN.xDETSyDM`; after copying the outputs
the prefix was removed to free root disk.

## A2 — English empty-directory run

One Bash, one fresh `work_dir`/prefix/result directory, fixed links, proxy.
Run IDs: official `a2e774eb-0c41-4586-b28f-553ef5431de3`; weighted and
recompute `c606f969-70d6-45df-9119-14eb5683dbd5`; recompute `status=PASS`,
`mismatches=[]`. Work directory was
`/data/s001/build/incfinder-linux8/tmp/incfinder-en.pF54yUWR`. Full command
trace and outputs under `a2-en/`; exit 0.

Both A2 runs completed the same page sequence: fixed-link download (5 files,
3/3 checks, signature), fresh `conda create` install, `incfinder version`
post9, official example `2/2 OK`, weighted predict, and weighted-recompute
`PASS`.

## Boundaries

The 29,477 bp positive run is the signed linux.6 numerical receipt and was not
rerun. No linux.8 native package; last native launcher is linux.4. Long-sequence
biological accuracy still needs independent labelled evaluation.
