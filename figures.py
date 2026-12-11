"""Generate publication figures from the frozen data and attributed conceptual models."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from experiments import probability

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "figures"
INK, NAVY, BLUE, TEAL, GOLD = "#1f2933", "#1f2933", "#3f6584", "#6f8fa8", "#9aa5b1"
plt.rcParams.update({"font.family": ["STIX Two Text", "DejaVu Sans"], "font.size": 10.5, "pdf.fonttype": 42,
                     "svg.fonttype": "none", "axes.spines.top": False, "axes.spines.right": False})

CAPTIONS = [
    "Domestic merchant-presented ecosystem. Roles are documented [1]–[4]. Links are conceptual.",
    "Selected EMV MPM objects. Template identifiers are scoped. Tag labels describe the EMV baseline [5], [6].",
    "TLV boundaries in an inert teaching fixture. The inner tag is interpreted within its parent.",
    "Static and dynamic QRIS MPM. BI documents who supplies the amount. The checkout binding is provider-specific [3], [12].",
    "Illustrative issuer-led purchase sequence. Arrows depict messages. Ordering and the provider interfaces are conceptual.",
    "Evidence flow for order verification. The provider record, merchant ledger and payout statement have distinct roles.",
    "Simplified payment state model. The successful branch separates confirmation, clearing, settlement and merchant credit.",
    "Trust boundaries from physical presentation to merchant accounting. Controls shown are requirements of the model.",
    "Conceptual clearing, interparticipant settlement and disbursement. The gross-to-net values are synthetic units.",
    "Pinned repository runtime paths inferred from source. The display and notification branches have no demonstrated provider order binding.",
    "Measured local execution times. Markers show batch medians and bars show the bootstrap 95% intervals.",
    "Uniform 16-bit birthday model and 2,000 simulated groups at each marked size. Bars show pointwise Wilson 95% intervals.",
    "Qualitative risk matrix for the audited design. Ratings are conditional scenario judgments.",
    "Matched and erroneous receipt decisions on 14 constructed scenarios. Counts describe the fixture set.",
]


def save(fig, n):
    OUT.mkdir(exist_ok=True)
    for extension in ("pdf", "svg", "png"):
        fig.savefig(OUT / f"fig{n:02}.{extension}", format=extension, dpi=360,
                    bbox_inches="tight", pad_inches=.13, facecolor="white")
    plt.close(fig)


def panel(width=8, height=2.25):
    fig, ax = plt.subplots(figsize=(width, height))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    return fig, ax


def box(ax, x, y, label, w=.19, h=.25, color=BLUE):
    ax.add_patch(FancyBboxPatch((x-w/2, y-h/2), w, h, boxstyle="round,pad=.008,rounding_size=.017",
                                linewidth=1.05, edgecolor=color, facecolor="#f4f7fa"))
    ax.text(x, y, label, ha="center", va="center", fontsize=9, color=NAVY)


def arrow(ax, a, b, dashed=False):
    ax.annotate("", xy=b, xytext=a, arrowprops={"arrowstyle": "-|>", "linewidth": 1.05, "color": TEAL,
                                                "linestyle": "--" if dashed else "-"})


def row(ax, labels, y, color=BLUE, connect=True, h=.215):
    count = len(labels)
    width = min(.265, (.76 if connect else .87) / count)
    xs = [(i+.5)/count for i in range(count)]
    for x, label in zip(xs, labels):
        box(ax, x, y, label, width, h, color)
    if connect:
        for left, right in zip(xs, xs[1:]):
            arrow(ax, (left+width/2+.01, y), (right-width/2-.01, y))


def diagram(n, groups, unlinked=()):
    fig, ax = panel(height=1.65 + (len(groups)-1)*.9)
    for i, (heading, labels) in enumerate(groups):
        span = 1/len(groups)
        baseline = 1-(i+.60)*span
        ax.text(.018, baseline+.28*span+.10/len(groups), heading, fontsize=10, fontweight="bold", color=NAVY)
        row(ax, labels, baseline, BLUE if i == 0 else TEAL, i not in unlinked, .36 if len(groups) == 1 else .215)
    save(fig, n)


def sequence():
    fig, ax = panel(height=3.6)
    xs = [.075, .275, .49, .70, .90]
    names = ["Merchant", "Payer app", "Issuer", "Switch", "Acquirer"]
    for x, name in zip(xs, names):
        ax.text(x, .96, name, ha="center", fontweight="bold", color=NAVY)
        ax.plot((x,x), (.08,.92), color="#c9d2db", linestyle=":")
    events = [(0,1,"Present / scan",.86), (1,2,"Authenticate / initiate",.73),
              (2,3,"Validated request",.60), (3,4,"Forward",.48),
              (4,2,"Result through switch",.35), (2,1,"Display result",.22),
              (4,0,"Merchant confirmation via provider",.10)]
    for a,b,label,y in events:
        arrow(ax,(xs[a],y),(xs[b],y))
        ax.text((xs[a]+xs[b])/2,y+.025,label,ha="center",fontsize=8)
    save(fig,5)


def trust():
    fig, ax = panel(height=2)
    for i, (name, detail) in enumerate([("Physical channel","QR and payee display"), ("Issuer / acquirer","Authenticated request"),
                                        ("Merchant backend","Verified order binding"), ("Finance records","Ledger / statement tie")]):
        x=.125+i*.25
        ax.add_patch(Rectangle((x-.109,.18),.218,.66,edgecolor=BLUE,facecolor="#f4f7fa",linestyle="--"))
        ax.text(x,.65,name,ha="center",fontweight="bold",fontsize=9)
        ax.text(x,.41,detail,ha="center",fontsize=8)
        if i<3:
            arrow(ax,(x+.105,.53),(x+.148,.53))
    save(fig,8)


def charts(data):
    fig, axes = plt.subplots(1,2,figsize=(8,2.7),layout="constrained")
    for ax, op, label, color in zip(axes, ("tlv","crc"), ("A. Python TLV parser","B. Standard-library CRC"), (BLUE,TEAL)):
        rows = [r for r in data["benchmarks"] if r["operation"]==op]
        x=[r["bytes"] for r in rows]
        y=[r["median_ns"]/1000 for r in rows]
        ax.errorbar(x,y,yerr=[[v-r["median_ci_low_ns"]/1000 for v,r in zip(y,rows)],
                              [r["median_ci_high_ns"]/1000-v for v,r in zip(y,rows)]],
                    fmt="o-",capsize=3,color=color)
        ax.set(title=label,xlabel="Input size (ASCII bytes)",ylabel="Median time (µs / call)")
        ax.grid(alpha=.22)
    save(fig,11)
    fig, ax=plt.subplots(figsize=(7.4,2.85),layout="constrained")
    xs=range(1,601)
    ax.plot(xs,[100*probability(n) for n in xs],color=BLUE,label="Uniform model")
    points=data["collisions"]
    ax.errorbar([r["n"] for r in points],[100*r["estimate"] for r in points],
                yerr=[[100*(r["estimate"]-r["ci_low"]) for r in points],
                      [100*(r["ci_high"]-r["estimate"]) for r in points]],
                fmt="o",capsize=3,color=INK,label="Simulation and Wilson interval")
    ax.set(xlabel="Group size (identifiers)",ylabel="Groups with collision (%)",ylim=(-4,104))
    ax.legend(frameon=False,loc="upper left",fontsize=9)
    ax.grid(alpha=.22)
    save(fig,12)
    fig,ax=plt.subplots(figsize=(7.4,2.75),layout="constrained")
    matrix=[[1,1,2],[1,2,3],[2,3,3]]
    ax.imshow(matrix,origin="lower",cmap=matplotlib.colors.ListedColormap(["#f1f4f7","#dde6ee","#c3d2df"]),
              extent=(-.5,2.5,-.5,2.5),aspect="auto",vmin=1,vmax=3)
    for x,y,t in [(2,2,"Unauthenticated status\nIncorrect order binding"),(1,2,"QR substitution\nCross-context disclosure"),
                  (2,1,"Replay / stale status\nLost status after restart"),(1,1,"Misparsed fields\nPayout mismatch")]:
        ax.text(x,y,t,ha="center",va="center",fontsize=8.5)
    ax.set(xticks=range(3),xticklabels=["Low","Medium","High"],yticks=range(3),
           yticklabels=["Low","Medium","High"],xlabel="Conditional likelihood",ylabel="Business impact")
    save(fig,13)
    fig,ax=plt.subplots(figsize=(7.4,2.5),layout="constrained")
    for i,(k,label,color) in enumerate([("status_only","Notice alone",GOLD),("verified","Bound record",TEAL)]):
        ax.bar([v+(i-.5)*.32 for v in range(4)], [data["reconciliation"][k][v] for v in ("TP","TN","FP","FN")],
               width=.29,label=label,color=color)
    ax.set(xticks=range(4),xticklabels=["True receipt","True exclusion","False receipt","Missed receipt"],
           ylabel="Fixture count",ylim=(0,11))
    ax.legend(frameon=False)
    ax.grid(axis="y",alpha=.2)
    save(fig,14)


def main():
    diagram(1,[("Payment initiation and routing",["Customer /\nwallet","Issuer PSP","Switch","Acquirer PSP","Merchant"]),
               ("Supporting roles and records",["Merchant\naggregator","Merchant\nrepository","Settlement\nparticipants"])], unlinked=(1,))
    diagram(2,[("Selected objects under the root",["00\nFormat","01\nInitiation","26–51\nAccount templates","53 / 54\nCurrency / amount","62 / 63\nData / CRC"])], unlinked=(0,))
    diagram(3,[("Root object in a nonpayment fixture",["94\nID","07\nLength","9003LAB\nTemplate value"]),
               ("Within template 94",["90\nID","03\nLength","LAB\nPrimitive value"])], unlinked=(0,1))
    diagram(4,[("Static merchant-presented code",["Reusable display","Payer supplies\namount","Issuer initiates\npayment"]),
               ("Dynamic merchant-presented code",["Merchant sets\namount","Amount in\npresented code","Provider may bind\ncheckout intent"])])
    sequence()
    diagram(6,[("Receipt evidence",["Checkout\nexpectation","Provider\nrecord","Exact match\nand state gate","Merchant\norder ledger"]),
               ("Accounting evidence",["Transaction\nreport","Fees /\nadjustments","Payout\nstatement","Bank credit\nmatching"])])
    diagram(7,[("Successful path",["Created /\npresented","Authorized","Paid /\nconfirmed","Cleared /\nsettled","Disbursed"]),
               ("Alternate paths",["Pending → expired","Authorization → declined","Paid → reversal review"])], unlinked=(1,))
    trust()
    diagram(9,[("Illustrative accounting flow · synthetic units",["Gross\n125","Clear obligations\n125","Settle participants\n125","Disburse net\n123 + fee 2"])])
    diagram(10,[("Display path",["Browser\nform","Express\nhandler","Local text\ntransformation","QR encoder","Browser\nsummary"]),
                ("Status path",["Incoming\nnotification","In-memory\nmap","Socket\nbroadcast","Browser\nfilter"])])
    charts(json.loads((ROOT/"data/summary.json").read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
