"""Read published spectra from the three already frozen local caches, without writing to them."""

import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import zipfile

import h5py
import numpy as np
from scipy.io import loadmat

HERE = Path(__file__).resolve().parent
PARENT = HERE.parents[2]
os.environ.setdefault(
    "OPTO_REAL_STATE",
    str(PARENT / "optobench-microring-real-chips/.optobench-real-chips"),
)
os.environ.setdefault(
    "OPTOBENCH_V02_STATE", str(PARENT / "optical-spec-agent/.optobench-v02")
)
FEAS = Path(
    os.getenv(
        "OPTO_FEAS_STATE",
        PARENT / "optobench-real-chip-feasibility/.optobench-real-chips/feasibility",
    )
)
from benchmarks.microring_v02 import measurements as v02  # noqa: E402
from evaluations.microring_real_chips import acquire, observations as r1, records  # noqa: E402
from evaluations.real_chip_feasibility import resources, screen  # noqa: E402

NAMES = {
    "5083349": "Twayana",
    "7894620": "Xiang",
    "17349057": "Ulanov",
    "Li": "Li",
    "4273990": "Liu",
    "8125893": "Gao",
    "7529404": "Lei",
    "18164363": "Persia",
    "14922369": "Chen-USTC",
}
R1 = acquire.HERE
ARCHIVES = json.loads(resources.MANIFEST.read_text())
ORIGINS = {
    v["local"]: (record["doi"], v.get("member", v["local"]), v["sha256"])
    for record in ARCHIVES["archives"]
    for v in record["members"]
}
ORIGINS.update(
    {v["local"]: (v["doi"], v["local"], v["sha256"]) for v in ARCHIVES["direct"]}
)
MEMBERS = {row["member"]: row for row in json.loads((R1 / "members.json").read_text())}


def read_rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def record(source, chip, dev, lab, kind, unit, origin):
    doi, member, sha = origin
    return dict(
        source=source,
        chip=chip,
        dev=dev,
        lab=lab,
        kind=kind,
        raw_unit=unit,
        doi=doi,
        member=member,
        sha256=sha,
        license="CC BY 4.0",
    )


def window(meta, index, center, half, dx, p, eligible, **extra):
    full_x = 0.32 * dx / half
    # Recalculate the frozen reader independently for each window before comparing selectors.
    obs, target = r1.observation(dx[eligible], p[eligible], half)
    return dict(
        **meta,
        index=index,
        center=float(center),
        half=float(half),
        full_x=full_x,
        full_p=p,
        x=full_x[eligible],
        p=p[eligible],
        eligible=eligible,
        guard=target["guard"],
        scale=target["normalization"],
        initial=obs["start"]["initial"],
        **extra,
    )


def slice_scan(x, y, center, half, stride):
    lo, hi = np.searchsorted(x, [center - half, center + half], side="left")
    i = np.arange(lo, hi)
    eligible = np.flatnonzero(i % stride != 0) if stride else np.arange(len(i))
    return x[i] - center, y[i], eligible


def wang_metadata(path):
    """Inventory all MATLAB datasets, retaining optical metadata but no serial port ID."""
    data = {}
    with h5py.File(path) as stream:

        def inspect(name, item):
            if isinstance(item, h5py.Dataset):
                row = {"shape": list(item.shape), "dtype": str(item.dtype)}
                if name.startswith("laser/") or name in (
                    "DarkLevel",
                    "offsetFrequency",
                    "offsetIndexInValidData",
                ):
                    val = item[()].ravel()
                    row["value"] = val.item() if val.size == 1 else val.tolist()
                elif name.startswith("#") and not item.dtype.hasobject:
                    row["payload_sha256"] = hashlib.sha256(
                        item[()].tobytes()
                    ).hexdigest()
                data[name] = row

        stream.visititems(inspect)
    return data


def wang(cache, audit):
    files = sorted((cache / "raw/lt").glob("*WG004_pol1_laser?_calibData.mat"))
    if len(files) != 3:
        raise ValueError("Wang needs the complete three-band acquisition")
    bands = [screen.read_band(f) for f in files]
    audit["wang_bands"] = [
        dict(**b[2], sha256=screen.fingerprint(f), metadata=wang_metadata(f))
        for b, f in zip(bands, files, strict=True)
    ]
    x, p, _, segments = bands[0]
    if len(segments) != 1:
        raise ValueError("Wang primary acquisition is nonmonotone")
    h = screen.HALF
    centers, stride = r1.locate(x, p, h)
    mapped = read_rows(Path(screen.__file__).parent / "results/wang-windows.csv")
    if len(centers) != 208 or len(centers) != len(mapped):
        raise ValueError("Wang count mismatch")
    meta = record(
        "Wang",
        "D101_LT_A2/F1/C4",
        "02/WG004/pol1",
        "EPFL et al.",
        "systematic",
        "MHz; trans",
        ORIGINS["lt/" + files[0].name],
    )
    for i, ((c, count), old) in enumerate(zip(centers, mapped, strict=True)):
        repeat = [screen.repeat_morphology(b, c) for b in bands[1:]]
        inside = bool(bands[1][0][0] <= c - h and c + h <= bands[1][0][-1])
        if (
            c != float(old["center_mhz_estimate"])
            or count != int(old["locator_components"])
            or str(inside) != old["laser2_span_contains"]
            or any(
                ("" if v is None else str(v)) != old[f"repeat_laser{j}_two_valleys"]
                for j, v in enumerate(repeat, 2)
            )
        ):
            raise ValueError(f"Wang locator or repeat changed at {i}")
        data = window(
            meta,
            i,
            c,
            h,
            *slice_scan(x, p, c, h, stride),
            id=f"Wang-{i:03d}",
            cohort="Wang",
            components=count,
            stride=stride,
            repeat2_shape=repeat[0],
            repeat3_shape=repeat[1],
            laser2_covers=inside,
            laser3_covers=bool(bands[2][0][0] <= c - h and c + h <= bands[2][0][-1]),
        )
        if r1.morphology(data["initial"]["x"], data["initial"]["values"])[
            "two_valleys"
        ] != (old["opening_two_valleys"] == "True"):
            raise ValueError(f"Wang M0 changed at {i}")
        yield data


def localized(meta, name, index, x, p, author):
    x, p = r1.ordered(x, p)
    center = 0.0 if x[0] < 0 < x[-1] else 0.5 * (x[0] + x[-1])
    h = min(center - x[0], x[-1] - center)
    use = abs(x - center) <= h
    return window(
        meta,
        index,
        center,
        h,
        x[use] - center,
        p[use],
        np.arange(use.sum()),
        id=name,
        cohort="publication",
        author=author,
        stride=0,
        components=1,
        source_points=len(x),
    )


def publication(cache):
    lab = "Caltech et al."
    files = sorted((cache / "raw/fibre").glob("*__Q_*nm.mat"))
    if len(files) != 7:
        raise ValueError("Expected all seven Chen spectra")
    old = read_rows(Path(screen.__file__).parent / "results/chen-visible-points.csv")
    for f in files:
        wl = int(f.stem.split("__Q_")[1][:-2])
        sample = loadmat(f, simplify_cells=True)
        meta = record(
            "Chen-Caltech",
            "Caltech-Fig1f-unlinked",
            "Ge-silica / Fig.1f",
            lab,
            "published",
            "detuning (MHz); Transmission",
            ORIGINS["fibre/" + f.name],
        )
        label = {
            780: "作者归因背散射",
            1064: "作者归因背散射",
            458: "作者归因多模 Fano",
        }.get(wl, "未确证单模")
        result = localized(
            meta,
            f"Chen-Caltech-{wl}",
            wl,
            sample["Frequency_MHz"],
            sample["Transmission"],
            label,
        )
        check_opening(result, [r for r in old if int(r["wavelength_nm"]) == wl])
        yield result
    b = subprocess.check_output(
        ["bsdtar", "-xOf", str(cache / "raw/Fig2.rar"), "Fig2/Fig2b_data.csv"]
    )
    table = list(csv.reader(io.StringIO(b.decode("utf-8-sig"))))
    if (table[0][0], table[1][0].strip(), *table[2][:2]) != (
        "Pa=0",
        "Experimental",
        "Detuning (Hz)",
        "T",
    ):
        raise ValueError("Xu cold experimental headers")
    x, y = np.array(
        [[float(r[0]) / 1e6, float(r[1])] for r in table[3:] if r[0] and r[1]]
    ).T
    meta = record(
        "Xu",
        "Xu-Fig2-unlinked",
        "TE / 1561 nm / Pa=0",
        "USTC et al.",
        "published",
        "Hz; experimental T",
        ORIGINS["Fig2.rar"],
    )
    meta["member"] += "/Fig2/Fig2b_data.csv"
    result = localized(meta, "Xu-cold", 0, x, y, "作者解释为单洛伦兹主谷")
    check_opening(
        result,
        read_rows(Path(screen.__file__).parent / "results/xu-visible-points.csv"),
    )
    yield result


def check_opening(entry, archive):
    current = list(zip(entry["initial"]["x"], entry["initial"]["values"], strict=True))
    for (x, p), saved in zip(current, archive, strict=True):
        if x * entry["half"] / 0.32 != float(saved["offset_mhz"]) or p != float(
            saved["normalized_power"]
        ):
            raise ValueError(f"Published opening changed: {entry['id']}")


def r1_data(audit, keys=None):
    mapping = json.loads((acquire.STATE / "blind/map.json").read_bytes())
    old = {
        (r["src"], r["member"], r["locator_index"]): r
        for r in mapping
        if r["window_role"] == "fixed_power"
    }
    unseen = {k for k in old if keys is None or k[0] in keys}
    for src in keys or records.READERS:
        if src in acquire.SOURCES:
            spec = acquire.SOURCES[src]
            sha = screen.fingerprint(acquire.archive(src))
            if sha != spec["files"][0]["sha256"]:
                raise ValueError(f"Source changed: {src}")
            doi = spec["doi"]
        else:
            doi = "10.5281/zenodo.14922369"
            for n, row in MEMBERS.items():
                file = acquire.STATE / "members" / src / n
                if screen.fingerprint(file) != row["sha256"]:
                    raise ValueError(f"Member changed: {n}")
        for serial, rec in enumerate(records.READERS[src]()):
            if src in ("14922369",):
                sha = MEMBERS[rec["member"]]["sha256"]
            meta = record(
                NAMES[src],
                rec["chip"],
                rec["dev"],
                rec["lab"],
                rec["kind"],
                rec["raw_unit"],
                (doi, rec["member"], sha),
            )
            x, p, h = rec["x"], rec["y"], rec["half"]
            if rec["centers"] is None:
                centers, stride = r1.locate(x, p, h)
            else:
                centers, stride = [(float(c), 1) for c in rec["centers"]], 0
            for i, (c, count) in enumerate(centers):
                key = (src, rec["member"], i)
                unseen.remove(key)
                saved = old[key]
                if (c, count, stride) != (
                    saved["center_mhz"],
                    saved["locator_components"],
                    saved["scout_stride"],
                ):
                    raise ValueError(f"Changed historical locator: {key}")
                if saved["selection"] not in ("all", "secondary systematic reserve"):
                    audit["exclusions"].append(
                        [src, rec["member"], i, saved["selection"]]
                    )
                    continue
                cohort = "R1" if saved["selection"] == "all" else "reserve"
                name = f"{NAMES[src]}-{serial:02d}-{i:03d}"
                result = window(
                    meta,
                    i,
                    c,
                    h,
                    *slice_scan(x, p, c, h, stride),
                    id=name,
                    cohort=cohort,
                    components=count,
                    stride=stride,
                    author=rec.get("author", ""),
                    engineered=saved["split_gold"] == "engineered",
                    direction=saved["branch_gold"],
                    repeat2_shape=saved.get("repeat_morphology", {}).get("two_valleys"),
                )
                if cohort == "R1":
                    orig = json.loads(
                        (
                            acquire.STATE / "blind/inputs" / (saved["id"] + ".json")
                        ).read_bytes()
                    )
                    if orig["start"]["initial"] != result["initial"]:
                        raise ValueError(f"Changed R1 opening: {name}")
                yield result
    if unseen:
        raise ValueError("Historical windows omitted")


def archived_ab(audit):
    for name in ("Microresonator780_raw.mat", "Microresonator780phase_raw.mat"):
        if not (v02.STATE / "raw/15773181" / name).is_file():
            raise FileNotFoundError(
                "Require existing read-only v0.2 extraction " + name
            )
    import itertools

    with (
        zipfile.ZipFile(v02.source_file("A", "Figure.zip")) as a,
        zipfile.ZipFile(v02.source_file("B", "FigureCode.zip")) as b,
    ):
        examples = v02.examples(a, b)
        for row in itertools.chain(
            examples,
            v02.wide_a(a, examples),
            v02.wide_b(b, [r for r in examples if r["source"] == "B"]),
        ):
            src = row["source"]
            if row.get("excluded"):
                audit["exclusions"].append([src, row["id"], None, row["excluded"]])
                continue
            spec = v02.SOURCES[src]
            published = "phase_x" in row and row["id"] in {r["id"] for r in examples}
            file = (
                "Figure.zip"
                if src == "A"
                else "FigureCode.zip"
                if published
                else "Rawdata_of_780nm_microresonator.zip"
            )
            if src == "A":
                member = "Fig3/" + (
                    row["id"].split("-")[-1] + ".mat"
                    if published
                    else "Transmission_wide.mat"
                )
            elif published:
                member = v02.B_MEMBER
            else:
                member = (
                    "Microresonator780"
                    + ("phase" if "phase_x" in row else "")
                    + "_raw.mat"
                )
            meta = record(
                "Luo" if src == "A" else "Shi",
                row["group"],
                row["group"],
                "IQA/USTC et al.",
                "published" if published else "historical-v02",
                "Hz; trans",
                (spec["dataset_doi"], member, spec["files"][file]["sha256"]),
            )
            dx, p = row["power_x"], row["power"]
            if len(dx) < 32:
                audit["exclusions"].append(
                    [src, row["id"], None, "fewer than 32 points"]
                )
                continue
            try:
                win = window(
                    meta,
                    row["id"],
                    row["center_hz"] / 1e6,
                    row["half"],
                    dx,
                    p,
                    np.arange(len(dx)),
                    id=row["id"],
                    cohort="AB-fig" if published else "AB-scan",
                    stride=0,
                    components=1,
                    author="作者解释欠耦合、分裂"
                    if row["id"] == "A-res60"
                    else row["shape"],
                )
            except ValueError as exc:
                audit["exclusions"].append([src, row["id"], None, str(exc)])
                continue
            yield win


def windows(audit, pilot=False):
    resources.verify(FEAS)
    audit.update(exclusions=[])
    yield from wang(FEAS, audit)
    yield from publication(FEAS)
    yield from r1_data(audit, keys=["17349057"] if pilot else None)
    if not pilot:
        yield from archived_ab(audit)
