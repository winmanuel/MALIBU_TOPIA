"""V1.2 display and treatment helpers. Does not change the baseline model."""
import numpy as np
import plotly.graph_objects as go
from scipy.special import ndtr

D2_MEDIANS = [8., 12., 18., 30., 60.]
D1_MEDIANS = [6., 10., 16., 30., 60.]
TREATMENT_DEFAULT = 100*(1-0.4/0.7)

def scenario_chart(r):
    ids=[f'H{i+1}' for i in range(len(r['rates']))]
    rates=[float(v) for v in r['rates']]; pga=[float(v) for v in r['pga']]
    f=go.Figure(go.Bar(x=ids,y=rates,text=[f'{v:.5f}' for v in rates],textposition='outside',cliponaxis=False,marker=dict(color='#367eb8',line=dict(width=0)),customdata=pga,hovertemplate='%{x}<br>PGA: %{customdata:.3f} g<br>Annual rate: %{y:.6f} yr⁻¹<extra></extra>'))
    f.update_layout(title='Hazard scenarios — annual occurrence rates',template='plotly_white',height=420,margin=dict(l=70,r=25,t=65,b=80),font=dict(color='#17324a',size=13),showlegend=False)
    f.update_xaxes(type='category',categoryorder='array',categoryarray=ids,tickmode='array',tickvals=ids,ticktext=[f'{a}<br>{b:.3f} g' for a,b in zip(ids,pga)],title='Scenario / representative PGA')
    f.update_yaxes(type='linear',range=[0,max(rates)*1.28],title='Annual occurrence rate (yr⁻¹)',tickformat='.3f')
    return f

def budget_chart(label,value,limit,unit):
    value=float(value);limit=float(limit);excess=max(value-limit,0.);remaining=max(limit-value,0.);inside=min(value,limit)
    fmt=lambda x: f'€{x:,.0f}' if unit=='€' else f'{x:,.3f} d'
    if max(value,limit)==0:
        f=go.Figure(go.Pie(labels=['No risk and no allowance'],values=[1],hole=.76,marker_colors=['#dbe6ed'],textinfo='none',hoverinfo='skip',sort=False)); center='0 / 0'
    else:
        labels=['Allowance used','Allowance remaining','Risk above allowance']; vals=[inside,remaining,excess]; colors=['#16877e','#e1eaf0','#d15b52']; keep=[i for i,v in enumerate(vals) if v>0]
        f=go.Figure(go.Pie(labels=[labels[i] for i in keep],values=[vals[i] for i in keep],marker_colors=[colors[i] for i in keep],hole=.76,sort=False,direction='clockwise',rotation=90,textinfo='none',customdata=[fmt(vals[i]) for i in keep],hovertemplate='%{label}<br>%{customdata}<extra></extra>'))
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
    """Re-evaluate V3–V5 on the exact same conditional V2 sample, scaled uniformly."""
    if not 0<=reduction<=100: raise ValueError('EDP reduction must be in [0,100].')
    scale=1-reduction/100; med=np.asarray(rc['medians'][:5 if rc['ds5'] else 4]); costs=np.asarray(rc['costs'][:len(med)+1]); days=np.asarray(rc['days'][:len(med)+1]); beta=rc['beta']
    fr=[]
    for sample in r['edp']:
        d=np.asarray(sample)*scale
        z=np.log(np.maximum(d,1e-300)); fr.append([float(ndtr((z-np.log(m))/beta).mean()) for m in med])
    fr=np.asarray(fr); probs=np.column_stack([1-fr[:,0],fr[:,:-1]-fr[:,1:],fr[:,-1]])
    return dict(annual_e=float(np.dot(r['rates'],probs@costs)),annual_f=float(np.dot(r['rates'],probs@days)),fragility=fr,probabilities=probs,loss_e=probs@costs/rc['asset_cost'],loss_f=probs@days/77,scale=scale)
