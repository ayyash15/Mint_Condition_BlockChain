# Sample data (fictional)

Everything here is made up for demos and tests. No real people, deeds or personal data.

| File | Use in the demo |
|---|---|
| `deed_original.pdf` | Upload and anchor this. |
| `deed_tampered.pdf` | Same deed with one changed figure. Verify it against the original: **MISMATCH**. |
| `folio_extract.pdf` | A second document for the same case (timeline with two events). |

Demo flow: create case -> upload `deed_original.pdf` -> anchor -> verify `deed_original.pdf` (MATCH) -> verify `deed_tampered.pdf` with the document selected (MISMATCH) -> upload `deed_original.pdf` into a second case (duplicate flag) -> generate report + QR.
Regenerate with `python make_samples.py` (needs `reportlab`).
