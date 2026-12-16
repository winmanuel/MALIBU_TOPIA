"""Dashboard presentation and treatment helpers; report-compatible weighting."""
import numpy as np
import plotly.graph_objects as go
from model import COURSE, interval_probs, fragility_samples, damage_probs, scenario_consequences, risk_at

D2_MEDIANS = [8., 12., 18., 30., 60.]
D1_MEDIANS = [6., 10., 16., 30., 60.]
TREATMENT_DEFAULT = 100*(1-0.4/0.7)

def scenario_chart(r,years=None,method=None):
    years=r.get('years',100) if years is None else years
    if method not in (None,COURSE): raise ValueError('Only course formulation supported.')
    rates=np.asarray(r['rates']); pga=np.asarray(r['pga']); h=interval_probs(rates,years)
    ids=[f'H{i+1}' for i in range(len(rates))]
    values=h
    title='Hazard scenarios — interval probabilities'
    ylabel=f'Interval probability in {years} years'
    f=go.Figure(go.Bar(x=ids,y=values.tolist(),text=[f'{v:.2%}' for v in values],textposition='outside',cliponaxis=False,marker=dict(color='#367eb8',line=dict(width=0)),customdata=np.column_stack([pga,rates,h]).tolist(),hovertemplate='%{x}<br>PGA: %{customdata[0]:.3f} g<br>Annual occurrence rate: %{customdata[1]:.6f} yr⁻¹<br>Interval probability: %{customdata[2]:.2%}<extra></extra>'))
    f.update_layout(title=title,template='plotly_white',height=420,margin=dict(l=70,r=25,t=65,b=80),font=dict(color='#17324a',size=13),showlegend=False)
    f.update_xaxes(type='category',categoryorder='array',categoryarray=ids,tickmode='array',tickvals=ids,ticktext=[f'{a}<br>{b:.3f} g' for a,b in zip(ids,pga)],title='Scenario / representative PGA')
    f.update_yaxes(type='linear',range=[0,max(values.max()*1.28,1e-9)],title=ylabel,tickformat='.1%')
    return f

def budget_chart(label,value,limit,unit):
    value=float(value);limit=float(limit);excess=max(value-limit,0.);remaining=max(limit-value,0.);inside=min(value,limit)
    fmt=lambda x: f'€{x:,.0f}' if unit=='€' else f'{x:,.3f} d'
    if max(value,limit)==0:
        f=go.Figure(go.Pie(labels=['No risk and no allowance'],values=[1],hole=.76,marker_colors=['#dbe6ed'],textinfo='none',hoverinfo='skip',sort=False)); center='0 / 0'
    else:
        labels=['Allowance used','Allowance remaining','Risk above allowance']; vals=[inside,remaining,excess]; colors=['#16877e','#e1eaf0','#d15b52']; keep=[i for i,v in enumerate(vals) if v>0]
        f=go.Figure(go.Pie(labels=[labels[i] for i in keep],values=[vals[i] for i in keep],hole=.76,sort=False,direction='clockwise',rotation=90,textinfo='none',customdata=[fmt(vals[i]) for i in keep],hovertemplate='%{label}<br>%{customdata}<extra></extra>'))
        center=f'{100*value/limit:.2f}%' if limit else 'No allowance'
    f.update_layout(title=dict(text=label,x=.5),annotations=[dict(text=f'<b>{center}</b><br><span style="font-size:11px">of allowance</span>',x=.5,y=.5,showarrow=False,font=dict(size=21,color='#17324a'))],height=295,template='plotly_white',margin=dict(l=8,r=8,t=48,b=15),legend=dict(orientation='h',x=.5,xanchor='center',y=-.06),font=dict(color='#17324a',size=12))
    return f

def wavelength_chart():
    x=np.linspace(0,90,361).tolist(); f=go.Figure()
    for wl,label,col in [(15,'D1 · λ = 15 m','#367eb8'),(45,'D2 · λ = 45 m','#d99a42')]:
        f.add_scatter(x=x,y=(10*np.sin(2*np.pi*np.array(x)/wl)).tolist(),mode='lines',name=label,line=dict(color=col,width=3),hovertemplate='Distance %{x:.1f} m<br>Deviation %{y:.1f} mm<extra>%{fullData.name}</extra>')
    f.update_layout(template='plotly_white',height=280,margin=dict(l=45,r=12,t=10,b=60),xaxis_title='Distance along track (m)',yaxis_title='Deviation (mm)',legend=dict(orientation='h',y=-.28))
    return f

def treatment_response(r,rc,reduction):
    """Scale the same V2 realisations, recalculate V3–V5, retain consequences per bin."""
    if not 0<=reduction<=100: raise ValueError('EDP reduction must be in [0,100].')
    scale=1-reduction/100; med=np.asarray(rc['medians'][:5 if rc['ds5'] else 4]); beta=rc['beta']
    fr=np.array([fragility_samples(np.asarray(s)*scale,med,beta).mean(axis=0) for s in r['edp']]); probs=damage_probs(fr)
    ce,cf=scenario_consequences(rc,probs)
    tr=dict(rates=r['rates'],pga=r['pga'],Ce=ce,Cf=cf,fragility=fr,probabilities=probs,loss_e=ce/rc['asset_cost'],loss_f=cf/77,scale=scale)
    re,rf=risk_at(rc,tr);tr.update(economic=float(re.sum()),functional=float(rf.sum()),cost_contrib=re,day_contrib=rf)
    return tr
