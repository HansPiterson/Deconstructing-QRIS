# Deconstructing QRIS

Payment protocols, transaction processing, and security. Code, data and figures behind the research report published at [lab.zhans.web.id/research/deconstructing-qris-payment-protocols-security](https://lab.zhans.web.id/research/deconstructing-qris-payment-protocols-security).

The study separates three things that a QRIS payment is easy to conflate: a valid merchant-presented payload, an authoritative payment record held by the provider, and the merchant's later accounting (clearing, settlement, payout). It combines public regulation and the EMV merchant-presented specification, a static audit of one pinned JavaScript repository ([HansPiterson/Static-QRIS-To-Dynamic](https://github.com/HansPiterson/Static-QRIS-To-Dynamic) at `7de54d9cde7780be4f79ff24fa9a688a544fa942`) and six offline experiments.

**Report:** [paper/Deconstructing-QRIS.pdf](paper/Deconstructing-QRIS.pdf)

## Results in the frozen run

| Experiment | Result |
| --- | --- |
| E1 TLV structure | Bounded parser agreed with all 13 labelled fixtures |
| E2 Checksum | CRC-16/CCITT-FALSE gives `29B1` for `123456789`. The pinned helper (UTF-16 code units) disagrees with CRC over UTF-8 bytes on `café` and `LAB-😀` |
| E3 16-bit collisions | At 256 uniform IDs: 42.20% of 2,000 groups had a repeat (Wilson 95% CI 40.05–44.38%), exact model 39.27% |
| E4 Reconciliation | Notice-only rule: 6 of 14 correct (7 false receipts, 1 missed). Bound provider record: 14 of 14 on the constructed set |
| E5 Local timing | TLV parse 2.015 to 101.256 µs per call, CRC 0.176 to 1.725 µs, 10 to 480 bytes, one Windows host |
| E6 QR round trip | Two nonpayment strings round-tripped with qrcode 8.2 and ZXing-C++ 3.2.2 |

The reconciliation scores describe 14 deliberately constructed scenarios against a trusted snapshot. They are not an estimate of real-world error rates.

## Layout

```
experiments.py        offline harness: E1 to E6 plus the static source checks
test_experiments.py   seven regression tests
figures.py            regenerates the 14 figures from data/
data/                 frozen outputs (fixtures, 8,000 collision trials, 280 timing batches, receipts, ledger trace, summary.json)
figures/              figures as PDF, SVG and 360 dpi PNG
docs/                 methodology, source audit, literature review, evidence register, references, research log
paper/                report PDF, manuscript and report text, IEEEtran source, report builder
logs/                 console output of the frozen run and the tests
```

## Reproduce

Python 3.12 or newer, Git and Node.

```text
git clone --no-checkout https://github.com/HansPiterson/Static-QRIS-To-Dynamic.git ../qris-reference
python -m pip install -r requirements.txt
python -B -m unittest -v
python -B experiments.py --repo ../qris-reference --output rerun-data
python -B figures.py
```

The fixture, collision, reconciliation and checksum results should match `data/` exactly. Timings depend on the machine. To rebuild the PDF: `python paper/build/build_report.py . paper/build/fonts /tmp/report.html`, then `npm install --prefix paper/build` and `node paper/build/print.mjs /tmp/report.html paper/Deconstructing-QRIS.pdf` (needs Chrome).

## Scope and safety

All inputs are inert laboratory strings. No payment, provider endpoint, credential or merchant identifier is used or stored, and the reference application is never started. Only two pure helpers from the pinned repository (`calculateCRC`, `getOrderIdFromQris`) are evaluated with Node. Provider sandbox acceptance, QRIS certification-grade profile testing, settlement traces and multi-host timing remain pending.

## License

Code: MIT. Fonts in `paper/build/fonts` (STIX Two Text, IBM Plex Mono) are under the SIL Open Font License.
