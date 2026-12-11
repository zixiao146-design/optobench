"""Judge-side native source readers. MATLAB plot scripts are inspected, never executed."""
import io
from pathlib import Path
import zipfile
import numpy as np
from scipy.io import loadmat
from .acquire import archive,STATE
from .observations import C,ordered

def suffix(z,text):
    matches=[n for n in z.namelist() if n.endswith(text) and not n.startswith("__MACOSX/")]
    if len(matches)!=1:raise ValueError((text,matches))
    return matches[0]

def mat(z,n,keys=None):
    return loadmat(io.BytesIO(z.read(n)),simplify_cells=True,variable_names=keys)

def lines(node):
    if isinstance(node,(tuple,list,np.ndarray)):
        for child in node:yield from lines(child)
    if isinstance(node,dict):
        p=node.get("properties",{})
        if "XData" in p and "YData" in p:yield p
        if "children" in node:yield from lines(node["children"])

def rec(src,device,member,axis,vals,half,*,chip,lab,kind="systematic",centers=None,phase=None,
        phase_windows=None,repeat=None,raw_unit="MHz",resolution=None,coordinates="frequency",**extra):
    x,y=ordered(axis,vals)
    return dict(src=src,dev=device,member=member,x=x,y=y,half=half,chip=chip,lab=lab,
                kind=kind,centers=centers,phase=phase,phase_windows=phase_windows,repeat=repeat,
                raw_unit=raw_unit,resolution=resolution,coordinates=coordinates,**extra)

def twayana():
    with zipfile.ZipFile(archive("5083349")) as z:
        n=suffix(z,"Amplitude and phase response.fig")
        root=mat(z,n,["hgS_070000"])["hgS_070000"]
        curves=[p for p in lines(root) if np.size(p["XData"])>10000]
        if len(curves)!=2:raise ValueError("Twayana native traces differ")
        # Axis units and quantities are attested by the original figure axes and README.
        power=next(p for p in curves if 1400<float(p["XData"][0])<1700)
        phase=next(p for p in curves if 170<float(p["XData"][0])<210)
        def freq(p):
            xx=np.ravel(p["XData"]);m=float(np.median(xx[::1024]))
            if 1400<m<1700:return C*1000/xx
            if 170<m<210:return xx*1e6
            if 1e14<m<3e14:return xx*1e-6
            raise ValueError("unknown native optical scale")
        px,ph=ordered(freq(phase),np.ravel(phase["YData"])*np.pi)
        yield rec("5083349","wafer242-gap3",n,freq(power),power["YData"],400.,
            chip="Chalmers-wafer242",lab="Chalmers",phase=(px,ph),direction_port=True,
            raw_unit="native optical frequency / wavelength; phase per pi",resolution=1.0,
            known_mhz=[186909000.,189224000.,195958000.])
        for title in ("overcouple","undercouple","critical couple"):
            n=suffix(z,"/"+title+".mat");d=mat(z,n);xx=d["freq"]*1.e-6
            yield rec("5083349","wafer242-gap3",n,xx,d["tx"],399.,chip="Chalmers-wafer242",lab="Chalmers",
                kind="published_duplicate",centers=[np.median(xx)],phase=ordered(xx,d["phi"]),
                direction_port=True,raw_unit="Hz; phase rad",resolution=1.,author=title)

def xiang():
    with zipfile.ZipFile(archive("7894620")) as z:
        for nm in ("1558","1575"):
            n=suffix(z,nm+".mat");d=mat(z,n)
            # The third MATLAB cell contains the jagged instrument samples; cell 2 is the smooth transmission fit.
            yield rec("7894620","ED5-adjacent-die",n,d["x"][2],d["y"][2],94.,
                      chip="UCSB-adjacent-die",lab="UCSB",kind="published",centers=[0.],
                      author="unresolved" if nm=="1558" else "resolved-doublet",
                      raw_unit="local MHz (cell 3); photodiode normalized intensity")

def ulanov():
    with zipfile.ZipFile(archive("17349057")) as z:
        n=suffix(z,"/trace.npy");wl,p=np.load(io.BytesIO(z.read(n)),allow_pickle=False)
        yield rec("17349057","PhCR-2b",n,C*1000/wl,p,12000.,chip="Hamburg-PhCR",lab="Hamburg/DESY",
                  kind="engineered",raw_unit="nm; normalized transmission",target_outer=True)

def li():
    with zipfile.ZipFile(archive("Li")) as z:
        n="Fig.4 transmission.txt";wl,p=np.loadtxt(z.open(n),unpack=True)
        yield rec("Li","transfer-printed-ring",n,C*1000/wl,p,24000.,chip="Strathclyde-LN-on-SiN",
                  lab="Strathclyde",kind="transverse-mode-control",raw_unit="nm; transmitted intensity")

def liu():
    with zipfile.ZipFile(archive("4273990")) as z:
        n=suffix(z,"_res3599782.fig")
        vals=next(s for s in lines(mat(z,n)["hgS_070000"]) if s.get("DisplayName")=="data")
        sb=suffix(z,"/Consistent/sb.fig")
        trace=next(s for s in lines(mat(z,sb)["hgS_070000"]) if s.get("DisplayName")=="resonance")
        yield rec("4273990","D48-4-F8-C7",n,vals["XData"],vals["YData"],100.,
                  centers=[0.],chip="EPFL-D48-4-F8",lab="EPFL",kind="published",
                  repeat=ordered(trace["XData"],trace["YData"]),repeat_member=sb)

def gao():
    with zipfile.ZipFile(archive("8125893")) as z:
        for n in sorted(s for s in z.namelist() if s.startswith("Fig3/preprocessed_") and s.endswith(".mat")):
            d=mat(z,n,["freq_vector","ring_res"])
            yield rec("8125893",Path(n).stem,n,d["freq_vector"]*1.e-6,d["ring_res"],600.,
                chip="Chalmers-LNC49-cluster",lab="Chalmers",raw_unit="Hz; preprocessed detector intensity")

def lei():
    with zipfile.ZipFile(archive("7529404")) as z:
        for tail,ky,device in [("Figure3EXP.mat","Tranmission","Fig3"),("gap150nm_T_Q.mat","transmission","gap150")]:
            n=suffix(z,tail);d=mat(z,n,["freq",ky,"freq_mode_span","phase"])
            phase=[ordered(np.ravel(i)*1e6,np.ravel(j)*np.pi) for i,j in zip(d["freq_mode_span"],d["phase"],strict=True)]
            yield rec("7529404",device,n,d["freq"]*1e6,d[ky],750.,chip="Chalmers-Lei-unlinked",
                      lab="Chalmers",kind="multimode-BIC",phase_windows=phase,raw_unit="THz; normalized phase per pi")
        n=suffix(z,"bus1200nm_tranmission.mat");d=mat(z,n,["f_vect","response"])
        yield rec("7529404","bus1200nm",n,d["f_vect"]*1.e-6,d["response"],750.,
                  chip="Chalmers-Lei-unlinked",lab="Chalmers",kind="multimode-BIC",raw_unit="Hz; detector voltage")

def persia():
    with zipfile.ZipFile(archive("18164363")) as z:
        n=suffix(z,"Transmission_data_wafer28_chip_410_Device_12.mat")
        d=mat(z,n,["f_vect","response","phase_response"])
        yield rec("18164363","device12",n,d["f_vect"]*1.e-6,d["response"],750.,
                  chip="Chalmers-wafer28-chip410",lab="Chalmers",kind="multimode-BIC",
                  raw_unit="Hz; direct spectrum; phase_response raw scale not certified",
                  extra_channel="phase_response exists; figure script does not certify rad or sign")

def chen():
    root=STATE/"members"/"14922369"
    for p in sorted(root.rglob("*-0V-1.txt")):
        def read(path):
            # Author's forward-scan clock, sample indices are one-based in MATLAB. The reference is a frequency ruler.
            watts=np.loadtxt(path,usecols=1)
            expected=11*320000
            if len(watts)!=expected:raise ValueError("Chen capture length changed")
            t=np.arange(1,expected+1)/320000
            keep=(t>=2.5)&(t<10.5)
            wl=1520+6*(t[keep]-.5)
            return ordered(C*1000/wl,watts[keep])
        xx,yy=read(p);rr=p.with_name(p.name.replace("-0V-1.","-0V-2."))
        yield rec("14922369",p.name[:3],str(p.relative_to(root)),xx,yy,24000.,
                  chip="Chen-device-family-unknown-die",lab="USTC",kind="nominal-axis-repeat",
                  repeat=read(rr),repeat_member=str(rr.relative_to(root)),raw_unit="320 kS/s; nominal forward sweep nm",
                  coordinates="nominal ramp; stable cavity separate, absolute frequency registration unverified")

READERS={"5083349":twayana,"7894620":xiang,"17349057":ulanov,"Li":li,"4273990":liu,"8125893":gao,
         "7529404":lei,"18164363":persia,"14922369":chen}
