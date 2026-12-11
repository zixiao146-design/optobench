"""Instrument adapter. The frozen terminal sees these observations only."""
import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import find_peaks
from benchmarks.microring_v02.measurements import roles, evenly
from benchmarks.microring_v02.simulate import spectrum, public_start

C=299792458.
def ordered(x,y):
    x,y=np.ravel(x),np.ravel(y)
    good=np.isfinite(x)&np.isfinite(y)
    x,y=x[good],y[good]
    if x.size<2:raise ValueError("missing axis")
    if x[0]>x[-1]:x,y=x[::-1],y[::-1]
    if np.any(x[1:]<x[:-1]):raise ValueError("nonmonotonic acquisition")
    distinct=np.r_[True,x[1:]>x[:-1]]
    return (x,y) if distinct.all() else (x[distinct],y[distinct])

def locate(x,y,half):
    """Scout readings are disjoint from the subsequently presented and scored arrays."""
    stride=max(2,min(16,round(half/(30*max(np.median(np.diff(x[::64]))/64,1e-8)))))
    sx=x[::stride];sy=y[::stride]
    step=np.median(np.diff(sx))
    if step<=0:return [],stride
    smooth=median_filter(sy,size=3)
    # The locator uses a conservative contrast relative to the detector level. This scale never enters a prediction.
    prom=.12*abs(np.median(sy))
    peaks,_=find_peaks(-smooth,prominence=max(1e-12,prom),distance=max(1,round(.08*half/step)),
                       wlen=max(5,round(4*half/step))|1)
    clusters=[]
    for pos in sx[peaks]:
        if clusters and pos-clusters[-1][0]<2*half:clusters[-1].append(pos)
        else:clusters.append([pos])
    return [(float((v[0]+v[-1])/2),len(v)) for v in clusters],stride

def axis_slice(x,y,c,h,stride=0):
    lo,hi=np.searchsorted(x,[c-h,c+h],side="left")
    i=np.arange(lo,hi)
    if stride:i=i[i%stride!=0]
    return x[i]-c,y[i]

def phase_anchor(x,p):
    left=p[x<=-.265];right=p[x>=.265]
    if min(len(left),len(right))<2:raise ValueError("insufficient phase anchors")
    z=np.mean(np.exp(1j*np.r_[left,right]))
    if abs(z)<.6:raise ValueError("inconsistent phase wings")
    return float(np.angle(z))

def observation(dx,power,half,phase=None,show_phase=False):
    x=.32*dx/half
    if len(x)<32:raise ValueError("fewer than 32 power coordinates")
    guard=max(.018,2.1*float(np.median(np.diff(x))))
    permitted,blocks=roles(x,guard)
    wings=permitted[abs(x[permitted])>=.255]
    wing=evenly(wings,16)
    if len(permitted)<20 or len(wing)<4 or min(map(len,blocks))<3:
        raise ValueError("insufficient disjoint opening, wings or holdout")
    scale=float(np.median(power[wing]))
    if not np.isfinite(scale) or scale<=0:raise ValueError("invalid visible normalization")
    opening=evenly(permitted,49)
    hold=np.concatenate([evenly(block,10) for block in blocks])
    held={float(x[i]):float(power[i]/scale) for i in hold}
    paid={};act={};phase_truth={};phase_anchor_rad=None;anchor_obs=None
    if show_phase:
        if phase is None:raise ValueError("missing phase")
        px,ph=phase;px=.32*px/half;pg=max(guard,2.1*float(np.median(np.diff(px))))
        ok,pblocks=roles(px,pg)
        wings=np.r_[evenly(ok[px[ok]<=-.265],4),evenly(ok[px[ok]>=.265],4)]
        phase_anchor_rad=phase_anchor(px[wings],ph[wings]);pp=np.angle(np.exp(1j*(ph-phase_anchor_rad)))
        near=evenly(ok[abs(px[ok])<.043],7)
        central=opening[abs(x[opening])<=.043]
        low=len(central)==0 or np.min(power[central]/scale)<.045
        if low: near=near[abs(px[near])>=.025]
        if len(near)<2 or min(map(len,pblocks))<2:raise ValueError("phase aperture/guards insufficient")
        act["phase_near"]={"x":px[near].tolist(),"channel":"phase","cost":0}
        paid["phase_near"]=spectrum(px[near],pp[near],"phase")
        anchor_obs=spectrum(px[wings],np.angle(np.exp(1j*ph[wings])),"phase")
        for blk in pblocks:
            for i in evenly(blk,10):
                if not low or abs(px[i])>=.025:phase_truth[float(px[i])]=float(pp[i])
    axis=sorted(held.keys()|phase_truth.keys())
    inst=dict(aperture="local_spectrum",reference_link="DUT_wings" if show_phase else "unavailable",
              phase_coherent=show_phase,ref_std=[.75,.55],ref_mean=[0.,0.],coord_scale=.32,
              power_sigma=.015,phase_sigma=.12,ref_sigma=.14,power_floor=0.,phase_floor=.045,
              noise_calibrated=False,real_fit_scale_only=True,target_phase="observed",
              reacquisition="fixed archival readings; no purchasable instrument")
    start=public_start("measured",spectrum(x[opening],power[opening]/scale,"power"),act,axis,inst)
    start.update(budget=0,normalization_monitor=spectrum(x[wing],power[wing],"power"))
    if anchor_obs is not None:start["visible_phase_wings"]=anchor_obs
    assert all(min(abs(x[opening]-h))>=guard-1e-10 for h in held)
    return ({"start":start,"paid":paid},
            {"x":axis,"power":[held.get(v) for v in axis],"phase":[phase_truth.get(v) for v in axis],
             "normalization":scale,"phase_anchor_rad":phase_anchor_rad,"guard":guard,
             "native_point_n":len(x),"spacing_mhz":float(np.median(np.diff(dx))),
             "visible_spacing_mhz":float(np.median(np.diff(dx[opening])))})

def morphology(x,power):
    x=np.asarray(x);p=np.asarray(power)
    if len(p)<12:return {"two_valleys":None}
    edge=p[abs(x)>=.255]
    if len(edge)<4:return {"two_valleys":None}
    noise=max(1e-8,1.4826*float(np.median(abs(edge-np.median(edge)))))
    peaks,meta=find_peaks(-p,prominence=5*noise,distance=3)
    candidates=[(a,b) for a,b in zip(peaks[:-1],peaks[1:]) if b-a>=3 and np.max(p[a:b+1])-max(p[a],p[b])>5*noise
                and np.max(np.diff(x[a:b+1]))<(x[b]-x[a])*.65]
    best=max(candidates,key=lambda z:min(1-p[z[0]],1-p[z[1]]),default=None)
    return {"two_valleys":best is not None,"wing_mad_sigma":noise,
            "separation_x":float(x[best[1]]-x[best[0]]) if best is not None else None}

def winding(px,ph,dx,power,half):
    """Only a held independent coherent port, physically identified and reliably sampled, may supply direction."""
    if len(ph)<32:return None,{}
    u=px/half
    left=(u<-.7);right=(u>.7)
    if min(left.sum(),right.sum())<6:return None,{}
    angle=np.unwrap(ph)
    turns=float((np.median(angle[right])-np.median(angle[left]))/(2*np.pi))
    step=float(np.max(abs(np.diff(angle))))
    level=float(np.min(power)/np.median(power[abs(dx)>.7*half])) if np.any(abs(dx)>.7*half) else 0.
    evidence={"unwrapped_turns":turns,"max_phase_step_rad":step,"minimum_power_fraction":level}
    label="over" if .78<=abs(turns)<=1.22 and step<.7 and level>.045 else None
    return label,evidence
