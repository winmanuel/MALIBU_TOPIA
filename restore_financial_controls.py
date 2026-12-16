"""MALIBU-TOPIA V1.8.1: restore optional financial controls without changing course risk.
Run from the existing dashboard directory: python restore_financial_controls.py . --check
Then omit --check to install. Only app.py is modified, with a backup.
"""
from pathlib import Path
import argparse
import ast
import datetime
import shutil

MARKER = '# MALIBU-TOPIA v1.8.1 financial scenario'
HELPERS = '''
# MALIBU-TOPIA v1.8.1 financial scenario
# Separate price-date scenario; do not modify interval probabilities or base-year risk.
def financial_scenario(c, base_risk):
    year = min(max(int(c.get('valuation_year', 50)), 0), int(c['years']))
    inflation = float(c.get('inflation', 0.)) / 100
    discount = float(c.get('discount', 0.)) / 100
    nominal = float(base_risk) * (1 + inflation)**year
    present = nominal / (1 + discount)**year
    return year, nominal, present

def show_financial_scenario(c, base_risk):
    year, nominal, present = financial_scenario(c, base_risk)
    with st.expander('Financial valuation scenario', expanded=True):
        st.caption(f'Illustrative assumption: the governing-event consequence is valued in year {year}. This is not a forecast of the event date or cumulative repair expenditure.')
        a,b,d = st.columns(3)
        a.metric('Base-date economic risk', money(base_risk))
        b.metric('Nominal value in assumed year', money(nominal))
        d.metric('Discounted illustrative value', money(present))
        st.caption(f'Inflation {c.get("inflation",0.):g}% · nominal discount {c.get("discount",0.):g}%. Main course risk, criteria and functional risk are unchanged.')
'''

def patch(s):
    if MARKER in s:
        return s
    if '# MALIBU-TOPIA v1.8 course-only revision' not in s:
        raise ValueError('Install the course-only V1.8 update first.')
    def rep(old, new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError('Expected exactly one matching app anchor: '+repr(old[:110]))
        s = s.replace(old, new, 1)
    rep('def stakeholder(prefix):', HELPERS+'\n\ndef stakeholder(prefix):')
    rep("        new['availability']=d.number_input('Required availability (%)',0.,100.,float(c['availability']),.0001,format='%.4f')", """        new['inflation']=a.number_input('Annual inflation (%)',0.,20.,float(c.get('inflation',0.)),.1,help='Used only in the separate financial scenario.')
        new['discount']=b.number_input('Annual nominal discount (%)',0.,20.,float(c.get('discount',0.)),.1,help='Used only in the separate financial scenario.')
        new['availability']=d.number_input('Required availability (%)',0.,100.,float(c['availability']),.0001,format='%.4f')
        new['valuation_year']=d.number_input('Assumed financial valuation year',0,150,min(int(c.get('valuation_year',50)),int(c['years'])),help='Illustrative price date; not an earthquake prediction. Capped at the submitted assessment horizon.')
        new['valuation_year']=min(new['valuation_year'],new['years'])""")
    rep("    st.caption('Course risks are undiscounted; the governing event time is not modelled.')", """    st.caption('Primary risks are undiscounted at base-date prices. Financial valuation is a separate scenario, not an event-timing model.')
    show_financial_scenario(c,float(pv[-1]))""")
    rep("        if st.form_submit_button('Evaluate treatment benefits',type='primary'):", """        priced=b.checkbox('Incremental mitigation cost is known',value=settings.get('priced',False))
        cost=d.number_input('Upfront incremental cost (€)',min_value=0.,value=float(settings.get('cost',0.)),step=1000.,help='Base-date euros; not a verified report cost.')
        if st.form_submit_button('Evaluate treatment benefits',type='primary'):""")
    rep("settings={'reduction':reduction,'priced':False,'cost':0.}","settings={'reduction':reduction,'priced':priced,'cost':cost}")
    rep("    st.caption('This difference is not a forecast of cumulative repair savings or net present benefit. Treatment performance remains an unverified engineering target.')", """    st.caption('This difference is not a forecast of cumulative repair savings or net present benefit. Treatment performance remains an unverified engineering target.')
    with st.expander('Illustrative financial treatment comparison', expanded=True):
        year, nominal, present = financial_scenario(c,benefit)
        st.caption(f'Both designs use the same assumed valuation year {year} and the stakeholder inflation and discount rates. Upfront cost is in base-date euros.')
        a,b,d=st.columns(3)
        a.metric('Nominal risk difference',money(nominal))
        b.metric('Discounted risk difference',money(present))
        if priced:
            d.metric('Difference less entered cost',money(present-cost))
        else:
            d.metric('Difference less entered cost','Unpriced')
        st.caption('Illustrative comparison only: not a lifetime investment appraisal or a verified benefit-cost assessment. Functional risk is not monetised.')""")
    s=s.replace('V1.8 • research prototype','V1.8.1 • research prototype')
    ast.parse(s)
    return s

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',nargs='?',default='.')
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    root=Path(args.project).resolve(); app=root/'app.py'
    if not app.is_file(): raise SystemExit('Cannot find '+str(app))
    old=app.read_text(encoding='utf-8-sig')
    try: new=patch(old)
    except (ValueError,SyntaxError) as e: raise SystemExit(str(e)+' — no changes made.')
    if new==old:
        print('Financial controls already installed. No changes.'); return
    if args.check:
        print('PASS: V1.8 anchors and Python syntax. Nothing changed.'); return
    backup=root/('app_before_financial_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'.py.bak')
    shutil.copy2(app,backup)
    app.write_text(new,encoding='utf-8')
    print('Updated:',app,'\nBackup:',backup,'\nRun the existing test_report_revision.py, then launch Streamlit.')

if __name__=='__main__': main()
