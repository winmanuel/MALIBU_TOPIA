import copy
import numpy as np
from model import BASE, simulate
from dashboard_tools import scenario_chart, budget_chart, treatment_response, TREATMENT_DEFAULT
r=simulate(BASE,200000)
assert r['stable']==170741
assert abs(r['economic']/7026.280561754926-1)<1e-8
zero=treatment_response(r,BASE,0)
t=treatment_response(r,BASE,TREATMENT_DEFAULT)
full=treatment_response(r,BASE,100)
cc=copy.deepcopy(BASE);cc['alpha']=.4;direct=simulate(cc,200000)
assert np.isclose(zero['annual_e'],r['annual_e']) and np.isclose(zero['annual_f'],r['annual_f'])
assert np.isclose(t['annual_e'],direct['annual_e']) and np.isclose(t['annual_f'],direct['annual_f'])
assert np.allclose(t['probabilities'].sum(axis=1),1) and np.all(t['probabilities']>=-1e-12)
assert full['annual_e']==0 and full['annual_f']==0
f=scenario_chart(r);assert f.layout.xaxis.type=='category' and len(f.data[0].x)==len(f.data[0].y)==10
for v,l in [(3,10),(15,10),(0,10),(3,0),(0,0)]:
    f=budget_chart('Test',v,l,'€');assert all(x>0 for x in f.data[0].values);assert np.isclose(sum(f.data[0].values),max(v,l) or 1)
print('PASS: baseline, treatment equivalence and endpoints, probability mass, categorical scenario chart and budget cases')
