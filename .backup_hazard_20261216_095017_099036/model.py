import numpy as np
import pandas as pd
from scipy.special import ndtr
from pathlib import Path
import json
ROOT=Path(__file__).parent
BASE=json.loads((ROOT/'data/baseline.json').read_text())
HAZ=pd.read_csv(ROOT/'data/hazard.csv')
LEVELS=[10000,50000,100000,200000,1000000]

def hazard(curve='Mean'):
    x=HAZ[curve].to_numpy(); l=HAZ.annual_rate.to_numpy()
    tail=x[-1]+(x[-1]-x[-2])/np.log(l[-2]/l[-1])
    return np.r_[(x[:-1]+x[1:])/2,tail],np.r_[l[:-1]-l[1:],l[-1]]

def simulate(c,n):
    rng=np.random.default_rng(c['seed']); vals=[]
    for a,b,d in c['parameters'].values():
        if not a<=b<=d: raise ValueError('Triangular bounds must satisfy min ≤ mode ≤ max.')
        vals.append(np.full(n,a) if a==d else rng.triangular(a,b,d,n))
    h,g,theta,k0,phi,coh,pore,vs,te,eta_d,eta_o,k=vals
    t=np.deg2rad(theta); sv=g*h/1000; sh=k0*sv; sn=sv*np.cos(t)**2+sh*np.sin(t)**2; tau0=np.abs(sv-sh)*np.sin(t)*np.cos(t); strength=coh+(sn-pore)*np.tan(np.deg2rad(phi)); mask=(strength>tau0)&(sn>pore)&(k>0)
    if not mask.any(): raise ValueError('No initially stable samples.')
    # rho = unit weight / gravity; MPa conversion. PGA in g.
    transfer=eta_d*eta_o*(g*1000/9.81)*vs*9.81*te/(2*np.pi)/1e6
    pga,rates=hazard(c['curve']); edp=[]; fr=[]; per_e=np.zeros(mask.sum()); per_f=per_e.copy()
    med=np.array(c['medians'][:5 if c['ds5'] else 4]); costs=np.array(c['costs'][:len(med)+1]); days=np.array(c['days'][:len(med)+1]); beta=c['beta']
    if np.any(np.diff(med)<=0) or np.any(med<=0) or beta<=0: raise ValueError('Damage medians must be positive and strictly increasing; beta > 0.')
    for a,r in zip(pga,rates):
        d=1000*np.maximum(0,(tau0+a*transfer-strength)[mask])/k[mask]*c['alpha']*np.abs(np.sin(t[mask])); edp.append(d)
        z=ndtr(np.log(np.maximum(d[:,None],1e-300)/med)/beta); z[d==0]=0; fr.append(z.mean(axis=0)); p=np.column_stack([1-z[:,0],z[:,:-1]-z[:,1:],z[:,-1]])
        per_e+=r*(p@costs); per_f+=r*(p@days)
    fr=np.array(fr); probs=np.column_stack([1-fr[:,0],fr[:,:-1]-fr[:,1:],fr[:,-1]])
    T=c['years']; factor=sum(((1+c['inflation']/100)/(1+c['discount']/100))**t for t in range(1,T+1)); econ=per_e.mean()*factor; func=per_f.mean()*T
    return dict(pga=pga,rates=rates,edp=edp,fragility=fr,probabilities=probs,economic=econ,functional=func,e_se=per_e.std(ddof=1)/np.sqrt(len(per_e))*factor,f_se=per_f.std(ddof=1)/np.sqrt(len(per_f))*T,stable=int(mask.sum()),n=n,cost_contrib=rates*(probs@costs)*factor,day_contrib=rates*(probs@days)*T,loss_e=probs@costs/c['asset_cost'],loss_f=probs@days/77,annual_e=per_e.mean(),annual_f=per_f.mean())

def run(c,levels,tolerance=1,adaptive=True):
    history=[]; prev=None
    for n in sorted(set(levels)):
        result=simulate(c,n); row={k:result[k] for k in ('n','stable','economic','functional','e_se','f_se')}; row['change_pct']=None; row['stop']=False
        if prev:
            pairs=[(result[k],prev[k]) for k in ('economic','functional')]; change=max(abs(a-b)/max(abs(b),1e-12)*100 for a,b in pairs); row['change_pct']=change
            # require 95% MC half-width and severe fragility stability; zero risk cannot certify convergence
            precision=all(result[k]>0 and 1.96*result[s]/result[k]*100<=tolerance for k,s in [('economic','e_se'),('functional','f_se')]); severe=np.max(np.abs(result['fragility'][:,-1]-prev['fragility'][:,-1])); row['stop']=bool(adaptive and change<=tolerance and precision and severe<=tolerance/100)
        history.append(row)
        if row['stop']: break
        prev={k:result[k] for k in ('economic','functional','fragility')}
    return result,pd.DataFrame(history)
