import copy,json
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy.special import ndtr
from scipy.stats import gamma
import streamlit as st
from case_study import render_case_study
from model import BASE,HAZ,LEVELS,run,hazard,COURSE,METHOD_NAMES,interval_probs,valuation,functional_trend,risk_at,economic_allowance
from report_reference import show_report_reference
# MALIBU-TOPIA v1.8 course-only revision
from dashboard_tools import D1_MEDIANS,D2_MEDIANS,TREATMENT_DEFAULT,scenario_chart,budget_chart,wavelength_chart,treatment_response
st.set_page_config(page_title='MALIBU-TOPIA | DGRMS',page_icon='🚆',layout='wide')
st.markdown('''<style>
.block-container{padding-top:2rem;max-width:1450px}
[data-testid="stMetric"]{border:1px solid #d6e0e8;border-radius:16px;padding:18px;background:linear-gradient(145deg,#fff,#f1f8fa);box-shadow:0 3px 12px #17324a0b}
[data-testid="stSidebar"]{border-right:1px solid #d6e0e8}
@media (min-width: 850px){
  [data-testid="stSidebar"][aria-expanded="true"]{width:350px!important;min-width:350px!important;max-width:350px!important}
}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:1rem}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] button p,[data-testid="stSidebar"] [data-baseweb="select"]{font-size:1rem;line-height:1.45}
[data-testid="stSidebar"] h3{font-size:1.25rem;font-weight:700}
[data-testid="stSidebar"] [role="radiogroup"]{gap:.35rem}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:.25rem 0}
.sidebar-risk-card{border:1px solid #cadde3;border-radius:14px;background:#fff;padding:.85rem 1rem;margin:.5rem 0 .75rem;color:#17324a;box-shadow:0 2px 10px #17324a0a}
.sidebar-risk-title{font-size:.92rem;font-weight:650;color:#38556b}
.sidebar-risk-value{font-size:1.55rem;font-weight:750;line-height:1.3;letter-spacing:-.025em;font-variant-numeric:tabular-nums;margin:.18rem 0}
.sidebar-risk-limit{font-size:.91rem;line-height:1.4;color:#526b7a}
.sidebar-risk-status{font-size:.91rem;font-weight:650;margin-top:.5rem}
.sidebar-risk-track{height:8px;background:#e6edf1;border-radius:6px;overflow:hidden;margin:.6rem 0 .3rem}
.sidebar-risk-fill{height:100%;border-radius:6px}
.sidebar-risk-ratio{font-size:.83rem;color:#526b7a;font-variant-numeric:tabular-nums}
h1{letter-spacing:-.04em}
[data-testid="stPlotlyChart"]{border:1px solid #e4ecf1;border-radius:14px;padding:6px}
/* Sticky navigation in the main scroll area. Streamlit versions may wrap a
   keyed vertical block in a border wrapper; make that wrapper sticky instead
   of allowing it to limit the sticky block to its own height. */
.st-key-engineer_navigation,
[data-testid="stVerticalBlockBorderWrapper"]:has(> .st-key-engineer_navigation),
[data-testid="stElementContainer"]:has(> .st-key-engineer_navigation){
  position:sticky!important;top:3.5rem;z-index:90;overflow:visible!important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(> .st-key-engineer_navigation) > .st-key-engineer_navigation,
[data-testid="stElementContainer"]:has(> .st-key-engineer_navigation) > .st-key-engineer_navigation{position:relative!important;top:auto}
.st-key-engineer_navigation{
  background:#ffffff;border:1px solid #d6e0e8;border-radius:12px;
  padding:.65rem .8rem;box-shadow:0 5px 16px #17324a16;
}
.st-key-engineer_navigation [role="radiogroup"]{display:flex;flex-wrap:wrap;gap:.45rem;align-items:stretch}
.st-key-engineer_navigation [role="radiogroup"] > label{border:1px solid #d6e0e8;border-radius:10px;padding:.55rem .8rem;margin:0;background:#f7fafb;transition:background .15s ease,border-color .15s ease;cursor:pointer}
.st-key-engineer_navigation [role="radiogroup"] > label p{font-size:.95rem;line-height:1.3;font-weight:550;color:#17324a}
.st-key-engineer_navigation [role="radiogroup"] > label:hover{border-color:#16877e;background:#eef8f7}
.st-key-engineer_navigation [role="radiogroup"] > label:has(input:checked){background:#e2f4f1;border-color:#16877e;box-shadow:inset 0 -2px #16877e;color:#116b63}
@media(max-width:850px){.st-key-engineer_navigation{padding:.4rem}.st-key-engineer_navigation [role="radiogroup"] > label{padding:.35rem .5rem}.st-key-engineer_navigation [role="radiogroup"] > label p{font-size:.85rem}}
</style>''',unsafe_allow_html=True)
PALETTE=['#16877e','#367eb8','#9672be','#d99a42','#c55352']
PARAM_LABELS=dict(h_m='Overburden depth, h (m)',gamma_kN_m3='Rock unit weight, γ (kN/m³)',dip_deg='Fault dip, θ (°)',K0='Horizontal / vertical stress ratio, K₀ (–)',friction_deg='Fault friction angle, φ (°)',cohesion_MPa='Fault cohesion, c (MPa)',pore_MPa='Pore water pressure, u (MPa)',Vs_m_s='Shear-wave velocity, Vₛ (m/s)',Te_s='Equivalent seismic period, Tₑ (s)',eta_d='Seismic loading transfer, ηd (–)',eta_o='Seismic orientation transfer, ηo (–)',stiffness_MPa_m='Post-yield shear stiffness, kₛ (MPa/m)')
CURVES=[x for x in HAZ.columns if x not in ['return_years','annual_rate']]
CURVE_NAMES={'Mean':'Mean hazard','P2.5':'2.5th percentile','P16':'16th percentile','P84':'84th percentile','P97.5':'97.5th percentile'}
SCENARIOS=[f'H{i}' for i in range(1,11)]
ENGINE_SECTIONS=['Model configuration','Hazard','Mechanical response','Damage & fragility','Exposure & risk','Simulation accuracy & sensitivity','Stakeholder interaction']
WORKSPACES=['Case Study Description','Stakeholder','Engineer','Risk evaluation & treatment']

def select_engine_section(section):
    # Separate persistent navigation state from Streamlit's page-local widget key.
    st.session_state.engine_section=section
    st.session_state['_engine_nav']=section
    st.session_state['_sidebar_engine_nav']=section

def remember_engine_section():
    select_engine_section(st.session_state['_engine_nav'])

def remember_sidebar_section():
    select_engine_section(st.session_state['_sidebar_engine_nav'])


@st.cache_data(show_spinner=False,max_entries=3)
def cached(c,levels,tol,adaptive):
    return run(c,levels,tol,adaptive)
def fig(title,x,y,logx=False,logy=False):
    f=go.Figure(); f.update_layout(title=title,xaxis_title=x,yaxis_title=y,template='plotly_white',height=410,margin=dict(l=75,r=35,t=65,b=75),font=dict(family='Arial',size=13,color='#17324a'),paper_bgcolor='white',plot_bgcolor='white',legend=dict(orientation='h',y=-.25),hovermode='closest'); f.update_xaxes(type='log' if logx else 'linear'); f.update_yaxes(type='log' if logy else 'linear'); return f
def plot(f): st.plotly_chart(f,use_container_width=True,config={'toImageButtonOptions':{'format':'svg','scale':2}})
def line(f,x,y,name,color=None,**kw): f.add_trace(go.Scatter(x=x,y=y,name=name,mode='lines',line=dict(color=color,width=2.8),**kw))
def money(x): return f'€{x:,.0f}'
def check(c):
    if c['curve'] not in CURVES: raise ValueError('Select an available embedded hazard curve.')
    if c['domain']=='D1' and not 3<c['wavelength']<=25 or c['domain']=='D2' and not 25<c['wavelength']<=70: raise ValueError('Wavelength must be within selected domain.')
    if c['domain']=='D2' and not c.get('d2_confirmed'): raise ValueError('Confirm D2 response compatibility and custom medians before running.')
    if c['ds5'] and not c.get('ds5_confirmed'): raise ValueError('Confirm DS5 assumptions before enabling.')
    for key in ['costs','days']:
        a=np.array(c[key][:6 if c['ds5'] else 5]);
        if a[0]!=0 or np.any(np.diff(a)<0): raise ValueError('Consequences must start at zero and be nondecreasing.')
    if c['asset_cost']<=0 or c['project_cost']<=0: raise ValueError('Costs must be positive.')
    for k,v in c['parameters'].items():
        if len(v)!=3 or not 0<=v[0]<=v[1]<=v[2]: raise ValueError('Invalid distribution: '+k)
        if k in ['eta_d','eta_o'] and v[2]>1: raise ValueError('Transfer coefficients must be in [0,1].')
        if k=='stiffness_MPa_m' and v[0]<=0: raise ValueError('Stiffness must be positive.')
        if k in ['dip_deg','friction_deg'] and v[2]>=90: raise ValueError('Angles must be below 90 degrees.')
# Financial assumptions can be recomputed without mechanics.
def sidebar_risk_values(c,r):
    """Use exactly the current stakeholder valuation and latest completed PBD run."""
    _,_,pv,fd=valuation(c,r)
    return (float(pv[-1]),float(economic_allowance(c)),
            float(fd),float(365*c['years']*(1-c['availability']/100)))

def sidebar_risk_card(label,value,limit,unit):
    ratio=value/limit*100 if limit>0 else None
    within=value<=limit
    color='#11766b' if within else '#b13b3b'
    fmt=money if unit=='€' else lambda v:f'{v:,.3f} days'
    fill=min(100,max(0,ratio)) if ratio is not None else (100 if value>0 else 0)
    ratio_label=f'{ratio:,.2f}% of allowance used' if ratio is not None else ('Zero allowance · positive risk' if value>0 else 'Zero risk / zero allowance')
    # Keep a visible minimum marker for nonzero values without changing the displayed ratio.
    marker='min-width:2px;' if fill>0 else ''
    st.markdown(f'''<div class="sidebar-risk-card">
      <div class="sidebar-risk-title">{label}</div>
      <div class="sidebar-risk-value">{fmt(value)}</div>
      <div class="sidebar-risk-limit">Tolerable: {fmt(limit)}</div>
      <div class="sidebar-risk-track" aria-hidden="true"><div class="sidebar-risk-fill" style="width:{fill:.6f}%;background:{color};{marker}"></div></div>
      <div class="sidebar-risk-ratio">{ratio_label}</div>
      <div class="sidebar-risk-status" style="color:{color}">{'Within modelled criterion' if within else 'Exceeds modelled criterion'}</div>
    </div>''',unsafe_allow_html=True)

if st.session_state.get('hazard_schema') != 'v1.8-course':
    for key in ('config','result','history','run_config','sensitivity_results','treatment_settings','_risk_method'):
        st.session_state.pop(key,None)
    st.session_state.hazard_schema='v1.8-course'
if 'config' not in st.session_state: st.session_state.config=copy.deepcopy(BASE)
if 'result' not in st.session_state:
    with st.spinner('Calculating reference assessment (200,000 realisations)…'):
        st.session_state.result,st.session_state.history=cached(BASE,(200000,),1.,False)
    st.session_state.run_config=copy.deepcopy(BASE)
    st.session_state.audit=[]
c=st.session_state.config;r=st.session_state.result; h=st.session_state.history; rc=st.session_state.run_config
st.title('MALIBU-TOPIA')
st.caption('Dynamic Geotechnical Risk Management System  •  Godwin Emmanuel Bandawa  ')
st.warning('Research prototype, not an approved railway safety assessment. ')
if st.session_state.get('workspace') not in WORKSPACES:
    st.session_state.workspace='Case Study Description'
if st.session_state.get('engine_section') not in ENGINE_SECTIONS:
    st.session_state.engine_section=ENGINE_SECTIONS[0]
def restore_reference():
    st.session_state.config=copy.deepcopy(BASE)
    st.session_state.result,st.session_state.history=cached(BASE,(200000,),1.,False)
    st.session_state.run_config=copy.deepcopy(BASE)
    for key in ('loaded','treatment_settings','sensitivity_results','just_recalculated'):
        st.session_state.pop(key,None)
    select_engine_section(ENGINE_SECTIONS[0])
    st.session_state.engine_revision=st.session_state.get('engine_revision',0)+1

# MALIBU-TOPIA v1.8.3 stakeholder controls
# MALIBU-TOPIA v1.8.1 financial scenario
# Separate price-date scenario; do not modify interval probabilities or base-year risk.
def financial_scenario(c, base_risk):
    year = min(max(int(c.get('valuation_year', 50)), 0), int(c['years']))
    inflation = float(c.get('inflation', 0.)) / 100
    discount = float(c.get('discount', 0.)) / 100
    nominal = float(base_risk) * (1 + inflation)**year
    present = nominal / (1 + discount)**year
    return year, nominal, present

def show_financial_scenario(c, base_risk, limit):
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

with st.sidebar:
    st.markdown('### Navigation')
    view=st.radio('Workspace',WORKSPACES,key='workspace',label_visibility='collapsed')
    if view=='Engineer':
        if '_sidebar_engine_nav' not in st.session_state:
            st.session_state['_sidebar_engine_nav']=st.session_state.engine_section
        st.selectbox('Jump to engineering section',ENGINE_SECTIONS,key='_sidebar_engine_nav',on_change=remember_sidebar_section,help='Alternative navigation if the top menu is not pinned in your browser.')
    st.divider()
    st.markdown('### Hazard formulation')
    c['method']=COURSE
    st.caption('Course formulation — maximum-PGA interval probabilities (undiscounted).')
    st.markdown('### Risk & tolerability')
    st.caption(f'{CURVE_NAMES.get(rc["curve"],rc["curve"])} · {rc["domain"]} · {c["years"]} years · {r["n"]:,} draws')
    current_e,limit_e,current_f,limit_f=sidebar_risk_values(c,r)
    sidebar_risk_card('Economic risk (undiscounted)',current_e,limit_e,'€')
    fin_year, fin_nominal, fin_pv = financial_scenario(c,current_e)
    st.caption(f'Illustrative financial scenario (year {fin_year}): nominal {money(fin_nominal)} · discounted {money(fin_pv)}. Not the formal risk criterion.')
    sidebar_risk_card('Functional risk (expected downtime)',current_f,limit_f,'days')
    st.caption('Latest completed untreated assessment, evaluated against current stakeholder criteria. Mitigation comparisons remain in Risk evaluation & treatment.')
    st.divider()
    st.markdown('**Revised report benchmark**  \n100 years · 200,000 draws  \n'+('€6,548 · 0.335478 days'))
    st.caption('MPS19 node 7104 · embedded data · selectable hazard curves')
    st.button('Restore report configuration',on_click=restore_reference)
    st.download_button('Export current configuration',json.dumps(c,indent=2),'configuration.json','application/json')





def stakeholder(prefix):
    with st.form(prefix+'_criteria'):
        st.subheader('Risk criteria')
        a,b,d=st.columns(3)
        new=copy.deepcopy(c)
        new['project_cost']=a.number_input('Economic criterion valuation (€)',min_value=1.,value=float(c['project_cost']),step=10000.)
        current_total_pct = float(c['annual_acceptable_pct'])*int(c['years'])
        selected_total_pct = b.number_input('Tolerable loss over assessment period (%)', min_value=1, max_value=100, value=max(1,min(100,round(current_total_pct))), step=1, help='Whole percentage of criterion valuation for the full selected assessment horizon. Report default: 10% over 100 years (equivalent to 0.1% per year).',key=prefix+'_horizon_pct_v183')
        if not 1 <= current_total_pct <= 100 or abs(current_total_pct-round(current_total_pct)) > 1e-8:
            b.caption('Previous allowance is outside the whole-percentage range or fractional. The displayed value is a proposed rounded/bounded selection; it takes effect only after submission.')
        new['years']=d.number_input('Assessment horizon (years)',1,150,int(c['years']))
        new['inflation']=a.number_input('Annual inflation (%)',0.,20.,float(c.get('inflation',0.)),.1,help='Used only in the separate financial scenario.')
        new['discount']=b.number_input('Annual nominal discount (%)',0.,20.,float(c.get('discount',0.)),.1,help='Used only in the separate financial scenario.')
        new['availability']=d.number_input('Required availability (%)',0.,100.,float(c['availability']),.0001,format='%.4f')
        new['valuation_year']=d.number_input('Assumed financial valuation year',0,150,min(int(c.get('valuation_year',50)),int(c['years'])),help='Illustrative price date; not an earthquake prediction. Capped at the submitted assessment horizon.')
        new['valuation_year']=min(new['valuation_year'],new['years'])
        st.caption('The selected percentage applies to the whole assessment period; changing the horizon does not multiply the selected allowance again. Click Update risk evaluation to apply all fields.')
        if st.form_submit_button('Update risk evaluation',type='primary'):
            new['annual_acceptable_pct'] = float(selected_total_pct)/int(new['years'])
            st.session_state.config=new;st.session_state.audit.append({'action':'Stakeholder criteria / valuation update','configuration':copy.deepcopy(new)});st.rerun()
    t,nom,pv,fd=valuation(c,r); lim=economic_allowance(c); ft=365*c['years']*(1-c['availability']/100)
    st.subheader('Risk decision overview');st.caption(METHOD_NAMES[c['method']])
    st.caption(f'{CURVE_NAMES.get(rc["curve"],rc["curve"])} · {c["years"]} years · {r["n"]:,} Monte Carlo draws')
    a,b,d,e=st.columns(4);a.metric('Economic risk (base-date)',money(pv[-1]));b.metric('Economic risk allowance',money(lim));d.metric('Expected service interruption',f'{fd:.3f} days');e.metric('Downtime allowance',f'{ft:.3f} days')
    show_financial_scenario(c,float(pv[-1]),float(lim))
    left,right=st.columns(2)
    for box,label,value,limit,unit in [(left,'Economic risk',pv[-1],lim,'€'),(right,'Functional risk',fd,ft,'days')]:
        with box:
            if value<=limit: st.success(f'{label}: within modelled criterion')
            else: st.error(f'{label}: exceeds modelled criterion')
            plot(budget_chart(label+' budget',value,limit,unit))
            if value>limit: st.caption('Red segment = risk above allowance. The centre percentage uses the actual allowance, not the pie total.')
            st.caption(f'Expected: {money(value) if unit=="€" else f"{value:.3f} days"} · Allowance: {money(limit) if unit=="€" else f"{limit:.3f} days"}')
    st.caption(f"Full-period tolerance = {c['annual_acceptable_pct']*c['years']:g}% of criterion valuation (annual equivalent: {c['annual_acceptable_pct']:.4g}%). The criterion valuation can differ from V5 exposure. Downtime allowance is an expectation benchmark, not guaranteed availability.")
    st.caption('Primary risks are undiscounted at base-date prices. Financial valuation is a separate scenario, not an event-timing model.')
    st.subheader('Risk versus reference period')
    st.caption('The trend charts focus on the predicted losses rather than compressing them against a much larger tolerance. The separate comparison above shows the available risk budget.')
    a,b=st.columns(2)
    with a:
        f=fig('Economic risk versus reference period','Reference period (years)','Expected loss (€)');f.add_scatter(x=np.r_[0,t],y=np.r_[0,pv],name='Course risk',mode='lines',fill='tozeroy',fillcolor='rgba(22,135,126,.13)',line=dict(color='#16877e',width=3));
        if not np.allclose(nom,pv):line(f,np.r_[0,t],np.r_[0,nom],'Nominal','#d99a42')
        f.update_yaxes(rangemode='tozero',tickprefix='€');plot(f)
    with b:
        f=fig('Functional risk versus reference period','Reference period (years)','Expected downtime (days)');f.add_scatter(x=np.r_[0,t],y=np.r_[0,functional_trend(c,r,t)],name='Expected downtime',mode='lines',fill='tozeroy',fillcolor='rgba(54,126,184,.13)',line=dict(color='#367eb8',width=3));f.update_yaxes(rangemode='tozero');plot(f)
    st.caption('Model excludes direct shaking damage, human safety and other mechanisms outside fault-slip assessment.')
if view=='Case Study Description':
    render_case_study()
elif view=='Stakeholder':
    stakeholder('standalone')
elif view=='Engineer':
    st.markdown('### Engineering workspace')
    st.caption('The engineering menu stays at the top when scrolling. Submit model edits before switching sections.')
    if '_engine_nav' not in st.session_state:
        st.session_state['_engine_nav']=st.session_state.engine_section
    with st.container(key='engine_navigation'):
        section=st.radio('Engineering section',ENGINE_SECTIONS,horizontal=True,key='_engine_nav',on_change=remember_engine_section,label_visibility='collapsed')
    st.divider()
    st.caption(METHOD_NAMES[c['method']])
    st.caption(f'Active assessment: {CURVE_NAMES.get(rc["curve"],rc["curve"])} · {rc["domain"]} · {r["n"]:,} draws | {section}')
    if section==ENGINE_SECTIONS[0]:
        if st.session_state.pop('just_recalculated',False):
            st.success('PBD chain recalculated. Open Stakeholder interaction to test criteria, or Risk evaluation & treatment in the sidebar to compare mitigation.')
        nav_a,nav_b=st.columns(2)
        nav_a.button('Open stakeholder interaction →',on_click=select_engine_section,args=('Stakeholder interaction',),key='open_stakeholder')
        nav_b.button('Open risk treatment →',on_click=lambda: st.session_state.update(workspace='Risk evaluation & treatment'),key='open_treatment')
        domain_col,help_col=st.columns([3,1])
        revision=st.session_state.get('engine_revision',0)
        with domain_col:
            domain=st.selectbox('Track wavelength domain',['D1','D2'],index=['D1','D2'].index(c['domain']),key=f'domain_{revision}',help='D1: 3 < λ ≤ 25 m. D2: 25 < λ ≤ 70 m. Open the adjacent wavelength guide for a visual comparison.')
        with help_col:
            with st.popover('ⓘ Wavelength guide'):
                st.markdown('**D1 — short wavelength:** 3 < λ ≤ 25 m.  **D2 — longer wavelength:** 25 < λ ≤ 70 m.')
                plot(wavelength_chart())
                st.caption('Same 10 mm amplitude; different spatial wavelengths. Illustration only, not the fault deformation profile.')
        defaults=c['medians'] if domain==c['domain'] else (D2_MEDIANS if domain=='D2' else D1_MEDIANS)
        if domain=='D2':
            st.info('D2 starter representative EDP values at 300 km/h: 8, 12, 18 mm (AL, IL, IAL proxies); DS4/DS5 retain 30/60 mm assumed medians. Editable. EN 13848-5:2017 Table B.3 ranges: AL 8–12 mm, IL 10–14 mm; Table 4 IAL 18 mm. Not calibrated structural damage limits.')
        with st.form('eng'):

            new=copy.deepcopy(c); new['curve']=st.selectbox('Seismic hazard curve',CURVES,index=CURVES.index(c['curve']),format_func=lambda x:CURVE_NAMES.get(x,x)); st.subheader('Mechanical properties and seismic loading transfer'); st.caption('Triangular min / mode / max; equal bounds produce a fixed value. ηd and ηo govern seismic loading transfer; α governs displacement transfer.')
            edited=st.data_editor(pd.DataFrame([{'Parameter':PARAM_LABELS[k],'Min':v[0],'Mode':v[1],'Max':v[2]} for k,v in c['parameters'].items()]),disabled=['Parameter'],column_config={'Parameter':st.column_config.TextColumn('Physical parameter (unit)',width='large'),'Min':st.column_config.NumberColumn('Minimum'),'Mode':st.column_config.NumberColumn('Most likely'),'Max':st.column_config.NumberColumn('Maximum')},hide_index=True,use_container_width=True,key='params_'+str(hash(json.dumps(c,sort_keys=True))))
            new['parameters']={k:[float(row.Min),float(row.Mode),float(row.Max)] for k,row in zip(c['parameters'],edited.itertuples())}
            a,b,d=st.columns(3);new['alpha']=a.number_input('α displacement transfer',0.,1.,float(c['alpha']),.05);new['beta']=b.number_input('Damage log dispersion β',0.,2.,float(c['beta']),.05);new['seed']=d.number_input('Random seed',0,2**32-1,int(c['seed']))
            new['domain']=domain; new['wavelength']=b.number_input('Wavelength (m)',3.01 if domain=='D1' else 25.01,25. if domain=='D1' else 70.,float(c['wavelength'] if domain==c['domain'] else (15 if domain=='D1' else 45)),.5,key=f'wavelength_{domain}_{revision}');new['asset_cost']=d.number_input('Exposed asset value (€)',1.,value=float(c['asset_cost']))
            st.caption('D1: 3–25 m; D2: >25–70 m. D2 uses standard-informed representative EDP values pending confirmation of compatible EDP. The existing mechanical EDP is a D1 proxy.')
            new['d2_confirmed']=st.checkbox('I have verified D2 EDP compatibility and accept or have edited the proposed representative EDP values',value=c.get('d2_confirmed',False) if domain==c['domain'] else False,key=f'd2_confirm_{domain}_{revision}')
            new['ds5']=st.checkbox('Enable DS5 extension (otherwise original DS0–DS4)',value=c['ds5']);new['ds5_confirmed']=st.checkbox('I accept the entered DS5 assumptions as an exploratory scenario',value=c.get('ds5_confirmed',False))
            st.caption('DS5 starter values 60 mm, €4.5M and 180 days are illustrative, not report values.')
            table=pd.DataFrame({'DS':list(range(6)),'Median_mm':[0.]+list(defaults),'Cost_EUR':c['costs'],'Downtime_days':c['days']})
            dt=st.data_editor(table,disabled=['DS'],hide_index=True,use_container_width=True,key='damage_'+domain+'_'+str(revision)+'_'+str(hash(json.dumps(c,sort_keys=True))))
            new['medians']=dt.Median_mm.tolist()[1:];new['costs']=dt.Cost_EUR.tolist();new['days']=dt.Downtime_days.tolist()
            st.subheader('Simulation levels'); levels=st.multiselect('Select sample budgets',LEVELS,default=[200000],format_func=lambda n:f'{LEVELS.index(n)+1}: {n:,} draws'); adaptive=st.checkbox('Adaptive early stopping',True);tol=st.number_input('Relative tolerance / 95% MC half-width (%)',.1,20.,1.,.1)
            if st.form_submit_button('Recalculate complete PBD chain',type='primary'):
                try:
                    check(new)
                    if not levels: raise ValueError('Select at least one level.')
                    with st.spinner('Running selected Monte Carlo levels…'): rr,hh=cached(new,tuple(levels),tol,adaptive)
                    st.session_state.config=new;st.session_state.run_config=copy.deepcopy(new);st.session_state.result=rr;st.session_state.history=hh;st.session_state.just_recalculated=True;st.session_state.engine_revision=revision+1;st.session_state.audit.append({'action':'Engineering recalculation','configuration':copy.deepcopy(new),'economic':float(rr['economic']),'functional':float(rr['functional'])});st.rerun()
                except Exception as ex: st.error(str(ex))
    elif section==ENGINE_SECTIONS[1]:
        st.subheader('Hazard analysis — embedded MPS19 curves');st.info('Active assessment: '+CURVE_NAMES.get(rc['curve'],rc['curve']));st.caption('Select a curve in Model configuration and recalculate. The active curve is shown in bold. All five curves and annual exceedance rates are transcribed from final report Table 6 and Appendix A.')
        f=fig('Hazard curves','PGA (g)','Annual exceedance rate',True,True)
        for k,col in zip(CURVES,PALETTE):
            f.add_scatter(x=HAZ[k],y=HAZ.annual_rate,name=CURVE_NAMES.get(k,k),mode='lines+markers',line=dict(color=col,width=4 if k==rc['curve'] else 1.8,dash='solid' if k==rc['curve'] else 'dash'))
        plot(f);f=fig('Probability of at least one exceedance','PGA (g)',f'Probability in {c["years"]} years')
        for k in CURVES:line(f,HAZ[k],-np.expm1(-HAZ.annual_rate*c['years']),CURVE_NAMES.get(k,k))
        plot(f);plot(scenario_chart(r,c['years'],c['method']))
        hbin=interval_probs(r['rates'],c['years'])
        st.caption(f'Represented maximum-PGA probability: {hbin.sum():.4%}; probability below the first represented PGA (including no represented event): {1-hbin.sum():.4%}.')
        st.latex(r'H_k=e^{-T_L\lambda(a_{k+1})}-e^{-T_L\lambda(a_k)}')
        st.latex(r'R=\sum_k H_k V_k E')
        st.caption('Interval probabilities describe the maximum PGA in each bin over the reference period.')
        st.dataframe(pd.DataFrame({'Scenario':SCENARIOS,'PGA_g':r['pga'],'Annual_occurrence_rate':r['rates'],'Interval_probability':hbin}),hide_index=True)
    elif section==ENGINE_SECTIONS[2]:
        st.metric('Initially stable samples',f'{r["stable"]:,} / {r["n"]:,}');st.caption('All downstream results conditional on initial stability; rejected samples not assigned zero risk.')
        k=st.select_slider('Hazard scenario',options=list(range(1,11)),value=10)-1; x=r['edp'][k];pos=x[x>0]; st.metric('Zero deformation probability',f'{(x==0).mean():.2%}')
        f=fig('V2 — Response model: positive EDP probability density','Track deviation (mm)','Conditional density')
        if len(pos)>2 and np.std(pos)>0:
            f.add_histogram(x=pos,histnorm='probability density',nbinsx=50,name='Monte Carlo',marker_color='#367eb8');a,loc,scale=gamma.fit(pos,floc=0);xx=np.linspace(max(pos.min(),1e-8),np.quantile(pos,.995),300);line(f,xx,gamma.pdf(xx,a,loc=loc,scale=scale),'Gamma fit','#d99a42')
        plot(f);f=fig('V2 — Response model: representative EDP and percentile curves','PGA (g)','EDP (mm)')
        for q in [50,84,95,99]:line(f,r['pga'],[np.percentile(x,q) for x in r['edp']],f'P{q}')
        plot(f)
    elif section==ENGINE_SECTIONS[3]:
        m=np.array(rc['medians'][:5 if rc['ds5'] else 4]); xx=np.linspace(.001,max(m)*2,400); f=fig('V3 — Damage model: P(DS ≥ dsᵢ | EDP)','Track deviation (mm)','Probability of exceedance')
        for i,v in enumerate(m):line(f,xx,(xx>=v).astype(float) if rc['beta']==0 else ndtr(np.log(xx/v)/rc['beta']),f'DS{i+1}',PALETTE[i])
        plot(f);f=fig('V4 — Fragility curves: P(DS ≥ dsᵢ | IM)','PGA (g)','P(DS ≥ j | PGA)')
        for i in range(len(m)):line(f,r['pga'],r['fragility'][:,i],f'DS{i+1}',PALETTE[i])
        plot(f);f=fig('V4 — Damage state probability curves: P(DS = dsᵢ | IM)','PGA (g)','Probability')
        for i in range(len(m)+1):line(f,r['pga'],r['probabilities'][:,i],f'DS{i}',(['#8093a7']+PALETTE)[i])
        f.update_yaxes(range=[0,1.03],tickformat='.0%');plot(f)
        with st.expander('Damage state probability matrix'):
            st.dataframe(pd.DataFrame(r['probabilities'],columns=[f'DS{i}' for i in range(len(m)+1)]).assign(PGA_g=r['pga']),hide_index=True)
        wl=rc['wavelength'];x=np.linspace(0,150,1000);f=fig(f'{rc["domain"]} wavelength illustration — λ = {wl:g} m','Distance along track (m)','Illustrative deviation (mm)');line(f,x,10*np.sin(2*np.pi*x/wl),'10 mm sinusoid');plot(f)
    elif section==ENGINE_SECTIONS[4]:
        t,nom,pv,fd=valuation(c,r);a,b=st.columns(2);a.metric('Economic risk',money(pv[-1]));b.metric('Functional risk',f'{fd:.3f} days')
        f=fig('V5 — Vulnerability functions','PGA (g)','Expected degree of loss');line(f,r['pga'],r['loss_e'],'Economic','#367eb8');line(f,r['pga'],r['loss_f'],'Functional','#d99a42');plot(f)
        cost,days=risk_at(c,r)
        f=fig('Economic risk disaggregation','PGA (g)','Expected loss (€)');f.add_bar(x=r['pga'],y=cost,marker_color='#16877e');plot(f);f=fig('Functional risk disaggregation','PGA (g)','Expected downtime (days)');f.add_bar(x=r['pga'],y=days,marker_color='#367eb8');plot(f)
        out=pd.DataFrame({'PGA_g':r['pga'],'Annual_occurrence_rate':r['rates'],'Interval_probability':interval_probs(r['rates'],c['years']),'Economic_consequence_EUR':r['Ce'],'Functional_consequence_days':r['Cf'],'Economic_risk_EUR':cost,'Functional_risk_days':days,'Method':c['method'],'Years':c['years']});st.dataframe(out,hide_index=True);st.download_button('Download scenario risk CSV',out.to_csv(index=False),'risk.csv')
    elif section==ENGINE_SECTIONS[5]:
        st.subheader('Monte Carlo convergence and estimation precision');st.caption('Convergence history applies to '+METHOD_NAMES[rc.get('method',COURSE)]+f' at {rc["years"]} years. Recalculate to refresh for the active reference period.');st.dataframe(h.rename(columns={'n':'Realisations','stable':'Initially stable','economic':'Economic risk (€)','functional':'Functional risk (days)','e_se':'Economic MC standard error (€)','f_se':'Functional MC standard error (days)','change_pct':'Maximum risk change (%)','stop':'Early stop triggered'}),hide_index=True);st.caption('Sample budgets are separately regenerated with the same seed to preserve the original 200k sampling order; they are not nested. Early stop requires both risk changes and both 95% MC half-widths within tolerance, plus extreme-state fragility stability.')
        f=fig('Monte Carlo convergence','Draws','Economic risk (€)',True);f.add_scatter(x=h.n,y=h.economic,error_y=dict(type='data',array=1.96*h.e_se),mode='lines+markers');plot(f)
        f=fig('Functional convergence','Draws','Expected downtime (days)',True);f.add_scatter(x=h.n,y=h.functional,error_y=dict(type='data',array=1.96*h.f_se),mode='lines+markers');plot(f)
        st.divider();st.subheader('Sensitivity analysis — influence of engineering parameters');st.caption('One-at-a-time comparison using 50,000 draws per setting.');
        sensitivity_key=json.dumps({'engineering':rc,'method':c['method'],'years':c['years']},sort_keys=True)
        if st.button('Run parameter sensitivity analysis'):
            base=copy.deepcopy(rc); base['method']=c['method'];base['years']=c['years'];br,_=cached(base,(50000,),1.,False); rows=[]
            for k,lo,hi in [('alpha',.4,1.),('stiffness_MPa_m',.5,1.5),('friction_deg',.8,1.2)]:
                values=[]
                for v in [lo,hi]:
                    q=copy.deepcopy(base)
                    if k=='alpha':q[k]=v
                    else:q['parameters'][k]=[v*x for x in q['parameters'][k]]
                    z,_=cached(q,(50000,),1.,False);values.append(z['economic']-br['economic'])
                rows.append([PARAM_LABELS.get(k,'Displacement transfer, α'),*values])
            st.session_state.sensitivity_results={'key':sensitivity_key,'rows':rows}
        saved=st.session_state.get('sensitivity_results')
        if saved and saved['key']==sensitivity_key:
            rows=saved['rows']
            f=fig('Exploratory one-at-a-time sensitivity','Change in expected loss (€)','Parameter');f.update_yaxes(type='category');f.add_bar(y=[x[0] for x in rows],x=[x[1] for x in rows],orientation='h',name='Lower setting');f.add_bar(y=[x[0] for x in rows],x=[x[2] for x in rows],orientation='h',name='Upper setting');plot(f)

        with st.expander('Full revised report sensitivity and treatment benchmarks (100 years)'):
            show_report_reference(st,c['method'])

    elif section==ENGINE_SECTIONS[6]:
        st.caption('Interact with the latest completed engineering assessment without rerunning the mechanical model. Changes apply across both workspaces.')
        stakeholder('engineering')
elif view=='Risk evaluation & treatment':
    st.subheader('Risk evaluation and risk treatment');st.caption(METHOD_NAMES[c['method']])
    st.caption(f'Current untreated design: {CURVE_NAMES.get(rc["curve"],rc["curve"])} · {rc["domain"]} · {r["n"]:,} draws · α = {rc["alpha"]:.3f}. Treatment does not change hazard.')
    st.info('Treatment uses the latest completed assessment. Submit any engineering changes before evaluating mitigation.')
    a_nav,b_nav=st.columns(2)
    a_nav.button('← Engineering configuration',on_click=lambda: (select_engine_section('Model configuration'),st.session_state.update(workspace='Engineer')),key='treatment_back')
    b_nav.button('Stakeholder criteria →',on_click=lambda: st.session_state.update(workspace='Stakeholder'),key='treatment_criteria')
    settings=st.session_state.get('treatment_settings',{'reduction':TREATMENT_DEFAULT,'priced':False,'cost':0.})
    with st.form('treatment'):
        a,b,d=st.columns(3)
        reduction=a.number_input('Target EDP reduction at every PGA (%)',0.,100.,float(settings['reduction']),1.,format='%.4f',help='Scales every existing EDP realisation by 1 − reduction/100. Original target α 0.70 → 0.40 gives 42.8571%.')
        priced=b.checkbox('Incremental mitigation cost is known',value=settings.get('priced',False))
        cost=d.number_input('Upfront incremental cost (€)',min_value=0.,value=float(settings.get('cost',0.)),step=1000.,help='Base-date euros; not a verified report cost.')
        if st.form_submit_button('Evaluate treatment benefits',type='primary'):
            settings={'reduction':reduction,'priced':priced,'cost':cost};st.session_state.treatment_settings=settings
    reduction=settings['reduction']; cost=settings['cost']; priced=settings['priced']
    tr=treatment_response(r,rc,reduction)
    t,nom,pv,fd=valuation(c,r); _,tn,tpv,tfd=valuation(c,tr); e=float(pv[-1]); te=float(tpv[-1]); lim=economic_allowance(c); ft=365*c['years']*(1-c['availability']/100)
    benefit=e-te; saved_days=fd-tfd; epct=100*benefit/e if e else 0.; fpct=100*saved_days/fd if fd else 0.
    a,b,d,e_col=st.columns(4);a.metric('Target EDP reduction',f'{reduction:.2f}%');b.metric('Equivalent treated α',f'{rc["alpha"]*tr["scale"]:.3f}');d.metric('Modelled risk reduction (€)',money(benefit));e_col.metric('Avoided downtime',f'{saved_days:.3f} d')
    st.caption(f'{METHOD_NAMES[c["method"]]} · {c["years"]} years · economic risk reduction {epct:.1f}% · functional risk reduction {fpct:.1f}%.' + ' Undiscounted.')
    a,b=st.columns(2)
    for col,title,old,newval,limit,unit in [(a,'Economic risk',e,te,lim,'€'),(b,'Functional risk',fd,tfd,ft,'days')]:
        with col:
            f=fig(title+' — untreated vs treated','Design','Expected loss ('+unit+')');f.update_xaxes(type='category');f.add_bar(x=['Untreated','Treated'],y=[old,newval],text=[money(v) if unit=='€' else f'{v:.3f} d' for v in [old,newval]],textposition='outside',cliponaxis=False,marker_color=['#748da2','#16877e']);f.update_yaxes(range=[0,max(old,newval,1e-9)*1.3]);plot(f)
            plot(budget_chart(title+' · residual risk',newval,limit,unit))
            st.caption(f'Criterion: {money(limit) if unit=="€" else f"{limit:.3f} days"} · Untreated: {"within" if old<=limit else "exceeds"} · Treated: {"within" if newval<=limit else "exceeds"}')
    f=fig('V2 — Response model: treatment effect on EDP','PGA (g)','EDP (mm)')
    for quantile,col in [(95,'#367eb8'),(99,'#d99a42')]:
        q=[float(np.percentile(x,quantile)) for x in r['edp']];line(f,r['pga'],q,f'P{quantile} untreated',col);f.add_scatter(x=r['pga'],y=[x*tr['scale'] for x in q],name=f'P{quantile} treated',mode='lines',line=dict(color=col,dash='dash',width=3))
    plot(f)
    f=fig('V5 — Vulnerability functions: treatment effect','PGA (g)','Expected degree of loss')
    for key,label,col in [('loss_e','Economic','#16877e'),('loss_f','Functional','#367eb8')]:
        line(f,r['pga'],r[key],label+' untreated',col);f.add_scatter(x=r['pga'],y=tr[key],name=label+' treated',mode='lines',line=dict(color=col,dash='dash',width=3))
    plot(f)
    st.subheader('Modelled risk reduction')
    st.metric('Undiscounted economic risk reduction',money(benefit))
    st.caption('This difference is not a forecast of cumulative repair savings or net present benefit. Treatment performance remains an unverified engineering target.')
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
        st.caption('Illustrative comparison only: not a lifetime investment appraisal or a verified benefit-cost assessment. Functional risk is not monetised.')
