"""External documents are specifications. Revision ancestry and budgets live in the workspace."""

import json
import math
import re
from copy import deepcopy
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path

from pic_models.r3.io import digest, need, read, sha
from pic_models.r3.model import guard
from pic_models.rev1 import cascade

ROOT = Path(__file__).parent
CAT = read(ROOT / "models.json")
TEMPLATES = {
    "double": ["mzi", "mzi"],
    "hybrid": ["mzi", "ring"],
    "mzi": ["mzi"],
    "ring": ["ring"],
}
PORTS = {
    k: (["input", "through"] if k == "ring" else ["in0", "in1", "out0", "out1"])
    for k in TEMPLATES
}
LIMIT = dict(actions=24, forward=512, gradients=64, points=262144)
SCHEMA = "pic-workbench/4"
PLANE = "component; relative instrument phase unavailable"
CONFIG = dict(
    precision="float64", backend="sax/filipsson_gunnar", validation="nested-v1"
)
CARD_KEYS = set(next(iter(CAT.values()))["card"])
NC = "NOT_COMPUTED"
METRICS = ("minimum", "maximum", "mean")
EDIT = {
    "<first-id>.trim": "rad",
    "minimum": "normalized",
    "maximum": "normalized",
    "points": "count",
    "start_nm": "nm",
    "stop_nm": "nm",
}
FIELDS = "schema_version project_id template instances input output mode plane power wavelength conditions control requirements intent assumptions objective acceptance numeric budget"


def keys(d, fields):
    expected = set(fields.split() if isinstance(fields, str) else fields)
    need(type(d) is dict, "OBJECT_REQUIRED")
    need(set(d) == expected, "FIELDS " + str(sorted(set(d) ^ expected)))


def label(s):
    need(
        type(s) is str and re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,63}", s), "INVALID_ID"
    )
    return s


def num(v):
    need(type(v) in (int, float) and math.isfinite(v), "FINITE_NUMBER")
    return v


def load(path):
    def unique(pairs):
        d = dict(pairs)
        need(len(d) == len(pairs), "DUPLICATE_KEY")
        return d

    return json.loads(
        Path(path).read_bytes(),
        object_pairs_hook=unique,
        parse_constant=lambda _: num(None),
    )


@lru_cache
def engine():
    from importlib.util import find_spec

    core = Path(find_spec("pic_core").origin).parent
    files = [
        *sorted(ROOT.glob("*.py")),
        ROOT / "models.json",
        core / "accuracy.py",
        core / "circuit.py",
    ]
    return dict(
        packages={
            x: version(x)
            for x in (
                "pic-models",
                "pic-core",
                "pic-workbench",
                "jax",
                "jaxlib",
                "sax",
                "numpy",
                "scipy",
            )
        },
        adapter=digest([sha(f) for f in files]),
        backend=cascade.code(),
    )


def model(i):
    key = i["model"]
    if type(key) is str:
        need(key in CAT, "UNKNOWN_MODEL")
        m = CAT[key]
        need(m["card_sha256"] == digest(m["card"]), "CARD_BINDING")
        return m
    keys(key, "card version")
    need(key["version"] == "pic-models/3", "CARD_VERSION")
    return dict(
        key,
        source={"temperature_C": None, "process": None, "calibration": None},
        fit=None,
        card_sha256=digest(key["card"]),
    )


def cards(p):
    return [model(i)["card"] for i in p["instances"]]


def ids(p):
    return {i["id"]: digest(model(i)) for i in p["instances"]}


def scope(p):
    c = p["conditions"]
    for i in p["instances"]:
        s = model(i)["source"]
        for k in ("process", "temperature_C"):
            if c[k] is None or s[k] is None:
                return "UNKNOWN"
    return "IN_DOMAIN"


def check(p):
    keys(p, FIELDS)
    need(p["schema_version"] == SCHEMA, "UNSUPPORTED_SCHEMA")
    label(p["project_id"])
    t = p["template"]
    need(t in TEMPLATES, "UNSUPPORTED_TOPOLOGY")
    ports = PORTS[t]
    need(
        p["input"] in ports[: len(ports) // 2]
        and p["output"] in ports[len(ports) // 2 :],
        "PORT",
    )
    need(
        (p["mode"], p["plane"], p["power"]) == ("TE", PLANE, "normalized"),
        "MODE_PLANE_POWER",
    )
    w = p["wavelength"]
    keys(w, "unit start_nm stop_nm points")
    need(
        w["unit"] == "nm" and 1520 <= num(w["start_nm"]) < num(w["stop_nm"]) <= 1580,
        "BAND_OR_UNIT",
    )
    need(type(w["points"]) is int and 3 <= w["points"] <= 2049, "GRID")
    need(
        w["stop_nm"] - w["start_nm"] >= 2048 * math.ulp(float(w["stop_nm"])),
        "GRID_PRECISION",
    )
    cond = p["conditions"]
    keys(cond, "process temperature_C lot")
    for k in ("process", "lot"):
        need(cond[k] is None or type(cond[k]) is str and cond[k].strip(), "CONDITION")
    if cond["temperature_C"] is not None:
        num(cond["temperature_C"])
    ins = p["instances"]
    need(type(ins) is list and len(ins) == len(TEMPLATES[t]), "TOPOLOGY")
    for i, kind in zip(ins, TEMPLATES[t], strict=True):
        keys(i, "id model")
        label(i["id"])
        m = model(i)
        d = m["card"]
        keys(d, CARD_KEYS)
        need(
            d["kind"] == kind and d["plane"] == PLANE and d["power"] == "normalized",
            "MODEL_INTERFACE",
        )
        need(
            d["validation"] == "NOT_VALIDATED"
            and d["numerical"] == "PREFLIGHT_REQUIRED",
            "CARD_EVIDENCE",
        )
        for (
            k
        ) in "ng slope_per_THz length_um phase_rad a t lambda_nm frequency_THz".split():
            num(d[k])
        for k in "binding origin branch support uncertainty".split():
            need(isinstance(d[k], str) and d[k], "CARD_METADATA")
        need(
            d["frequency_THz"] == 299792458 / 1550000
            and (kind == "ring" or d["t"] == 1),
            "CARD_CONVENTION",
        )
        guard(d, [w["start_nm"], w["stop_nm"]])
        if kind == "ring":
            need(1 - d["a"] * d["t"] >= 0.001, "NUMERICAL_RISK")
        for k in ("process", "temperature_C"):
            v = m["source"][k]
            need(v is None or cond[k] in (None, v), "CONDITION_CONFLICT " + k)
    need(len(ids(p)) == len(ins), "DUPLICATE_INSTANCE")
    u = p["control"]
    keys(u, "id unit value bounds scale")
    need(u["id"] == ins[0]["id"] + ".trim" and u["unit"] == "rad", "CONTROL_OR_UNIT")
    need(type(u["bounds"]) is list and len(u["bounds"]) == 2, "BOUNDS")
    lo, hi = u["bounds"]
    need(
        -math.pi <= num(lo) < num(hi) <= math.pi
        and lo <= num(u["value"]) <= hi
        and 1e-4 <= num(u["scale"]) <= 10,
        "CONTROL_BOUNDS",
    )
    q = p["requirements"]
    keys(q, "minimum maximum")
    need(0 <= num(q["minimum"]) <= num(q["maximum"]) <= 1, "CONSTRAINT_CONFLICT")
    need(
        type(p["intent"]) is str
        and p["intent"].strip()
        and type(p["assumptions"]) is list
        and all(type(x) is str for x in p["assumptions"]),
        "PURPOSE",
    )
    need(
        p["numeric"] == CONFIG
        and p["objective"] == "max_min_margin"
        and p["acceptance"] == "finite_grid",
        "UNSUPPORTED_NUMERICS_OR_GOAL",
    )
    keys(p["budget"], LIMIT)
    for k, z in p["budget"].items():
        need(type(z) is int and 0 <= z <= LIMIT[k], "LIMIT " + k)
    return p


def example(name="sample", template="double"):
    refs = {
        "mzi": ["AdanW_MZI1.A0"],
        "ring": ["IME_die6_418.A0"],
        "double": ["AdanW_MZI1.A0", "AdanW_MZI2.A0"],
        "hybrid": ["AdanW_MZI1.A0", "IME_die6_418.A0"],
    }[template]
    known = template in ("mzi", "double")
    return dict(
        schema_version=SCHEMA,
        project_id=name,
        template=template,
        instances=[dict(id=k, model=r) for k, r in zip(("front", "back"), refs)],
        input=PORTS[template][0],
        output=PORTS[template][len(PORTS[template]) // 2],
        mode="TE",
        plane=PLANE,
        power="normalized",
        wavelength=dict(unit="nm", start_nm=1549.94, stop_nm=1550.06, points=65),
        conditions=dict(
            process=CAT[refs[0]]["source"]["process"] if known else None,
            temperature_C=25 if known else None,
            lot=None,
        ),
        control=dict(
            id="front.trim",
            bounds=[-math.pi, math.pi],
            scale=1.0,
            value=-1.5,
            unit="rad",
        ),
        requirements=dict(minimum=0.72, maximum=1.0),
        intent="指定端口在检查网格内保持足够透射",
        assumptions=["首段理想相移", "采用已见开发模型，独立元件级联"],
        objective="max_min_margin",
        acceptance="finite_grid",
        numeric=CONFIG.copy(),
        budget=LIMIT.copy(),
    )


def migrate(doc):
    if doc.get("schema") != cascade.SCHEMA:
        return check(doc)
    need(cascade.gate(doc, True) == "READY", "CASCADE_GATE")
    s = doc["spec"]
    p = example("cascade_" + digest(doc)[:10], s["kind"])
    p.update(
        input=s["input"],
        output=s["output"],
        conditions=dict(temperature_C=None, process=None, lot=None),
        assumptions=["OB-PIC-3.1/cascade", "取相移边界中点，257 点起算，工作条件未知"],
    )
    for i, d in zip(p["instances"], doc["cards"], strict=True):
        i["model"] = next(
            (k for k, m in CAT.items() if digest(d) == m["card_sha256"]),
            dict(card=d, version="pic-models/3"),
        )
    p["wavelength"].update(
        start_nm=s["center_nm"] - s["halfwidth_nm"],
        stop_nm=s["center_nm"] + s["halfwidth_nm"],
        points=257,
    )
    p["control"].update(bounds=s["trim_rad"], value=sum(s["trim_rad"]) / 2)
    p["requirements"] = {k: s[k] for k in ("minimum", "maximum")}
    return check(p)


def edit(p, key, value, unit):
    q = deepcopy(p)
    template = "<first-id>.trim" if key == q["control"]["id"] else key
    need(
        template in EDIT and key != "<first-id>.trim",
        "NOT_EDITABLE",
    )
    need(unit == EDIT[template], "UNIT")
    if key == q["control"]["id"]:
        q["control"]["value"] = num(value)
    elif key in q["requirements"]:
        q["requirements"][key] = value
    else:
        q["wavelength"][key] = value
    return check(q)


def physical(p):
    return dict(
        engine=engine(),
        models=ids(p),
        order=list(ids(p)),
        **{
            k: p[k]
            for k in "template input output mode plane power wavelength conditions control numeric".split()
        },
    )


def binding(p):
    return dict(
        document=digest(p),
        response=digest(physical(p)),
        requirements=digest(p["requirements"]),
        models=ids(p),
    )


def schema():
    return dict(
        example=example(),
        required=FIELDS.split(),
        instance_model="catalog key or {card,version: pic-models/3}",
        inline_card=next(iter(CAT.values()))["card"],
        ports=PORTS,
        templates=TEMPLATES,
        edit=EDIT,
        evaluation_only=["ng", "slope_per_THz", "phase_rad", "a", "t", "length_um"],
        units={
            "temperature_C": "degC",
            "ng": "1",
            "slope_per_THz": "1/THz",
            "phase_rad": "rad",
            "a": "field",
            "t": "field",
            "length_um": "um",
        },
        trim_scale_rad=[1e-4, 10],
        minimum_band_width="2048 binary64 ulp at upper nm",
        range_nm=[1520, 1580],
        grid=[3, 2049],
        budget_max=LIMIT,
        metrics=METRICS,
        acceptance="finite_grid",
        physical_validation="NOT_VALIDATED",
        scope=["IN_DOMAIN", "OUT_OF_DOMAIN", "UNKNOWN"],
        execution=[
            "COMPLETED",
            "FAILED",
            "REJECTED",
            "PARTIAL",
            "BUDGET_EXHAUSTED",
            "INTERRUPTED",
        ],
        numerical=[NC, "OK", "NUMERICAL_RISK", "UNRESOLVED", "UNSTABLE", "FAILED"],
        exit_codes={
            "0": "COMPLETED",
            "2": "REJECTED",
            "3": "BUDGET_EXHAUSTED",
            "4": "FAILED/PARTIAL/INTERRUPTED",
        },
    )
