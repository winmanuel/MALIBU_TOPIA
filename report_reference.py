"""Frozen 100-year results from the revised computational annex.
These panels do not represent the user's current engineering configuration.
"""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
from model import COURSE, METHOD_NAMES
ROOT=Path(__file__).parent

def show_report_reference(st, method=COURSE):
    st.markdown('### Revised report — fixed numerical reference')
    st.caption('Tables 21, 22 and 24 and combined adverse treatment comparison. These are the saved 200,000-draw, 100-year report results, not a recalculation of the active inputs.')
    st.caption(METHOD_NAMES[method]+' · no financial escalation or discount')
    s=pd.read_csv(ROOT/'data/report_sensitivity_revised.csv')
    t=pd.read_csv(ROOT/'data/report_treatment_revised.csv')
    ec='economic_100'; fc='functional_100'
    for key,col,unit in [('Economic',ec,'€'),('Functional',fc,'days')]:
        base=s.iloc[0][col]
        v=s[~s.group.isin(['Baseline','Combined','Exposure'])].groupby('group')[col].agg(['min','max'])
        v['min']=v['min'].clip(upper=base);v['max']=v['max'].clip(lower=base)
        v=v.assign(span=v['max']-v['min']).sort_values('span')
        f=go.Figure()
        f.add_bar(y=v.index,x=base-v['min'],base=v['min'],orientation='h',name='Below baseline',marker_color='#367eb8')
        f.add_bar(y=v.index,x=v['max']-base,base=base,orientation='h',name='Above baseline',marker_color='#d99a42')
        f.add_vline(x=base,line_dash='dash',line_color='#555555')
        f.update_layout(title=f'{key} risk: report one-at-a-time sensitivity',xaxis_title=f'Expected loss over 100 years ({unit})',barmode='overlay',template='plotly_white',height=480)
        st.plotly_chart(f,use_container_width=True)
    tab=s[['case',ec,fc,'valid_pct','economic_tol','functional_tol']].copy()
    tab['Economic criterion used (%)']=100*tab[ec]/tab.economic_tol
    tab['Functional criterion used (%)']=100*tab[fc]/tab.functional_tol
    tab=tab.rename(columns={'case':'Case',ec:'Economic risk (€)',fc:'Functional risk (days)','valid_pct':'Stable (%)','economic_tol':'Economic criterion (€)','functional_tol':'Functional criterion (days)'})
    st.dataframe(tab,hide_index=True,use_container_width=True)
    st.download_button('Download fixed report sensitivity results',tab.to_csv(index=False),'report_sensitivity.csv',key='reference_sens_csv')
    g=pd.read_csv(ROOT/'data/report_gamma_spread_revised.csv').query("curve=='Mean'")
    # The saved Gamma file carries the primary course weighting only.
    st.markdown('**Gamma response-spread diagnostic (Table 22)**')
    st.dataframe(g.groupby('spread',as_index=False)[['Re','Rf']].sum().rename(columns={'spread':'CV multiplier','Re':'Economic risk (€)','Rf':'Functional risk (days)'}),hide_index=True)
    st.markdown('**Report treatment comparisons (Table 24 and adverse case)**')
    st.dataframe(t[['case',ec,fc,'valid_pct']].rename(columns={'case':'Case',ec:'Economic risk (€)',fc:'Functional risk (days)','valid_pct':'Stable (%)'}),hide_index=True,use_container_width=True)
    st.download_button('Download fixed report treatment results',t.to_csv(index=False),'report_treatment.csv',key='reference_treatment_csv')
