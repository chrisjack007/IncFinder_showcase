# `v0.5.0rc2-linux.7` acceptance receipt

Tag `v0.5.0rc2-linux.7`, engine `0.5.0rc2.post8`, frozen models `0.5.0rc2`.
Conda-only release; no linux.7 native package. Tag commit/tree:
`2106f17cf4d5abc2ca5b51587f1e8df82f47221e` /
`48b5b038e928e97592f973b9bbc47b0babb29f9c` (recorded in `release.json`).

## Package identity

| Asset | Size | SHA-256 |
|---|---:|---|
| `incfinder-0.5.0rc2.post8-conda-linux-64.tar.gz` | 304,708 | `67566088759db8dbd0342c9b504b842eee07bdf0a14f45ba87253afd3c08b483` |
| `release.json` | 12,823 | `e880c296b0cf61f9e772b45e2fa5d028a42645ecb6aa68063580b34ed1be925d` |
| `SHA256SUMS` | 274 | `1b6fd3e9e5c3e6d8d6c3d1584c9d2521d389067909f698704128e63007e55358` |
| `SHA256SUMS.sig` | 314 | `4f0b832ccd022e7ceea57d1620b82ab30f93c4458c2b6e2fa108067b07d79703` |
| `allowed_signers` | 130 | `25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b` |

The installer contains `dist/channel/noarch/incfinder-0.5.0rc2.post8-py_0.conda`
(SHA-256 `0760b5ddee93cd43452404a78a858239cb6bfa68953109a1562d528e3f2478c8`)
and `share/incfinder-launcher/tools/{prepare_inc_fragments,aggregate_inc_scores}.py`.
Both tools were invoked with the installed `env-post8` Python; `--help` exits 0.

## Runs

| Check | Result |
|---|---|
| Official example, CPU | Run `e7db7d67-c9c0-4afb-a00f-a4e270120410`; inline check against packaged Linux `ct` arrays: **2/2 OK** |
| Positive `CP178569.1`, 29,477 bp, IncR, default GPU | Run `a0703915-9d94-4b35-b762-461986f8c0ca`; Stage 1 `0.90231082554640318`, gate `1`, ratio `1`, 21 finite, IncR |
| Positive recompute | `PASS`, `mismatches: []` |
| Official sample weighted, CPU | Run `15e75efb-bcef-4f43-a165-a6deb353c9bd`; `weighted-recompute`: `PASS`, `mismatches: []` |
| No usable GPU with `--device cuda` | exit `2`, message names explicit `--device cpu` |
| All-short weighted input | exit `0`, `SKIPPED_NO_PREDICTABLE_FRAGMENTS`, no output Run |

The positive sequence SHA-256 is
`6f7ac49d1e643c2871253a3285e2b3a812b3db44c9564f24d3013117e9c04a07`.
The `.6` synthetic 25 kb gate-rejection remains at
`../v0.5.0rc2-linux.6/long-sequence/` as branch evidence; it is not the
acceptance sample.

## Engine tests

The `distribution.yml` run on the `.7` tag commit passed `linux`,
`engine-tests` (397 tests) and `IncFinder_Test Linux premerge`, including
all-short CLI/API, three-state fragment failure, duplicate backfill, nine
fragment/one failure, FASTA/table order, cross-pair rejection, rules metadata
and the independent weighted-script tests.

## Boundaries

The full GX2 six-grid and the bilingual `.7` tutorial rerun were not completed
before this receipt; the `.7` official example (CPU), positive GPU weighted,
no-GPU rejection and all-short API were run. The `.6` bilingual two-prefix
tutorial receipt remains at `../v0.5.0rc2-linux.6/`. Long-sequence biological
accuracy still needs independent labelled evaluation.
