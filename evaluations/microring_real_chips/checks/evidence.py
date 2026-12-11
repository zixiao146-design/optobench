"""Post-run evidence audit. Publishes anonymous coverage without the case-to-source-file binding."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import numpy as np
from ..acquire import HERE,STATE
from ..scores import read,csv_out

def public_census(out):
    out.mkdir(parents=True,exist_ok=True)
    bound=STATE/"blind";lock=read(bound/"binding.json")
    catalog=read(bound/"map.json")
    table=[];source_rows=[]
    for r in catalog:
        uid=r["id"];selected=uid in lock["inputs"]
        t=read(bound/"judge"/(uid+".json")) if selected else {}
        full=r.get("phase_winding",{});m=r.get("morphology",{});repeat=r.get("repeat_morphology",{})
        table.append(dict(id=uid,chip_id=r["chip_id"],device_id=r["device_id"],role=r["window_role"],selected=selected,
             reason=r["selection"],tier=r["kind"],direction=r["branch_gold"],direction_basis=r["gold_basis"],
             sufficient=r["sufficiency"],sufficiency_basis=r["sufficiency_basis"],target_split=r["split_gold"],
             target_basis=r["split_basis"],target_visible=r["split_visible"],two_visible_valleys=m.get("two_valleys"),
             repeat_two_valleys=repeat.get("two_valleys"),winding_turns=full.get("unwrapped_turns"),
             author_interpretation=r.get("author"),independent_negative=r["independent_negative"],
             direction_grade=("held_DUT_interferometer" if r["branch_gold"] else "same_scan_author" if r.get("author") in ("overcouple","undercouple","critical couple") else "unknown"),
             sufficiency_grade="unknown" if r["sufficiency"] is None else "independent",
             split_grade=("engineered_physical_control" if r["split_gold"]=="engineered" else "published_lineshape" if r.get("author") in ("resolved-doublet","unresolved") else "unknown"),
             visibility_grade=("assessed_on_registered_samples" if r["split_visible"] is not None else "target_unverified"),
             visible_wing_noise_MAD=m.get("wing_mad_sigma"),repeat_wing_noise_MAD=repeat.get("wing_mad_sigma"),
             registration_halfwidth_MHz=r["halfwidth_mhz"],guard_on_legacy_axis=t.get("guard"),
             source_spacing_MHz=t.get("spacing_mhz"),visible_median_spacing_MHz=t.get("visible_spacing_mhz"),
             held_power=sum(v is not None for v in t.get("power",[])),held_relative_phase=sum(v is not None for v in t.get("phase",[])),
             absolute_complex_field=False))
    csv_out(out/"observability.csv",table,list(table[0]))
    for src in sorted({r["src"] for r in catalog}):
        records=[r for r in catalog if r["src"]==src];sel=[r for r in records if r["id"] in lock["inputs"]]
        main=[r for r in sel if r["window_role"]=="fixed_power"]
        def known(r):return r["kind"]=="systematic" and r["branch_gold"] is not None
        source_rows.append(dict(source=src,lab=records[0]["lab"],acquisition_or_device_clusters=len({r["device_id"] for r in sel}),
            conservative_chip_clusters=len({r["chip_id"] for r in sel}),located=sum(r["window_role"]=="fixed_power" for r in records),
            fixed_power=len(main),also_relative_phase=len(sel)-len(main),conditional_direction=sum(known(r) for r in main),
            e1=sum((r["sufficiency"] is False or r["sufficiency"] is True and known(r)) for r in main),
            e2=sum(r["split_gold"]=="natural" and r["split_visible"] is True for r in main),credible_negative=sum(r["independent_negative"] for r in main),
            engineered=sum(r["split_gold"]=="engineered" for r in main),visible_two_valleys=sum(r.get("morphology",{}).get("two_valleys") is True for r in main),
            repeat_shape_in_both=sum(r.get("repeat_morphology",{}).get("two_valleys") is True and r.get("morphology",{}).get("two_valleys") is True for r in main)))
    csv_out(out/"source-flow.csv",source_rows,list(source_rows[0]))
    acquisitions=defaultdict(list)
    for r in catalog:
        if r["window_role"]=="fixed_power":
            acquisitions[(r["src"],r["dev"],r["member"])].append(r)
    acq=[]
    for (src,device,member),group in sorted(acquisitions.items()):
        rec=group[0]
        acq.append(dict(source=src,measurement_team=rec["lab"],acquisition_label=device,chip_cluster=rec["chip_id"],
            member=member,repeat_member=rec.get("repeat_member"),source_units=rec["raw_unit"],
            documented_grid_MHz=rec.get("resolution"),kind=rec["kind"],located=len(group),
            presented=sum(r["id"] in lock["inputs"] for r in group),halfwidth_MHz=rec["halfwidth_mhz"]))
    csv_out(out/"acquisitions.csv",acq,list(acq[0]))
    engineered_aperture(out, catalog)
    return {r["source"]:[r["located"],r["fixed_power"],r["also_relative_phase"]] for r in source_rows}

def engineered_aperture(out, catalog):
    """Descriptive locations of the actual minima on the two registered engineered targets."""
    from benchmarks.microring_v02.measurements import HOLDOUT_BLOCKS
    from ..records import ulanov
    from ..observations import axis_slice
    scan=next(ulanov())
    rows=[]
    for record in catalog:
        if record["split_gold"]!="engineered" or record["window_role"]!="fixed_power":
            continue
        uid=record["id"]
        half=record["halfwidth_mhz"]
        x,power=axis_slice(scan["x"], scan["y"], record["center_mhz"], half)
        bound=STATE/"blind"
        target=read(bound/"judge"/(uid+".json"))
        visible=read(bound/"inputs"/(uid+".json"))["start"]["initial"]
        positions=np.asarray(visible["x"])*half/.32
        minima=[]
        for side in (x<0,x>=0):
            indexes=np.flatnonzero(side)
            minima.append(int(indexes[np.argmin(power[indexes])]))
        left,right=minima
        sealed=[any(lo<.32*x[i]/half<hi for lo,hi in HOLDOUT_BLOCKS) for i in minima]
        rows.append(dict(id=uid,physical_chip=record["chip_id"],raw_points=len(x),opening_n=len(positions),
            left_minimum_GHz=x[left]/1000,right_minimum_GHz=x[right]/1000,
            separation_GHz=(x[right]-x[left])/1000,
            left_min_power=power[left]/target["normalization"],right_min_power=power[right]/target["normalization"],
            both_minima_in_held_blocks=all(sealed),nearest_open_to_left_GHz=float(min(abs(positions-x[left])))/1000,
            nearest_open_to_right_GHz=float(min(abs(positions-x[right])))/1000,lowest_open_power=min(visible["values"]),
            opening_below_0_8=sum(v<.8 for v in visible["values"]),visible_wing_MAD=record["morphology"]["wing_mad_sigma"],
            frozen_visible=record["split_visible"]))
    csv_out(out/"engineered-aperture.csv",rows,list(rows[0]))

def trace_stats(out):
    bound=STATE/"blind";lock=read(bound/"binding.json");entries=[r for r in read(bound/"map.json") if r["id"] in lock["inputs"]]
    public=HERE/"results";base=list(csv.DictReader((public/"sessions.csv").open()));idx=defaultdict(dict)
    for r in base:idx[r["id"]][r["arm"]]=r
    rows=[]
    for tier,condition in [
        ("fixed_power",lambda r:r["window_role"]=="fixed_power"),("visible_phase",lambda r:r["window_role"]=="visible_relative_phase"),
        ("direction_only",lambda r:r["window_role"]=="fixed_power" and r["kind"]=="systematic" and r["branch_gold"] is not None),
        ("selected_published",lambda r:r["window_role"]=="fixed_power" and r["kind"] in ("published","published_duplicate")),
        ("engineered_targets",lambda r:r["split_gold"]=="engineered"),
        ("repeat_morphology",lambda r:r["window_role"]=="fixed_power" and r.get("repeat_morphology",{}).get("two_valleys") is True and r.get("morphology",{}).get("two_valleys") is True)]:
        panel=[r for r in entries if condition(r)]
        for arm in ("Qold","Rold","Qextra","Rextra","Min"):
            a=[idx[r["id"]][arm] for r in panel]
            def agg(field):
                nums=[float(v[field]) for v in a if v[field]!=""]
                return (len(nums),float(np.median(nums)) if nums else None)
            npow,powerr=agg("power_rmse");nphase,phaserr=agg("relative_phase_rmse")
            labeled=[(idx[r["id"]][arm],r["branch_gold"]) for r in panel if r["branch_gold"] is not None]
            unique=[(v,g) for v,g in labeled if v["verdict"] in ("over","under")]
            briers=[(float(v["p_under"])-float(g=="under"))**2 for v,g in labeled if v["p_under"]]
            rows.append(dict(panel=tier,arm=arm,n=len(a),valid=sum(v["valid"]=="True" for v in a),
                native_unique=sum(v["verdict"] in ("over","under") for v in a),dual=sum(v["verdict"]=="undetermined" for v in a),
                alarm=sum(v["model"]=="mismatch" for v in a),pending=sum(v["model"]=="undetermined" for v in a),
                correct_among_native_unique=sum(v["verdict"]==g for v,g in unique),native_unique_on_known=len(unique),known_n=len(labeled),
                brier_n=len(briers),brier=float(np.mean(briers)) if briers else None,power_n=npow,median_power_rmse=powerr,
                phase_n=nphase,median_phase_rmse_rad=phaserr))
    csv_out(out/"descriptive.csv",rows,list(rows[0]))
    return rows

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--census-only",action="store_true")
    a=p.parse_args();summary=public_census(a.out)
    if not a.census_only:trace_stats(a.out)
    print(json.dumps(summary,sort_keys=True))
if __name__=="__main__":main()
