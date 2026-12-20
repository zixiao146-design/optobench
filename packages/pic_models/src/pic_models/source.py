"""Read the fixed openEBL export and its design annotations. No PDK layout engine."""

from pathlib import Path
import hashlib
import json
import re
import struct
import numpy as np
from scipy.io import loadmat

DATA = Path(__file__).with_name("data")


def read(p):
    return Path(p).read_bytes()


def digest(p):
    return hashlib.sha256(read(p)).hexdigest()


def obj(p):
    return json.loads(read(p))


def save(p, value):
    tmp = p.with_suffix(".part")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    )
    tmp.replace(p)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


PR = obj(DATA / "preregistration.json")
INDEX = obj(DATA / "files.json")["files"]


def checked(name):
    path = DATA / name
    require(
        name in PR["inputs"]
        and digest(path) == PR["inputs"][name] == INDEX[name]["sha256"],
        "SOURCE_MISMATCH " + name,
    )
    return path


def layout():
    """GDS STRNAME, SNAME and STRING records, only for this hashed export."""
    data = read(checked("ebl/layout.gds"))
    n = 0
    cells = {}
    while n < len(data):
        length, kind = struct.unpack_from(">HH", data, n)
        require(length >= 4 and n + length <= len(data), "GDS record")
        if kind in (0x0606, 0x1206, 0x1906):
            name = data[n + 4 : n + length].rstrip(b"\x00").decode("ascii")
            if kind == 0x0606:
                cells[name] = cell = []
            else:
                cell.append(name)
        n += length
    top = cells["EBeam_AnandaMajid_v1"]
    result = {}
    for key in sorted(k for k in top if re.fullmatch(r"MZIa[0-9]+", k)):
        label = "opt_in_TE_1550_device_AnandaMajid_" + key
        require(
            top.count(key) == 1
            and cells[key].count(label) == 1
            and cells[key].count("ebeam_y_1550") == 2,
            "layout identity",
        )
        arms = {}
        for ref in cells[key]:
            if ref.startswith("Waveguide"):
                (L,) = [
                    re.match(r"Spice_param:wg_length=(\S+) wg_width=(\S+)", s)
                    for s in cells[ref]
                    if s.startswith("Spice_param:wg_length")
                ]
                require(float(L[2]) == 500e-9, "layout width")
                arms[ref] = float(L[1])
        require(len(arms) == 2, "arm count")
        result[key] = dict(
            label=label, arms_m=arms, delta_m=max(arms.values()) - min(arms.values())
        )
    return result


def trace(name):
    p = checked("ebl/" + name + ".mat")
    data = loadmat(p, simplify_cells=True)["testResult"]
    x = data["header"]["wavelength"]
    raw = np.stack([data["rows"]["channel_" + str(i)] for i in range(1, 5)])
    require(
        np.isrealobj(raw) and raw.shape == (4, 20000) and np.isfinite(raw).all(),
        "finite real channels",
    )
    require(
        x.shape == (20000,)
        and np.max(np.abs(x - (1500.004 + np.arange(20000) * 0.004))) < 1e-9,
        "wavelength grid",
    )
    return x, raw


def inspect(spec, out):
    require(
        spec
        == {
            "dataset": "rmicanek_MRR01",
            "unit": "nm",
            "channel_unit": "dB",
            "request": "raw",
        },
        "raw instrument data only",
    )
    x, y = trace("open")
    np.savez_compressed(
        out / "observation.npz",
        wavelength_nm=x,
        transmission_db=y,
        valid=np.isfinite(y),
    )
    data = {
        "dataset": "rmicanek_MRR01",
        "file": INDEX["ebl/open.mat"],
        "role": "DEVELOPMENT_ONLY",
        "axes": ["instrument_channel", "wavelength_nm"],
        "shape": list(y.shape),
        "quantity": "instrument_dB",
        "domain_nm": [float(x.min()), float(x.max())],
        "valid_points": int(np.isfinite(y).sum()),
        "reference": "unknown",
        "phase": "missing",
        "chip": "unknown",
        "unit_basis": "viewer.py L138-151",
    }
    attempts = {}
    for key in ("complex_field", "deembedded_power", "chip_test"):
        try:
            authorize(data, key)
        except ValueError as e:
            attempts[key] = str(e)
        else:
            raise AssertionError(key)
    data["refusals"] = attempts
    save(out / "inspection.json", data)
    return data


def authorize(record, claim):
    """A capability needs positive, scoped, traceable evidence."""

    def known(x):
        return (
            isinstance(x, str)
            and x.strip() == x
            and x.casefold()
            not in {"", "missing", "unknown", "null", "n/a", "none", "unspecified", "?"}
        )

    rules = {
        "complex_field": ("phase", "CALIBRATED_COMMON_REFERENCE", "NO_PHASE"),
        "deembedded_power": ("reference", "DEEMBEDDED_POWER", "NO_REFERENCE_PLANE"),
        "chip_test": ("independence", "VERIFIED_DISTINCT_DIE", "NO_INDEPENDENT_CHIP"),
    }
    require(claim in rules, "UNSUPPORTED_CLAIM")
    key, status, error = rules[claim]
    require(isinstance(record, dict) and record.get(key) == status, error)
    ev = record.get("evidence")
    require(
        isinstance(ev, dict) and known(ev.get(key)) and known(record.get("device")),
        error,
    )
    if claim == "chip_test":
        require(
            known(record.get("chip"))
            and record.get("role") == "HOLDOUT"
            and isinstance(record.get("training_dies"), list)
            and record["training_dies"]
            and all(known(d) and d != record["chip"] for d in record["training_dies"]),
            error,
        )
    else:
        require(
            known(record.get("reference_plane"))
            and known(record.get("port"))
            and record.get("mode") in ("TE", "TM"),
            error,
        )
    return True


def other_sources(out):
    rows = {}
    for key, fields in [
        ("ime/chip10.mat", ["wavelengths", "power_matrix"]),
        ("zen/overcouple.mat", ["freq", "tx", "phi"]),
        ("zen/undercouple.mat", ["freq", "tx", "phi"]),
    ]:
        data = loadmat(checked(key))
        rows[key] = {}
        for field in fields:
            v = data[field]
            require(np.isfinite(v).all(), "source values")
            rows[key][field] = dict(
                shape=list(v.shape), minimum=float(v.min()), maximum=float(v.max())
            )
    save(out / "other_sources.json", rows)
