"""Power and complex amplitude with explicit propagation and local reference."""
import numpy as np
from .io import need,digest
C=299792458.
L0=1550.
K=2*np.pi*1e6/C # rad per THz per um
NOM=4.19088
SLOPE=-.000354275*1.55**2
def freq(x):return C/1000*(1/np.asarray(x)-1/L0)
def nm(q): return 1/(q*1000/C+1/L0)
def db(y):return 10*np.log10(np.maximum(y,1.e-12))
def make(kind,length,ng,phase,a,t,slope=SLOPE,origin='nominal',binding='published',branch='effective'):
    d=dict(schema='pic-models/3',kind=kind,length_um=length,ng=ng,phase_rad=phase,a=a,t=t,slope_per_THz=slope,
        origin=origin,binding=binding,branch=branch,lambda_nm=L0,frequency_THz=C/(1000*L0),band_nm=[1520,1580],
        mode='TE',plane='component; relative instrument phase unavailable',power='normalized',port='out0' if kind=='mzi' else 'through',
        support='conditional power; nominal geometry',uncertainty='finite hypotheses, no coverage guarantee',
        validation='NOT_VALIDATED',numerical='PREFLIGHT_REQUIRED')
    return d
def guard(card,wl):
    d=card;k=d['kind']
    need(k in ('mzi','ring') and d['schema']=='pic-models/3','MODEL')
    need(d['mode']=='TE' and d['port']==('out0' if k=='mzi' else 'through'),'PORT_MODE')
    need(d['lambda_nm']==L0 and d['band_nm']==[1520,1580] and d['binding'] and d['plane'],'DOMAIN')
    w=np.asarray(wl)
    need(w.ndim==1 and len(w)>0 and np.all(np.diff(w)>0) and np.all((w>=1520)&(w<=1580)),'DOMAIN')
    n,L,t,a=d['ng'],d['length_um'],d['t'],d['a']
    need(3<=n<=5 and 1<=L<=8000 and 0<t<=1 and 0<a<=1 and abs(d['phase_rad'])<1e5 and abs(d['slope_per_THz'])<=.1,'PARAMETER')
    if k=='ring':
        # Conservative R1 wavelength risk plus a separate allowance for the local phase polynomial.
        from pic_core.accuracy import ring_budget
        risk=ring_budget(dict(parameters=dict(t=t,alpha_power_per_m=-2*np.log(a)/(L*1e-6),length_m=L*1e-6,
                  lambda0_m=1.55e-6,n0=2.44553,ng0=n),model={'name':'ring'},sweep={'values':w*1e-9}))
        eps=32*2.**-53*(1+abs(d['phase_rad'])+K*L*24)
        need(risk['status']=='PASS' and 1-a*t>eps and 2*eps/(1-a*t-eps)+32*2**-53<=1e-8,'NUMERICAL_RISK')
        return risk
    return {'status':'PASS'}
def phase(d,q):
    return d['phase_rad']+K*d['length_um']*q*(d['ng']+.5*q*d['slope_per_THz'])
def field(d,q):
    z=d['a']*np.exp(-1j*phase(d,q))
    return (1+z)/2 if d['kind']=='mzi' else (d['t']-z)/(1-d['t']*z)
def power(d,q):return abs(field(d,q))**2
def observe(d,x,base):
    u=(x-1545)/25
    return db(power(d,freq(x)))+base[0]+base[1]*u+base[2]*u*u
def twin(d):
    need(d['kind']=='ring','RING_ONLY')
    return dict(d,a=d['t'],t=d['a'],branch='exchange')
