"""Read archived R3 benchmark; independent accounting and constructive diagnostic examples.

Does not import pic_models, run LLMs, modify archives, or replace frozen scores.
Profiled alternatives are post-publication audit examples, not a replacement benchmark.
"""
from pathlib import Path
import gzip,json,collections,hashlib,os
import numpy as np
from scipy.optimize import least_squares

BASE=Path(os.environ.get('PIC_R3_RELEASE_ROOT','/workspace/scratch/35dfc45c225e/r3_review/source/OptoBench-PIC-Core-R3')).expanduser().resolve()
ART=BASE/'artifacts/pic_core_r3'
OUT=Path(__file__).parent
SIG=.002
POWER=np.unique(np.r_[np.linspace(-.82,.82,141),np.linspace(-.07,.07,83)])
IQ=np.array([0.,-.019,.019,-.05,.05,-.28,.35])

def load(p):
    with gzip.open(p,'rt') if str(p).endswith('.gz') else open(p) as f:return json.load(f)

def coordinates(ids):return np.array([POWER[i] if i>=0 else IQ[-i-1] for i in ids])

def latent(record):
    g=record['run'];p=record['public'];r=np.random.default_rng(int(g['group'],16))
    edge=g['domain']=='S4';blocked=edge and g['index']%4==0;hard=edge and not blocked
    length=r.uniform(76,128)
    gap=.012 if hard else r.uniform(.017,.033)
    x0=r.uniform(-.135,.135)
    assert abs(length-p['length_um'])<1e-12 and abs(gap-p['gap'])<1e-12
    assert abs(x0-p['specification']['x0'])<1e-12
    z=np.array([r.uniform(-.22,.22),p['ng0']+r.uniform(-.092,.092),p['base']+r.uniform(-1,1)*(.011 if hard else .035)])
    label=('extra' if g['domain']=='S3' else 'plain')+('+' if r.integers(2) else '-')
    noise=r.normal(0,SIG,len(POWER)+2*len(IQ))
    return z,label,noise

def field(p,z,label,x,stress=True,cross=False,u=0):
    phase=z[0]+2*np.pi*x*(z[1]+.5*p['slope_per_THz']*p['FSR_THz']*x)/p['ng0']
    extra=label.startswith('extra');sgn=1 if label.endswith('+') else -1
    if extra and stress:phase=phase+.012*x**3
    if p['kind']=='ring':
        a=z[2]+sgn*p['gap'];t=z[2]-sgn*p['gap']
        def ring(shift):
            v=a*np.exp(-1j*(phase+u+shift))
            return (t-v)/(1-t*v)
        return (ring(p['extra_strength'])+ring(-p['extra_strength']))/2 if extra else ring(0)
    y=z[2]*np.exp(-1j*phase)
    if extra:y=y*(1+p['extra_strength']*np.exp(-1j*(5*np.pi*x+.6)))/(1+p['extra_strength'])
    left,right=(1,y) if sgn==1 else (y,1)
    return (left+(-1 if cross else 1)*right*np.exp(-1j*u))/2

def observable(p,z,label,ids,stress=True):
    x=coordinates(ids);m=np.array(ids)<0
    y=abs(field(p,z,label,x,stress))**2
    if m.any():
        iq=field(p,z,label,x[m],stress,cross=True)
        y[m]=iq.real;y=np.r_[y,iq.imag]
    return y

def get_observed(record):
    # Real-valued entries for each action, followed by the IQ imaginary entries.
    real=[];imag=[]
    for tag,ids,vals in record['calls']:
        if tag=='buy':real.extend(vals[:len(ids)]);imag.extend(vals[len(ids):])
    return np.array(real+imag)

rows=[load(p) for p in sorted((ART/'formal/shards').glob('*.gz'))]
assert len(rows)==3984
counts=collections.Counter((r['run']['actor'],r['run']['level']) for r in rows)
main=[r for r in rows if r['run']['level']=='main' and r['run']['actor']!='local']
summary={}
for actor in ['F0','F1','F2','F3']:
    rr=[r for r in main if r['run']['actor']==actor]
    summary[actor]={'runs':len(rr),'success':sum(r['score']['success'] for r in rr),'by_task':{t:sum(r['score']['success'] for r in rr if r['run']['task']==t) for t in ['predict','diagnose','design']}}
models=[r for r in rows if r['run']['actor']=='local']
primary_models=[r for r in models if r['run']['repeat']==0]
summary['local']={'sessions':len(models),'primary':len(primary_models),'success':sum(r['score']['success'] for r in primary_models),'by_task':{t:sum(r['score']['success'] for r in primary_models if r['run']['task']==t) for t in ['predict','diagnose','design']},'generations':sum(c[0]=='model' for r in models for c in r['calls']),'plans':dict(collections.Counter(r['client']['sub'].get('plan','domain') for r in primary_models))}
summary['runs_by_actor_level']=[{'actor':k[0],'level':k[1],'count':v} for k,v in sorted(counts.items())]
summary['states']=dict(collections.Counter(r['score']['state'] for r in rows))
summary['sax_leaf_calls']=sum(r['client']['reduced']['sax_leaf_calls'] for r in rows)
summary['full_matrices']=sum(r['client']['reduced']['full_matrices'] for r in rows)
summary['logical_total']=np.sum([r['client']['cost'] for r in rows],axis=0).tolist()
summary['unique_formal_groups']=len({r['run']['group'] for r in rows})
summary['unique_llm_primary_groups']=len({r['run']['group'] for r in primary_models})
controls={k:{'n':0,'accepted':0,'success':0,'false_pass':0} for k in ['nominal','point','set']}
for r in main:
    if r['run']['actor']!='F1' or r['run']['task']!='design' or r['score']['scope']!='applicable':continue
    for k in controls:
        s=r['score'] if k=='set' else r['score']['controls'][k]
        d=controls[k];d['n']+=1
        for a in ['accepted','success','false_pass']:d[a]+=int(s.get(a,False))
summary['design_controls']=controls

# Full archive accounting and frozen first-response bindings, without using project validators.
levels={'low':[16,128,32,65536],'main':[32,512,128,262144],'high':[64,2048,512,1048576]}
accounting={'records':0,'budget_violations':0,'cost_trace_mismatches':0,'first_reply_mismatches':0,'observations_checked':0,'max_observation_difference':0.0,'llm_design_without_final_check_packet':[]}
for r in rows:
    c=r['client'];trace=c['trace'];paid=r['paid']
    counted=[sum(1+(i<0) for i in paid),len(trace),sum(t[5] for t in trace),sum(t[4] for t in trace)]
    accounting['records']+=1
    accounting['cost_trace_mismatches']+=int(counted!=c['cost'])
    accounting['budget_violations']+=int(any(a>b for a,b in zip(c['cost'],levels[r['run']['level']])))
    if paid:
        z,label,noise=latent(r)
        inds=[i if i>=0 else len(POWER)-1-i for i in paid]+[len(POWER)+len(IQ)-1-i for i in paid if i<0]
        expected=observable(r['public'],z,label,paid)+noise[inds]
        actual=get_observed(r)
        d=float(np.max(abs(expected-actual)))
        accounting['max_observation_difference']=max(d,accounting['max_observation_difference'])
        accounting['observations_checked']+=len(actual)
        assert d<2e-10,(r['key'],d)
    for op,arg,reply in r['calls']:
        if op!='model':continue
        request=load(ART/'formal/requests'/(arg['key']+'.request.json.gz'))
        first=load(ART/'formal/requests'/(arg['key']+'.reply.json.gz'))
        accounting['first_reply_mismatches']+=int(reply!=first['response'])
        payload=json.loads(request['prompt'])
        assert payload['source']==r['public'] and payload['task']==r['run']['task']
        if payload['step']=='submit' and r['run']['task']=='design' and r['run']['repeat']==0:
            accounting['llm_design_without_final_check_packet'].append({'key':r['key'],'model_prompt_keys':list(payload.keys()),'received_design_check':('checks' in payload or 'feasible' in payload),'computed_tool_feasible':c['sub'].get('feasible'),'accepted':r['score']['accepted'],'success':r['score']['success'],'reach':r['score'].get('reach'),'false_pass':r['score'].get('false_pass')})
summary['accounting']={k:v for k,v in accounting.items() if k!='llm_design_without_final_check_packet'}
(OUT/'llm_design_information.json').write_text(json.dumps(accounting['llm_design_without_final_check_packet'],ensure_ascii=False,indent=2)+'\n')

failures=[]
for r in main:
    if r['run']['actor']!='F2' or r['run']['task']!='diagnose' or r['score']['success']:continue
    p=r['public'];ids=r['paid'];z,label,noise=latent(r)
    mu=observable(p,z,label,ids);obs=get_observed(r)
    candidates=r['client']['sub']['candidates']
    dist={l:float(np.linalg.norm(mu-observable(p,z,l,ids))/SIG) for l in ['plain+','plain-','extra+','extra-']}
    assert max(abs(dist[l]-r['score']['distances'][l]) for l in dist)<1e-8
    c=next(c for c in candidates if c['label']=='extra-')
    stored=np.array(c['z'])
    chis={q['label']:float(np.sum(((observable(p,np.array(q['z']),q['label'],ids,False)-obs)/SIG)**2)) for q in candidates}
    assert max(abs(chis[q['label']]-q['chi2']) for q in candidates)<1e-6
    prof=[]
    for target_name,target in [('mean',mu),('observed',obs)]:
        for stress in [True,False]:
            fun=lambda alt:(observable(p,alt,'extra-',ids,stress)-target)/SIG
            fits=[least_squares(fun,np.clip(start,np.array(p['box'][0])+1e-10,np.array(p['box'][1])-1e-10),bounds=p['box'],x_scale=[.15,.06,.03],max_nfev=150,ftol=1e-12,xtol=1e-12,gtol=1e-12) for start in [stored,z,np.array([0,p['ng0'],p['base']])]]
            best=min(fits,key=lambda f:np.linalg.norm(f.fun))
            prof.append({'target':target_name,'higher_order_stress':stress,'whitened_distance':float(np.linalg.norm(best.fun)),'chi2':float(np.dot(best.fun,best.fun)),'parameters':best.x.tolist(),'inside_public_box':bool(np.all(best.x>=p['box'][0]) and np.all(best.x<=p['box'][1]))})
    failures.append({'key':r['key'],'group':r['run']['group'],'ids':ids,'public_box':p['box'],'original_score_success':r['score']['success'],'original_support':r['score']['reference_set'],'submitted_support':r['client']['sub']['support'],'true_label':label,'true_parameters':z.tolist(),'true_mean':mu.tolist(),'observed_values':obs.tolist(),'fixed_parameter_distances':dist,'archived_fit_chi2':chis,'archived_extra_parameters':stored.tolist(),'archived_extra_mean_distance':float(np.linalg.norm(mu-observable(p,stored,'extra-',ids,False))/SIG),'profiles':prof})
summary['F2_failed_diagnoses']=len(failures)
summary['F2_failed_with_constructive_extra_mean_distance_le4']=sum(any(p['target']=='mean' and p['higher_order_stress'] and p['whitened_distance']<=4 for p in f['profiles']) for f in failures)
OUT.mkdir(exist_ok=True,parents=True)
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(OUT/'diagnosis_counterexamples.json').write_text(json.dumps(failures,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
print('DIAGNOSIS_CONSTRUCTIVE_EXAMPLES')
for f in failures:
    p=next(p for p in f['profiles'] if p['target']=='mean' and p['higher_order_stress'])
    print(f['key'],f['fixed_parameter_distances']['extra-'],'->',p['whitened_distance'])
