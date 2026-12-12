"""只分解已存三家族的分数；不优化、不再造读数、不调用物理生成或搜索。"""

from collections import defaultdict
import gzip
from hashlib import sha256
import json
import math

from .core import FAMILIES, PRIMARY, RESULTS, canon, check, digest, pair, read, table

MARGIN = 3.0
EXAMPLE = "963c437f2d3f28b961e2"


def shard(root, panel, i):
    path = root / panel / f"{i:05}.gz"
    compressed = path.read_bytes()
    raw = gzip.decompress(compressed)
    check(sha256(raw).hexdigest() == path.with_suffix(".sha").read_text(), "分片摘要")
    return json.loads(raw)["data"], sha256(compressed).hexdigest()


def judge_summary(g):
    y = {k for k in FAMILIES if g["distance"][k] < 5 or g["log_odds"][k] < math.log(19)}
    close = {k for k in y if g["distance"][k] <= 3.29}
    tier = "identified" if len(y) == 1 else "ambiguous" if len(close) > 1 else "insufficient"
    adequate = "yes" if "single" in close else "unknown" if "single" in y else "no"
    check(
        g["kind"] in y
        and canon(y) == canon(g["support"])
        and tier == g["evidence"]
        and g["adequate"] == adequate,
        "支持集重建",
    )
    return y


def select(fits, field):
    best = min(FAMILIES, key=lambda k: fits[k][field])
    selected = {k for k in FAMILIES if fits[k][field] <= fits[best][field] + MARGIN}
    return best, selected


def check_bic(fits, evidence, n):
    for k, p in zip(FAMILIES, (5, 6, 8)):
        f, e = fits[k], evidence[k]
        check(e["n"] == n and e["k"] == p == f["k"] == len(f["par"]), "样本或维数")
        check(
            math.isfinite(f["chi2"])
            and f["chi2"] >= 0
            and math.isclose(f["bic"], f["chi2"] + p * math.log(n), abs_tol=1e-12, rel_tol=1e-14),
            "BIC",
        )
        check(all(e[x] == round(f[x], 4) for x in ("chi2", "bic")), "展示精度")


def split_terms(fits, best, family, n):
    f, a = fits[family], fits[best]
    d = f["chi2"] - a["chi2"]
    penalty = (f["k"] - a["k"]) * math.log(n)
    total = f["bic"] - a["bic"]
    error = abs(total - (d + penalty))
    check(error <= max(1e-12, 8 * math.ulp(max(f["bic"], a["bic"]))), "差值恒等式")
    return dict(d_chi=d, d_penalty=penalty, d_bic=total, identity_error=error)


def analyze(g, panel, plan, b, r):
    obs, pack, gold = b["obs"], b["pack"], b["gold"]
    fit = pack["fits"]
    n = len(obs["x"])
    check(len(set(obs["x"])) == n == len(obs["y"]), "有效点")
    check(
        digest(obs) == r["input_hash"]
        and digest(pack["evidence"]) == r["evidence_hash"]
        and digest([gold["power"], gold["complex"]]) == r["validation_hash"],
        "分片绑定",
    )
    y = judge_summary(gold)
    check(
        canon(y) == r["support"]
        and gold["kind"] == r["kind"]
        and gold["evidence"] == r["evidence"]
        and r["phase"] == obs["phase"],
        "裁判行",
    )
    check(set(FAMILIES) <= fit.keys(), (g, plan, "缺候选，终止而不插补"))
    check_bic(fit, pack["evidence"], n)
    best, old = select(fit, "bic")
    winner, new = select(fit, "chi2")
    check(canon(old) == canon(pack["arms"]["B6"]["mechanisms"]) == r["mechanisms"], "原保留集合")
    bad = {k for k in FAMILIES if not fit[k]["converged"]}
    missed = y - old
    rows = []
    for k in sorted(missed):
        t = split_terms(fit, best, k, n)
        rows.append(
            dict(
                group=g,
                panel=panel,
                plan=plan,
                kind=r["kind"],
                phase=obs["phase"],
                evidence=r["evidence"],
                truth=canon(y),
                B6=canon(old),
                new=canon(new),
                candidate=k,
                best=best,
                chi_best=winner,
                n=n,
                k=fit[k]["k"],
                k_best=fit[best]["k"],
                chi=fit[k]["chi2"],
                best_chi=fit[best]["chi2"],
                **t,
                margin=MARGIN,
                fixed_cross=int(t["d_chi"] <= MARGIN < t["d_bic"]),
                vs_chi_best=fit[k]["chi2"] - fit[winner]["chi2"],
                rescued=int(k in new),
                missing=0,
                failed_candidate=int(k in bad),
                failed_best=int(best in bad),
                not_converged=canon(bad),
                nonpower_judge=int(obs["phase"] != "none"),
            )
        )
    change = dict(
        supported=len(y),
        excluded=len(missed),
        excluded_groups=int(bool(missed)),
        fixed_cross=sum(t["fixed_cross"] for t in rows),
        rescued=len(missed & new),
        false_added=len((new - old) - y),
        true_removed=len((old - new) & y),
        false_removed=len((old - new) - y),
        unsupported_before=len(old - y),
        unsupported_after=len(new - y),
        nonpower=int(obs["phase"] != "none"),
        excluded_with_field=len(missed) if obs["phase"] != "none" else 0,
        changed_best=int(winner != best),
        moved_past_margin=sum(t["fixed_cross"] and not t["rescued"] for t in rows),
        neighbor_best=int(best == "neighbor"),
        neighbor_new_best=int(winner == "neighbor"),
        fit_gap_gt3=sum(t["d_chi"] > MARGIN for t in rows),
        excluded_field_free=len(missed) if obs["phase"] == "none" else 0,
        not_converged=len(bad),
        bad_groups=int(bool(bad)),
        excluded_not_converged=len(missed & bad),
        excluded_bad_groups=len(missed) if bad else 0,
        missing=0,
        nonfinite=0,
    )
    check(change["rescued"] <= change["fixed_cross"], "换优后反向越界")
    check(int(r["set_exact"]) == int(y == old) == int(r["mechanism_ok"]), "B6 原分")
    return dict(
        changes=change,
        kind=r["kind"],
        phase=obs["phase"],
        unique=len(y) == 1,
        old=y == old,
        new=y == new,
    ), rows


def example(g, b):
    f = b["pack"]["fits"]
    n = len(b["obs"]["x"])
    y = b["gold"]
    winner, old = select(f, "bic")
    other, new = select(f, "chi2")
    return [
        dict(
            group=g,
            n=n,
            kind=y["kind"],
            phase=b["obs"]["phase"],
            truth=canon(y["support"]),
            B6=canon(old),
            new=canon(new),
            family=k,
            k=f[k]["k"],
            chi2=f[k]["chi2"],
            bic=f[k]["bic"],
            display_chi=b["pack"]["evidence"][k]["chi2"],
            display_bic=b["pack"]["evidence"][k]["bic"],
            best=winner,
            **split_terms(f, winner, k, n),
            margin=MARGIN,
            chi_best=other,
            vs_chi_best=f[k]["chi2"] - f[other]["chi2"],
            converged=int(f[k]["converged"]),
            distance=y["distance"][k],
            llr=y["log_odds"][k],
        )
        for k in FAMILIES
    ]


def summary(panel, plan, rs):
    slices = {
        "全部": rs,
        "真单模": [r for r in rs if r["kind"] == "single"],
        "唯一": [r for r in rs if r["unique"]],
        "多解释": [r for r in rs if not r["unique"]],
        "全收敛": [r for r in rs if not r["changes"]["bad_groups"]],
    }
    for phase in sorted({r["phase"] for r in rs}):
        slices[phase] = [r for r in rs if r["phase"] == phase]
    for tier, group in slices.items():
        if not group:
            continue
        old = [r["old"] for r in group]
        new = [r["new"] for r in group]
        counts = {k: sum(x["changes"][k] for x in group) for k in rs[0]["changes"]}
        yield dict(
            panel=panel, plan=plan, tier=tier, old=sum(old), new=sum(new), **pair(new, old), **counts
        )


def decompose(arc, out, state):
    (root,) = (state / "matrix").glob("sealed-*")
    index = []
    cohorts = defaultdict(list)
    missed = []
    target = None
    control = None
    total = 0
    changes = defaultdict(list)
    for g, (panel, i) in arc.ids.items():
        if panel == "development":
            continue
        data, h = shard(root, panel, i)
        check(data["meta"]["group"] == g, "分片组号")
        index.append((panel, i, h))
        for plan, b in data["observations"].items():
            primary = panel == "sealed" and i < 1200
            a, rs = analyze(g, panel, plan, b, arc.numeric[g, plan])
            total += 1
            for ds in (panel, "主组") if primary else (panel,):
                cohorts[ds, plan].append(a)
                changes[ds, plan].append(
                    arc.numeric[g, PRIMARY]["support"] != arc.numeric[g, plan]["support"]
                )
            for row in rs:
                row["main_member"] = int(primary)
            missed.extend(rs)
            if primary and plan == PRIMARY:
                if g == EXAMPLE:
                    target = example(g, b)
                if (
                    a["kind"] == "single"
                    and a["old"]
                    and arc.numeric[g, plan]["support"] == "single|split"
                ):
                    key = (a["changes"]["bad_groups"], g)
                    if control is None or key < control[0]:
                        control = (key, example(g, b))
    check(total == len(arc.numeric) and target and control, "计划覆盖或对照")
    check(
        digest(index) == read(RESULTS / "audit.json")["fitting"]["sealed"]["archive_commitment"],
        "原档顺序",
    )
    table(out, "examples", target + control[1])
    reasons = defaultdict(list)
    for r in missed:
        if r["panel"] == "sealed" and r["main_member"] and r["plan"] == PRIMARY:
            reasons[r["candidate"], r["best"], r["chi_best"]].append(r)
    table(
        out,
        "exclusion_paths",
        (
            dict(
                candidate=k,
                best=w,
                chi_best=h,
                n=len(rs),
                fixed_cross=sum(r["fixed_cross"] for r in rs),
                rescued=sum(r["rescued"] for r in rs),
                failed_candidate=sum(r["failed_candidate"] for r in rs),
                with_field=sum(r["nonpower_judge"] for r in rs),
            )
            for (k, w, h), rs in sorted(reasons.items())
        ),
    )
    table(
        out,
        "excluded",
        sorted(missed, key=lambda r: (r["panel"], r["group"], r["plan"], r["candidate"])),
    )
    table(out, "ablation", (r for (p, k), group in cohorts.items() for r in summary(p, k, group)))
    table(
        out,
        "support_shift",
        (dict(panel=p, plan=k, n=len(v), changed_vs_M1=sum(v)) for (p, k), v in changes.items()),
    )
    return dict(
        shards=len(index),
        archive_commitment=digest(index),
        plans=total,
        finite_fits=3 * total,
        excluded_rows=len(missed),
        control=control[0][1],
        max_identity_error=max(r["identity_error"] for r in missed),
    )
