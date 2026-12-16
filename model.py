"""MALIBU-TOPIA v1.7: course interval probabilities only.
The V2–V5 mechanical and damage models are unchanged. Existing app API retained.
"""
import numpy as np
import pandas as pd
from scipy.special import ndtr
from pathlib import Path
import json
ROOT=Path(__file__).parent
COURSE='course'
METHOD_NAMES={COURSE:'Course — maximum-PGA interval probabilities'}
BASE=json.loads((ROOT/'data/baseline.json').read_text())
BASE['method']=COURSE
BASE['inflation']=BASE['discount']=0.
# Annual tolerance is 0.1% in the revised report; old 10% field meant 100 years.
BASE['annual_acceptable_pct']=0.1
HAZ=pd.read_csv(ROOT/'data/hazard.csv')
LEVELS=[10000,50000,100000,200000,1000000]
PARAM_ORDER=('h_m','gamma_kN_m3','dip_deg','K0','friction_deg','cohesion_MPa','pore_MPa','Vs_m_s','Te_s','eta_d','eta_o','stiffness_MPa_m')

def hazard(curve='Mean'):
    x=HAZ[curve].to_numpy(dtype=float); l=HAZ.annual_rate.to_numpy(dtype=float)
    if np.any(np.diff(x)<=0) or np.any(np.diff(l)>=0) or np.any(l<=0):
        raise ValueError('Hazard intensities must increase and exceedance rates decrease.')
    tail=x[-1]+(x[-1]-x[-2])/np.log(l[-2]/l[-1])
    return np.r_[(x[:-1]+x[1:])/2,tail],np.r_[l[:-1]-l[1:],l[-1]]

def interval_probs(rates,years):
    """P(maximum PGA in bin k), not P(at least one event in bin k)."""
    rates=np.asarray(rates,dtype=float)
    if rates.ndim!=1 or np.any(rates<0) or not np.all(np.isfinite(rates)) or not np.isfinite(years) or years<0:
        raise ValueError('Nonnegative finite rates and horizon required.')
    upper=np.r_[np.cumsum(rates[::-1])[::-1][1:],0.]
    return np.exp(-years*upper)*(-np.expm1(-years*rates))

def weights(rates,years,method=COURSE,inflation=0.,discount=0.):
    """Undiscounted course weighting, for both decision variables."""
    if method != COURSE:
        raise ValueError('Only the revised course formulation is supported.')
    h=interval_probs(rates,years)
    return h,h

def economic_allowance(c):
    """Annual criterion times reference period (report Eq. 3)."""
    annual_pct=c.get('annual_acceptable_pct',c.get('acceptable_pct',10.)/100.)
    return c['project_cost']*annual_pct/100*c['years']


def scenario_consequences(c,probs):
    n=probs.shape[1]
    costs=np.asarray(c['costs'][:n],dtype=float); days=np.asarray(c['days'][:n],dtype=float)
    return probs@costs,probs@days

def risk_at(c,r):
    """Reweight latest completed V2–V5 results at current stakeholder horizon.
    No resampling required when changing the reference period.
    """
    method=c.get('method',COURSE)
    we,wf=weights(r['rates'],c['years'],method,c['inflation'],c['discount'])
    ce,cf=np.asarray(r['Ce']),np.asarray(r['Cf'])
    re,rf=we*ce,wf*cf
    return re,rf

def valuation(c,r):
    """Same tuple API as existing app, for year-by-year horizon estimates."""
    t=np.arange(1,c['years']+1); rates=np.asarray(r['rates'])
    ce,cf=np.asarray(r['Ce']),np.asarray(r['Cf'])
    h=np.array([interval_probs(rates,int(y)) for y in t])
    e=h@ce; f=h@cf
    return t,e,e.copy(),float(f[-1])

def functional_trend(c,r,t):
    rates=np.asarray(r['rates']); cf=np.asarray(r['Cf'])
    return np.array([interval_probs(rates,int(y))@cf for y in t])

def fragility_samples(d,med,beta):
    if beta==0: return (d[:,None]>=med).astype(float)
    z=ndtr(np.log(np.maximum(d[:,None],1e-300)/med)/beta)
    z[d==0]=0
    return z

def damage_probs(fr):
    return np.column_stack([1-fr[:,0],fr[:,:-1]-fr[:,1:],fr[:,-1]])

def simulate(c,n):
    rng=np.random.default_rng(c['seed']); vals=[]
    for key in PARAM_ORDER:
        a,b,d=c['parameters'][key]
        if not a<=b<=d: raise ValueError('Triangular bounds must satisfy min ≤ mode ≤ max.')
        vals.append(np.full(n,a) if a==d else rng.triangular(a,b,d,n))
    h,g,theta,k0,phi,coh,pore,vs,te,eta_d,eta_o,k=vals
    t=np.deg2rad(theta); sv=g*h/1000; sh=k0*sv
    sn=sv*np.cos(t)**2+sh*np.sin(t)**2; tau0=np.abs(sv-sh)*np.sin(t)*np.cos(t)
    strength=coh+(sn-pore)*np.tan(np.deg2rad(phi)); mask=(strength>tau0)&(sn>pore)&(k>0)
    if not mask.any(): raise ValueError('No initially stable samples.')
    transfer=eta_d*eta_o*(g*1000/9.81)*vs*9.81*te/(2*np.pi)/1e6
    pga,rates=hazard(c['curve']); edp=[]; fr=[]
    method=c.get('method',COURSE); T=c['years']
    we,wf=weights(rates,T,method,c['inflation'],c['discount'])
    per_e=np.zeros(mask.sum()); per_f=per_e.copy()
    med=np.array(c['medians'][:5 if c['ds5'] else 4]); costs=np.array(c['costs'][:len(med)+1]); days=np.array(c['days'][:len(med)+1]); beta=c['beta']
    if np.any(np.diff(med)<=0) or np.any(med<=0) or beta<0: raise ValueError('Representative EDP values must be positive and strictly increasing; β ≥ 0.')
    for a,ew,fw in zip(pga,we,wf):
        d=1000*np.maximum(0,(tau0+a*transfer-strength)[mask])/k[mask]*c['alpha']*np.abs(np.sin(t[mask])); edp.append(d)
        z=fragility_samples(d,med,beta); fr.append(z.mean(axis=0)); p=damage_probs(z)
        per_e+=ew*(p@costs); per_f+=fw*(p@days)
    fr=np.array(fr); probs=damage_probs(fr); ce,cf=scenario_consequences(c,probs)
    re,rf=we*ce,wf*cf
    se=lambda a: float(a.std(ddof=1)/np.sqrt(len(a))) if len(a)>1 else float('nan')
    return dict(pga=pga,rates=rates,edp=edp,fragility=fr,probabilities=probs,
        Ce=ce,Cf=cf,method=method,years=T,interval_probability=interval_probs(rates,T),
        economic=float(re.sum()),functional=float(rf.sum()),e_se=se(per_e),f_se=se(per_f),stable=int(mask.sum()),n=n,
        cost_contrib=re,day_contrib=rf,loss_e=ce/c['asset_cost'],loss_f=cf/77,
        lifetime_damage_exceedance=-np.expm1(-T*(rates@fr)))

def run(c,levels,tolerance=1,adaptive=True):
    history=[]; prev=None
    for n in sorted(set(levels)):
        result=simulate(c,n); row={k:result[k] for k in ('n','stable','economic','functional','e_se','f_se')}; row['change_pct']=None; row['stop']=False
        if prev:
            pairs=[(result[k],prev[k]) for k in ('economic','functional')]; change=max(abs(a-b)/max(abs(b),1e-12)*100 for a,b in pairs); row['change_pct']=change
            precision=all(result[k]>0 and 1.96*result[s]/result[k]*100<=tolerance for k,s in [('economic','e_se'),('functional','f_se')]); severe=np.max(np.abs(result['fragility'][:,-1]-prev['fragility'][:,-1])); row['stop']=bool(adaptive and change<=tolerance and precision and severe<=tolerance/100)
        history.append(row)
        if row['stop']: break
        prev={k:result[k] for k in ('economic','functional','fragility')}
    if not history: raise ValueError('Select at least one sample budget.')
    return result,pd.DataFrame(history)
