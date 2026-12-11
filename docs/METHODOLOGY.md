# Research methodology

## Design

Triangulate public documents, static analysis of a single pinned repository and controlled offline experiments. Evaluate the MPM presentation layer independently from authorization, order binding, reconciliation and settlement. H1 predicts local serialization and valid checksums are independent of order creation. H2 predicts that a 16-bit identifier cannot uniquely distinguish all intents, even under favourable uniformity. H3 predicts that exact binding to a provider transaction and independent status confirmation improve reconciliation on the labelled fixture set.

## Protocol and case-study methods

Inspect root and template field rules against EMV QRCPS MPM v1.1, §§1.4 and 4.3–4.8. Compare QRIS usage against Bank Indonesia and ASPI public material. Read all first-party files at the pinned Git tree and use source assertions to track audit anchors. Isolate the upstream checksum and identifier derivation for benign unit checks. Never start the reference server. Fixture tags are deliberately incompatible with payment initialization. The QR image round trip uses nonpayment laboratory text. Inert amount-presence fixtures have no merchant account or network routing data.

## Experiment design

- E1 uses labelled structural cases with known expectations, including nested scopes, duplicates, non-ASCII headers and truncation. The parser uses Unicode code-point counts for the bounded fixture domain. It does not implement profile-wide semantics or grapheme normalization.
- E2 checks a standard ASCII CRC vector and compares the pinned isolated function with an independent standard-library UTF-8 byte implementation on nonpayment strings. A verifier-only test detects a fixed fixture alteration.
- E3 estimates the probability that at least two *independent uniform* 16-bit values collide in a group. Run 2,000 replicates each at n=10, 100, 256 and 500, with a fixed seed, and report Wilson 95% intervals. Measure CRC reuse across distinct labels for identical inputs separately. No search is conducted for selected collisions in payment data.
- E4 executes a deterministic, labelled fixture set covering status confirmation, binding, missing notices, repeated event observations, state immutability, posting versus payout, and gross/net matching. The count-based confusion matrix compares a status-only heuristic with a verifier using a trusted in-memory snapshot. Labels and rules define the scenario set. This is a design demonstration, not a representative estimate of payment error rates.
- E5 times the local TLV parser and C-library CRC with 35 warmed, sequential batches of 500 calls per operation and payload size. Use median and p95 across batch means, plus a seeded 2,000-resample percentile bootstrap interval for the median. The interval describes within-run variation. It does not cover hardware, OS or implementation variation.
- E6 performs a nonpayment QR image round trip using independent encoder/decoder libraries and logs version metadata. No merchant QR images are generated or included.

## Pending or inaccessible

Provider sandbox acceptance and integration, certification-grade QRIS profile testing, live acquiring/switching/settlement traces, timing through real rails, production reconciliation and multi-host benchmarks remain pending. No participant system was contacted by the test harness. Checkout order identifiers, callback security and expiration are provider-contract questions.
