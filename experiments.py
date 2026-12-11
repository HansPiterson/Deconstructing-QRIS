"""Offline QRIS research experiments. All inputs are intentionally nonpayment."""
import argparse
from binascii import crc_hqx
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import expm1, log1p, sqrt
import os
from pathlib import Path
import platform
import random
import re
from statistics import median, quantiles
import subprocess
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
PIN = "7de54d9cde7780be4f79ff24fa9a688a544fa942"
SEED = 421912
CASES = [
    ("primitive", "9003LAB", True),
    ("static_shape", "9003LAB9101S", True),
    ("dynamic_shape", "9003LAB9101D9203125", True),
    ("nested", "94079003LAB", True),
    ("unicode_value", "9001é", True),
    ("truncated_value", "9004LAB", False),
    ("truncated_header", "90", False),
    ("nondigit_length", "90ABLAB", False),
    ("zero_length", "9000", False),
    ("duplicate_root", "9001X9001Y", False),
    ("duplicate_nested", "94109001X9001Y", False),
    ("non_ascii_header", "９001X", False),
    ("empty", "", False),
]
# ground truth: order, amount, currency, merchant, transaction and state live in a trusted snapshot.
EXPECTED = ("LAB-ORDER", 125, "SIM", "LAB-MERCHANT", "LAB-TXN")
SCENARIOS = [
    # name, notice, payment record mode, expected verified receipt
    ("confirm", True, "paid", True),
    ("duplicate_observation", True, "paid", True),
    ("late_pending_observation", True, "paid", True),
    ("lost_notice", False, "paid", True),
    ("missing_record", True, "missing", False),
    ("amount_mismatch", True, "amount", False),
    ("currency_mismatch", True, "currency", False),
    ("merchant_mismatch", True, "merchant", False),
    ("transaction_mismatch", True, "transaction", False),
    ("order_mismatch", True, "order", False),
    ("pending", False, "pending", False),
    ("expired", False, "expired", False),
    ("declined", False, "declined", False),
    ("reversed", True, "reversed", False),
]


def parse_tlv(payload, level=0):
    if not payload or len(payload) > 1024 or level > 3:
        raise ValueError("fixture size/depth")
    result = {}
    cursor = 0
    while cursor < len(payload):
        header = payload[cursor:cursor + 4]
        if re.fullmatch(r"[0-9]{4}", header) is None:
            raise ValueError("bad header")
        tag = header[:2]
        size = int(header[2:])
        end = cursor + 4 + size
        if not size or end > len(payload) or tag in result:
            raise ValueError("zero, truncated or duplicate")
        value = payload[cursor + 4:end]
        result[tag] = parse_tlv(value, level + 1) if tag == "94" else value
        cursor = end
    return result


def checksum(data):
    return crc_hqx(data, 0xffff)


def verify_frame(frame):
    data, sep, hex_value = frame.rpartition(b"|")
    return (bool(sep) and re.fullmatch(rb"[0-9A-F]{4}", hex_value) is not None
            and int(hex_value, 16) == checksum(data))


def probability(n, space=65536):
    if n > space:
        return 1.0
    return -expm1(sum(log1p(-i / space) for i in range(n)))


def wilson(hits, trials):
    p = hits / trials
    z = 1.95996398454
    center = (p + z * z / (2 * trials)) / (1 + z * z / trials)
    radius = z * sqrt(p * (1 - p) / trials + z * z / (4 * trials**2)) / (1 + z * z / trials)
    return max(0, center - radius), min(1, center + radius)


def reconcile(record):
    return record is not None and record[:5] == EXPECTED and record[5] == "paid"


def record_for(mode):
    changes = {"order": (0, "LAB-OTHER"), "amount": (1, 126), "currency": (2, "TST"),
               "merchant": (3, "LAB-OTHER"), "transaction": (4, "LAB-OTHER")}
    if mode == "missing":
        return None
    record = list(EXPECTED) + ["paid"]
    if mode in changes:
        position, value = changes[mode]
        record[position] = value
    elif mode != "paid":
        record[5] = mode
    return tuple(record)


def ledger_trace():
    orders = {"LAB-ORDER": "created"}
    entries = {}
    trace = []
    for stage in ("presented", "authorized", "paid", "paid", "pending", "cleared", "settled", "disbursed"):
        previous = orders["LAB-ORDER"]
        valid = {"created": "presented", "presented": "authorized", "authorized": "paid",
                 "paid": "cleared", "cleared": "settled", "settled": "disbursed"}
        applied = valid.get(previous) == stage
        if applied:
            orders["LAB-ORDER"] = stage
            if stage == "paid":
                entries["provider_receivable"] = 125
            if stage == "settled":
                entries["interparty_settled"] = 125
            if stage == "disbursed":
                entries["merchant_net"] = 123
                entries["fee"] = 2
        trace.append({"requested": stage, "prior": previous, "result": orders["LAB-ORDER"],
                      "applied": applied, **entries})
    return trace


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def upstream(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], encoding="utf-8")

    def source(path):
        return git("show", f"{PIN}:{path}")

    def function(source_code, name):
        match = re.search(r"^function " + name + r"\(.*?\n}", source_code, re.M | re.S)
        if match is None:
            raise ValueError(f"Missing pinned function {name}")
        return match.group()

    server = source("app.js")
    browser = source("public/script.js")
    html = source("public/index.html")
    manifest = json.loads(source("package.json"))
    lock = json.loads(source("package-lock.json"))
    vectors = ["123456789", "synthetic-lab", "café", "LAB-😀"]
    # Only these pure helpers are evaluated. No app modules, dependencies or routes are loaded.
    js = "\n".join([function(server, "calculateCRC"), function(browser, "getOrderIdFromQris"),
                    f"const v = {json.dumps(vectors)};",
                    "console.log(JSON.stringify(v.map(t => [calculateCRC(t), getOrderIdFromQris('LAB' + calculateCRC(t))])));"])
    observed = json.loads(subprocess.check_output(["node", "-e", js], encoding="utf-8"))
    checks = [
        ("prefix_only_mode_search", "qris.replace(/^01" in server),
        ("unscoped_currency_search", "const tag53Regex = /(53" in server),
        ("unscoped_amount_removal", "qris.replace(/54" in server),
        ("unsigned_crc_over_code_units", "charCodeAt(i)" in server),
        ("numeric_coercion", "parseInt(nominal, 10)" in server),
        ("memory_status", "const paymentStatusMap = {}" in server),
        ("shared_broadcast", "io.emit('payment_status'" in server),
        ("browser_identifier_from_suffix", "qris.slice(-4)" in browser),
        ("client_plain_text_render", "qrisString.textContent = data.qris" in browser),
        ("socket_client_loaded", "/socket.io/socket.io.js" in html),
    ]
    assert all(found for _, found in checks)
    files = git("ls-tree", "-r", "--name-only", PIN).splitlines()
    installed = {}
    for name, declared in manifest["dependencies"].items():
        path = f"node_modules/{name}/package.json"
        vendored = json.loads(source(path))
        installed[name] = {"manifest": declared, "lock": lock["packages"][f"node_modules/{name}"]["version"],
                           "vendored": vendored["version"]}
    vectors = [{"text": name, "upstream": a, "suffix": b, "utf8_reference": f"{checksum(name.encode()):04X}",
                "agreement": a == f"{checksum(name.encode()):04X}"} for name, (a, b) in zip(vectors, observed)]
    assert [row["agreement"] for row in vectors] == [True, True, False, False]
    return {"commit": git("rev-parse", PIN).strip(), "node": subprocess.check_output(["node", "--version"], encoding="utf-8").strip(),
            "tree_files": len(files), "vendor_files": sum(p.startswith("node_modules/") for p in files),
            "lock_packages_including_root": len(lock["packages"]), "dependencies": installed,
            "source_checks": dict(checks), "vectors": vectors,
            "first_party_blob_ids": {p: git("rev-parse", f"{PIN}:{p}").strip() for p in files if not p.startswith("node_modules/")}}


def benchmark():
    raw, statistics = [], []
    bootstrap = random.Random(SEED + 1)
    for count in (1, 4, 16, 48):
        payload = "".join(f"{tag:02}06LABVAL" for tag in range(count))
        data = payload.encode()
        for name, operation, value in (("tlv", parse_tlv, payload), ("crc", checksum, data)):
            for _ in range(500):
                operation(value)
            samples = []
            for repeat in range(35):
                start = perf_counter_ns()
                for _ in range(500):
                    operation(value)
                samples.append((perf_counter_ns() - start) / 500)
                raw.append({"operation": name, "bytes": len(data), "batch": repeat, "ns_per_call": samples[-1]})
            boot = sorted(median(bootstrap.choices(samples, k=len(samples))) for _ in range(2000))
            statistics.append({"operation": name, "bytes": len(data), "median_ns": median(samples),
                               "p95_ns": quantiles(samples, n=100, method="inclusive")[94],
                               "median_ci_low_ns": boot[50], "median_ci_high_ns": boot[1949]})
    return raw, statistics


def qr_roundtrip():
    from importlib.metadata import version
    try:
        import qrcode
        import zxingcpp
    except ImportError as exc:
        return {"state": "pending", "reason": str(exc)}
    rows = []
    for value in ("LAB-NONPAYMENT-001", "LAB-NONPAYMENT-" + "A"*140):
        image = qrcode.make(value).get_image().convert("RGB")
        scanned = zxingcpp.read_barcode(image)
        rows.append({"characters": len(value), "pixels": image.width,
                     "round_trip": bool(scanned and scanned.text == value)})
    assert all(row["round_trip"] for row in rows)
    return {"state": "complete", "qrcode": version("qrcode"), "zxing_cpp": version("zxing-cpp"), "cases": rows}


def run(output, repo):
    output.mkdir(parents=True, exist_ok=True)
    fixtures = []
    for name, signal, expected in CASES:
        try:
            fields = parse_tlv(signal)
            accepted = True
        except ValueError:
            fields, accepted = {}, False
        assert expected == accepted, name
        fixtures.append({"case": name, "fixture": signal, "expected": expected, "accepted": accepted,
                         "amount_present_in_lab_schema": "92" in fields, "root_fields": len(fields)})
    write_csv(output / "tlv_fixtures.csv", fixtures)
    assert verify_frame(b"123456789|29B1") and not verify_frame(b"123456788|29B1")
    rng = random.Random(SEED)
    collisions, draws = [], []
    for n in (10, 100, 256, 500):
        for draw in range(2000):
            values = [rng.getrandbits(16) for _ in range(n)]
            draws.append({"n": n, "replicate": draw, "collision": int(len(set(values)) < n)})
        hits = sum(row["collision"] for row in draws[-2000:])
        low, high = wilson(hits, 2000)
        collisions.append({"n": n, "trials": 2000, "hits": hits, "estimate": hits/2000,
                           "ci_low": low, "ci_high": high, "theory": probability(n)})
    write_csv(output / "collision_trials.csv", draws)
    write_csv(output / "collision_summary.csv", collisions)
    receipts = [{"case": name, "status_only": notice, "verified": reconcile(record_for(mode)),
                 "record_mode": mode, "label": expected} for name, notice, mode, expected in SCENARIOS]
    write_csv(output / "reconciliation.csv", receipts)
    confusion = {}
    for key in ("status_only", "verified"):
        confusion[key] = {group: sum(row[key] == pred and row["label"] == label for row in receipts)
                          for group, pred, label in (("TP", True, True), ("TN", False, False),
                                                     ("FP", True, False), ("FN", False, True))}
        confusion[key]["accuracy"] = (confusion[key]["TP"]+confusion[key]["TN"]) / len(receipts)
    ledger = ledger_trace()
    (output / "ledger_trace.json").write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    raw, timings = benchmark()
    write_csv(output / "benchmark_batches.csv", raw)
    write_csv(output / "benchmark_summary.csv", timings)
    summary = {"utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
               "platform": platform.platform(), "processor": platform.processor(), "logical_cores": os.cpu_count(),
               "seed": SEED, "fixtures": len(fixtures), "fixture_agreement": sum(r["expected"] == r["accepted"] for r in fixtures),
               "fixed_crc_vector": "29B1", "identical_lab_input_unique_crc_count": len({checksum(b"immutable lab input") for _ in range(100)}),
               "collisions": collisions, "reconciliation": confusion, "reconciliation_n": len(receipts),
               "benchmarks": timings, "qr_roundtrip": qr_roundtrip(), "upstream": upstream(repo),
               "pending": ["provider sandbox acceptance", "QRIS certification", "provider trace and settlement observation",
                           "upstream HTTP or socket integration execution", "multi-host benchmark"],
               "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest()}
    (output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "data")
    args = parser.parse_args()
    run(args.output, args.repo)
