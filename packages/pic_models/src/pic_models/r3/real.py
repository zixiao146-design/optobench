"""Offline disclosure replay. Only the scorer or training stage sees the full trace."""
import time
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from scipy.signal import find_peaks
from scipy.optimize import least_squares
from .io import read,save,table,sha,digest,need
from .model import C,make,db,power,observe,NOM,SLOPE,freq,K,twin,guard
from ..source import trace,layout
BAND=[1522.,1568.]
QMAX=3.7
PROTO='real-power-v3-1'
def read_raw(p):
    x=loadmat(p,simplify_cells=True)
    if 'metadata' in x:
        d=x['scandata'];md=x['metadata']
        need(',TE,1550,' in md['coord_file_line'] and p.stem.split('_')[2]==md['device'].split('_')[-1],'DEVICE')
        return d['wavelength']*1e9,np.array([d['power']]),{k:md[k] for k in ['device','time_str','time_seconds','gds_x_coord','gds_y_coord','coord_file_line']}
    d=x['testResult']
    return d['header']['wavelength'],np.stack([d['rows'][f'channel_{j}'] for j in range(1,5)]),{}
def get(row,raw):
    x,v,md=read_raw(raw/(row['id']+'.mat'))
    need(x.ndim==1 and np.all(np.diff(x)>0) and v.shape[1]==len(x),'GRID')
    y=v[0 if len(v)==1 else 1].astype(float)
    mask=np.isfinite(y)&(y>-65)&(y<=5)
    if row['reference']:
        xx,w,_=read_raw(raw/(row['reference']+'.mat'))
        need(np.array_equal(x,xx),'REFERENCE_GRID')
        mask &= (w[1]>-65)&(w[1]<=5)
        y-=w[1]
    return x,y,mask&(x>=BAND[0])&(x<=BAND[1]),md
def dips(x,y,w=1,ring=False):
    sm=np.convolve(y,np.ones(w)/w,mode='valid')
    ix=find_peaks(-sm,prominence=2 if ring else 6,distance=round((2 if ring else .5)/np.median(np.diff(x))))[0]+w//2
    if len(ix)<3:return dict(n=len(ix),mean=None,reg=None,depth=None,edge=None)
    gaps=-np.diff(freq(x[ix]))*1000
    # intercept and slope in frequency, order curvature included for >=4 dips
    f=np.polyfit(freq(x[ix]),-np.arange(len(ix)),2 if len(ix)>=4 else 1)
    return dict(n=len(ix),mean=gaps.mean(),reg=1000/f[-2],depth=np.median(np.median(y)-sm[ix-w//2]),
                edge=min(x[ix[0]]-x[0],x[-1]-x[ix[-1]]),ratio=gaps.max()/gaps.min(),positions=x[ix])
def original():
    rows=[]
    g=layout();xx,ref=trace('MZIcalib')
    for w in [21,41,61]:
        obs={}
        for k,d in g.items():
            x,r=trace(k);z=r[1]-ref[1]
            m=(x>=1522)&(x<=1578)
            ix=find_peaks(-np.convolve(z,np.ones(w)/w,mode='same')[m],prominence=6,distance=125)[0]
            obs[k]=-np.diff(freq(x[m][ix])).mean()*1000
        ng=np.mean([C/(g['MZIa'+str(j)]['delta_m']*1e9*obs['MZIa'+str(j)]) for j in [75,200,400]])
        for j in [50,100,250,300,500]:
            k='MZIa'+str(j);a,b=[C/(g[k]['delta_m']*1e9*u) for u in (NOM,ng)]
            rows.append(dict(id=k,width=w,observed=obs[k],ng=ng,A0=a,B1=b,A0_abs=abs(a-obs[k]),B1_abs=abs(b-obs[k]),A0_pct=100*abs(a/obs[k]-1),B1_pct=100*abs(b/obs[k]-1)))
    return rows
def fit(row,x,y,ng,slope,binding,free=False):
    start=time.perf_counter()
    ring=row['kind']=='ring';L=row['design_um']
    q=freq(x);u=(x-1545)/25
    # background and starting points use only this paid slice
    coef=np.polyfit(u,y,2)[::-1];flat=y-np.polyval(coef[::-1],u)
    phi=K*L*q*(ng+q*slope*.5)
    theta=np.angle(np.sum(np.exp(-1j*phi)*(flat if not ring else np.maximum(-flat,0)**2)))
    if ring:coef[0]+=.3
    else:coef[0]+=5
    bounds=([-np.pi,.56,.80,-55,-30,-40,3.8,-.012],[np.pi,.9998,.999,-0+25,30,40,4.55,.012])
    select=[0,1]+([2] if ring else [])+[3,4,5]+([6,7] if free else [])
    def transform(vec):
        z=defaults.copy();z[select]=vec
        return make(row['kind'],L,z[6],theta+z[0],z[1],z[2] if ring else 1,z[7],row['id'],binding),z[3:6]
    evals=0
    def fun(vec):
        nonlocal evals
        evals+=1
        d,base=transform(vec)
        return observe(d,x,base)-y
    lo,hi=(np.array(t)[select] for t in bounds)
    defaults=np.array([0.,.973 if ring else .90,.941,*coef,ng,slope])
    candidates=[]
    for delta in ([0.,.08,-.08] if ring else [0.,.35]):
        defaults[0]=delta
        res=least_squares(fun,np.clip(defaults[select],lo+1.e-6,hi-1.e-6),bounds=(lo,hi),
               loss='soft_l1',f_scale=.45,x_scale='jac',max_nfev=55,ftol=1e-7)
        card,bg=transform(res.x)
        candidates.append(dict(cost=res.cost,card=card,base=bg,status=res.status,nfev=res.nfev,start=delta))
    best=min(candidates,key=lambda v:v['cost'])
    d=best['card'];guard(d,x)
    return dict(best=best,starts=candidates,evaluations=evals,samples=len(y)*evals,seconds=time.perf_counter()-start,
                paid=len(x),compat=[d,twin(d)] if ring else [d])
def fits(row,x,y,mask,prior,track,binding):
    # geometry-only uniform B points, C uses the first 70% of the physical band
    ix=np.flatnonzero((x>=BAND[0])&(x<=BAND[1]))
    if track=='C':
        measured=ix[x[ix]<1554.]
        test=ix[x[ix]>=1554.]
    else:
        measured=ix[np.linspace(0,len(ix)-1,256,dtype=int)]
        test=np.setdiff1d(ix,measured)
    train=measured[mask[measured]]
    test=test[mask[test]]
    need(len(train)>100 and len(test)>100,'MASK')
    runs={}
    for key,(n,s) in prior.items():
        runs[key]=fit(row,x[train],y[train],n,s,binding,free=track=='C' and key=='B1')
    xx=x[test]
    pred={k:observe(v['best']['card'],xx,v['best']['base']) for k,v in runs.items()}
    return dict(train=measured,test=test,runs=runs,pred=pred)
def register(rows,raw):
    out=[];split={};coords={}
    for r in rows:
        key=r['group'];p=raw/(r['id']+'.mat')
        need(split.setdefault(key,r['role'])==r['role'],'LEAK')
        rec=dict(id=r['id'],group=key,role=r['role'],series=r['series'],kind=r['kind'],die=r['die'],
          license='MIT',polarization='TE',process='Applied Nanotools SOI 220 nm' if r['source']=='openEBL' else 'IME SOI',
          temperature_C=25 if r['source']=='openEBL' else None,calibration='unknown',phase='missing',
          reference=r['reference'],physical='PARTIAL',merged_layout=False,historical=False,
          route='roles.json#'+r['id'],source=r['source'],raw_sha256=sha(p) if p.exists() else None)
        if not p.exists():rec.update(state='MISSING')
        elif r['kind']=='archive_check':
            d=loadmat(p,simplify_cells=True)['scanResults']
            rec.update(state='ARCHIVE_ONLY',columns='scanResults.Data; nm, levels',shapes=[w['Data'].shape for w in d])
        else:
            x,v,md=read_raw(p)
            if md:
                xy=[md['gds_x_coord'],md['gds_y_coord']]
                need(coords.setdefault(key,xy)==xy,'COORDINATE')
            rec.update(metadata=md,unit='dB level (IME assumed)' if md else 'instrument dB',
                columns='scandata.wavelength [m], power' if md else 'testResult.header.wavelength [nm], rows.channel_1..4',
                acquired_channel=1 if md else 2,band=[x.min(),x.max()],step_nm=np.median(np.diff(x)),shape=v.shape,
                state={'reference':'REFERENCE_ONLY','unresolved_network':'NETWORK_NOT_ALLPASS'}.get(r['kind'],
                        'ZERO_DELAY' if r['design_um']==0 else 'REPEAT' if r['id'].endswith('rescan') else 'SPECTRUM'))
        out.append(rec)
    return out
def calibrate(rows,raw):
    bindings=[];runs={};params={}
    for r in rows:
        if r['role']!='dev' or r['kind'] not in ('ring','mzi') or r['id'].endswith('rescan'):continue
        x,y,mask,_=get(r,raw)
        k=r['kind']; ix=np.flatnonzero(mask)
        refs=[sha(raw/(r['id']+'.mat'))]
        if r['reference']:refs.append(sha(raw/(r['reference']+'.mat')))
        bindings.append([r['id'],*refs])
        # Shared directions from full-band robust fits, no phase transfer.
        ii=ix[::max(1,len(ix)//3600)]
        fit0=fit(r,x[ii],y[ii],NOM,SLOPE,digest(refs),free=True)
        card=fit0['best']['card']
        runs[r['id']]=fit0
        params.setdefault(k,[]).append([card['ng'],card['slope_per_THz']])
    priors={}
    for k,v in params.items():
        ng,slope=np.median(v,axis=0)
        lo,hi=np.quantile(np.array(v)[:,0],[.1,.9])
        priors[k]=dict(A0=[NOM,SLOPE],B1=[ng,slope],low=[lo,slope],high=[hi,slope],linear=[ng,0])
    return dict(binding=digest([PROTO,bindings,priors]),protocol=PROTO,source=bindings,priors=priors,runs=runs)
def metric(yhat,target,x):
    residual=yhat-target
    pieces=[float(np.sqrt(np.mean(s*s))) for s in np.array_split(residual,8)]
    return dict(rmse_db=float(np.sqrt(np.mean(residual**2))),max_abs_db=np.max(abs(residual)),worst_db=max(pieces),segment=int(np.argmax(pieces))+1)
def study(catalog,raw,out,roles,cal=None):
    out.mkdir(parents=True,exist_ok=False)
    rows=[r for r in read(catalog/'roles.json') if r['role'] in roles]
    reg=register(rows,raw)
    save(out/'registry.json',reg)
    cal=cal or calibrate(rows,raw)
    save(out/'calibration.json',cal)
    table(out/'history.csv',original())
    zero={}
    for r in rows:
        k=r['kind']
        if k in ('mzi','ring') and r['design_um']:
            zero[r['id']]={name:C/(1000*r['design_um']*n) for name,(n,_) in cal['priors'][k].items()}
    save(out/'zero.json',zero)
    scores=[]
    for r,regrow in zip(rows,reg,strict=True):
        k=r['kind'];name=r['id']
        if regrow['state'] not in ('REPEAT','SPECTRUM'):
            scores.append(dict(id=name,role=r['role'],state=regrow['state']))
            continue
        x,y,mask,_=get(r,raw)
        ix=np.flatnonzero(mask)
        base=dict(id=name,family=k,role=r['role'],state=regrow['state'],die=r['die'],valid=len(ix),
               excluded=int(((x>=1522)&(x<=1568)&~mask).sum()),group=r['group'])
        if len(ix)<.8*np.sum((x>=1522)&(x<=1568)) or np.percentile(y[ix],90)<-50:
            scores.append(dict(base,state='INSUFFICIENT_SIGNAL')); continue
        features={str(w):dips(x[ix],y[ix],w,k=='ring') for w in (1,21,41,61)}
        main=features['1' if k=='ring' else '41']
        observed=main['reg'] if main['reg'] and main['ratio']<=1.25 else None
        packet=dict(base=base,features=features,zero=zero[name],raw_sha256=regrow['raw_sha256'],binding=cal['binding'],
            x=x[ix],y=y[ix],ix=ix,tracks={})
        for key in ('A0','B1','B2'):
            n=zero[name]
            interval=[min(n[z] for z in ('low','B1','high')),max(n[z] for z in ('low','B1','high'))]
            pred=n[key] if key!='B2' else np.clip(observed or n['B1'],*interval)
            scores.append(dict(base,track='A',method=key,paid=0,target_GHz=observed,FSR_GHz=pred if key!='B2' else None,
                APE_pct=100*abs(pred/observed-1) if observed and key!='B2' else None,
                width_GHz=np.ptp(interval) if key=='B2' else None,in_set=bool(interval[0]<=observed<=interval[1]) if observed and key=='B2' else None,
                reason='' if observed else 'UNSTABLE_FSR'))
        for track in ['B','C']:
            d=fits(r,x,y,mask,cal['priors'][k],track,cal['binding'])
            test=d['test'];truth=y[test];pred=d['pred'];packet['tracks'][track]=d
            for method in ['A0','B1','linear','B2']:
                keys=[method] if method!='B2' else ['B1','low','high']
                subset=np.stack([pred[z] for z in keys])
                runs=[d['runs'][z] for z in keys]
                lo,hi=subset.min(0),subset.max(0)
                score=metric(np.median(subset,axis=0),truth,x[test])
                scores.append(dict(base,track=track,method=method,paid=len(d['train']),scored=len(test),**score,
                     mean_width_db=np.mean(hi-lo),point_coverage=np.mean((lo<=truth)&(truth<=hi)),
                     simultaneous=bool(np.all((lo<=truth)&(truth<=hi))),
                     states=sum(v['evaluations'] for v in runs),seconds=sum(v['seconds'] for v in runs),
                     converged=all(v['best']['status']>0 for v in runs)))
        save(out/(name+'.json.gz'),packet)
    table(out/'devices.csv',scores)
    print(len(reg),'scans',len(zero),'targets',len(scores),'rows',cal['priors'],flush=True)
    return scores
