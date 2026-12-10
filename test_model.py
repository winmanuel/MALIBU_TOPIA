from model import BASE,simulate,hazard
import numpy as np
r=simulate(BASE,200000)
assert r['stable']==170741
assert np.allclose(r['probabilities'].sum(axis=1),1)
assert np.all(r['probabilities']>=-1e-12)
assert np.isclose(r['cost_contrib'].sum(),r['economic'])
assert np.isclose(r['day_contrib'].sum(),r['functional'])
assert abs(r['economic']/7030-1)<.02
assert abs(r['functional']/.362-1)<.02
print('PASS: stable count, probability mass, risk integration and approximate report reproduction')
print(f'Reconstructed risk: EUR {r["economic"]:.2f}; {r["functional"]:.6f} days; stable {r["stable"]}')
