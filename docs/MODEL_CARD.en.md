# IncFinder 0.5.0rc2 model card

[Provenance guide](../provenance/README.md) · [Data and replay results](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-provenance.1)

IncFinder assigns 21 candidate incompatibility labels per sequenced FASTA/FASTQ record. Training lengths were 200–10,000 bp. Stage 1 gates at 0.5. Rejected records remain in the evaluation denominator and have NA stage-2 probabilities. The default ct selects label thresholds from training out-of-fold predictions. The u05 mode uses 0.5 throughout.

The holdout has 200,095 records in 9,236 plasmid groups disjoint from training. It has already informed version comparisons. One original holdout sequence is identical to four training records. After excluding the holdout row, both F1 scores are unchanged at three decimals in both modes.

For a new external cohort, preregister its source, truth and historical exclusion inventory before scoring. The [external evaluation protocol](../provenance/evaluation/README.md) binds the sealed prediction and frozen thresholds to the row-level truth. The aggregate and per-label results below describe the historical holdout.

<a id="aggregate"></a>

## Overall performance

Each row applies one stage-two threshold **Mode** to the same holdout set. Micro averaging pools true positives, false positives and false negatives across all 21 labels. **Precision (micro)** is the percentage of positive calls that match reference positives. **Recall (micro)** is the percentage of reference positives detected.

**Micro-F1** is the harmonic mean of that pooled precision and recall. **Macro-F1** gives equal weight to the F1 of each of the 21 labels. Both F1 columns use a 0–1 scale. Parentheses give the 95% interval obtained by resampling source plasmid groups. Compare `ct` and `u05` within a column to see the effect of the thresholds.

| Mode | Precision (micro) | Recall (micro) | Micro-F1 (95% CI) | Macro-F1 (95% CI) |
|---|---:|---:|---:|---:|
| ct | 54.87% | 61.21% | 0.579 (0.568–0.589) | 0.445 (0.429–0.460) |
| u05 | 69.83% | 41.54% | 0.521 (0.509–0.532) | 0.351 (0.336–0.367) |

Percentile intervals resample whole plasmid groups 1,000 times with seed 20261123. Both modes detect only 1 of 326 reference-positive Inc18 records. A negative result cannot exclude Inc18. Raw-sequence embeddings vary between platforms. Release repeatability is assessed within the specified build, inputs and environment.

The earlier version-comparison readout reported group-bootstrap intervals of 0.569–0.589 and 0.429–0.461 for ct micro- and macro-F1, and 0.510–0.532 and 0.336–0.366 for u05. The table above reports an independently seeded resampling. The point estimates agree.

<a id="per-label"></a>

## Holdout results by label

Each row is one **Inc** label. **Ref +** counts the holdout records carrying that reference label among all 200,095 records. The next six columns give precision, recall and F1 first for `ct`, then for `u05`. Within each group, precision is the fraction of calls for that label that are reference positives, recall is the fraction of its reference positives detected, and F1 is their harmonic mean. These three metrics use a 0–1 scale. A record can carry several reference labels, so summing **Ref +** across rows can count a record more than once.

| Inc | Ref + | ct precision | ct recall | ct F1 | u05 precision | u05 recall | u05 F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Inc18 | 326 | 0.500 | 0.003 | 0.006 | 0.500 | 0.003 | 0.006 |
| IncC | 1839 | 0.771 | 0.484 | 0.595 | 0.861 | 0.446 | 0.588 |
| IncFIA | 10565 | 0.633 | 0.632 | 0.632 | 0.795 | 0.445 | 0.571 |
| IncFIB | 17969 | 0.574 | 0.814 | 0.673 | 0.636 | 0.712 | 0.672 |
| IncFIC | 5290 | 0.449 | 0.669 | 0.537 | 0.627 | 0.193 | 0.295 |
| IncFII | 12765 | 0.514 | 0.668 | 0.581 | 0.693 | 0.400 | 0.507 |
| IncHI1 | 4035 | 0.535 | 0.598 | 0.565 | 0.711 | 0.282 | 0.404 |
| IncHI2 | 2224 | 0.769 | 0.592 | 0.669 | 0.882 | 0.479 | 0.621 |
| IncI | 1509 | 0.587 | 0.478 | 0.527 | 0.841 | 0.315 | 0.458 |
| IncK | 620 | 0.661 | 0.465 | 0.545 | 0.865 | 0.290 | 0.435 |
| IncL | 217 | 0.699 | 0.502 | 0.584 | 0.873 | 0.318 | 0.466 |
| IncN | 1161 | 0.571 | 0.281 | 0.376 | 0.792 | 0.194 | 0.311 |
| IncP | 1152 | 0.641 | 0.172 | 0.271 | 0.833 | 0.113 | 0.199 |
| IncQ | 813 | 0.241 | 0.157 | 0.190 | 0.893 | 0.092 | 0.167 |
| IncR | 3322 | 0.325 | 0.295 | 0.309 | 0.885 | 0.085 | 0.156 |
| IncU | 2604 | 0.547 | 0.336 | 0.417 | 0.912 | 0.107 | 0.192 |
| IncX1 | 906 | 0.507 | 0.301 | 0.378 | 0.936 | 0.178 | 0.299 |
| IncX3 | 590 | 0.652 | 0.283 | 0.395 | 0.976 | 0.139 | 0.243 |
| IncX_other | 164 | 0.482 | 0.250 | 0.329 | 0.852 | 0.140 | 0.241 |
| IncY | 563 | 0.330 | 0.410 | 0.366 | 0.566 | 0.099 | 0.169 |
| Inc_other | 875 | 0.957 | 0.255 | 0.403 | 0.990 | 0.225 | 0.367 |

The training runs, input identities, RF digests and threshold identities are recorded in [research_index.json](../NT_V3_650M_TSRF_SW/config/research_index.json).

## Counting results from this run

These counts describe the current output. The holdout metrics above retain their original definitions.

- Count original records in `sequence_results.csv` for both modes. Check `length_mode`. In weighted mode `inc_results.csv` in `scoring/` counts fragments.
- A `predicted_label_count` of 0 means a completed decision with no calls. Rejection at Stage 1 counts as complete even though Stage 2 scores are `NA`. Incomplete (`incomplete`) and skipped (`skipped_below_minimum`) records have a call count of `NA`.
- In weighted mode, divide completed records by `record_count` for the completion rate. For the fraction of completed records with calls, use `predicted_records` as the denominator, including zero-call records. Duplicate rows (`duplicates`) already count toward their respective statuses. Report `NA` for a zero denominator.
- An unknown reference label cannot count as a negative. For each label in an independent evaluation, report how many completed records have eligible reference data. Report unknown, incomplete and skipped counts separately. Duplicates do not supply independent evidence.
