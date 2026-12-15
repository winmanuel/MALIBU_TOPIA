"""Check revised calculations against the earlier report consolidation."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'outputs'
REF = ROOT/'reference_results'


def compare(a,b,keys,cols):
    m = a.merge(b,on=keys,suffixes=('_new','_ref'),validate='one_to_one')
    assert len(m)==len(a)==len(b)
    for col in cols:
        x,y = m[col+'_new'],m[col+'_ref']
        assert np.allclose(x,y,rtol=1e-7,atol=1e-9),col
    err = max(abs(m[c+'_new']-m[c+'_ref']).max() for c in cols)
    print(f'{len(m)} rows checked; max absolute difference {err:.3g}')


def main():
    a = pd.read_csv(OUT/'scenarios.csv')
    b = pd.read_csv(REF/'fragility.csv')
    compare(a,b,['curve','alpha','scenario'],
        [f'F{i}' for i in range(1,5)]+[f'DS{i}' for i in range(5)])
    assert np.allclose(a.Re,a.interval_probability*a.Ce)
    assert np.allclose(a.Rf,a.interval_probability*a.Cf)
    assert np.allclose(a.groupby(['curve','alpha']).interval_probability.sum(),
                       -np.expm1(-100*.0332))
    cols = ['economic_100','functional_100','valid_pct',
            'repeated_economic_100','repeated_functional_100']
    for name in ['sensitivity.csv','treatment.csv']:
        print(name)
        compare(pd.read_csv(OUT/name),pd.read_csv(REF/name),['case'],cols)
    a = pd.read_csv(OUT/'equivalence.csv',index_col=0).iloc[:,0]
    b = pd.read_csv(REF/'equivalence.csv',index_col=0).iloc[:,0]
    assert np.allclose(a.loc[b.index],b,rtol=1e-7,atol=1e-9)
    g = pd.read_csv(OUT/'gamma_spread.csv').query("curve=='Mean'")
    g = g.groupby('spread')[['Re','Rf']].sum().reset_index()
    compare(g,pd.read_csv(REF/'gamma_spread.csv'),['spread'],['Re','Rf'])
    print('Interval weights, repeated-event comparison and equivalence checked.')
    print('PASS: agreement with revised consolidation, not physical validation.')


if __name__=='__main__':
    main()
