"""Build a judge-side screening packet and audit fixed original instrument samples."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import secrets
import subprocess

import h5py
import numpy as np
from scipy.io import loadmat

from evaluations.microring_real_chips import observations as frozen
from evaluations.microring_real_chips.binding import digest
from evaluations.microring_real_chips.checks import intake

DEFAULT_CACHE = Path(".optobench-real-chips/feasibility")
SCOPE = "D101_LT_A2/F1/C4/02/WG004/pol1"
HALF = 400.0
ARCHIVE = "10.5281/zenodo.10979503"


def save(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def fingerprint(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_ids(private_ids, count):
    if not private_ids.exists():
        ids = [secrets.token_hex(10) for _ in range(count)]
        with private_ids.open("x") as stream:
            json.dump(ids, stream)
        private_ids.chmod(0o600)
    ids = json.loads(private_ids.read_bytes())
    if len(ids) != count or len(set(ids)) != count:
        raise ValueError("private ID roster does not match the frozen locator")
    return ids


def read_band(path):
    with h5py.File(path) as data:
        offset = float(data["offsetFrequency"][0, 0])
        x = offset - data["xAxis"][0, ::1][::-1]
        y = data["trans"][0, ::1][::-1]
        if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
            raise ValueError("invalid native sweep")
        breaks = np.flatnonzero(np.diff(x) <= 0) + 1
        segments = [
            (int(a), int(b))
            for a, b in zip(np.r_[0, breaks], np.r_[breaks, len(x)], strict=True)
        ]
        info = dict(
            rollback_steps=len(breaks),
            file=path.name,
            points=len(x),
            estimated_axis_mhz=[float(x[0]), float(x[-1])],
            wavelength_command_nm=[
                float(data["laser/" + k][0, 0])
                for k in ("startWavelength", "stopWavelength")
            ],
            median_step_mhz=float(np.median(np.diff(x))),
            resolution_mhz=None,
            laser_power_native=float(data["laser/laserPower"][0, 0]),
        )
        for channel in ("refl", "phase", "input"):
            values = data[channel][0]
            info[channel] = {
                "finite": int(np.isfinite(values).sum()),
                "range": [float(values.min()), float(values.max())],
            }
    return x, y, info, segments


def bracketed_native(x, y, center, stride):
    left, right = np.searchsorted(x, [center - HALF, center + HALF])
    lower = int(left) - 1
    upper = int(right)
    if lower % stride == 0:
        lower -= 1
    if upper % stride == 0:
        upper += 1
    if lower < 0 or upper >= len(x):
        raise ValueError("incomplete acquisition edge")
    indices = np.arange(lower, upper + 1)
    used = indices[indices % stride != 0]
    return x[used] - center, y[used]


def repeat_morphology(band, center):
    x, y, _, segments = band
    left, right = center - HALF, center + HALF
    overlaps = [(a, b) for a, b in segments if x[a] <= right and x[b - 1] >= left]
    if len(overlaps) != 1:
        return None
    a, b = overlaps[0]
    if x[a] > left or x[b - 1] < right:
        return None
    x, y = x[a:b], y[a:b]
    dx, p = frozen.axis_slice(x, y, center, HALF)
    norm_x = 0.32 * dx / HALF
    wings = p[np.abs(norm_x) >= 0.255]
    if len(p) < 32 or len(wings) < 4 or np.median(wings) <= 0:
        return None
    return frozen.morphology(norm_x, p / np.median(wings))["two_valleys"]


def frequency_check(catalog, centers, x):
    # Published fitted positions only audit the nominal absolute axis. Never shift any scan or window.
    rows = loadmat(catalog, simplify_cells=True)["res"]
    f = np.array([r["freq"] / 1e6 for r in rows])
    f = f[(f >= x[0]) & (f <= x[-1])]
    pos = np.searchsorted(centers, f)
    distances = np.minimum(
        abs(centers[np.clip(pos - 1, 0, len(centers) - 1)] - f),
        abs(centers[np.clip(pos, 0, len(centers) - 1)] - f),
    )
    return dict(
        author_modes_in_band=len(f),
        nearest_scout_mhz_median=float(np.median(distances)),
        nearest_scout_mhz_p90=float(np.quantile(distances, 0.9)),
        nearest_within_halfwindow=int(np.sum(distances <= HALF)),
        offset_fitted=False,
    )


def screen_wang(raw, out, ids_path):
    paths = sorted((raw / "lt").glob("*WG004_pol1_laser?_calibData.mat"))
    if len(paths) != 3:
        raise ValueError("expected all three preselected F1 laser files")
    bands = [read_band(path) for path in paths]
    x, y, _, primary_segments = bands[0]
    if len(primary_segments) != 1:
        raise ValueError("R1 locator requires one monotone primary acquisition")
    centers, stride = frozen.locate(x, y, HALF)
    ids = load_ids(ids_path, len(centers))
    packet = out / "packet"
    scans = packet / "measurements"
    scans.mkdir(parents=True)
    rows, cases = [], []
    for i, ((center, components), uid) in enumerate(zip(centers, ids, strict=True)):
        runs = [repeat_morphology(band, center) for band in bands[1:]]
        row = dict(
            locator_index=i,
            center_mhz_estimate=center,
            locator_components=components,
            laser2_span_contains=bool(
                bands[1][0][0] <= center - HALF and center + HALF <= bands[1][0][-1]
            ),
            repeat_laser2_two_valleys=runs[0],
            repeat_laser3_two_valleys=runs[1],
            opening_points=None,
            opening_two_valleys=None,
            status=None,
        )
        rows.append(row)
        try:
            dx, p = bracketed_native(x, y, center, stride)
            # R1 public_case checks coverage, then uses only native points strictly inside.
            inner, inner_p = frozen.axis_slice(x, y, center, HALF, stride)
            reference, _ = frozen.observation(inner, inner_p, HALF)
        except ValueError as exc:
            row["status"] = str(exc)
            continue
        dest = scans / (uid + ".csv")
        np.savetxt(
            dest,
            np.column_stack((dx, p)),
            delimiter=",",
            header="offset_mhz,power",
            comments="",
            fmt="%.17g",
        )
        case = dict(
            id=uid,
            source="zenodo-10979503-F1",
            source_locator="https://doi.org/" + ARCHIVE,
            lab="Wang et al., LTOI wafer spectroscopy",
            chip="urn:zenodo:10979503:D101_LT_A2:F1:C4",
            device="02/WG004",
            mode=f"pol1 scout {i}; transverse family unconfirmed",
            condition="native passive laser1 scan; coupled power unreported",
            cohort="new_systematic",
            mechanism="natural",
            halfwidth_mhz=HALF,
            claims={},
            measurement=dict(
                file=dest.relative_to(packet).as_posix(),
                acquisition=SCOPE + "/laser1",
                channel="trans",
                sha256=fingerprint(dest),
            ),
        )
        obs, _ = intake.public_case(packet, case)
        reference["start"]["case_id"] = uid
        if digest(reference) != digest(obs):
            raise ValueError(
                "round trip from native rows changed frozen public observation"
            )
        initial = obs["start"]["initial"]
        row.update(
            opening_points=len(initial["x"]),
            opening_two_valleys=frozen.morphology(initial["x"], initial["values"])[
                "two_valleys"
            ],
            status="screened; independent claims pending",
        )
        if row["opening_two_valleys"] and not (out / "example-opening.csv").exists():
            write_csv(
                out / "example-opening.csv",
                [
                    dict(
                        locator_index=i, offset_mhz=x * HALF / 0.32, normalized_power=p
                    )
                    for x, p in zip(initial["x"], initial["values"], strict=True)
                ],
            )
        cases.append(case)
    save(
        packet / "manifest.json",
        {
            "schema": intake.SCHEMA,
            "purpose": "prospective",
            "target_split_mhz": 5.0,
            "cases": cases,
        },
    )
    write_csv(out / "wang-windows.csv", rows)
    repeat = [r for r in rows if r["repeat_laser2_two_valleys"] is not None]
    opened = [r for r in rows if r["opening_points"] is not None]
    both = [r for r in repeat if r["opening_points"] is not None]
    return dict(
        scope=SCOPE,
        bands=[b[2] for b in bands],
        scout_halfwidth_mhz=HALF,
        scout_stride=stride,
        located=len(rows),
        presented=len(cases),
        incomplete=len(rows) - len(cases),
        opening_points=sorted({r["opening_points"] for r in opened}),
        laser2_span_contains=sum(r["laser2_span_contains"] for r in rows),
        repeat_laser2_covered=len(repeat),
        repeat_laser3_covered=sum(
            r["repeat_laser3_two_valleys"] is not None for r in rows
        ),
        repeat_laser2_two_valleys=sum(r["repeat_laser2_two_valleys"] for r in repeat),
        opening_two_valleys=sum(r["opening_two_valleys"] for r in opened),
        both_evaluable=len(both),
        both_unregistered_shapes=sum(
            bool(r["opening_two_valleys"] and r["repeat_laser2_two_valleys"])
            for r in both
        ),
        author_frequency_check=frequency_check(
            raw / "lt-summary.mat", np.array([c for c, _ in centers]), x
        ),
        independent_split_certificates=sum("split" in c["claims"] for c in cases),
        registered_visibility_evaluated=sum(
            c["claims"].get("split", {}).get("value") == "natural" for c in cases
        ),
        optical_resolution_mhz=None,
        registration_tolerance_mhz=None,
        independent_branch=None,
        sufficiency=None,
        independent_negative=None,
    )


def publication_window(x, y, zero):
    x, p = frozen.ordered(x, y)
    center = 0.0 if zero and x[0] < 0 < x[-1] else 0.5 * (x[0] + x[-1])
    half = float(min(center - x[0], x[-1] - center))
    dx = x - center
    keep = abs(dx) <= half
    obs, target = frozen.observation(dx[keep], p[keep], half)
    init = obs["start"]["initial"]
    shape = frozen.morphology(init["x"], init["values"])
    return dict(
        native_points=len(x),
        center_mhz=center,
        halfwidth_mhz=half,
        step_mhz=target["spacing_mhz"],
        opening_points=len(init["x"]),
        opening_two_valleys=shape["two_valleys"],
        unregistered_opening_separation_mhz=(
            None if not shape["two_valleys"] else shape["separation_x"] * half / 0.32
        ),
        independent_truth=None,
        registered_visible=None,
    ), init


def published(raw, out):
    rows, points = [], []
    for file in sorted((raw / "fibre").glob("*__Q_*nm.mat")):
        data = loadmat(file, simplify_cells=True)
        wavelength = int(file.stem.split("__Q_")[1][:-2])
        facts, opening = publication_window(
            data["Frequency_MHz"], data["Transmission"], True
        )
        rows.append(dict(source="Chen Fig.1f", spectrum=f"{wavelength} nm", **facts))
        for x, p in zip(opening["x"], opening["values"], strict=True):
            points.append(
                dict(
                    wavelength_nm=wavelength,
                    offset_mhz=x * facts["halfwidth_mhz"] / 0.32,
                    normalized_power=p,
                )
            )
    if len(rows) != 7:
        raise ValueError("expected seven published wavelength windows")
    csv_bytes = subprocess.check_output(
        ["bsdtar", "-xOf", str(raw / "Fig2.rar"), "Fig2/Fig2b_data.csv"]
    )
    table = list(csv.reader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
    if (
        table[0][0] != "Pa=0"
        or table[1][0].strip() != "Experimental"
        or table[2][:2] != ["Detuning (Hz)", "T"]
    ):
        raise ValueError("unexpected Xu column mapping")
    values = np.array(
        [[float(r[0]) / 1e6, float(r[1])] for r in table[3:] if r[0] and r[1]]
    )
    facts, opening = publication_window(*values.T, zero=True)
    write_csv(
        out / "xu-visible-points.csv",
        [
            dict(offset_mhz=x * facts["halfwidth_mhz"] / 0.32, normalized_power=p)
            for x, p in zip(opening["x"], opening["values"], strict=True)
        ],
    )
    rows.append(
        dict(source="Xu Fig.2b", spectrum="Pa=0 first measured channel only", **facts)
    )
    write_csv(out / "published-openings.csv", rows)
    write_csv(out / "chen-visible-points.csv", points)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--ids",
        type=Path,
        help="Optional existing private ID roster for an exact rerun",
    )
    args = parser.parse_args()
    from .resources import verify

    verify(args.cache)
    args.out.mkdir(parents=True, exist_ok=False)
    ids = args.ids or args.cache / "private-ids.json"
    wang = screen_wang(args.cache / "raw", args.out, ids)
    display = published(args.cache / "raw", args.out)
    facts = dict(wang=wang, published=display, model_requests=0)
    save(args.out / "screen.json", facts)
    print(
        json.dumps(
            {
                k: wang[k]
                for k in (
                    "located",
                    "presented",
                    "repeat_laser2_covered",
                    "both_unregistered_shapes",
                    "registered_visibility_evaluated",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
