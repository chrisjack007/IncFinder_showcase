# `v0.5.0rc2-linux.13` acceptance receipt

Tag `v0.5.0rc2-linux.13`, engine `0.5.0rc2.post14`, frozen models `0.5.0rc2`.

## B2 — full-Run sign-off

| Case | Exit | Output |
|---|---:|---|
| original mixed input | 0 | created |
| fragment scored class `NaN` | 1 | not created |
| fragment `weight=NaN` / `stage1=NaN` | 1 | not created |
| missing/extra/duplicate fragment row | 2 | not created |
| `fragment_run.run_id` wrong | 2 | not created |
| `counts` deleted | 2 | not created |
| `predicted_records` wrong | 2 | not created |
| output SHA-256 wrong | 2 | not created |
| Stage 1 `0.49999995` + `gate_pass=1` | 1 | not created |
| support threshold sides | 1 | not created |

Logs: `b2/stage1-fragment-aggregation.log`,
`b2/identity-fragment-support.log`, `b2/fields-order-package.log`,
`b2/threshold-boundary.log`.

## A1 / B4 / C1

A1 dtype evidence is `.12/post13` `a1/classification-dtype.log`; B4 identity and
C1 gate evidence are unchanged from `.10` and copied under `b4/`, `c1/`.

## Docs

`.6` steps use the real `post14` bundle root, repository root, fresh `OUT`, and
a max-error command that prints `no finite support scores` for all-NA tables.
Short sample (889/901 bp) and long examples (29,477/25,000 bp) are listed
separately.

## Short sample 889/901\n\n`short-889-901/` records the two-record short run (889 bp, 901 bp), both language command logs (`zh/`, `en/`), exit 0, and 42/42 verification rows. The fixture is derived from the signed `.8` weighted sample; only a local `run_id` and resealed manifest were added.\n\n## Boundaries

GPU path: `.7` 29,477 bp default-GPU Run `a0703915-9d94-4b35-b762-461986f8c0ca`
and `.6` V100 record. CPU official A2: `.8/post9`. `.6` A2 remains historical.
29,477 bp is not rerun. linux.12 immutable; no linux.13 native package; last
native is linux.4.

