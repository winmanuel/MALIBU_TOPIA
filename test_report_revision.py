"""Regression against the revised annex's 100-year results; run in dashboard root."""
import copy
from pathlib import Path
import numpy as np
import pandas as pd
from model import BASE, COURSE, HAZ, simulate, interval_probs, risk_at, valuation, functional_trend, economic_allowance
from dashboard_tools import scenario_chart, treatment_response, TREATMENT_DEFAULT, budget_chart
ROOT=Path(__file__).parent

def test_model():
    targets=pd.read_csv(ROOT/'data/report_treatment_revised.csv').query("group=='Treatment'")
    assert np.array_equal(HAZ.annual_rate.to_numpy(),[.0332,.0199,.0139,.0099,.0071,.005,.0021,.001,.0004,.0002])
    assert BASE.get('method')==COURSE
    assert BASE['years']==100 and BASE['alpha']==.7 and BASE['beta']==.5 and BASE['seed']==42
    assert BASE['domain']=='D1' and not BASE['ds5']
    assert np.isclose(economic_allowance(BASE),450000.)
    assert np.isclose(365*BASE['years']*(1-BASE['availability']/100),36.5)
    for row in targets.itertuples():
        c=copy.deepcopy(BASE);c.update(curve=row.curve,alpha=float(row.case.split('=')[-1]),years=100,inflation=0.,discount=0.,method=COURSE)
        r=simulate(c,200000)
        assert r['stable']==170741
        assert np.allclose(r['probabilities'].sum(1),1) and np.all(r['probabilities']>=-1e-12)
        assert np.isclose(r['rates'].sum(),.0332)
        h=r['interval_probability']; assert np.all(h>=0) and np.isclose(h.sum(),.9638471682459536)
        assert np.allclose([r['economic'],r['functional']],[row.economic_100,row.functional_100],rtol=1e-8,atol=1e-11),row.case
        assert np.allclose([r['cost_contrib'].sum(),r['day_contrib'].sum()],[r['economic'],r['functional']])
        print(row.case, f'course {r["economic"]:.4f} EUR, {r["functional"]:.8f} d')
    print('PASS: all five curves × two treatments; probability mass and criteria')

def test_update():
    c=copy.deepcopy(BASE); c.update(curve='Mean',alpha=.7,years=100,inflation=0.,discount=0.,method=COURSE)
    r=simulate(c,200000)
    assert np.isclose(r['economic'],6548.252826492811,rtol=1e-8)
    assert np.isclose(r['functional'],.33547799880434337,rtol=1e-8)
    zero=treatment_response(r,c,0);tr=treatment_response(r,c,TREATMENT_DEFAULT);full=treatment_response(r,c,100)
    direct=simulate(dict(c,alpha=.4),200000)
    for k in ['Ce','Cf','fragility','probabilities']:
        assert np.allclose(zero[k],r[k]) and np.allclose(tr[k],direct[k])
    assert np.all(full['Ce']==0) and np.all(full['Cf']==0)
    assert np.isclose(tr['economic'],2224.1101445495924,rtol=1e-8)
    assert np.isclose(tr['functional'],.1179490166713051,rtol=1e-8)
    for method in (COURSE,):
        for years in (1,50,100,150):
            q=dict(c,method=method,years=years,inflation=3.,discount=5.)
            re,rf=risk_at(q,r);t,nom,pv,fd=valuation(q,r)
            assert np.isclose(re.sum(),pv[-1]) and np.isclose(rf.sum(),fd)
            assert np.isclose(functional_trend(q,r,t)[-1],fd)
            assert np.isclose(interval_probs(r['rates'],years).sum(),-np.expm1(-.0332*years))
            if method==COURSE:
                assert np.allclose(nom,pv) and np.allclose(re,r['Ce']*interval_probs(r['rates'],years))
            te,tf=risk_at(q,tr); assert te.sum()<=re.sum()+1e-9 and tf.sum()<=rf.sum()+1e-12
            chart=scenario_chart(r,years,method); assert chart.layout.xaxis.type=='category' and len(chart.data[0].y)==10
            assert np.allclose(chart.data[0].y,interval_probs(r['rates'],years))
    try:
        risk_at(dict(c,method='repeated'),r)
    except ValueError:
        pass
    else:
        raise AssertionError('Superseded method must be rejected')
    q=dict(c,beta=0); det=simulate(q,20000); assert np.isfinite(det['economic']);assert np.allclose(det['probabilities'].sum(1),1)
    for v,l in [(3,10),(15,10),(0,10),(3,0),(0,0)]:
        f=budget_chart('Test',v,l,'€');assert all(x>0 for x in f.data[0].values);assert np.isclose(sum(f.data[0].values),max(v,l) or 1)
    print('PASS: treatment endpoints and direct α check; variable horizons; valuation; chart weights; deterministic damage; risk budgets')

if __name__=='__main__':
    test_model();test_update()
