"""MALIBU-TOPIA: PBD calculation script (Sections 4–6).
AI-assisted consolidated implementation; see report for assumptions.
Run: python ip_calc.py. Outputs are saved in outputs/.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import ndtr
from scipy import stats
from scipy.integrate import quad

OUT = Path(__file__).resolve().parent / 'outputs'
OUT.mkdir(exist_ok=True)
N, SEED, TL = 200_000, 42, 100
E, TREF = 4_500_000., 77.
ALPHA, BETA = .70, .50
MED = np.array([6., 10., 16., 30.])  # representative EDP medians [mm]
# MPS19 node 7104, p. 2: exceedance rates [1/yr], PGA [g].
LAM = np.array([.0332,.0199,.0139,.0099,.0071,.005,.0021,.001,.0004,.0002])
CURVES = dict(zip(['P2.5','P16','Mean','P84','P97.5'], [
    [.019,.031,.042,.055,.068,.086,.138,.191,.278,.358],
    [.029,.046,.059,.074,.091,.112,.170,.231,.341,.451],
    [.041,.060,.077,.095,.116,.142,.221,.310,.462,.610],
    [.053,.075,.094,.115,.138,.164,.252,.353,.534,.705],
    [.076,.109,.137,.168,.202,.245,.370,.501,.718,.928]]))
NU = np.r_[LAM[:-1]-LAM[1:],LAM[-1]]
H = np.diff(np.exp(-TL*np.r_[LAM,0]))
# Independent triangular distributions before stability conditioning.
# Draw order must be retained for exact numerical reproducibility.
PARAMS = {
    'h': (450,500,550), 'gamma': (25,26,28),
    'theta': (50,55,60), 'K': (.4,.6,.9),
    'phi': (15,25,30), 'c': (0,.05,.1), 'u': (0,2,3.58),
    'Vs': (1000,1500,2500), 'Te': (.2,.5,1),
    'eta_d': (.5,.8,1), 'eta_o': (.3,.8,1), 'k': (10,50,100)}

# Consequence model: RFI 2026 rates and engineering allowances.
LENGTH = np.array([0,5,15,30,60])
FRACTION = np.array([0,0,0,.25,1])
TRACK = np.array([0,7.88*1.4,2000,2000,2000])
ANC = np.array([0,0,1000,3000,5000])
MOB = np.array([0,10000,25000,100000,250000])
RI = np.sqrt(82/np.pi)
AREA = np.pi*((RI+.8)**2-RI**2)
CL = AREA*(164.58+(211.64+184.15)/2+100*1.59+19.49)
COST = np.round(MOB+LENGTH*(FRACTION*CL+2*TRACK+ANC),2)
Q = np.array([np.inf,10,5,2,1])
OTHER = np.array([0,.5,2,10,17])
TIME = OTHER+LENGTH/Q
assert np.array_equal(COST,[0,10110.32,100000,422349.06,1688792.45])
assert np.array_equal(TIME,[0,1,5,25,77])

# --------------------------------------------------------------- Hazard

def hazard(curve='Mean',tail='mean',lower=False):
    """Return representative PGA and annual interval occurrence rates."""
    a = np.asarray(CURVES[curve])
    x,w = list((a[:-1]+a[1:])/2),list(NU[:-1])
    scale = (a[-1]-a[-2])/np.log(LAM[-2]/LAM[-1])
    if tail == 'split':
        # Equal occurrence-rate-mass bins; exact conditional mean.
        q = np.arange(9)/8
        lo = -np.log1p(-q[:-1])
        hi = np.r_[-np.log1p(-q[1:-1]),np.inf]
        finite = np.isfinite(hi)
        z = np.zeros(8)
        z[finite] = (hi[finite]+1)*np.exp(-hi[finite])
        mean = ((lo+1)*np.exp(-lo)-z)*8
        x.extend(a[-1]+scale*mean)
        w.extend([NU[-1]/8]*8)
    else:
        x.append(a[-1]+(scale if tail == 'mean' else 0))
        w.append(NU[-1])
    if lower:
        # Illustrative extension to zero; not supplied by INGV.
        z = np.linspace(0,a[0],11)
        slope = np.log(LAM[0]/LAM[1])/(a[1]-a[0])
        lam = LAM[0]*np.exp(slope*(a[0]-z))
        x = list((z[:-1]+z[1:])/2)+x
        w = list(lam[:-1]-lam[1:])+w
    x,w = np.asarray(x),np.asarray(w)
    assert np.all(w>=0)
    if not lower:
        assert np.isclose(w.sum(),.0332)
    return x,w


def interval_probs(w):
    # Exceedance rate at each lower edge, then zero at infinity.
    lam = np.r_[np.cumsum(w[::-1])[::-1],0.]
    h = np.diff(np.exp(-TL*lam))
    assert np.all(h>=0) and np.isclose(h.sum(),-np.expm1(-TL*lam[0]))
    return h

# ------------------------------------------- V2: Monte Carlo response

def mechanical(p):
    """All stresses in MPa; B is dynamic shear stress per unit PGA [g]."""
    theta = np.deg2rad(p['theta'])
    sv = p['gamma']*p['h']/1000
    sh = p['K']*sv
    sn = sv*np.cos(theta)**2+sh*np.sin(theta)**2
    tau = abs(sv-sh)*np.sin(theta)*np.cos(theta)
    strength = p['c']+(sn-p['u'])*np.tan(np.deg2rad(p['phi']))
    margin = strength-tau
    # rho*g = gamma*1000; cancels g in harmonic impedance proxy.
    B = (p['eta_d']*p['eta_o']*p['gamma']*1000*p['Vs']*p['Te']
         /(2*np.pi*1e6))
    return sn,tau,strength,margin,B,theta


def sample(changes=None):
    pars = PARAMS.copy()
    pars.update(changes or {})
    rng = np.random.default_rng(SEED)
    p = {n:rng.triangular(*v,N) for n,v in pars.items()}
    sn,tau,strength,m,b,theta = mechanical(p)
    ok = (m>0)&(sn>p['u'])
    return dict(m=m[ok],b=b[ok],theta=theta[ok],k=p['k'][ok],
                stable=ok.mean())


def response(im,s,alpha=ALPHA):
    # MPa divided by MPa/m yields m; convert to mm.
    df = 1000*np.maximum(0,s['b']*im-s['m'])/s['k']
    return df,alpha*df*np.sin(s['theta'])


def gamma_fit(e):
    positive = e[e>0]
    p0 = 1-len(positive)/len(e)
    if len(positive)==0:
        return 1.,1.,1.
    shape,_,scale = stats.gamma.fit(positive,floc=0)
    return p0,shape,scale

# --------------------------------------- V3–V5: damage and vulnerability

def fragility(e,beta=BETA,med=MED):
    if beta==0:
        return (e[:,None]>=med).mean(0)
    z = e[e>0]
    return np.array([ndtr(np.log(z/t)/beta).sum()/len(e) for t in med])


def gamma_fragility(p0,shape,scale,beta=BETA,med=MED):
    if p0==1:
        return np.zeros(len(med))
    if beta==0:
        return (1-p0)*stats.gamma.sf(med,shape,scale=scale)
    # Integrate over standard-scale Gamma; zero mass contributes zero.
    return np.array([(1-p0)*quad(
        lambda z: ndtr(np.log(z*scale/t)/beta)*stats.gamma.pdf(z,shape),
        0,np.inf,epsabs=1e-10)[0] for t in med])


def damage_probs(f):
    f = np.atleast_2d(f)
    p = -np.diff(np.c_[np.ones(len(f)),f,np.zeros(len(f))],axis=1)
    assert np.all(p>=-1e-12) and np.allclose(p.sum(1),1)
    return p


def run(curve='Mean',changes=None,beta=BETA,alpha=ALPHA,
        tail='mean',lower=False,b4=30,cost=1,time=1,exposure=E,s=None):
    s = sample(changes) if s is None else s
    x,w = hazard(curve,tail,lower)
    med = np.array([6,10,16,b4])
    f = np.array([fragility(response(z,s,alpha)[1],beta,med) for z in x])
    p = damage_probs(f)
    ce,cf = p@COST*cost,p@TIME*time
    h = interval_probs(w)
    re,rf = h*ce,h*cf
    counts = TL*w@f  # supplementary independent-marking diagnostic
    return dict(x=x,w=w,H=h,F=f,P=p,Ce=ce,Cf=cf,Ve=ce/exposure,Vf=cf/TREF,
                repeated_economic_100=TL*w@ce,
                repeated_functional_100=TL*w@cf,
                Re=re,Rf=rf,economic_100=re.sum(),functional_100=rf.sum(),
                stable=s['stable'],economic_tol=.001*exposure*TL,
                functional_tol=.001*365*TL,counts=counts,
                exceed=-np.expm1(-counts))


def scenario_table(res,curve,alpha):
    d = pd.DataFrame(dict(curve=curve,alpha=alpha,
        scenario=np.arange(1,len(res['x'])+1),PGA=res['x'],
        annual_rate=res['w'],interval_probability=res['H'],
        at_least_one_bin_event=-np.expm1(-TL*res['w']),
        expected_count=TL*res['w']))
    for i in range(4):
        d[f'F{i+1}'] = res['F'][:,i]
    for i in range(5):
        d[f'DS{i}'] = res['P'][:,i]
    for key in ['Ce','Cf','Ve','Vf','Re','Rf']:
        d[key] = res[key]
    return d


def summary(case,group,curve,r):
    d = dict(case=case,group=group,curve=curve,valid_pct=100*r['stable'])
    for key in ['economic_100','functional_100','economic_tol','functional_tol',
                'repeated_economic_100','repeated_functional_100']:
        d[key] = r[key]
    for z in ['economic','functional']:
        d[z+'_util_pct'] = 100*r[z+'_100']/r[z+'_tol']
    for i in range(4):
        d[f'expected_DS{i+1}_100'] = r['counts'][i]
        d[f'P_DS{i+1}_100'] = r['exceed'][i]
    return d

# ------------------------------------------- Distribution fit and checks

def fit_models(e,curve,i,im):
    z = np.sort(e[e>0]); n = len(z); ps = n/len(e)
    rows = []
    models = [('Gamma',stats.gamma),('Weibull',stats.weibull_min),
              ('Exponential',stats.expon),('Lognormal',stats.lognorm)]
    for name,dist in models:
        par = dist.fit(z,floc=0)
        ll,k = dist.logpdf(z,*par).sum(),len(par)-1
        f = dist.cdf(z,*par)
        ks = max(np.max(np.arange(1,n+1)/n-f),np.max(f-np.arange(n)/n))
        err = abs(ps*dist.sf(MED,*par)-(e[:,None]>=MED).mean(0)).mean()
        rows.append(dict(curve=curve,scenario=i,PGA=im,model=name,
            AIC=2*k-2*ll,BIC=k*np.log(n)-2*ll,KS=ks,threshold_MAE_pp=100*err))
    return rows


def equivalence(base,s):
    h,x = base['H'],base['x']
    im = np.dot(h,x)/h.sum()
    p = damage_probs(fragility(response(im,s)[1]))[0]
    return dict(weighted_pga=im,single_ce=p@COST,single_cf=p@TIME,
        single_re=h.sum()*(p@COST),single_rf=h.sum()*(p@TIME),
        max_re=h@base['Ce'],max_rf=h@base['Cf'],Hnone=1-h.sum(),
        Hmaxsum=h.sum(),weighted_v_e=h@base['Ve']/h.sum(),
        weighted_v_f=h@base['Vf']/h.sum(),
        repeated_re=base['repeated_economic_100'],
        repeated_rf=base['repeated_functional_100'])

# ------------------------------------------------- Section 5 sensitivity
ADVERSE = dict(curve='P97.5',changes={'phi':(10,15,20),
    'u':(2,3,3.58),'k':(5,25,50)},beta=.7,b4=25,tail='split',
    cost=1.25,time=1.25,exposure=COST[-1])


def sensitivity():
    cases = [('Baseline','Baseline',{})]
    for c in ['P2.5','P16','P84','P97.5']:
        cases.append((c,'Hazard curve',dict(curve=c)))
    cases += [('H10 lower edge','Upper tail',dict(tail='lower')),
              ('H10 split into 8','Upper tail',dict(tail='split')),
              ('Low PGA extension','Lower tail',dict(lower=True))]
    for v in [0,.2,.3,.4,.7]:
        cases.append((f'Beta {v:.2f}','Damage dispersion',dict(beta=v)))
    for v in [.5,.9,1.]:
        cases.append((f'Alpha {v:.2f}','Displacement transfer',dict(alpha=v)))
    for key,group,label,vals in [
        ('phi','Friction','Friction 10/15/20 deg',(10,15,20)),
        ('phi','Friction','Friction 20/30/35 deg',(20,30,35)),
        ('u','Pore pressure','Pore pressure 0/0.5/1 MPa',(0,.5,1)),
        ('u','Pore pressure','Pore pressure 2/3/3.58 MPa',(2,3,3.58)),
        ('k','Stiffness','Stiffness 5/25/50 MPa/m',(5,25,50)),
        ('k','Stiffness','Stiffness 20/100/200 MPa/m',(20,100,200))]:
        cases.append((label,group,dict(changes={key:vals})))
    for v in [25,40]:
        cases.append((f'DS4 median {v} mm','DS4 representative EDP',dict(b4=v)))
    for v in [.75,1.25]:
        cases.extend([(f'Cost x{v}','Repair cost',dict(cost=v)),
                      (f'Downtime x{v}','Recovery time',dict(time=v))])
    cases += [('Exposure = DS4 cost proxy','Exposure',dict(exposure=COST[-1])),
              ('Combined adverse stress test','Combined',dict(ADVERSE,alpha=1.))]
    return pd.DataFrame([summary(n,g,kw.get('curve','Mean'),run(**kw))
                         for n,g,kw in cases])

# -------------------------------------------------------- Run all modules

def main():
    s = sample()
    assert len(s['m'])==170741
    base = run(s=s)
    nominal = {key:vals[1] for key,vals in PARAMS.items()}
    sn,tau,tf,m,b,theta = mechanical(nominal)
    pd.Series(dict(normal_stress_MPa=sn,shear_stress_MPa=tau,
        shear_resistance_MPa=tf,margin_MPa=m,FS=tf/tau,
        dynamic_MPa_per_g=b,critical_PGA_g=m/b)).to_csv(OUT/'nominal.csv')
    tables,sums,fits,responses,gamma_rows = [],[],[],[],[]
    hazard_rows,lower_rows = [],[]
    for curve in CURVES:
        a = np.asarray(CURVES[curve]); x,w = hazard(curve)
        for i in range(10):
            hazard_rows.append(dict(curve=curve,scenario=i+1,
                lower_PGA=a[i],upper_PGA=a[i+1] if i<9 else np.inf,
                representative_PGA=x[i],annual_rate=w[i],
                interval_probability=H[i],
                at_least_one_bin_event=-np.expm1(-TL*w[i]),
                expected_count=TL*w[i]))
        _,e0 = response(a[0],s)
        lower_rows.append(dict(curve=curve,PGA=a[0],
            fixed_DS1plus_count=int(np.sum(e0>=MED[0])),
            probabilistic_DS1plus=fragility(e0)[0]))
        for alpha in [.7,.4]:
            r = run(curve,alpha=alpha,s=s)
            tab = scenario_table(r,curve,alpha)
            edp = [response(z,s,alpha)[1] for z in r['x']]
            tab['EDP_mean'] = [v.mean() for v in edp]
            tab['EDP_p95'] = [np.quantile(v,.95) for v in edp]
            tab['slide_pct'] = [100*np.mean(v>0) for v in edp]
            tables.append(tab)
            sums.append(summary(f'{curve} alpha={alpha}','Treatment',curve,r))
            if alpha!=.7:
                continue
            for i,(im,w) in enumerate(zip(r['x'],r['w']),1):
                d,e = response(im,s)
                p0,sh,sc = gamma_fit(e)
                fits.extend(fit_models(e,curve,i,im))
                responses.append(dict(curve=curve,scenario=i,PGA=im,
                    annual_rate=w,p0=p0,mean=e.mean(),median=np.median(e),
                    p95=np.quantile(e,.95),shape=sh,scale=sc,
                    positive_logsd=np.std(np.log(e[e>0]),ddof=1),
                    Df_mean=d.mean(),Df_p95=np.quantile(d,.95)))
                for spread in [.75,1.,1.25]:
                    # CV multiplier: mean and zero probability held fixed.
                    a2,sc2 = sh/spread**2,sc*spread**2
                    fg = gamma_fragility(p0,a2,sc2)
                    pg = damage_probs(fg)[0]
                    gamma_rows.append(dict(curve=curve,scenario=i,
                        spread=spread,Re=H[i-1]*(pg@COST),Rf=H[i-1]*(pg@TIME),
                        **{f'F{j+1}':v for j,v in enumerate(fg)}))
    for alpha in [1.,.4,.7]:
        sums.append(summary(f'Adverse alpha={alpha}','Combined','P97.5',
                            run(**ADVERSE,alpha=alpha)))
    pd.concat(tables,ignore_index=True).to_csv(OUT/'scenarios.csv',index=False)
    pd.DataFrame(hazard_rows).to_csv(OUT/'hazard_scenarios.csv',index=False)
    pd.DataFrame(lower_rows).to_csv(OUT/'lower_tail.csv',index=False)
    pd.DataFrame(sums).to_csv(OUT/'treatment.csv',index=False)
    pd.DataFrame(responses).to_csv(OUT/'response.csv',index=False)
    fit = pd.DataFrame(fits)
    fit['delta_AIC'] = fit.AIC-fit.groupby(['curve','scenario']).AIC.transform('min')
    fit.to_csv(OUT/'distribution_fits.csv',index=False)
    pd.DataFrame(gamma_rows).to_csv(OUT/'gamma_spread.csv',index=False)
    sensitivity().to_csv(OUT/'sensitivity.csv',index=False)
    pd.Series(equivalence(base,s)).to_csv(OUT/'equivalence.csv')
    pd.DataFrame(dict(DS=np.arange(5),length=LENGTH,repair_cost=COST,
        downtime=TIME,economic_degree_of_loss=COST/E,
        functional_degree_of_loss=TIME/TREF)).to_csv(OUT/'consequences.csv',index=False)
    assert np.isclose(base['economic_100'],6548.25282,rtol=1e-7)
    assert np.isclose(base['repeated_economic_100'],7026.28056,rtol=1e-7)
    assert np.isclose(base['functional_100'],.335477999,rtol=1e-7)
    assert np.isclose(base['repeated_functional_100'],.3617442024,rtol=1e-7)
    print('Admissible samples:',len(s['m']))
    print('Baseline 100-year risks:',base['economic_100'],base['functional_100'])
    print('All calculations saved in',OUT)


if __name__=='__main__':
    main()
