# QC long sequence (25,000 bp)

This fixture is a **software quality-control input**, not a biological accuracy
benchmark. It exercises three contiguous fragments and the weighted aggregation
on the signed `v0.5.0rc2-linux.6` Conda package.

## Construction

The two sequences in `NT_V3_650M_TSRF_SW/examples/sample.fasta` (889 bp and
901 bp) are concatenated in that order into a 1,790 bp unit, repeated until at
least 25,000 bp, and truncated to exactly 25,000 bp. The record ID is
`qc_long_25000`.

- File: `qc_long_25000.fasta`
- Length: 25,000 bp
- SHA-256: `f436f388130739b92dade565641f582bedf114b10b253bfd668ff009f7d0f1cc`
- Expected fragments: `1–10000`, `10001–20000`, `20001–25000`
- Expected weights: `0.4`, `0.4`, `0.2`

The construction is fixed before the GX2 run. If the whole-record Stage 1 is
below `0.5`, the run is recorded as a gate rejection; the 21-class numeric
acceptance remains pending. The sequence is not replaced to obtain a pass.

## Reproduction

```bash
python3 - <<'PY'
from pathlib import Path
sample = Path("NT_V3_650M_TSRF_SW/examples/sample.fasta").read_text(encoding="ascii").splitlines()
sequences, current = [], []
for line in sample:
    if line.startswith(">"):
        if current:
            sequences.append("".join(current)); current = []
    else:
        current.append(line.strip())
if current:
    sequences.append("".join(current))
unit = sequences[0] + sequences[1]
sequence = (unit * ((25000 // len(unit)) + 1))[:25000]
Path("qc_long_25000.fasta").write_text(">qc_long_25000\n" + sequence + "\n", encoding="ascii")
PY
sha256sum qc_long_25000.fasta
```
