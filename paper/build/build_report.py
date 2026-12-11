"""Build the tidied Deconstructing QRIS report (HTML for Chrome print) from the frozen package.

Usage: python paper/build/build_report.py . FONT_DIR paper/build/report.html  (then: node paper/build/print.mjs ABS_HTML paper/Deconstructing-QRIS.pdf)
Text comes from manuscript.txt and report.txt, numbers from data/, figures from figures/*.svg.
"""
import csv
import json
import re
import sys
from html import escape
from pathlib import Path

PKG, FONTS, OUT = (Path(a) for a in sys.argv[1:4])
DATA = json.loads((PKG / "data/summary.json").read_text(encoding="utf-8"))
REFS = json.loads((PKG / "docs/references.json").read_text(encoding="utf-8"))
LEDGER = json.loads((PKG / "data/ledger_trace.json").read_text(encoding="utf-8"))
RECON = list(csv.DictReader((PKG / "data/reconciliation.csv").open(encoding="utf-8")))
FIXTURES = list(csv.DictReader((PKG / "data/tlv_fixtures.csv").open(encoding="utf-8")))
CAPTIONS = [l[l.index(". ", 6) + 2:] for l in (PKG / "docs/FIGURE_CAPTIONS.md").read_text(encoding="utf-8").splitlines() if l.startswith("- Fig.")]
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


def variables():
    g = next(r for r in DATA["collisions"] if r["n"] == 256)
    bench = {op: [r for r in DATA["benchmarks"] if r["operation"] == op] for op in ("tlv", "crc")}
    rc = DATA["reconciliation"]
    qr = DATA["qr_roundtrip"]
    v = {
        "PIN": DATA["upstream"]["commit"], "TLV_N": DATA["fixtures"], "RECON_N": DATA["reconciliation_n"],
        "VERIFIED_HITS": rc["verified"]["TP"] + rc["verified"]["TN"],
        "NOTICE_HITS": rc["status_only"]["TP"] + rc["status_only"]["TN"],
        "PYTHON": DATA["python"], "NODE": DATA["upstream"]["node"],
        "BUILD": DATA["platform"].split("-")[2].split(".")[-1],
        "ROUNDTRIP": f"Both nonpayment QR images round-tripped exactly using qrcode {qr['qrcode']} and ZXing-C++ {qr['zxing_cpp']}.",
        "THEORY": f"{g['theory']:.2%}", "COLLISION": f"{g['estimate']:.2%}",
        "COLLISION_CI": f"{g['ci_low']:.2%}–{g['ci_high']:.2%}",
    }
    for op in bench:
        v[f"{op.upper()}_FIRST"] = f"{bench[op][0]['median_ns'] / 1000:.3f}"
        v[f"{op.upper()}_LAST"] = f"{bench[op][-1]['median_ns'] / 1000:.3f}"
    return v


VARS = variables()
table_no = 0
shown_figures = set()
shown_tables = set()


def pct(x):
    return f"{x:.2%}"


def tables(key):
    if key == "tags":
        return "Selected EMV MPM objects [5], [6].", ("ID", "Object", "Role"), [
            ("00 / 01", "Format / initiation", "Format version and optional initiation method. 11 denotes a reusable code and 12 a code newly generated for each transaction."),
            ("02–25 / 26–51", "Merchant accounts", "Primitive assignments or payment-system-specific templates. Template child 00 denotes its namespace."),
            ("52 / 53 / 54", "Category / currency / amount", "Category and ISO 4217 numeric currency. Amount uses a decimal string when present."),
            ("58 / 59 / 60", "Country / name / city", "Merchant location and display attributes."),
            ("62 / 63", "Additional data / CRC", "Template for contextual references. Terminal label is child 07 of 62. CRC is the final object."),
        ], "wide"
    if key == "vectors":
        return "Checksums from the pinned source helper and an independent UTF-8 reference, on inert inputs.", ("Inert input", "Pinned helper", "UTF-8 reference", "Agreement"), [
            (r["text"].replace("😀", "U+1F600"), r["upstream"], r["utf8_reference"], "Yes" if r["agreement"] else "No")
            for r in DATA["upstream"]["vectors"]], "num"
    if key == "collisions":
        return "Uniform-model collision experiment, 2,000 simulated groups per size.", ("Group size n", "Collisions", "Simulated", "Wilson 95% CI", "Exact model"), [
            (str(r["n"]), f"{r['hits']:,}", pct(r["estimate"]), f"{pct(r['ci_low'])} – {pct(r['ci_high'])}", pct(r["theory"]))
            for r in DATA["collisions"]], "num"
    if key == "deps":
        return "Direct dependencies at the pinned commit.", ("Package", "Manifest range", "Lock version", "Vendored version"), [
            (n, r["manifest"], r["lock"], r["vendored"]) for n, r in DATA["upstream"]["dependencies"].items()], "num"
    if key == "timing":
        return "Local timing in µs per call (median of 35 batch means, 500 calls each).", ("Operation", "Bytes", "Median", "p95", "Bootstrap 95% CI"), [
            (r["operation"].upper(), str(r["bytes"]), f"{r['median_ns'] / 1000:.3f}", f"{r['p95_ns'] / 1000:.3f}",
             f"{r['median_ci_low_ns'] / 1000:.3f} – {r['median_ci_high_ns'] / 1000:.3f}") for r in DATA["benchmarks"]], "num"
    if key == "recon":
        return "Receipt classification on 14 constructed scenarios.", ("Rule", "TP", "TN", "FP", "FN", "Accuracy"), [
            ({"status_only": "Notice only", "verified": "Bound provider record"}[k], *(str(r[n]) for n in ("TP", "TN", "FP", "FN")), pct(r["accuracy"]))
            for k, r in DATA["reconciliation"].items()], "num"
    if key == "scenarios":
        yn = lambda s: "receipt" if s == "True" else "no receipt"
        return "Per-scenario decisions (data/reconciliation.csv). Shaded rows are errors of the notice-only rule.", ("Scenario", "Provider record", "Correct label", "Notice only", "Bound record"), [
            (r["case"].replace("_", " "), r["record_mode"], yn(r["label"]), yn(r["status_only"]), yn(r["verified"])) for r in RECON], "recon"
    if key == "ledger":
        return "Ordered ledger trace for one synthetic order (data/ledger_trace.json). Values are abstract units.", ("Step", "Requested", "Prior state", "Result", "Applied", "Entries after step"), [
            (str(i + 1), r["requested"], r["prior"], r["result"], "yes" if r["applied"] else "no (rejected)",
             ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in r.items() if k not in ("requested", "prior", "result", "applied")) or "–")
            for i, r in enumerate(LEDGER)], "ledger"
    if key == "fixtures":
        return "Labelled TLV fixtures (data/tlv_fixtures.csv). Tag 94 is the only template in the laboratory schema.", ("Case", "Fixture", "Expected", "Parser", "Amount tag 92"), [
            (r["case"].replace("_", " "), r["fixture"] or "(empty)", "accept" if r["expected"] == "True" else "reject",
             "accept" if r["accepted"] == "True" else "reject", "present" if r["amount_present_in_lab_schema"] == "True" else "–")
            for r in FIXTURES], "fix"
    raise KeyError(key)


def cite(text):
    text = escape(text, quote=False)
    text = re.sub(r"\[(\d+)\]", r'<span class="cite">[\1]</span>', text)
    text = re.sub(r"(Figs?\.\s[\d,–\sand]+\d)", r'<span class="xref">\1</span>', text)
    text = text.replace("µs", "µs")
    return text


def figure(n):
    shown_figures.add(n)
    svg = (PKG / "figures" / f"fig{n:02}.svg").read_text(encoding="utf-8")
    svg = svg[svg.index("<svg"):]
    svg = re.sub(r'width="[\d.]+pt" height="[\d.]+pt"', 'preserveAspectRatio="xMidYMid meet"', svg, count=1)
    svg = re.sub(r"<metadata>.*?</metadata>", "", svg, flags=re.S)
    return f'<figure class="fig" id="fig{n}">{svg}<figcaption><b>Figure {n}.</b> {cite(CAPTIONS[n - 1])}</figcaption></figure>'


def table(key):
    global table_no
    table_no += 1
    shown_tables.add(key)
    cap, head, rows, cls = tables(key)
    hi = []
    if key == "scenarios":
        hi = [i for i, r in enumerate(RECON) if r["status_only"] != r["label"]]
    body = "".join(
        f'<tr{" class=hl" if i in hi else ""}>' + "".join(f"<td>{escape(c)}</td>" for c in r) + "</tr>" for i, r in enumerate(rows))
    return (f'<div class="tbl {cls}"><div class="tcap"><b>Table {ROMAN[table_no - 1]}.</b> {cite(cap)}</div>'
            f'<table><thead><tr>{"".join(f"<th>{escape(h)}</th>" for h in head)}</tr></thead><tbody>{body}</tbody></table></div>')


EQUATION = """<div class="eq"><math display="block"><mrow><mi>P</mi><mo>(</mo><mtext>collision</mtext><mo>)</mo><mo>=</mo><mn>1</mn><mo>−</mo>
<munderover><mo>∏</mo><mrow><mi>i</mi><mo>=</mo><mn>0</mn></mrow><mrow><mi>n</mi><mo>−</mo><mn>1</mn></mrow></munderover>
<mrow><mo>(</mo><mn>1</mn><mo>−</mo><mfrac><mi>i</mi><mi>M</mi></mfrac><mo>)</mo></mrow></mrow></math><span class="eqn">(1)</span></div>"""


def render(stem, section_prefix=None, skip_figs=False):
    text = (PKG / "paper" / f"{stem}.txt").read_text(encoding="utf-8")
    text = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: str(VARS[m[1]]), text)
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("# ") or line.startswith("@subtitle") or line.startswith("@label") or line == "@references":
            continue
        if line.startswith("## "):
            h = line[3:]
            if h.startswith("Appendix"):
                break
            if section_prefix:
                m = re.match(r"(\d+)\.\s+(.*)", h)
                h = f"{section_prefix}.{m[1]} {m[2]}" if m else h
                out.append(f'<h3 id="{slug(h)}">{escape(h)}</h3>')
            else:
                if h in ("Abstract", "Keywords"):
                    out.append(f'<h2 class="plain" id="{slug(h)}">{h}</h2>')
                else:
                    num, _, rest = h.partition(". ")
                    out.append(f'<h2 id="{slug(h)}"><span class="sn">{num}</span>{escape(rest)}</h2>')
            continue
        if line.startswith("@figure"):
            n = int(line.split()[1])
            if not (skip_figs and n in shown_figures):
                out.append(figure(n))
            continue
        if line.startswith("@table"):
            key = line.split()[1]
            if key not in shown_tables:
                out.append(table(key))
            continue
        if line.startswith("@equation"):
            if stem == "manuscript":
                out.append(EQUATION)
            continue
        line = line.replace("in LITERATURE_REVIEW.md", "in LITERATURE_REVIEW.md in the reproducibility package")
        out.append(f"<p>{cite(line)}</p>")
    return "\n".join(out)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def references():
    items = []
    for key, author, title, year, venue, url, doi, *_ in REFS:
        t = f"{escape(author)}, “{escape(title)},” {escape(venue)}, {escape(year)}."
        if doi:
            t += f" doi: {escape(doi)}."
        t += f' <a href="{escape(url)}">{escape(re.sub(r"^https?://(www\.)?", "", url).split("/")[0])}</a>'
        items.append(f"<li>{t}</li>")
    return "<ol class=refs>" + "".join(items) + "</ol>"


def fontface():
    css = []
    for fam, files in (("STIX Two Text", [("400", "normal", "stix-two-text-latin-400-normal"), ("400", "italic", "stix-two-text-latin-400-italic"),
                                           ("600", "normal", "stix-two-text-latin-600-normal"), ("700", "normal", "stix-two-text-latin-700-normal")]),
                       ("IBM Plex Mono", [("400", "normal", "ibm-plex-mono-latin-400-normal"), ("500", "normal", "ibm-plex-mono-latin-500-normal")])):
        for w, st, f in files:
            css.append(f"@font-face{{font-family:'{fam}';font-weight:{w};font-style:{st};src:url('file://{FONTS}/{f}.woff2') format('woff2')}}")
    return "\n".join(css)


def glance():
    v = DATA["reconciliation"]["verified"]
    s = DATA["reconciliation"]["status_only"]
    g = next(r for r in DATA["collisions"] if r["n"] == 256)
    cells = [
        (f"{DATA['fixtures']} / {DATA['fixtures']}", "TLV fixtures where the bounded parser matched its label"),
        ("2 of 4", "Checksum vectors where the pinned helper disagrees with UTF-8 CRC (both non-ASCII)"),
        (pct(g["estimate"]), f"Groups of 256 uniform 16-bit IDs with a repeat (model {pct(g['theory'])})"),
        (f"{s['TP'] + s['TN']} → {v['TP'] + v['TN']} of 14", "Correct receipt decisions, notice only → bound provider record"),
    ]
    return '<div class="glance">' + "".join(f'<div><span class="gv">{a}</span><span class="gl">{escape(b)}</span></div>' for a, b in cells) + "</div>"


CSS = """
@page{size:A4;margin:20mm 19mm 20mm 19mm}
:root{--ink:#1f2933;--muted:#5f6b7a;--line:#d9dfe6;--blue:#3f6584;--wash:#f4f7fa}
html{font-family:'STIX Two Text',serif;color:var(--ink);font-size:10.6pt;line-height:1.46;-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0}
p{margin:0 0 .62em;text-align:justify;hyphens:auto;orphans:3;widows:3}
.mono,.kicker,.meta dt,.tcap b,figcaption b,.sn,.gl,.eqn,.colophon{font-family:'IBM Plex Mono',monospace}
.kicker{font-size:7.6pt;letter-spacing:.08em;text-transform:uppercase;color:var(--blue);margin-bottom:10pt}
h1{font-size:25pt;line-height:1.1;font-weight:600;margin:0 0 4pt;letter-spacing:-.01em}
.subtitle{font-size:13.5pt;font-style:italic;color:var(--muted);margin:0 0 14pt}
.meta{display:grid;grid-template-columns:30mm 1fr;gap:2pt 6pt;margin:0 0 12pt;font-size:9.6pt;border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:7pt 0}
.meta dt{font-size:7.4pt;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);padding-top:2pt}
.meta dd{margin:0}
.glance{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line);margin:4pt 0 14pt;break-inside:avoid}
.glance div{padding:7pt 8pt;border-right:1px solid var(--line)}
.glance div:last-child{border-right:0}
.gv{display:block;font-size:14pt;font-weight:600;color:var(--blue);line-height:1.15;margin-bottom:3pt}
.gl{display:block;font-size:6.9pt;line-height:1.35;color:var(--muted)}
h2{font-size:13pt;font-weight:600;margin:16pt 0 6pt;break-after:avoid;border-top:1px solid var(--line);padding-top:7pt}
h2.plain{border-top:0;padding-top:0;margin-top:10pt}
h2 .sn{font-size:8.4pt;color:var(--blue);margin-right:8pt;font-weight:500;letter-spacing:.04em}
h3{font-size:11pt;font-weight:600;margin:12pt 0 4pt;break-after:avoid}
.abstract p{font-size:10.4pt}
.cite{color:var(--blue)}
.fig{margin:10pt 0 12pt;break-inside:avoid;text-align:center}
.fig svg{width:100%;height:auto;max-height:95mm}
figcaption,.tcap{font-size:8.8pt;line-height:1.38;color:var(--muted);text-align:left;margin-top:4pt}
figcaption b,.tcap b{font-size:7.6pt;color:var(--ink);font-weight:500;margin-right:3pt}
.tbl{margin:10pt 0 12pt;break-inside:avoid}
.tcap{margin:0 0 4pt}
table{width:100%;border-collapse:collapse;font-size:8.9pt;line-height:1.32}
thead th{text-align:left;font-weight:600;border-top:1.2px solid var(--ink);border-bottom:.8px solid var(--ink);padding:3.5pt 6pt 3.5pt 0}
td{border-bottom:.5px solid var(--line);padding:3pt 6pt 3pt 0;vertical-align:top}
tbody tr:last-child td{border-bottom:1.2px solid var(--ink)}
.num td+td,.num th+th{text-align:right;font-variant-numeric:tabular-nums}
.num td:first-child{font-family:'IBM Plex Mono',monospace;font-size:8.2pt}
.wide td:first-child{font-family:'IBM Plex Mono',monospace;font-size:8.2pt;white-space:nowrap}
.fix td:nth-child(2),.ledger td:nth-child(n+2):nth-child(-n+4){font-family:'IBM Plex Mono',monospace;font-size:8.2pt}
tr.hl td{background:var(--wash)}
.eq{display:flex;align-items:center;justify-content:center;gap:18pt;margin:8pt 0 10pt;font-size:12pt}
.eqn{font-size:8.5pt;color:var(--muted)}
pre{font-family:'IBM Plex Mono',monospace;font-size:8pt;line-height:1.45;background:var(--wash);border:1px solid var(--line);padding:7pt 9pt;white-space:pre-wrap;break-inside:avoid}
.refs{font-size:8.9pt;line-height:1.4;padding-left:18pt}
.refs li{margin-bottom:3pt;break-inside:avoid}
.refs a{color:var(--blue);text-decoration:none;font-family:'IBM Plex Mono',monospace;font-size:7.6pt}
.appendix{break-before:page}
.note{border-left:2px solid var(--blue);padding:2pt 0 2pt 9pt;margin:8pt 0;font-size:9.8pt}
.keywords{font-size:10pt}
.colophon{font-size:7.2pt;color:var(--muted);margin-top:16pt;border-top:1px solid var(--line);padding-top:6pt}
"""


def main():
    up = DATA["upstream"]
    body = []
    body.append('<div class="kicker">Zhans Wei Lab · Technical report · 12 December 2026</div>')
    body.append("<h1>Deconstructing QRIS</h1>")
    body.append('<p class="subtitle">Payment protocols, transaction processing, and security</p>')
    body.append('<dl class="meta"><dt>Author</dt><dd>Hadi Sanjaya</dd>'
                "<dt>Affiliation</dt><dd>Department of Computer Engineering, Faculty of Computer Science, Universitas Sriwijaya</dd>"
                f'<dt>Case study</dt><dd>HansPiterson/Static-QRIS-To-Dynamic at commit <span class="mono" style="font-size:8.4pt">{up["commit"][:12]}</span></dd>'
                "<dt>Code and data</dt><dd>github.com/HansPiterson/Deconstructing-QRIS</dd></dl>")
    body.append(glance())
    manuscript = render("manuscript")
    # Abstract and keywords get their own styling.
    manuscript = manuscript.replace('<h2 class="plain" id="abstract">Abstract</h2>', '<div class="abstract"><h2 class="plain" id="abstract">Abstract</h2>', 1)
    manuscript = manuscript.replace('<h2 class="plain" id="keywords">Keywords</h2>\n<p>', '</div><p class="keywords"><b>Keywords:</b> ', 1)
    body.append(manuscript)

    body.append('<section class="appendix"><h2><span class="sn">A</span>Technical report</h2>')
    body.append('<p>This appendix expands the evidence, the source review and the experiment configuration behind Sections V to IX. Figures already shown above are referenced by number.</p>')
    body.append(render("report", "A", skip_figs=True))
    body.append(table("scenarios"))
    body.append(table("ledger"))
    body.append("</section>")

    body.append('<section class="appendix"><h2><span class="sn">B</span>Reproducibility</h2>')
    body.append(f"<p>The frozen run used Python {DATA['python']} and Node {up['node']} on one Windows 11 host. The seed for uniform draws is {DATA['seed']} and the bootstrap seed is {DATA['seed'] + 1}. The experiment script hash (SHA-256) is <span class=mono style='font-size:8pt'>{DATA['script_sha256']}</span>.</p>")
    body.append(table("fixtures"))
    body.append("<p>The package contains individual TLV cases, 8,000 collision outcomes, 280 benchmark batches, 14 labelled receipt decisions and a ledger trace. Seven automated tests cover parsing, template scope, the CRC vector, the collision model, receipt labels and idempotent posting. Run them first, then execute the offline harness against the pinned Git object.</p>")
    body.append("<pre>git clone --no-checkout https://github.com/HansPiterson/Static-QRIS-To-Dynamic.git ../qris-reference\n"
                "python -m pip install -r requirements.txt\npython -B -m unittest -v\n"
                "python -B experiments.py --repo ../qris-reference --output rerun-data\npython -B figures.py</pre>")
    body.append('<p class="note">Independent re-run, 12 December 2026: the seven tests passed and the experiment script was executed again on a Linux host with Python 3.13 and Node against the same commit. The TLV fixture results, the four collision counts, the 14 reconciliation decisions and the four checksum vectors were identical to the frozen data. Timings were not compared, because they depend on the machine.</p>')
    body.append("<p>Pending: provider sandbox acceptance, QRIS certification-grade profile testing, observation of provider traces and settlement, execution of the upstream HTTP and socket paths, and multi-host benchmarks. No human subjects, credentials, merchant identifiers or payments were used.</p>")
    body.append("</section>")

    body.append('<h2 id="references" style="break-before:page"><span class="sn">R</span>References</h2>')
    body.append(references())
    body.append('<p class="colophon">Zhans Wei Lab · lab.zhans.web.id/research · Typeset in STIX Two Text and IBM Plex Mono. Figures regenerated from the frozen data in data/.</p>')

    html = f"<!doctype html><html lang=en><head><meta charset=utf-8><title>Deconstructing QRIS: Payment Protocols, Transaction Processing, and Security</title><meta name=author content='Hadi Sanjaya'><style>{fontface()}{CSS}</style></head><body>{''.join(body)}</body></html>"
    OUT.write_text(html, encoding="utf-8")
    print("figures", sorted(shown_figures), "tables", table_no)


main()
