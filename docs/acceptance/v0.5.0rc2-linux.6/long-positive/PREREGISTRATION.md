# Positive long-sequence pre-registration

Recorded on 2026-12-07 (Asia/Shanghai) before the `.6` positive run.

## Selection rule

From the frozen holdout metadata (`holdout_metadata_source.tsv`), take complete
plasmids with `original_length_bp >= 25,000` and at least one positive non-
`No_Inc` label in `holdout_label_source.npy`; choose the shortest; break ties by
`plasmid_id` ascending. The rule does not use any `.6` prediction.

## Selected sample

- Accession: `CP178569.1` (Klebsiella pneumoniae strain KP09 plasmid pKP09-5)
- Length: 29,477 bp (three fragments: 10,000 + 10,000 + 9,477)
- Independent label: IncR, from the frozen holdout fragment labels
- Sequence source: NCBI nuccore `CP178569.1`, downloaded with E-utilities
- File: `CP178569.1.fasta`
- SHA-256: `6f7ac49d1e643c2871253a3285e2b3a812b3db44c9564f24d3013117e9c04a07`

The earlier synthetic 25,000 bp QC input (`../long-sequence/`) is retained as
gate-rejection branch evidence; it is not replaced by this sample.
