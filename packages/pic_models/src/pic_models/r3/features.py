"""Descriptive features of locked spectra. Never select a fit using a withheld point."""

import csv
import numpy as np
from .io import read, table


def width(x, y, center):
    # Fixed 1.4 nm neighborhood, shoulder 90th-percentile in linear power.
    mask = abs(x - center) < 0.7
    if mask.sum() < 10:
        return None
    a = x[mask]
    p = 10 ** (y[mask] / 10)
    j = p.argmin()
    half = 0.5 * (p[j] + np.percentile(p, 90))
    v = np.flatnonzero(p[:j] >= half)
    w = np.flatnonzero(p[j:] >= half)
    if len(v) == 0 or len(w) == 0:
        return None
    return float(a[j]), float(a[j + w[0]] - a[v[-1]])


def features(a, dest):
    rows = []
    rep = []
    sensitivity = []
    reference = {}
    for fold in ["preflight", "holdout"]:
        for f in sorted((a / "arrays" / fold).glob("*.json.gz")):
            item = read(f)
            base = item["base"]
            name = base["id"]
            g = item["tracks"]["B"]
            pick = np.searchsorted(item["ix"], g["test"])
            x = np.array(item["x"])[pick]
            y = np.array(item["y"])[pick]
            for win, b in item["features"].items():
                sensitivity.append(
                    dict(
                        id=name,
                        win=win,
                        n=b["n"],
                        mean_GHz=b["mean"],
                        reg_GHz=b["reg"],
                        edge_nm=b["edge"],
                        depth_db=b["depth"],
                    )
                )
            s = item["features"]["1" if base["family"] == "ring" else "41"]
            if base["family"] != "ring":
                continue
            if not s["reg"]:
                continue
            if name.endswith("_rescan"):
                old = reference.get(base["group"])
                if old:
                    diffs = [
                        min(abs(np.array(s["positions"]) - v)) for v in old["positions"]
                    ]
                    rep.append(
                        dict(
                            group=base["group"],
                            role=base["role"],
                            die=base["die"],
                            first_GHz=old["reg"],
                            second_GHz=s["reg"],
                            first_dips=old["n"],
                            second_dips=s["n"],
                            median_nearest_pm=1000 * np.median(diffs),
                            delta_pct=100 * (s["reg"] / old["reg"] - 1),
                            masked=base["excluded"],
                        )
                    )
            else:
                reference[name] = s
            for k in ("A0", "B1", "B2"):
                yh = (
                    np.median([g["pred"][b] for b in ("low", "B1", "high")], axis=0)
                    if k == "B2"
                    else np.array(g["pred"][k])
                )
                results = []
                for center in s["positions"]:
                    if not (1522.7 <= center <= 1567.3):
                        continue
                    b = width(x, y, center)
                    h = width(x, yh, center)
                    if b and h:
                        results.append([abs(b[0] - h[0]) * 1e3, abs(b[1] - h[1]) * 1e3])
                rows.append(
                    dict(
                        **base,
                        model=k,
                        n_dips=s["n"],
                        paired=len(results),
                        center_mae_pm=np.mean(results, axis=0)[0] if results else None,
                        width_mae_pm=np.mean(results, axis=0)[1] if results else None,
                    )
                )
    table(dest / "sensitivity.csv", sensitivity)
    table(dest / "repeats.csv", rep)
    table(dest / "linewidth.csv", rows)
    # Each A4 die is a cluster. openEBL is one unidentified substrate block.
    study = list(csv.DictReader((a / "real/holdout/devices.csv").open()))
    grouped = []
    for track in "ABC":
        metric = "APE_pct" if track == "A" else "rmse_db"
        for key in ["", "5", "29", "32", "35", "pooled_IME"]:
            batch = [
                r
                for r in study
                if r["state"] == "SPECTRUM"
                and r["track"] == track
                and (r["die"] == key or key == "pooled_IME" and r["family"] == "ring")
            ]
            scores = {
                m: [float(r[metric]) for r in batch if r["method"] == m and r[metric]]
                for m in ("A0", "B1", "B2", "linear")
            }
            a0, b1 = map(np.array, [scores["A0"], scores["B1"]])
            grouped.append(
                dict(
                    track=track,
                    group=key or "openEBL",
                    metric=metric,
                    n=len(a0),
                    **{m: np.mean(v) if v else None for m, v in scores.items()},
                    better=(b1 < a0).sum(),
                    difference=np.mean(b1 - a0),
                )
            )
    table(dest / "by_die.csv", grouped)
    return dict(repeated=len(rep), features=len(rows))
