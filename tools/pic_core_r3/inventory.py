"""Assign roles from indexes and submitted GDS alone. Never decode target traces."""

from collect import CAT, raw, tree, base, rev, ime
from pathlib import Path
import re, csv, json, struct, hashlib, math, collections, urllib.parse


def cells(file):
    data = file.read_bytes()
    out = {}
    i = 0
    while i < len(data):
        n, key = struct.unpack_from(">HH", data, i)
        assert n >= 4 and i + n <= len(data)
        if key in (0x0606, 0x1206, 0x1906):
            s = data[i + 4 : i + n].rstrip(b"\0").decode("ascii")
            if key == 0x0606:
                out[s] = cell = []
            elif key == 0x1206 or s.startswith(("Spice_param", "opt_in")):
                cell.append(s.split(" points=")[0])
        i += n
    return out


def match(label):
    ar = label.startswith("Armin")
    g = (
        "EBeam_ArminTabesh523"
        + (
            ""
            if any(s in label for s in ("DL060", "DL160", "MZI1", "MZI2", "MZI3"))
            else "_v2"
        )
        + ".gds"
        if ar
        else "EBeam_adan-wang.gds"
        if label.startswith("Adan")
        else "OpenEBL_rmicanek_MRR_BR.gds"
        if label.startswith("rmic")
        else "Ebeam_EnricoRenzi.gds"
    )
    gd = raw / g
    table = cells(gd)
    (cell,) = [
        k
        for k, v in table.items()
        if any(s.startswith("opt_in") and s.endswith("_" + label) for s in v)
    ]
    kind = "mzi"
    ref = None
    arms = []
    if "rmicanek" in label:
        kind = "unresolved_network"
    elif "Calib" in label or "RefTE" in label:
        kind = "reference"
    elif ar:
        sub = label.split("_")[1][:-1]
        assert table[cell].count(sub) == 3
        cell = sub
        ref = "ArminTabesh523_W500CalibrationForMZI" + ("1" if "_v2" not in g else "4")
    elif label.startswith("Adan"):
        (cell,) = [s for s in table[cell] if s.startswith("MZI")]
        ref = "AdanW_CalibrationSh"
    else:
        ref = "EnricoRenzi_RefTE"
    refs = table[cell]
    lengths = [
        float(s.split("=")[1].split()[0]) * 1e6
        for w in refs
        for s in table.get(w, [])
        if s.startswith("Spice_param:wg_length=") and "wg_width=5e-07" in s
    ]
    if kind == "mzi":
        assert refs.count("ebeam_y_1550") + (ar and refs.count("ebeam_bdc_te1550")) == 2
        arms = (
            sorted(lengths)[-2:]
            if not ar
            else [x for x in lengths if min(abs(x - 49.91), abs(x - 210.843)) > 1e-4]
        )
        assert len(arms) == 2
        if ar:
            assert abs(abs(arms[1] - arms[0]) - float(label.split("DL")[1][:3])) < 0.002
    return dict(
        gds=g,
        layout_sha256=hashlib.sha256(gd.read_bytes()).hexdigest(),
        cell=cell,
        components=refs,
        lengths_um=lengths,
        arms_um=arms,
        design_um=round(abs(arms[0] - arms[1]), 4) if arms else None,
        kind=kind,
        reference=ref,
    )


def build():
    rows = []
    with (CAT / "census.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["path", "git_blob", "status"])
        for p, h in sorted(tree.items()):
            if not p.endswith(".mat"):
                continue
            s = p.split("/")[-2]
            k = re.fullmatch(
                r"AdanW_(MZI[1-6]|CalibrationSh)|EnricoRenzi_(MZI[1-8]|RefTE)|ArminTabesh523_W500(DL\d+MachZehnder\d|CalibrationForMZI\d)|rmicanek_MRR0[2-9]",
                s,
            )
            w.writerow(
                [
                    p,
                    h,
                    "selected"
                    if k
                    else "historical/family"
                    if "AnandaMajid" in s or "MRR01" in s
                    else "unregistered topology/label",
                ]
            )
            if k:
                info = match(s)
                role = (
                    "dev"
                    if s.startswith(("Adan", "rmic"))
                    else "selection"
                    if s.startswith("Enrico")
                    else "holdout"
                )
                rows.append(
                    dict(
                        id=s,
                        group=s,
                        role=role,
                        source="openEBL",
                        series=s.split("_")[0],
                        die=None,
                        blob=h,
                        path=p,
                        url=base + urllib.parse.quote(p),
                        **info,
                    )
                )
    for file in sorted(CAT.glob("*.zip.csv")):
        name = file.name[:-4]
        for r in csv.DictReader(file.open()):
            m = r["member"]
            if m.startswith("__") or not m.endswith(".mat"):
                continue
            if name.startswith("IME"):
                die = int(re.search(r"/die(\d+)/", m)[1])
                num = m.split("_")[-1][:-4]
                role = {
                    2: "dev",
                    6: "dev",
                    11: "selection",
                    18: "selection",
                    5: "holdout",
                    32: "holdout",
                    29: "holdout",
                    35: "holdout",
                }.get(die)
                if not role or int(num) not in (426, 418, 424, 425, 419, 421):
                    continue
                group = f"IME_die{die}_{num}"
                row = dict(
                    id=group + ("_rescan" if "second measurement" in m else ""),
                    group=group,
                    role=role,
                    source="IME",
                    series="A4",
                    die=die,
                    kind="ring",
                    design_um=2 * math.pi * 12 + 9,
                    reference=None,
                )
            else:
                if not (name.startswith("A1S3") and "_065_" in m):
                    continue
                row = dict(
                    id="chip13_065_" + name[-9:-4],
                    group="chip13_065",
                    role="dev",
                    source="IME",
                    series="A1",
                    die=13,
                    kind="archive_check",
                    design_um=None,
                    reference=None,
                )
            rows.append(
                dict(
                    **row,
                    archive=name,
                    url=f"https://media.githubusercontent.com/media/lukasc-ubc/SiP-variability/{ime}/datasets/"
                    + name,
                    **r,
                )
            )
    assert len({r["id"] for r in rows}) == len(rows)
    print(collections.Counter((r["role"], r["kind"]) for r in rows))
    (CAT / "roles.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1) + "\n"
    )


if __name__ == "__main__":
    build()
