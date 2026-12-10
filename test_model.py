"""Final report Appendix A regression, all five hazard curves."""
import copy
import numpy as np
from model import BASE, simulate, hazard, HAZ
expected = {
    'P2.5': (1408.8711858001705,.0750559896386662,378.02969578151163,.020929317484287686),
    'P16': (2949.6872955357076,.15466890650936677,873.5740452652689,.0474703462429901),
    'Mean': (7026.280561754926,.3617442023897477,2335.5826665009963,.12427933430818594),
    'P84': (10450.689971735534,.5343247910652774,3648.6111787780496,.19243545032901116),
    'P97.5': (24116.451000793164,1.2232260968977389,8923.816586976656,.4657886921143481),
}
assert np.array_equal(HAZ.annual_rate.to_numpy(),[.0332,.0199,.0139,.0099,.0071,.005,.0021,.001,.0004,.0002])
for curve, values in expected.items():
    c=copy.deepcopy(BASE);c['curve']=curve
    for alpha,target in [(.7,values[:2]),(.4,values[2:])]:
        c['alpha']=alpha;r=simulate(c,200000)
        assert r['stable']==170741
        assert np.allclose(r['probabilities'].sum(axis=1),1)
        assert np.all(r['probabilities']>=-1e-12)
        assert np.isclose(r['cost_contrib'].sum(),r['economic'])
        assert np.isclose(r['day_contrib'].sum(),r['functional'])
        assert np.isclose(r['rates'].sum(),.0332)
        assert np.allclose([r['economic'],r['functional']],target,rtol=1e-9,atol=1e-12)
        print(curve,alpha,round(r['economic'],4),round(r['functional'],8))
print('PASS: all five curves; original and treated; Appendix A baseline assertions.')
