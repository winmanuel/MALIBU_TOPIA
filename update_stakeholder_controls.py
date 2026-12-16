"""MALIBU-TOPIA V1.8.3: whole-horizon percentage and visible financial scenario.
Requires course-only V1.8 with the V1.8.1 financial-controls patch.
Works with or without the V1.8.2 criteria-reset patch.
Only app.py is edited. --check validates without writing.
"""
from pathlib import Path
import argparse
import ast
import datetime
import re
import shutil

MARKER = '# MALIBU-TOPIA v1.8.3 stakeholder controls'


def patch(s):
    if MARKER in s:
        return s
    if '# MALIBU-TOPIA v1.8 course-only revision' not in s or '# MALIBU-TOPIA v1.8.1 financial scenario' not in s:
        raise ValueError('Requires V1.8 course-only dashboard and restore_financial_controls.py.')
    ast.parse(s)
    def rep(old, new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError('Expected exactly one app anchor: '+repr(old[:110]))
        s = s.replace(old, new, 1)

    # Keep the existing allowance function, which uses annual_acceptable_pct.
    # The form converts the selected full-horizon percentage on submission.
    start = s.index('def stakeholder(prefix):\n')
    end = s.index("if view=='Stakeholder':", start)
    block = s[start:end]
    lines = block.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.lstrip().startswith("new['annual_acceptable_pct']=") and '.number_input(' in line]
    if len(matches) != 1:
        raise ValueError('Cannot identify the annual percentage widget.')
    i = matches[0]
    old_line = lines[i]
    indent = old_line[:len(old_line)-len(old_line.lstrip())]
    key = ",key=f'{prefix}_horizon_pct_{criteria_revision}'" if 'criteria_revision' in block else ",key=prefix+'_horizon_pct_v183'"
    lines[i] = indent + "current_total_pct = float(c['annual_acceptable_pct'])*int(c['years'])\n" + indent + "selected_total_pct = b.number_input('Tolerable loss over assessment period (%)', min_value=1, max_value=100, value=max(1,min(100,round(current_total_pct))), step=1, help='Whole percentage of criterion valuation for the full selected assessment horizon. Report default: 10% over 100 years (equivalent to 0.1% per year).'" + key + ")\n" + indent + "if not 1 <= current_total_pct <= 100 or abs(current_total_pct-round(current_total_pct)) > 1e-8:\n" + indent + "    b.caption('Previous allowance is outside the whole-percentage range or fractional. The displayed value is a proposed rounded/bounded selection; it takes effect only after submission.')\n"
    block = ''.join(lines)
    submit = "        if st.form_submit_button('Update risk evaluation',type='primary'):\n"
    if block.count(submit) != 1:
        raise ValueError('Cannot identify stakeholder submit handler.')
    block = block.replace(submit, "        st.caption('The selected percentage applies to the whole assessment period; changing the horizon does not multiply the selected allowance again. Click Update risk evaluation to apply all fields.')\n" + submit + "            new['annual_acceptable_pct'] = float(selected_total_pct)/int(new['years'])\n", 1)
    old = "    st.caption('Economic criterion = annual allowable fraction × criterion valuation × reference period. Criterion valuation can differ from the exposed asset value used in V5. Downtime criterion is an expectation benchmark, not guaranteed availability.')"
    if block.count(old)!=1:
        raise ValueError('Cannot identify existing criterion explanation.')
    block = block.replace(old, "    st.caption(f\"Full-period tolerance = {c['annual_acceptable_pct']*c['years']:g}% of criterion valuation (annual equivalent: {c['annual_acceptable_pct']:.4g}%). The criterion valuation can differ from V5 exposure. Downtime allowance is an expectation benchmark, not guaranteed availability.\")")
    # Relocate the already installed financial display above the charts.
    if block.count('    show_financial_scenario(c,float(pv[-1]))\n')!=1:
        raise ValueError('Cannot identify financial display call.')
    block = block.replace('    show_financial_scenario(c,float(pv[-1]))\n','')
    anchor = '    left,right=st.columns(2)\n'
    if block.count(anchor)!=1:
        raise ValueError('Cannot identify risk overview chart anchor.')
    block = block.replace(anchor, '    show_financial_scenario(c,float(pv[-1]),float(lim))\n'+anchor, 1)
    block = block.replace("a.metric('Economic risk',money(pv[-1]))", "a.metric('Economic risk (base-date)',money(pv[-1]))")
    s = s[:start]+block+s[end:]

    # Show nominal and discounted values without an expander or hidden lower panel.
    start = s.index('def show_financial_scenario(c, base_risk):\n')
    end = s.index('\n\n', start)
    # Existing function has no blank lines inside it. Verify the exact span.
    if 'a.metric' not in s[start:end] or 'present' not in s[start:end]:
        raise ValueError('Unexpected financial display structure.')
    s = s[:start]+'''def show_financial_scenario(c, base_risk, limit):
    year, nominal, present = financial_scenario(c, base_risk)
    st.markdown('#### Inflation and discount-adjusted economic risk (illustrative)')
    st.caption(f'Assumed consequence valuation in year {year}; inflation {c.get("inflation",0.):g}% and nominal discount {c.get("discount",0.):g}%.')
    a,b,d = st.columns(3)
    a.metric('Inflation-adjusted risk (nominal)', money(nominal), delta=f'{(nominal/base_risk-1)*100:+.2f}% vs base-date' if base_risk else None, delta_color='off')
    b.metric('Discounted illustrative risk (PV)', money(present), delta=f'{(present/base_risk-1)*100:+.2f}% vs base-date' if base_risk else None, delta_color='off')
    d.metric('Illustrative PV / base-date allowance', f'{100*present/limit:.2f}%' if limit else 'No allowance')
    if present <= limit:
        st.caption('Illustrative discounted value is within the base-date allowance.')
    else:
        st.caption('Illustrative discounted value exceeds the base-date allowance.')
    st.caption('These financial values respond to the submitted inflation, discount and valuation year. They assume the governing-event consequence is valued in the selected year. The primary course risk, its formal tolerability decision and functional risk are unchanged.')
''' + s[end:]
    # Make the financial effect visible in sidebar too, but do not replace formal risk card.
    anchor = "    sidebar_risk_card('Economic risk (undiscounted)',current_e,limit_e,'€')\n"
    if anchor not in s:
        raise ValueError('Cannot identify sidebar risk card.')
    rep(anchor, anchor+"    fin_year, fin_nominal, fin_pv = financial_scenario(c,current_e)\n    st.caption(f'Illustrative financial scenario (year {fin_year}): nominal {money(fin_nominal)} · discounted {money(fin_pv)}. Not the formal risk criterion.')\n")
    # Financial helper must be defined before the sidebar executes; relocate both helpers.
    start = s.index('# MALIBU-TOPIA v1.8.1 financial scenario\n')
    helper_end = s.index('\n\n', s.index("    st.caption('These financial values",start))
    helper = s[start:helper_end].rstrip()+'\n\n'
    s = s[:start]+s[helper_end:]
    rep('with st.sidebar:\n',MARKER+'\n'+helper+'with st.sidebar:\n')
    s = re.sub(r'V1\.8(?:\.[12])? • research prototype','V1.8.3 • research prototype',s)
    ast.parse(s)
    return s


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',nargs='?',default='.')
    p.add_argument('--check',action='store_true')
    a=p.parse_args(); app=Path(a.project).resolve()/'app.py'
    if not app.is_file(): raise SystemExit('Cannot find '+str(app))
    old=app.read_text(encoding='utf-8-sig')
    try: new=patch(old)
    except (ValueError,SyntaxError) as e: raise SystemExit(str(e)+' — no changes made.')
    if new==old:
        print('V1.8.3 already installed. No changes.'); return
    if a.check:
        print('PASS: expected anchors and Python syntax. Nothing changed.'); return
    backup=app.parent/('app_before_stakeholder_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.py.bak')
    shutil.copy2(app,backup)
    app.write_text(new,encoding='utf-8')
    print('Updated:',app,'\nBackup:',backup,'\nRestart Streamlit. Restore report criteria for the 10% default, and click Update risk evaluation after changing financial assumptions.')

if __name__=='__main__': main()
