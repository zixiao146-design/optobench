"""Render R3 figures and their source tables from adjudicated participant records.

The default run requires BOTH score files. --development uses the numerical
development matrix and marks missing model panels explicitly. No inference.
"""

import argparse
import csv
import gzip
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

from evaluations.microring_observability_r2.figures import (
    canvas,
    panel,
    key,
    note,
    BLUE,
    INK,
    GRID,
    ORANGE,
    TEAL,
    PLUM,
    GOLD,
    MUTED,
)
from .common import STATE, RESULTS, HERE, PRIMARY, BRIDGE, HIST
from .contrasts import paired, interval, forced

mpl.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "font.size": 8.5,
    }
)
DENSE = "M7-1025"
NUMERIC = tuple("B" + str(i) for i in range(7))
MAIN = ("Q-A", "Q-B", "Q-C", "Q-D", "Q-E")
COST = ("Q-A", "Q-B", "Q-C", "Q-E", "Q-D0", "Q-D")
MODEL_LABEL = HIST["model"]
ACCENT = {
    "Q-A": MUTED,
    "Q-B": GOLD,
    "Q-C": BLUE,
    "Q-D": TEAL,
    "Q-E": PLUM,
    "Q-D0": INK,
    "B6": ORANGE,
}
LABELS = {
    "Q-A": "A   Raw",
    "Q-B": "B   Formula",
    "Q-C": "C   Evidence",
    "Q-D": "D   With tool",
    "Q-E": "E   Length control",
    "Q-D0": "D   Before tool",
    "B0": "B0   Random",
    "B1": "B1   Two dips",
    "B3": "B3   Ordinary fit",
    "B4": "B4   Blur refit",
    "B5": "B5   Best BIC",
    "B6": "B6   Set rule",
    "B7": "B7   Dense ref.",
    "J-D": "D   Hybrid",
}


def load(path):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


class Cohort:
    def __init__(self, source, stage):
        self.dev = stage == "development"
        self.label = "Development simulation" if self.dev else "Held-out simulation"
        self.data = {}

        def insert(r):
            table = self.data.setdefault((r["plan"], r["arm"]), {})
            if r["group"] in table:
                raise ValueError("Duplicate participant score")
            table[r["group"]] = r

        if not self.dev:
            for r in load(source / "models.csv.gz"):
                if r["panel"] != stage or r["variant"]:
                    continue
                if (r["plan"] == PRIMARY and r["arm"] in (*COST, "J-D", "Qold")) or (
                    r["plan"] == BRIDGE and r["arm"] == "Qold"
                ):
                    insert(r)
        ids = set(self.data.get((PRIMARY, "Q-A"), {}))
        all_groups = set()
        for r in load(source / (stage + "-numeric.csv.gz")):
            if r["panel"] != stage:
                continue
            plan, arm = r["plan"], r["arm"]
            if plan == PRIMARY and arm == "B6":
                all_groups.add(r["group"])
            if not self.dev and r["group"] not in ids:
                continue
            if (
                (plan == PRIMARY and arm in NUMERIC)
                or (plan == BRIDGE and arm == "B2")
                or (plan == DENSE and arm == "B7")
            ):
                insert(r)
        if self.dev:
            ids = all_groups
        if not ids or not ids <= all_groups:
            raise ValueError("No complete matched sample")
        self.n = len(ids)
        self.total = len(all_groups)
        self.ids = sorted(ids)
        expected = [(PRIMARY, k) for k in NUMERIC] + [(BRIDGE, "B2"), (DENSE, "B7")]
        if not self.dev:
            expected.extend(
                [(PRIMARY, k) for k in (*COST, "J-D", "Qold")] + [(BRIDGE, "Qold")]
            )
        for k in expected:
            if set(self.data.get(k, {})) != ids:
                raise ValueError("Missing matched records for " + str(k))
            for uid in ids:
                comp = self.data[k][uid]
                base = self.data[PRIMARY, "B6"][uid]
                if any(
                    comp[c] != base[c] for c in ("kind", "eligible", "validation_hash")
                ):
                    raise ValueError("Different physical groups or validation scans")
                if (
                    k[0] == PRIMARY
                    and k[1] not in ("B2", "Qold")
                    and comp["input_hash"] != base["input_hash"]
                ):
                    raise ValueError("Different primary observations")
                if k[1] == "Qold":
                    ref = self.data[k[0], "B2"][uid]
                    if any(comp[c] != ref[c] for c in ("input_hash", "legacy_hash")):
                        raise ValueError(
                            "Bridge participants received different observations or tables"
                        )
        self.sub = f"{self.label}   /   {self.n:,} independent device groups"
        if self.dev:
            self.sub += ". Model responses unavailable in this run."
        else:
            self.sub += f" matched across conditions. Model, {MODEL_LABEL}."

    def arm(self, arm, plan=PRIMARY):
        rows = self.data.get((plan, arm))
        return [] if rows is None else [rows[k] for k in self.ids]


def stat(rows, metric, keep=lambda r: True):
    ok = [int(r[metric]) for r in rows if keep(r) and r[metric] != ""]
    return sum(ok), len(ok)


def fraction(k, n):
    return 100 * k / n if n else np.nan


def pct(k, n):
    return f"{fraction(k, n):.1f}" if n else "NA"


def heat(ax, z, labels, x, y, *, warm=False):
    arr = np.asarray(z)
    col = (
        ["#FEF0E4", "#ECA481", "#89301C"] if warm else ["#ECF4F8", "#80BDCF", "#114769"]
    )
    cmap = mpl.colors.LinearSegmentedColormap.from_list("probability", col)
    cmap.set_bad("#E5E9EC")
    ax.imshow(arr, vmin=0, vmax=100, aspect="auto", interpolation="nearest", cmap=cmap)
    for i, j in np.ndindex(arr.shape):
        ax.text(
            j,
            i,
            labels[i][j],
            va="center",
            ha="center",
            fontsize=8.0,
            color="white"
            if arr[i, j] >= 68
            else INK
            if np.isfinite(arr[i, j])
            else MUTED,
        )
    ax.set(xticks=range(len(x)), xticklabels=x, yticks=range(len(y)), yticklabels=y)
    ax.tick_params(length=0, pad=4, labelsize=8.0)
    for v in np.arange(len(x) - 1) + 0.5:
        ax.axvline(v, color="white", lw=1)
    for v in np.arange(len(y) - 1) + 0.5:
        ax.axhline(v, color="white", lw=1)
    ax.spines[["left", "bottom"]].set_visible(False)


def unavailable(ax):
    ax.set_axis_off()
    ax.text(
        0.5,
        0.5,
        "No model scores in this run",
        transform=ax.transAxes,
        ha="center",
        va="center",
        color=MUTED,
    )


def architecture(c):
    n = c.n
    fig, (ax,) = canvas(
        "OptoBench R3    /    A matched test of microring diagnosis",
        f"{c.label}   /   {c.total:,} numerical groups. Each device yields a public opening and a separate validation scan.",
        4.45,
        top=43,
        bottom=22,
        left=0.03,
        right=0.97,
    )
    ax.set_axis_off()
    labels = [
        (
            0.5,
            0.925,
            INK,
            "Single resonance, backscattering or a neighboring mode",
            "A shared physical draw fixes the device and its measurement noise.",
        ),
        (
            0.237,
            0.678,
            BLUE,
            "Public measurements",
            "49 uniform power readings and optional field",
        ),
        (
            0.237,
            0.443,
            BLUE,
            "Readers on matched openings",
            "Numerical rules and fitted physical models",
        ),
        (0.237, 0.208, BLUE, "Answers", "Shape, adequacy, mechanisms and direction"),
        (
            0.763,
            0.678,
            TEAL,
            "Private controls",
            "Mechanism, twins and counterfactuals",
        ),
        (
            0.763,
            0.443,
            TEAL,
            "Independent evidence checks",
            "Visibility and compatible explanations",
        ),
        (
            0.763,
            0.208,
            TEAL,
            "Validation scan",
            "97 offset points withheld from all readers",
        ),
    ]
    if not c.dev:
        labels[2] = (
            0.237,
            0.443,
            BLUE,
            "Readers on matched openings",
            f"Rules and {MODEL_LABEL} on {n:,} devices",
        )
    for center, level, color, head, body in labels:
        width = 0.46 if center != 0.5 else 0.755
        ax.add_patch(
            Rectangle(
                (center - width * 0.5, level - 0.078),
                width,
                0.156,
                transform=ax.transAxes,
                facecolor="#F3F7F9",
                edgecolor=GRID,
                lw=0.7,
            )
        )
        ax.text(
            center,
            level + 0.026,
            head,
            transform=ax.transAxes,
            ha="center",
            va="center",
            color=color,
            weight="bold",
            fontsize=9.3,
        )
        ax.text(
            center,
            level - 0.034,
            body,
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=8.3,
        )
    for center in (0.237, 0.763):
        for start, end in (
            (0.845, 0.756),
            (0.599, 0.522),
            (0.364, 0.287),
            (0.129, 0.055),
        ):
            ax.annotate(
                "",
                xy=(center, end),
                xytext=(center, start),
                xycoords="axes fraction",
                arrowprops=dict(
                    arrowstyle="-|>", color=MUTED, lw=0.9, shrinkA=1, shrinkB=1
                ),
            )
    ax.text(
        0.5,
        0.012,
        "Device-level pairing    /    Separate task scores, risks, errors and measurement costs",
        transform=ax.transAxes,
        ha="center",
        va="center",
        weight="bold",
        fontsize=9,
    )
    note(
        fig,
        "The bridge compares the masked and uniform 49-point openings with the same two power-only readers.",
    )
    return fig, [
        dict(
            cohort=c.label,
            numeric_groups=c.total,
            paired_groups=n if not c.dev else "",
            primary=PRIMARY,
            validation_points=97,
            observer="unavailable" if c.dev else MODEL_LABEL,
        )
    ]


def tasks(c):
    arms = [
        "B0",
        "B1",
        "B3",
        "B4",
        "B5",
        "B6",
        "B7",
        "Q-A",
        "Q-B",
        "Q-C",
        "Q-E",
        "Q-D",
        "J-D",
    ]
    metrics = [
        ("Shape", "shape_ok", lambda r: True),
        ("Adequacy", "adequate_ok", lambda r: True),
        ("Mechanism", "mechanism_ok", lambda r: True),
        ("Branch", "branch_ok", lambda r: r["kind"] == "single"),
        (
            "Keep both",
            "dual",
            lambda r: r["kind"] == "single" and r["sufficient"] == "0",
        ),
        ("Alarm", "alarm", lambda r: r["eligible"] == "1"),
    ]
    fig, (ax,) = canvas(
        "Performance depends on the decision being scored",
        c.sub,
        5.28,
        top=60,
        bottom=34,
        left=0.213,
    )
    x = []
    values = []
    labels = []
    source = []
    for arm in arms:
        plan = DENSE if arm == "B7" else PRIMARY
        records = c.arm(arm, plan)
        vals = []
        texts = []
        for title, metric, keep in metrics:
            k, n = stat(records, metric, keep)
            source.append(
                dict(
                    arm=arm,
                    plan=plan,
                    metric=metric,
                    k=k if n else "",
                    n=n,
                    percent=pct(k, n),
                )
            )
            vals.append(fraction(k, n))
            texts.append(pct(k, n))
        values.append(vals)
        labels.append(texts)
    for j, (title, _, _) in enumerate(metrics):
        if any(
            row["n"] != source[j]["n"] for row in source[j :: len(metrics)] if row["n"]
        ):
            raise ValueError(f"Different denominators for {title}")
        x.append(f"{title}\nn = {source[j]['n']:,}")
    heat(ax, values, labels, x, [LABELS[a] for a in arms])
    ax.tick_params(labeltop=True, labelbottom=False)
    for y in (5.5, 6.5, 11.5):
        ax.axhline(y, color="white", lw=3)
    note(
        fig,
        "Percentages. Keep both uses insufficient single-mode cases. Alarm uses resolved splits. B7 uses all 1,025 readings.",
    )
    return fig, source


def bridge(c):
    keep = np.array([r["eligible"] == "1" for r in c.arm("B2")])
    n = int(keep.sum())

    def changes(a, b, metric):
        return [
            np.array([int(r[metric]) for r in c.arm(arm, plan)])[keep]
            for arm, plan in ((a, BRIDGE), (b, PRIMARY))
        ]

    vis0, vis1 = changes("B2", "B2", "visible")
    improve = (vis0 == 0) & (vis1 == 1)
    fig, (left, right) = canvas(
        "What changes when the mask is removed?",
        f"{c.label}   /   {n:,} resolved doublets. The two historical readers use identical power tables within each design.",
        4.35,
        ncols=2,
        top=78,
        bottom=76,
        wspace=0.51,
        left=0.1,
    )
    panel(left, "a", "Single-mode mismatch alarms")
    panel(right, "b", f"Newly visible   /   {improve.sum():,}")
    labels = ["B2   Frozen rule", "Qold   Qwen"]
    key(
        fig,
        [
            Line2D([], [], color=color, lw=1.1, marker=marker, ms=4.7, label=name)
            for name, color, marker in zip(
                labels, (TEAL, BLUE), ("s", "o"), strict=True
            )
        ],
    )
    source = []
    benefits = []
    deltas = []
    for arm, marker, color, shift in (
        ("B2", "s", TEAL, -0.045),
        ("Qold", "o", BLUE, 0.045),
    ):
        if not c.arm(arm):
            source.append(
                dict(reader=arm, measure="unavailable", k="", n=0, percent="NA")
            )
            continue
        old, new = changes(arm, arm, "alarm")
        benefits.append((old == 0) & (new == 1))
        deltas.append(new - old)
        if n:
            height = []
            ci = []
            for plan, k in zip(
                (BRIDGE, PRIMARY), (int(old.sum()), int(new.sum())), strict=True
            ):
                source.append(
                    dict(reader=arm, measure=plan, k=k, n=n, percent=pct(k, n))
                )
                height.append(fraction(k, n))
                ci.append(100 * np.array(interval(k, n)))
            left.errorbar(
                np.arange(2) + shift,
                height,
                yerr=np.abs(np.array(ci) - np.array(height)[:, None]).T,
                color=color,
                lw=1.3,
                marker=marker,
                ms=5.1,
                capsize=2,
            )
    left.set(
        xlim=(-0.33, 1.33),
        xticks=[0, 1],
        xticklabels=["M0   Mask (63)", "M1   Uniform (49)"],
        ylim=(-4, 104),
        yticks=[0, 25, 50, 75, 100],
        ylabel="Alarm rate (%)",
        xlabel="49 diagnostic points (total readings)",
    )
    left.grid(axis="y", lw=0.55, color=GRID)
    if len(benefits) == 2 and improve.any():
        b, q = benefits
        masks = (b & q, b & ~q, q & ~b, ~(b | q))
        rownames = ["Both", "Rule only", "Qwen only", "Neither"]
        for i, (title, mask) in enumerate(zip(rownames, masks, strict=True)):
            num = int((mask & improve).sum())
            den = int(improve.sum())
            rate = 100 * num / den
            source.append(
                dict(
                    reader="paired", measure=title, k=num, n=den, percent=pct(num, den)
                )
            )
            right.barh(i, rate, color=(INK, TEAL, BLUE, MUTED)[i], height=0.54)
            right.text(104, i, str(num), va="center", fontsize=8.4)
        right.set(
            xlim=(0, 119),
            xticks=[0, 25, 50, 75, 100],
            yticks=np.arange(4),
            yticklabels=rownames,
            ylim=(3.55, -0.55),
            xlabel="New alarms by reader (%)",
        )
    elif len(benefits) == 2:
        right.set_axis_off()
        right.text(
            0.5, 0.5, "No newly visible cases", ha="center", transform=right.transAxes
        )
    else:
        unavailable(right)
    if n and len(deltas) == 2:
        delta_rule, delta_qwen = deltas
        summaries = []
        for label, delta in (
            ("Qold", delta_qwen),
            ("Qold minus B2", delta_qwen - delta_rule),
        ):
            result = paired(delta, True)
            lo, hi = 100 * np.array(result["simultaneous"])
            value = result["delta"] * 100
            summaries.append(f"{label}   {value:+.1f} [{lo:+.1f}, {hi:+.1f}]")
            source.append(
                dict(
                    reader=label,
                    measure="M1 minus M0",
                    k="",
                    n=n,
                    percent="",
                    delta_pp=value,
                    adjusted_lower=lo,
                    adjusted_upper=hi,
                )
            )
        fig.text(
            0.025,
            0.066,
            "Change in percentage points [98.75% CI]      " + "       ".join(summaries),
            fontsize=8.2,
            weight="bold",
        )
    note(
        fig,
        "a, marginal 95% exact intervals. b, counts of M0 misses becoming M1 alarms when the registered dips first become visible.",
    )
    return fig, source


def confusion(c):
    fig, axes = canvas(
        "Physical origin and the mechanism a reader reports",
        c.sub,
        6.63,
        nrows=3,
        top=58,
        bottom=54,
        left=0.176,
        hspace=0.48,
    )
    origins = ["single", "split", "neighbor"]
    cols = origins + ["multiple", "abstain", "invalid"]
    source = []
    for i, (ax, arm) in enumerate(zip(axes, ("B6", "Q-C", "Q-D"), strict=True)):
        panel(ax, "abc"[i], LABELS[arm])
        records = c.arm(arm)
        if not records:
            unavailable(ax)
            source.append(
                dict(reader=arm, origin="", assigned="", k="", n=0, percent="NA")
            )
            continue
        values = []
        texts = []
        names = []
        for origin in origins:
            subset = [r for r in records if r["kind"] == origin]
            n = len(subset)
            names.append(f"{origin.capitalize()}   {n:,}")
            rates = []
            labels = []
            for col in cols:
                k = sum(r["assigned"] == col for r in subset)
                rates.append(fraction(k, n))
                labels.append(pct(k, n))
                source.append(
                    dict(
                        reader=arm,
                        origin=origin,
                        assigned=col,
                        k=k if n else "",
                        n=n,
                        percent=pct(k, n),
                    )
                )
            values.append(rates)
            texts.append(labels)
        heat(
            ax,
            values,
            texts,
            ["Single", "Split", "Neighbor", "Multiple", "Abstain", "Invalid"],
            names,
        )
    axes[-1].set_xlabel("Submitted explanation", labelpad=6)
    note(
        fig,
        "Rows show simulated origin and device count. Cells show row percentages. Multiple explanations can be correct.",
    )
    return fig, source


def risk(c):
    arms = ["B6", "Q-A", "Q-B", "Q-C", "Q-D"]
    fig, (ax, table) = canvas(
        "Direction risk at forced and native coverage",
        c.sub,
        5.63,
        nrows=2,
        top=77,
        bottom=32,
        hspace=0.68,
        left=0.178,
    )
    source = []
    values = []
    labels = []
    panel(ax, "a", "Forced choice on true single-mode devices")
    panel(table, "b", "Native decisions and the 50% coverage comparison")
    handles = []
    for a, ls in zip(arms, ("-", ":", "--", "-.", "-"), strict=True):
        records = [r for r in c.arm(a) if r["kind"] == "single"]
        valid = [r for r in records if r["valid"] == "1"]
        ordered = sorted(
            records,
            key=lambda r: (
                not int(r["valid"]),
                -abs(float(r["p"] or 0.5) - 0.5),
                r["group"],
            ),
        )
        n = len(ordered)
        k = 0
        y = []
        for m, r in enumerate(ordered, 1):
            assigned = "under" if float(r["p"] or 0.5) >= 0.5 else "over"
            k += int(
                r["valid"] != "1"
                or r["sufficient"] != "1"
                or r["direction"] != assigned
            )
            y.append(100 * k / m)
            source.append(
                dict(
                    arm=a,
                    metric="forced",
                    coverage=100 * m / n,
                    k=k,
                    n=m,
                    percent=pct(k, m),
                )
            )
        if n:
            (line,) = ax.plot(
                np.arange(1, n + 1) * 100 / n,
                y,
                c=ACCENT[a],
                ls=ls,
                lw=1.2,
                label=LABELS[a],
            )
            handles.append(line)
        native = sum(int(r["covered"]) for r in valid)
        errors = sum(int(r["direction_loss"]) for r in valid)
        f, den = forced(records)
        if den and not np.isclose(f / den, y[den - 1] / 100):
            raise ValueError("Risk ranking differs from protocol")
        row = []
        texts = []
        for tag, num, denom in (
            ("native_coverage", native, n),
            ("native_risk", errors, native),
            ("risk_at_half", f, den),
        ):
            row.append(fraction(num, denom))
            texts.append(pct(num, denom))
            source.append(
                dict(
                    arm=a,
                    metric=tag,
                    coverage="",
                    k=num if denom else "",
                    n=denom,
                    percent=pct(num, denom),
                )
            )
        values.append(row)
        labels.append(texts)
    # At forced coverage tied probabilities use the same ID order. If the
    # complete model curves coincide, draw their common path only once.
    if len(handles) == len(arms) and all(
        np.array_equal(line.get_ydata(), handles[-1].get_ydata())
        for line in handles[1:-1]
    ):
        for line in handles[1:-1]:
            line.remove()
        label = "A, B, C and D coincide"
        if all(
            row["valid"] == "1" and float(row["p"]) == 0.5
            for arm in arms[1:]
            for row in c.arm(arm)
            if row["kind"] == "single"
        ):
            label += "   /   All p = 0.5, ties ordered by group ID"
        handles[-1].set_label(label)
        handles = [handles[0], handles[-1]]
    if handles:
        key(fig, handles)
    ax.set(
        xlim=(0, 100),
        ylim=(-2, 103),
        xticks=np.arange(0, 101, 20),
        yticks=[0, 25, 50, 75, 100],
        xlabel="Fraction assigned (%)",
        ylabel="Risk (%)",
    )
    ax.grid(axis="y", lw=0.55, color=GRID)
    heat(
        table,
        values,
        labels,
        ["Coverage (%)", "Native risk (%)", "Forced risk at 50% (%)"],
        [LABELS[a] for a in arms],
        warm=True,
    )
    note(
        fig,
        "Wrong or unsupported choices count as errors. Forced ranking places invalid replies last and counts them as errors.",
    )
    return fig, source


def information(c):
    fig, (ax,) = canvas(
        "How the information given to Qwen changes mechanism accuracy",
        c.sub,
        4.5,
        top=64,
        bottom=50,
        left=0.345,
        right=0.77,
    )
    tests = [
        ("Formula", "Q-B", "Q-A"),
        ("Evidence", "Q-C", "Q-B"),
        ("Extra text", "Q-E", "Q-B"),
        ("Beyond length", "Q-C", "Q-E"),
        ("Tool access", "Q-D", "Q-C"),
        ("After tool", "Q-D", "Q-D0"),
        ("Tool vs rule", "Q-D", "B6"),
    ]
    source = []
    if c.dev:
        unavailable(ax)
        return fig, [dict(contrast=v[0], k="", n=0, percent="NA") for v in tests]
    ax.text(-0.74, 1.038, "Contrast", transform=ax.transAxes, weight="bold")
    ax.text(-0.31, 1.038, "Difference", transform=ax.transAxes, weight="bold")
    ax.text(1.05, 1.038, "Change   [95% CI]", transform=ax.transAxes, weight="bold")
    bounds = [0.0]
    for i, (label, a, b) in enumerate(tests):
        delta = np.array(
            [
                int(r["mechanism_ok"]) - int(s["mechanism_ok"])
                for r, s in zip(c.arm(a), c.arm(b), strict=True)
            ]
        )
        primary = (a, b) in (("Q-C", "Q-E"), ("Q-D", "B6"))
        result = paired(delta, primary)
        value = result["delta"] * 100
        lo, hi = np.array(result["ci95"]) * 100
        adj = 100 * np.array(result.get("simultaneous", [0.0, 0.0]))
        bounds.extend([lo, hi, *adj])
        source.append(
            dict(
                contrast=label,
                a=a,
                b=b,
                n=len(delta),
                gains=result["positive"],
                losses=result["negative"],
                delta_pp=value,
                lower95=lo,
                upper95=hi,
                adjusted_lower=adj[0] if primary else "",
                adjusted_upper=adj[1] if primary else "",
            )
        )
        trans = ax.get_yaxis_transform()
        color = TEAL if primary else BLUE
        ax.text(
            -0.74, i, label, transform=trans, va="center", color=color, weight="bold"
        )
        ax.text(
            -0.31,
            i,
            f"{a[2:] if a[0] == 'Q' else a} minus {b[2:] if b[0] == 'Q' else b}",
            transform=trans,
            va="center",
        )
        if primary:
            ax.hlines(i, *adj, lw=0.7, color=color)
            ax.vlines(adj, i - 0.09, i + 0.09, lw=0.7, color=color)
        ax.hlines(i, lo, hi, lw=2.6, color=color)
        ax.plot(
            value,
            i,
            color=color,
            marker="s" if primary else "o",
            ls="",
            ms=5,
            mec="white",
            mew=0.6,
        )
        ax.text(
            1.05,
            i,
            f"{value:+.2f}  [{lo:+.2f}, {hi:+.2f}]",
            transform=trans,
            va="center",
            fontsize=8,
        )
    pad = max(1, 0.06 * np.ptp(bounds))
    ax.set(
        xlim=(min(bounds) - pad, max(bounds) + pad),
        ylim=(len(tests) - 0.5, -0.5),
        yticks=[],
        xlabel="Change (percentage points)",
    )
    ax.axvline(0, ls="--", color=MUTED, lw=0.75, zorder=-1)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.spines["left"].set_visible(False)
    note(
        fig,
        "Thick lines, 95% paired intervals. Capped lines, 98.75% adjusted intervals for two primary contrasts. D0 is provisional.",
    )
    return fig, source


def flags(c):
    fig, (ax,) = canvas(
        "Observable failure flags by information condition",
        c.sub,
        4.8,
        top=56,
        bottom=38,
        left=0.31,
    )
    events = [
        "Knowledge",
        "Calculation",
        "Not visible on miss",
        "Wrong adequacy",
        "Unsupported choice",
        "Miss despite fit",
        "Probability conflict",
        "Tool failure",
        "Protocol failure",
        "Unclassified error",
    ]
    records = []
    table = []
    texts = []
    for j, name in enumerate(events, 1):
        tag = f"F{j}"
        vals = []
        labels = []
        for arm in MAIN[:4]:
            rows = c.arm(arm)
            applicable = (
                j not in (1, 2)
                and (j != 6 or arm in ("Q-C", "Q-D"))
                and (j != 8 or arm == "Q-D")
            )
            n = len(rows) if applicable else 0
            k = sum(tag in r["flags"].split("|") for r in rows)
            if k and not applicable:
                raise ValueError(f"Unexpected {tag} for {arm}")
            vals.append(fraction(k, n))
            labels.append(pct(k, n))
            records.append(
                dict(
                    arm=arm,
                    flag=tag,
                    description=name,
                    k=k if n else "",
                    n=n,
                    percent=pct(k, n),
                    status="scored"
                    if n
                    else "unavailable"
                    if applicable
                    else "not identifiable",
                )
            )
        table.append(vals)
        texts.append(labels)
    heat(
        ax,
        table,
        texts,
        [LABELS[a] for a in MAIN[:4]],
        [f"F{i}    {v}" for i, v in enumerate(events, 1)],
        warm=True,
    )
    ax.tick_params(labeltop=True, labelbottom=False)
    note(
        fig,
        "Percent of attempts. Flags can overlap. F3 records a miss without visible dips. NA means unassessed or unidentifiable.",
    )
    return fig, records


def inference_cost(c):
    fig, (left, right) = canvas(
        "Time spent and mechanism decisions on the same devices",
        c.sub,
        4.24,
        ncols=2,
        top=62,
        bottom=52,
        left=0.205,
        right=0.916,
        wspace=0.33,
    )
    panel(left, "a", "Mean inference time")
    panel(right, "b", "Mechanism accuracy")
    if c.dev:
        unavailable(left)
        unavailable(right)
        return fig, [dict(arm=a, n=0, status="unavailable") for a in COST]
    source = []
    time_ceiling = 0.0
    for i, a in enumerate(COST):
        rows = c.arm(a)
        times = [float(r["seconds"]) + float(r["tool_seconds"]) for r in rows]
        seconds = np.mean(times)
        time_ceiling = max(seconds, time_ceiling)
        k, n = stat(rows, "mechanism_ok")
        p = fraction(k, n)
        low, high = np.asarray(interval(k, n)) * 100
        source.append(
            dict(
                arm=a,
                n=n,
                mean_seconds=seconds,
                median_seconds=np.median(times),
                model_seconds=sum(float(r["seconds"]) for r in rows),
                tool_seconds=sum(float(r["tool_seconds"]) for r in rows),
                requests=sum(int(r["calls"]) for r in rows),
                tools=sum(int(r["tools"]) for r in rows),
                mechanism_correct=k,
                percent=pct(k, n),
                lower95=low,
                upper95=high,
            )
        )
        left.barh(i, seconds, color=ACCENT[a], height=0.5)
        left.text(
            1.025,
            i,
            f"{seconds:.2f}",
            transform=left.get_yaxis_transform(),
            va="center",
            fontsize=8.1,
        )
        right.hlines(i, low, high, color=ACCENT[a], lw=1.7)
        right.plot(
            p, i, marker="D", ms=5, ls="", color=ACCENT[a], mec="white", mew=0.45
        )
        right.text(
            1.025,
            i,
            pct(k, n),
            transform=right.get_yaxis_transform(),
            va="center",
            fontsize=8.1,
        )
    left.set(
        ylim=(len(COST) - 0.5, -0.5),
        yticks=np.arange(len(COST)),
        yticklabels=[LABELS[a] for a in COST],
        xlim=(0, 1.06 * time_ceiling + 0.01),
        xlabel="Seconds per device",
    )
    # The dot plot can have very narrow intervals at the full sample size.
    # Set its range from the interval endpoints so that both ends are legible.
    low = min(r["lower95"] for r in source)
    high = max(r["upper95"] for r in source)
    step = 5 if high - low <= 20 else 10 if high - low <= 40 else 25
    ticks = np.arange(np.floor(low / step), np.ceil(high / step) + 1) * step
    right.set(
        ylim=left.get_ylim(),
        yticks=[],
        xlim=(ticks[0] - 0.18 * step, ticks[-1] + 0.18 * step),
        xticks=ticks,
        xlabel="Accepted answers (%)",
    )
    for ax in (left, right):
        ax.grid(axis="x", color=GRID, lw=0.5)
    note(
        fig,
        "Includes failed attempts and requested tools. D includes its provisional response. Whiskers show marginal 95% exact intervals.",
    )
    return fig, source


BUILDERS = {
    "1": architecture,
    "2": tasks,
    "3": bridge,
    "4": confusion,
    "5": risk,
    "6": information,
    "7": flags,
    "8": inference_cost,
}


def render(c, out, numbers=tuple(BUILDERS), audit=None):
    out.mkdir(parents=True, exist_ok=True)
    for num in numbers:
        fig, source = BUILDERS[num](c)
        name = "fig" + num
        fig.canvas.draw()
        if audit:
            from audit_panel_alignment import require_matplotlib_panel_alignment

            audit.mkdir(parents=True, exist_ok=True)
            require_matplotlib_panel_alignment(
                fig,
                json_out=audit / (name + ".alignment.json"),
                tolerance_pt=1.5,
                gutter_tolerance_pt=1.5,
                strict=True,
            )
            fig.savefig(audit / (name + ".svg"), metadata={"Date": None})
        fig.savefig(
            out / (name + ".pdf"), metadata={"CreationDate": None, "ModDate": None}
        )
        fig.savefig(out / (name + ".png"), dpi=600)
        plt.close(fig)
        with (out / (name + ".csv")).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=list(dict.fromkeys(k for r in source for k in r)),
                lineterminator="\n",
            )
            writer.writeheader()
            writer.writerows(source)
        print(name, len(source), "source rows", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", action="store_true")
    parser.add_argument("--source", type=Path, default=RESULTS)
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--audit", type=Path, help="Optional local layout auditor directory"
    )
    parser.add_argument(
        "--only", nargs="+", choices=tuple(BUILDERS), default=tuple(BUILDERS)
    )
    args = parser.parse_args()
    destination = args.out or (
        STATE / "figures" / "dev" if args.development else HERE / "figures"
    )
    if args.development and destination.resolve() == (HERE / "figures").resolve():
        raise ValueError("Use a separate directory for development previews")
    c = Cohort(args.source, "development" if args.development else "sealed")
    render(c, destination, args.only, args.audit)


if __name__ == "__main__":
    main()
