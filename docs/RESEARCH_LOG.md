# Research log

## 2026-12-12 — Source acquisition and review design

- Fetched the public repository without a checkout and pinned commit `7de54d9cde7780be4f79ff24fa9a688a544fa942` (2026-01-12, +07:00). Read the complete first-party server, client, HTML and README, plus manifest and lock metadata. Kept merchant data out of the research package.
- Screened primary regulation, standard catalog and text, ASPI guidance, BIS definitions, provider references and academic studies. Recorded source scope and documentary gaps in the evidence register.
- Defined an offline experiment plan before generating outcomes. The source server and provider endpoints were outside the experiment harness.

## 2026-12-12 — Frozen run and publication build

- Seven automated tests passed. The final data snapshot contains 13 labelled TLV fixtures, four isolated upstream checksum comparisons, two benign QR round trips, 8,000 uniform collision trials, 14 reconciliation scenarios, a ledger trace and 280 benchmark batches. The run log carries the script hash, seed and dependency versions.
- At 256 independent uniform 16-bit draws, the simulated collision rate was 42.20% and the mathematical model gave 39.27%. Investigated the discrepancy through pointwise uncertainty. The case study's checksum differed from the UTF-8 reference on both non-ASCII probes. The reconciliation demonstration yielded 6/14 correct decisions with the notice-only rule and 14/14 with verified binding.
- Built both Word and PDF documents from shared text, plus the IEEEtran source. Compiled the six-page IEEEtran proof. The compiler reported underfull lines in some narrow columns and no fatal errors.
- Generated all 42 figure exports. Rendered the Word documents in Microsoft Word because bundled LibreOffice was unavailable for this Windows runtime. Rendered and checked the delivered PDFs with PDFium, including the equations, citations and exhibit boundaries. The quality check verifies body text, figure captions, table counts and document links.
- Authorized provider testing and internal participant records were unavailable. National QRIS profile conformance, upstream network integration behavior, real settlement traces, deep dependency security review and multi-host timing remain pending.

## 2026-12-12 — Regulatory context update

- Checked Bank Indonesia's official publication and attached regulation for PBI No. 10 of 2025. Article 181 confirms the conditional continuation of existing standards. Article 186 states the effective date of 31 March 2026.
- Added one regulatory-context paragraph to each document and appended reference [17] to preserve the existing citation numbers. Verified that the datasets, figures, experiment outputs and technical audit files match the previous package byte for byte.
- Rebuilt all document formats, compiled the revised IEEEtran source and reviewed the PDF and Word renderings. Verified 17 source links and the PBI citation across both documents, BibTeX and the evidence register.

## 2026-12-12 — Publication tidy

- Restyled the 14 figures (STIX Two Text, muted blue palette, roomier single-row diagrams) from the same frozen data. No values changed.
- Rebuilt the report as one PDF: manuscript, technical report as Appendix A, reproducibility as Appendix B, plus per-scenario reconciliation, ledger trace and fixture tables taken from data/.
- Independent re-run on a Linux host (Python 3.13, Node) against the pinned commit: seven tests passed, and the TLV fixtures, collision counts, reconciliation decisions and checksum vectors were identical to data/. Timings were not compared.
