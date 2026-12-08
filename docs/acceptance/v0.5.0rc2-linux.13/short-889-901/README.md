# Short sample 889/901 bp — independent aggregate

This fixture is derived from the signed `.8/post9` weighted sample
`docs/acceptance/v0.5.0rc2-linux.8/a2-zh/weighted`. The probability matrix,
features, prepared fragments and result tables are unchanged. A local
`fragment_run.run_id` (`short-889-901`) was added so the `.13` full-Run
identity check can run; the artifact manifest was resealed for that copy.

- records: `test_frag_000000001` 889 bp, `test_frag_000000002` 901 bp
- fragments: one per record
- independent aggregate: exit 0, `PASS`, `mismatches=[]`
- verification rows: 42 (2 records × 21 classes)
- `run/` holds the sealed short Run; `zh/` and `en/` hold the two independent
  outputs and command logs; `base.log`/`verify.log` are the first checks.

The output shows both the complete-scoring path (889 bp) and the normal
gate-rejection path (901 bp, 21 NA).
