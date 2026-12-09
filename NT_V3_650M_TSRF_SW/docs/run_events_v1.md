# Run journal v1

A Run starts with one attempt, its argument snapshot and an append-only SQLite journal. The historical v1 and current v1 projections both use the event timestamps and the original attempt identity.

| Current position | Accepted event or next position | Required evidence and effect |
|---|---|---|
| Empty | `run_created` | Supported entry point and parameter object. Starts `running/arguments`. |
| First checkpoint | `arguments → paths` | Only event sequence 2 can enter this earlier stage. |
| Preflight | Any later preflight stage in `ntv3_tsrf.event_stages` | Checks that do not apply may be skipped. Equal and backward stages fail. |
| Preflight to execution | `assets → staging` | This is the only permitted crossing. |
| Execution | Any later execution stage | Feature input can go directly from staging to classification. No backward or repeated stage entry. |
| Prediction contract | `computation_sealed` once | Records the summary and artifact manifest SHA-256 digests. |
| Result validation | `publication_prepared` | Historical unsealed v1 requires the summary digest. A sealed computation also requires the artifact manifest digest and an explicit report status. |
| Publication | `succeeded`, `publication_completed` or `publication_recovered` | Explicit success requires an available requested result. Completion of a failed/interrupted report projects the corresponding failure. Recovery uses the saved report status. |
| Running | Failure, interruption or cancellation | Preflight failure is valid only before execution, execution failure only during execution/publication. Interruption and cancellation can close any running stage. |
| Terminal | Retention events only | A matching published manifest and attempt are required. Unavailability requires a previously recorded intent for the same artifact and plan. Retention affects file availability without reopening the Run. |

The reader rejects unknown database or event versions. Schema changes must review this table, the table-driven tests and the golden v1 fixtures in `tests/compatibility/`. Perform any future migration on a copy and preserve the original file digest.
