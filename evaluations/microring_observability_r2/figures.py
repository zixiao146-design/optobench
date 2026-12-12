"""Render publication figures from measured spectra and sealed R2 results."""

import argparse
import csv
import gzip
import json
from pathlib import Path
from functools import lru_cache

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
from scipy.signal import find_peaks

from benchmarks.microring_v02.measurements import HOLDOUT_BLOCKS
from evaluations.microring_real_chips.observations import morphology

from .sampling import BUDGETS

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SOURCE = HERE.parent / "real_chip_feasibility" / "results"
WIDTH = 183 / 25.4
INK = "#182F40"
MUTED = "#476171"
BLUE = "#23628C"
ORANGE = "#B34217"
TEAL = "#007A70"
PLUM = "#854998"
GOLD = "#AB740E"
BLOCK = "#DBE2EE"
GUARD = "#F1F3F7"
GRID = "#DCE4E9"
STYLE = {
    "M5": ("R1 mask", INK, "o", "--"),
    "M1": ("Uniform", BLUE, "s", "-"),
    "M2": ("Central", PLUM, "^", "-."),
    "M3": ("Multiscale", GOLD, "D", ":"),
    "M4": ("Adaptive", TEAL, "v", "-"),
}
mpl.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "font.size": 8.5,
        "axes.labelsize": 9,
        "axes.linewidth": 0.6,
        "axes.edgecolor": MUTED,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "legend.frameon": False,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "savefig.facecolor": "white",
        "axes.axisbelow": True,
        "path.simplify": False,
    }
)


def rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        yield from csv.DictReader(stream)


def canvas(
    title,
    subtitle,
    height,
    nrows=1,
    ncols=1,
    *,
    top=62,
    bottom=42,
    left=0.108,
    right=0.97,
    hspace=0.5,
    wspace=0.29,
):
    fig, axes = plt.subplots(nrows, ncols, figsize=(WIDTH, height), squeeze=False)
    fig.subplots_adjust(
        left=left,
        right=right,
        top=1 - top / (height * 72),
        bottom=bottom / (height * 72),
        hspace=hspace,
        wspace=wspace,
    )
    fig.text(
        0.025, 1 - 8 / (height * 72), title, fontsize=12.4, weight="bold", va="top"
    )
    fig.text(
        0.025, 1 - 26 / (height * 72), subtitle, fontsize=8.4, va="top", color=MUTED
    )
    return fig, axes.flatten()


def panel(ax, letter, title, *, inset=0.0):
    ax.text(
        inset,
        1.065,
        letter,
        transform=ax.transAxes,
        weight="bold",
        fontsize=10,
        va="bottom",
    )
    ax.text(
        inset + 0.042 * WIDTH * ax.figure.dpi / ax.bbox.width,
        1.065,
        title,
        transform=ax.transAxes,
        weight="bold",
        fontsize=9.3,
        va="bottom",
    )


def key(fig, artists, top=41):
    fig.legend(
        handles=artists,
        loc="upper center",
        ncol=len(artists),
        fontsize=8.2,
        bbox_to_anchor=(0.5, 1 - top / (fig.get_figheight() * 72)),
        borderaxespad=0,
        borderpad=0,
        handlelength=2.5,
        columnspacing=1.75,
        handletextpad=0.55,
    )


def note(fig, text):
    fig.text(0.025, 0.015, text, fontsize=7.8, va="bottom", color=MUTED)


def mask(ax, half, guard):
    scale = half / 0.32
    for lo, hi in HOLDOUT_BLOCKS:
        ax.axvspan(
            (lo - guard) * scale, (hi + guard) * scale, fc=GUARD, lw=0, zorder=-2
        )
    for lo, hi in HOLDOUT_BLOCKS:
        ax.axvspan(lo * scale, hi * scale, fc=BLOCK, lw=0, zorder=-1)


def paired_spectra():
    from .realdata import FEAS, r1_data, wang

    observed = next(w for w in wang(FEAS, {}) if w["id"] == "Wang-049")
    controls = [
        w for w in r1_data({"exclusions": []}, keys=["17349057"]) if w["engineered"]
    ]
    if len(controls) != 2:
        raise ValueError("Expected both registered engineered resonances")
    engineered = max(controls, key=lambda w: w["center"])
    for frame in (observed, engineered):
        normalized = np.asarray(frame["initial"]["x"])
        full = frame["full_x"]
        locs = np.argmin(abs(normalized[:, None] - full[None, :]), axis=1)
        if len(np.unique(locs)) != 49:
            raise ValueError("R1 opening does not contain 49 distinct native readings")
        np.testing.assert_allclose(full[locs], normalized, rtol=0, atol=1e-14)
        np.testing.assert_allclose(
            frame["full_p"][locs] / frame["scale"],
            frame["initial"]["values"],
            rtol=0,
            atol=1e-14,
        )
    # Verify both registered minima remain inside the blocks, not just in their guards.
    pair = morphology(engineered["full_x"], engineered["full_p"] / engineered["scale"])
    peaks = find_peaks(
        -engineered["full_p"] / engineered["scale"],
        prominence=5 * pair["wing_mad_sigma"],
        distance=3,
    )[0]
    if len(peaks) != 2 or not all(
        any(lo <= x <= hi for lo, hi in HOLDOUT_BLOCKS)
        for x in engineered["full_x"][peaks]
    ):
        raise ValueError("Engineered minima are not in the R1 holdouts")
    fig, axes = canvas(
        "What the 49-point opening leaves unseen",
        "Measured through power   /   Each trace and its opening use the same frozen wing normalization.",
        5.1,
        2,
        top=78,
        bottom=48,
        hspace=0.59,
    )
    key(
        fig,
        [
            Line2D([], [], c=BLUE, lw=1.1, label="All native readings"),
            Line2D(
                [],
                [],
                ls="",
                marker="o",
                ms=4.2,
                mec=ORANGE,
                mfc="white",
                label="49 opening points",
            ),
            Patch(facecolor=BLOCK, label="R1 holdout blocks"),
            Patch(facecolor=GUARD, ec=GRID, label="Guard bands"),
        ],
    )
    for ax, data, unit in zip(
        axes, [observed, engineered], ["MHz", "GHz"], strict=True
    ):
        factor = 1.0 if unit == "MHz" else 0.001
        half = data["half"] * factor
        mask(ax, half, data["guard"])
        x = np.asarray(data["full_x"]) * half / 0.32
        p = np.asarray(data["full_p"]) / data["scale"]
        init = data["initial"]
        ax.plot(x, p, color=BLUE, lw=0.8 if unit == "MHz" else 0.45)
        ax.plot(
            np.asarray(init["x"]) * half / 0.32,
            init["values"],
            ls="",
            marker="o",
            ms=3.7,
            mfc="white",
            mec=ORANGE,
            mew=0.85,
            clip_on=False,
        )
        ax.set(
            xlim=(-half, half),
            xlabel=f"Frequency offset ({unit})",
            ylabel="Normalized power",
        )
        ax.set_ylim((0.51, 1.08) if unit == "MHz" else (-0.035, 1.105))
        ax.set_xticks(np.linspace(-half, half, 9 if unit == "MHz" else 7))
        ax.set_yticks([0.6, 0.8, 1] if unit == "MHz" else [0, 0.25, 0.5, 0.75, 1])
    panel(
        axes[0],
        "a",
        f"Wang, window 49    /    {len(observed['full_x']):,} readings, physical splitting unverified",
    )
    panel(
        axes[1],
        "b",
        f"Ulanov, engineered control    /    {len(engineered['full_x']):,} readings, both minima held out",
    )
    note(
        fig,
        "Two different devices. The optical frequency and power scales differ between panels.",
    )
    return fig


def omitted_point():
    original = np.genfromtxt(SOURCE / "example-opening.csv", names=True, delimiter=",")
    x, p = original["offset_mhz"], original["normalized_power"]
    norm = x * 0.32 / 400
    full = morphology(norm, p)
    sigma = full["wing_mad_sigma"]
    a, b = find_peaks(-p, prominence=5 * sigma, distance=3)[0]
    rise = np.max(p[a : b + 1]) - max(p[a], p[b])
    flips = []
    changes = []
    fixed = []
    for i in range(len(x)):
        keep = np.arange(len(x)) != i
        pos, y = x[keep], p[keep]
        result = morphology(norm[keep], y)
        flips.append(not result["two_valleys"])
        changes.append(5 * result["wing_mad_sigma"])
        # A counterfactual sensor threshold, holding only the original wing MAD fixed.
        peaks = find_peaks(-y, prominence=5 * sigma, distance=3)[0]
        detected = any(
            j - k >= 3
            and y[k : j + 1].max() - max(y[j], y[k]) > 5 * sigma
            and np.max(np.diff(pos[k : j + 1])) < 0.65 * (pos[j] - pos[k])
            for k, j in zip(peaks, peaks[1:])
        )
        fixed.append(not detected)
    flips, fixed, changes = map(np.asarray, (flips, fixed, changes))
    checks = [r for r in rows(RESULTS / "real" / "loocv.csv") if r["id"] == "Wang-049"]
    np.testing.assert_array_equal([int(r["index"]) for r in checks], np.arange(len(x)))
    np.testing.assert_allclose(
        [float(r["offset_mhz"]) for r in checks], x, atol=1e-12, rtol=0
    )
    np.testing.assert_allclose(
        [float(r["power"]) for r in checks], p, atol=1e-12, rtol=0
    )
    np.testing.assert_array_equal([int(r["flip"]) for r in checks], flips)
    lost_at_fixed = " and ".join(map(str, np.flatnonzero(fixed)))
    if not np.all(~fixed | flips):
        raise ValueError("Deletion groups are not nested for this measured window")
    groups = [
        (~flips, "Retained", BLUE, "o"),
        (flips & ~fixed, "Lost when noise is re-estimated", ORANGE, "s"),
        (fixed, "Lost even at fixed noise", PLUM, "D"),
    ]
    fig, axes = canvas(
        f"{flips.sum()} of {len(x)} one-point deletions overturn the two-valley call",
        "Measured Wang window 49   /   Each deletion starts from the original opening. Indices begin at zero.",
        4.95,
        2,
        top=80,
        bottom=51,
        hspace=0.49,
    )
    key(
        fig,
        [
            Line2D([], [], marker=m, ms=4.6, c=c, ls="", label=f"{name} ({g.sum()})")
            for g, name, c, m in groups
        ],
    )
    ax, lower = axes
    panel(ax, "a", "Original opening, coloured by the effect of each deletion")
    panel(lower, "b", "Detection threshold after each deletion")
    z = np.arange(len(x))
    for sel, _, c, m in groups:
        ax.plot(z[sel], p[sel], ls="", marker=m, ms=4.3, c=c)
        lower.plot(z[sel], changes[sel], ls="", marker=m, ms=4.3, c=c)
    lower.axhline(rise, ls="--", color=INK, lw=0.85)
    for axis in axes:
        axis.set_xlim(-1, 49)
        axis.set_xticks(range(0, 49, 4))
        axis.set_axisbelow(True)
    ax.set(
        ylabel="Normalized power",
        ylim=(0.535, 1.09),
        yticks=[0.6, 0.8, 1],
        xlabel="Index of original point",
    )
    lower.set(
        xlabel="Index of removed point",
        ylabel="5 × wing noise",
        ylim=(0.068, 0.0895),
        yticks=[0.070, 0.075, 0.080, 0.085],
    )
    note(
        fig,
        f"Dashed line, original rebound ({rise:.4f}). At a fixed threshold of {5 * sigma:.4f}, only deletions {lost_at_fixed} remove the call.",
    )
    return fig


def series_key(fig, include_dense=False):
    artists = [
        Line2D([], [], color=c, ls=ls, marker=m, ms=4.2, lw=1.1, label=f"{k}  {name}")
        for k, (name, c, m, ls) in STYLE.items()
    ]
    if include_dense:
        artists.append(
            Line2D([], [], color=ORANGE, marker="X", ms=5.6, ls="", label="M7  Dense")
        )
    key(fig, artists)


def curves(ax, scores, dense=None):
    ticks = list(map(str, BUDGETS))
    for i, (method, (_, colour, marker, ls)) in enumerate(STYLE.items()):
        location = np.arange(len(ticks)) + (i - 2) * 0.092
        y = [scores.get((method, b), np.nan) for b in BUDGETS]
        # The slight horizontal dodge separates observations at identical costs.
        ax.plot(
            location,
            y,
            c=colour,
            ms=4.1,
            marker=marker,
            ls=ls,
            lw=1.05,
            markeredgecolor="white",
            markeredgewidth=0.35,
        )
    if dense is not None:
        ticks.append("1,025")
        ax.plot(len(ticks) - 1, dense, c=ORANGE, ms=5.8, marker="X", ls="")
    else:
        ticks = ticks[:-1]
    ax.set(
        xlim=(-0.45, len(ticks) - 0.55), xticks=np.arange(len(ticks)), xticklabels=ticks
    )
    ax.grid(axis="y", color=GRID, lw=0.5)
    ax.set_xlabel("Power readings")


def retention():
    by_plan = {
        (r["method"], int(r["budget"])): r
        for r in rows(RESULTS / "real" / "summary.csv")
        if r["scope"] == "Wang/all" and r["budget"] != "all"
    }
    r1 = by_plan["M0", 49]
    n = int(r1["total"])
    pos = int(r1["dense_positive"])
    complete = {k: v for k, v in by_plan.items() if int(v["n"]) == n}
    if any(k[1] == 385 or int(v["dense_positive"]) != pos for k, v in complete.items()):
        raise ValueError("Unexpected change in the reference cohort or budget support")
    fig, axes = canvas(
        "How sampling changes the appearance of two valleys",
        f"Measured Wang data   /   {n} windows on one chip, compared with the two-valley call on all native readings.",
        3.77,
        1,
        2,
        top=78,
        bottom=50,
        wspace=0.32,
        left=0.099,
    )
    series_key(fig)
    for ax, (key, lab, name, denom, high) in zip(
        axes,
        [
            ("retained", "a", "Retained", pos, 100),
            ("added", "b", "Newly called", n - pos, 6),
        ],
        strict=True,
    ):
        panel(ax, lab, f"{name}   /   {denom} windows")
        scores = {k: 100 * int(v[key]) / denom for k, v in complete.items()}
        curves(ax, scores)
        ax.set(
            ylabel="Windows (%)",
            ylim=(-0.035 * high, high * 1.035),
            yticks=np.linspace(0, high, 5 if high > 10 else 4),
        )
    note(
        fig,
        f"M5 at 49 points equals M0. Only complete sets of {n} windows are shown. No design covers every window at 385 points.",
    )
    return fig


@lru_cache(maxsize=1)
def simulation():
    columns = {
        "group": str,
        "kind": str,
        "span": float,
        "resolution": float,
        "step": float,
        "eligible": int,
        "visible": int,
        "alarm": int,
        "morph": int,
        "rmse": float,
        "cause": str,
    }
    # Calibration controls share the two twins in one row of M0.
    channels = ("power", "known", "unknown", "independent", "shared")
    direction = [k + "_" + m for k in channels for m in ("cover", "brier")]
    by_plan = {}
    for row in rows(RESULTS / "sealed.csv.gz"):
        b = int(row["budget"])
        if b != int(row["cost"]):
            raise ValueError("Billed cost differs from panel labels")
        key = (row["method"], b)
        if key not in by_plan:
            by_plan[key] = {k: [] for k in columns}
            if key[0] == "M0":
                by_plan[key].update({field: [] for field in direction})
            if b == 49:
                by_plan[key]["corrected_alarm"] = []
        if b == 49:
            by_plan[key]["corrected_alarm"].append(int(row["corrected_alarm"]))
        if key[0] == "M0":
            for field in direction:
                by_plan[key][field].append(float(row[field] or "nan"))
        for name, kind in columns.items():
            by_plan[key][name].append(kind(row[name]))
    base = by_plan["M0", 49]
    if len(set(base["group"])) != len(base["group"]):
        raise ValueError("Repeated group in the held-out panel")
    for k in ("visible", "morph", "alarm", "rmse"):
        if by_plan["M5", 49][k] != base[k]:
            raise ValueError("M5 at 49 must equal M0")
        for count in BUDGETS:
            if by_plan["M1", count][k] != by_plan["M6", count][k]:
                raise ValueError("M6 must reproduce the M1 opening")
    for arm in by_plan.values():
        if any(
            arm[key] != base[key]
            for key in ("group", "kind", "eligible", "span", "resolution")
        ):
            raise ValueError("Unpaired simulation groups")
    return {
        plan: {k: np.asarray(v) for k, v in arm.items()}
        for plan, arm in by_plan.items()
    }


def ablation():
    sim = simulation()
    eligible = sim["M0", 49]["eligible"] == 1
    n = int(eligible.sum())
    fig, (ax,) = canvas(
        "Removing, reallocating and adding readings",
        f"Held-out simulation   /   Paired changes in registered recall on {n:,} devices with a resolved target.",
        5.92,
        top=55,
        bottom=48,
        left=0.34,
        right=0.78,
    )
    experiments = [
        ("Mask", BLUE, "s", [("M5", "M1", 49, 49), ("M5", "M1", 385, 385)]),
        ("Position", TEAL, "o", [("M1", m, 49, 49) for m in ("M2", "M3", "M4")]),
        (
            "Count",
            PLUM,
            "D",
            [("M1", "M1", a, b) for a, b in zip(BUDGETS, BUDGETS[1:])]
            + [("M5", "M5", 49, 385)],
        ),
    ]
    paired = []
    removal = list(rows(RESULTS / "sealed-removal.csv"))
    costs = json.loads((RESULTS / "sealed-removal.json").read_text())["counts"]
    np.testing.assert_array_equal(
        [r["group"] for r in removal], sim["M0", 49]["group"][eligible]
    )
    path = ["49-full", "49-blocks", "49-guard", "M0"]
    calls = {k: np.array([int(r[k]) for r in removal]) for k in path}
    np.testing.assert_array_equal(calls["49-full"], sim["M1", 49]["visible"][eligible])
    np.testing.assert_array_equal(calls["M0"], sim["M0", 49]["visible"][eligible])
    paired.append(
        (
            "Cuts",
            ORANGE,
            "^",
            [
                (
                    f"{description} ({costs[a]['points']} to {costs[b]['points']})",
                    calls[b] - calls[a],
                )
                for description, a, b in zip(
                    ("Blocks", "Guards", "Regrid"), path[:-1], path[1:], strict=True
                )
            ],
        )
    )
    for label, colour, marker, arms in experiments:
        paired.append(
            (
                label,
                colour,
                marker,
                [
                    (
                        f"{a} ({p})  to  {b} ({q})",
                        (sim[b, q]["visible"] - sim[a, p]["visible"])[eligible],
                    )
                    for a, b, p, q in arms
                ],
            )
        )
    points = []
    y = 0
    for label, colour, marker, pairs in paired:
        ax.text(
            -0.69,
            y,
            label,
            transform=ax.get_yaxis_transform(),
            va="center",
            weight="bold",
            color=colour,
        )
        for arms, diff in pairs:
            # Preregistered secondary paired estimates use physical groups as units.
            mean = 100 * diff.mean()
            half = 1.96 * 100 * diff.std(ddof=1) / np.sqrt(n)
            lo, hi = mean - half, mean + half
            points.extend([lo, hi, mean])
            ax.hlines(y, lo, hi, color=colour, lw=1.15)
            ax.plot(
                mean,
                y,
                color=colour,
                marker=marker,
                ms=3.6,
                markeredgewidth=1.1,
                markerfacecolor="none",
                ls="",
            )
            ax.text(-0.454, y, arms, transform=ax.get_yaxis_transform(), va="center")
            ax.text(
                1.045,
                y,
                f"{mean:+.2f}  [{lo:+.2f}, {hi:+.2f}]",
                transform=ax.get_yaxis_transform(),
                va="center",
                fontsize=8,
            )
            y += 1
        if label != "Count":
            ax.axhline(
                y - 0.25, color=GRID, lw=0.55, clip_on=False, xmin=-0.69, xmax=1.42
            )
        y += 0.5
    ax.text(
        -0.454, 1.035, "From  /  to  (readings)", weight="bold", transform=ax.transAxes
    )
    ax.text(1.045, 1.035, "Change  [95% CI]", weight="bold", transform=ax.transAxes)
    ax.set(
        xlim=(min(points) - 3, max(points) + 4),
        ylim=(y - 1, -0.5),
        yticks=[],
        xlabel="Recall change (percentage points)",
    )
    ax.spines["left"].set_visible(False)
    ax.axvline(0, c=MUTED, lw=0.8, ls="--", zorder=-1)
    ax.grid(axis="x", lw=0.45, color=GRID)
    note(
        fig,
        "Drop blocks, then guards, then use M0 outside the mask. Exploratory paired intervals use the group mean ± 1.96 SE.",
    )
    return fig


def resolution():
    arm = simulation()["M1", 49]
    use = arm["span"] > 0
    real_span = arm["span"][use]
    horizontal = real_span / arm["step"][use]
    vertical = real_span / arm["resolution"][use]
    bounds = np.array([0, 1, 2, 4, 8, 16, np.inf])
    labels = ["<1", "1–2", "2–4", "4–8", "8–16", "≥16"]
    grid = np.arange(len(labels))

    def counts(weights=None):
        return np.histogram2d(
            vertical, horizontal, bins=(bounds, bounds), weights=weights
        )[0].astype(int)

    n = counts()
    cmap = mpl.colors.LinearSegmentedColormap.from_list(
        "probability", ["#EBF3F6", "#7CB4CB", "#134669"]
    )
    fig, axes = canvas(
        "Resolution and sampling constrain two-valley visibility",
        f"Held-out simulation   /   All {use.sum():,} devices with backscattering. Each cell shows hits / devices at the same physical scales.",
        4.35,
        ncols=2,
        top=74,
        bottom=54,
        wspace=0.17,
        left=0.108,
    )
    key(
        fig,
        [Patch(color=cmap(t), label=f"{100 * t:.0f}%") for t in np.arange(5) * 0.25]
        + [Patch(color=GRID, label="No devices")],
    )
    for ax, label, title, metric in zip(
        axes,
        ("a", "b"),
        ("Clean dense spectrum", "Uniform, 49 noisy readings"),
        ("eligible", "visible"),
        strict=True,
    ):
        panel(ax, label, title)
        k = counts(arm[metric][use])
        rate = np.divide(k, n, out=np.full_like(n, np.nan, dtype=float), where=n > 0)
        ax.set_facecolor(GRID)
        ax.imshow(
            rate,
            vmin=0,
            vmax=1,
            interpolation="nearest",
            origin="lower",
            aspect="auto",
            cmap=cmap,
        )
        for i, j in np.ndindex(n.shape):
            if n[i, j]:
                ax.text(
                    j,
                    i,
                    f"{k[i, j]}/{n[i, j]}",
                    va="center",
                    ha="center",
                    fontsize=7.0,
                    color="white" if rate[i, j] > 0.66 else INK,
                )
        for t in grid[:-1] + 0.5:
            ax.axhline(t, c="white", lw=1.2)
            ax.axvline(t, c="white", lw=1.2)
        ax.set(
            xticks=grid,
            xticklabels=labels,
            yticks=grid,
            yticklabels=labels,
            xlabel="Splitting / median 49-point step",
        )
        ax.tick_params(length=0)
        ax.spines[["bottom", "left"]].set_visible(False)
    axes[0].set_ylabel("Splitting / instrument FWHM")
    note(
        fig,
        "In phase units, splitting is twice the backscattering parameter. Both axes show ratios. Lower bin edges are inclusive.",
    )
    return fig


def costs():
    sim = simulation()
    base = sim["M0", 49]
    eligible = base["eligible"] == 1
    single = np.isin(base["kind"], ["single", "critical"])
    fig, axes = canvas(
        "Diagnostic performance and prediction error by reading budget",
        f"Held-out simulation   /   {len(single):,} devices. Costs count diagnosis only. All methods share an independent test scan.",
        6.28,
        nrows=2,
        ncols=2,
        top=79,
        bottom=51,
        wspace=0.30,
        hspace=0.49,
        left=0.10,
    )
    series_key(fig, True)
    for ax, (label, title, metric, where, unit) in zip(
        axes,
        [
            ("a", "Registered two-valley recall", "visible", eligible, "Recall (%)"),
            ("b", "Morphology false alarms", "morph", single, "False alarms (%)"),
            ("c", "Fit false alarms", "alarm", single, "False alarms (%)"),
            (
                "d",
                "Repeat-scan prediction",
                "rmse",
                np.ones(len(single), bool),
                "Mean power RMSE",
            ),
        ],
        strict=True,
    ):
        panel(ax, label, f"{title}   /   {where.sum():,}")
        values = {}
        for k, arm in sim.items():
            metric_values = arm[metric][where]
            values[k] = (
                metric_values.mean()
                if metric == "rmse"
                else 100 * (metric_values == 1).mean()
            )
        curves(ax, values, values["M7", 1025])
        ax.set_ylabel(unit)
        if label == "a":
            ax.set(ylim=(-3, 105), yticks=[0, 25, 50, 75, 100])
        if label in "bc":
            step = 2 if label == "b" else 10
            up = max(10, step * np.ceil(max(values.values()) / step))
            ax.set(ylim=(-0.03 * up, 1.06 * up), yticks=np.arange(0, up + 0.01, step))
        if label == "d":
            up = 0.01 * np.ceil(max(values.values()) / 0.01)
            ax.set(ylim=(0, 1.025 * up), yticks=np.arange(0, up + 0.001, 0.02))
    note(
        fig,
        "M0 coincides with M5 at 49 readings. M6 shares the M1 opening. Panels b and c use the same true single-mode groups.",
    )
    return fig


def losses():
    arm = simulation()["M0", 49]
    use = arm["span"] > 0
    detected = arm["visible"][use].sum()
    missing = arm["cause"][use & (arm["visible"] == 0)]
    categories = [
        ("intrinsic", "Ideal spectrum", "No qualifying pair before blur", MUTED),
        ("resolution", "Instrument blur", "Target lost after convolution", MUTED),
        ("quantization", "Quantization", "Restored without rounding", PLUM),
        ("noise", "Readout noise", "Restored on the clean grid", PLUM),
        ("mask", "R1 mask", "Clean uniform grid restores pair", TEAL),
        ("sampling", "Grid density", "Clean dense grid restores pair", TEAL),
        (
            "residual",
            "Unresolved cause",
            "Dense-grid call still absent",
            ORANGE,
        ),
    ]
    n = len(missing)
    if not set(missing).issubset({k[0] for k in categories}):
        raise ValueError("Unknown missed-target category")
    fig, (ax,) = canvas(
        "Why a doublet goes undetected in the 49-point opening",
        f"Held-out simulation   /   M0 detected {detected:,} of {use.sum():,} devices with backscattering. Each of the {n:,} misses appears once.",
        3.67,
        top=56,
        bottom=49,
        left=0.253,
        right=0.555,
    )
    ax.text(
        -0.77, 1.05, "First applicable cause", weight="bold", transform=ax.transAxes
    )
    ax.text(1.05, 1.05, "Misses (%)", weight="bold", transform=ax.transAxes)
    ax.text(1.61, 1.05, "Counterfactual check", weight="bold", transform=ax.transAxes)
    for i, (code, label, condition, c) in enumerate(categories):
        k = int((missing == code).sum())
        rate = 100 * k / n
        trans = ax.get_yaxis_transform()
        ax.text(
            -0.77, i, f"{i + 1}", color=c, weight="bold", transform=trans, va="center"
        )
        ax.text(-0.65, i, label, transform=trans, va="center")
        ax.barh(i, rate, height=0.58, color=c)
        ax.text(1.05, i, f"{k:,}  ({rate:.1f}%)", transform=trans, va="center")
        ax.text(1.61, i, condition, transform=trans, va="center", fontsize=8.2)
    ax.set(
        xlim=(0, 100),
        ylim=(len(categories) - 0.5, -0.5),
        yticks=[],
        xticks=[0, 25, 50, 75, 100],
        xlabel="Share of misses (%)",
    )
    ax.grid(axis="x", lw=0.55, color=GRID)
    note(
        fig,
        "Attribution depends on test order. The analysis ends at morphology, before numerical fitting or model inference.",
    )
    return fig


def control_panel(ax, ylabels, a, b, first, second):
    y = np.arange(len(ylabels))
    ax.hlines(y, a, b, color="#ACBFCC", lw=1)
    ax.scatter(
        a,
        y,
        c=first,
        marker="o",
        s=np.where(np.asarray(a) == b, 66, 27),
        zorder=3,
        edgecolor="white",
        lw=0.5,
    )
    ax.scatter(b, y, c=second, marker="D", s=21, zorder=4, edgecolor="white", lw=0.5)
    ax.set(ylim=(len(ylabels) - 0.5, -0.5), yticks=y, yticklabels=ylabels)
    ax.tick_params(axis="y", length=0, labelsize=8)
    ax.grid(axis="x", color=GRID, lw=0.5)


def controls():
    sim = simulation()
    baseline = sim["M0", 49]
    one = np.isin(baseline["kind"], ["single", "critical"])
    near = baseline["kind"] == "critical"
    split = baseline["eligible"] == 1
    fig, axes = canvas(
        "Fit quality and the value of a phase reference",
        "Held-out simulation   /   Top row, identical 49 power readings per design. Bottom row, separate phase-reference controls.",
        6,
        nrows=2,
        ncols=2,
        top=80,
        bottom=49,
        wspace=0.40,
        hspace=0.71,
        left=0.14,
    )
    for first, second, top, desc_a, desc_b in [
        (
            MUTED,
            TEAL,
            41,
            "Original numerical fit",
            "Refit with blur and an extra starting point",
        ),
        (
            BLUE,
            ORANGE,
            0.5 * (fig.get_figheight() * 72) + 16,
            f"Single-mode groups ({one.sum():,})",
            f"Near-critical subset ({near.sum():,})",
        ),
    ]:
        key(
            fig,
            [
                Line2D([], [], marker="o", color=first, ms=5, ls="", label=desc_a),
                Line2D([], [], marker="D", color=second, ms=4.4, ls="", label=desc_b),
            ],
            top=top,
        )
    labels = [f"M{i}" for i in range(5)]
    for ax, letter, where, title, unit in [
        (axes[0], "a", one, "Single-mode false alarm", "Doublet selected (%)"),
        (axes[1], "b", split, "Resolved doublet hit", "Doublet selected (%)"),
    ]:
        pair = [
            [100 * (sim[m, 49][metric][where] == 1).mean() for m in labels]
            for metric in ("alarm", "corrected_alarm")
        ]
        control_panel(ax, labels, *pair, MUTED, TEAL)
        panel(ax, letter, f"{title}   /   {where.sum():,}")
        ax.set(
            xlabel=unit,
            xlim=(-2, 44) if letter == "a" else (40, 102),
            xticks=np.arange(0, 41, 10) if letter == "a" else np.arange(40, 101, 15),
        )
    channels = ["power", "unknown", "independent", "shared", "known"]
    labels = [
        "Power only",
        "Unknown bias",
        "Unlinked ref.",
        "Shared ref.",
        "Calibrated",
    ]
    for ax, letter, title, metric in [
        (axes[2], "c", "Branch coverage", "cover"),
        (axes[3], "d", "Probability error", "brier"),
    ]:
        factor = 100 if metric == "cover" else 1
        pair = [
            [factor * baseline[k + "_" + metric][where].mean() for k in channels]
            for where in (one, near)
        ]
        control_panel(ax, labels, *pair, BLUE, ORANGE)
        panel(ax, letter, title)
        if letter == "c":
            ax.set(
                xlabel="Unique attribution (%)",
                xlim=(-3, 103),
                xticks=np.arange(0, 101, 25),
            )
        else:
            ax.set(
                xlabel="Brier score",
                xlim=(-0.01, 0.26),
                xticks=np.arange(0, 0.26, 0.05),
            )
    note(
        fig,
        "Each group averages both swapped twins. Coincident markers indicate equal estimates for the full set and the subset.",
    )
    return fig


def save(fig, name, out, audit):
    out.mkdir(exist_ok=True, parents=True)
    fig.canvas.draw()
    if audit:
        from audit_panel_alignment import require_matplotlib_panel_alignment

        audit.mkdir(parents=True, exist_ok=True)
        fig.savefig(audit / (name + ".svg"), metadata={"Date": None})
        require_matplotlib_panel_alignment(
            fig,
            json_out=audit / (name + ".alignment.json"),
            tolerance_pt=1.5,
            gutter_tolerance_pt=1.5,
            strict=True,
        )
    fig.savefig(out / (name + ".pdf"), metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(out / (name + ".png"), dpi=600)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=RESULTS / "figures")
    parser.add_argument(
        "--audit",
        type=Path,
        help="Save physical panel checks with the optional layout auditor",
    )
    parser.add_argument(
        "--only", nargs="+", choices=list("12345678"), default=list("12345678")
    )
    args = parser.parse_args()
    builders = {
        "1": paired_spectra,
        "2": retention,
        "3": ablation,
        "4": omitted_point,
        "5": resolution,
        "6": costs,
        "7": losses,
        "8": controls,
    }
    for number in args.only:
        save(builders[number](), f"fig{number}", args.out, args.audit)


if __name__ == "__main__":
    main()
