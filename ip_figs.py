"""MALIBU-TOPIA: report figures and schematics (AI-assisted).
Run ip_calc.py first; then python ip_figs.py.
Redrawn data plots preserve the final numbers, not exact old styling.
"""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator
from scipy.special import ndtr
from scipy.stats import gamma
from PIL import Image
import fitz
import ip_calc as C

ROOT = Path(__file__).resolve().parent
SRC = ROOT/'sources'
FIG = ROOT/'outputs'/'figures'
FIG.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':11,'axes.spines.top':False,
    'axes.spines.right':False,'axes.grid':True,'grid.alpha':.22,
    'legend.frameon':False,'figure.dpi':150})
RED, GREY = '#7A0808','#555555'
HC = ['#7A9FB7','#326B8E',RED,'#CE9640','#6E343F']
DSC = ['#9AA5AE','#E7BF4F','#E8873A','#C8452C',RED]


def save(fig,name):
    fig.tight_layout()
    fig.savefig(FIG/(name+'.png'),dpi=300,bbox_inches='tight')
    plt.close(fig)


def source_figures():
    # Original educational geology records, not synthetic figures.
    for name in ['01_corridor_B.png','02_geological_section.png']:
        src = SRC/name
        if src.exists():
            Image.open(src).save(FIG/name)
        else:
            print('Source image not supplied:',src)


def mechanism():
    # Reconstructed schematic, not to scale. Response model only.
    fig,ax = plt.subplots(figsize=(10,4.2))
    ax.set(xlim=(0,12),ylim=(0,5),aspect='equal')
    ax.axis('off')
    ax.add_patch(Rectangle((.2,.3),11.6,4.4,fc='#e9e3d6',ec='none'))
    ax.plot([4.3,7.3],[.3,4.7],color='#9a5d43',lw=14,alpha=.5)
    ax.plot([4.3,7.3],[.3,4.7],color='#9a5d43',lw=1.5)
    ax.plot([.7,5.25,5.8,11.3],[2,2,2.38,2.38],lw=23,color=GREY)
    ax.plot([.7,5.25,5.8,11.3],[2,2,2.38,2.38],lw=15,color='white')
    ax.plot([.7,5.25,5.8,11.3],[1.94,1.94,2.32,2.32],lw=2,color=HC[1])
    ax.plot([.7,11.3],[1.94,1.94],ls='--',lw=1,color=GREY)
    ax.annotate('Vertical movement\n(track EDP proxy)',xy=(6.1,2.14),
        xytext=(8.5,1.05),arrowprops=dict(arrowstyle='->'),ha='center')
    ax.add_patch(FancyArrowPatch((5.5,2.9),(6.3,4.05),
        mutation_scale=18,arrowstyle='->',color=RED,lw=2))
    ax.text(6.6,3.8,r'Fault slip $D_f$',color=RED)
    ax.text(7.7,4.5,'Pre-existing non-seismogenic fault',ha='center')
    ax.text(2.0,2.75,'Railway tunnel',ha='center')
    x = np.linspace(.8,3.3,180)
    ax.plot(x,.8+.15*np.sin(20*x),color=HC[1],lw=2)
    ax.annotate('External seismic loading',xy=(2.8,.8),xytext=(2.5,.4),
        ha='center',color=HC[1])
    ax.set_title('Seismic-induced fault–tunnel interaction (schematic)')
    save(fig,'03_mechanism')


def hazard_figures():
    # Use EXCEEDANCE frequency, not individual bin occurrence rates.
    for probability in [False,True]:
        fig,ax = plt.subplots(figsize=(8,4.8))
        for (name,vals),color in zip(C.CURVES.items(),HC):
            a = np.asarray(vals); x = np.linspace(a[0],a[-1],300)
            loglam = PchipInterpolator(a,np.log(C.LAM))(x)
            scale = (a[-1]-a[-2])/np.log(2)
            tail = np.linspace(a[-1],a[-1]+scale,100)
            lam_tail = C.LAM[-1]*np.exp(-(tail-a[-1])/scale)
            trans = lambda v: -np.expm1(-C.TL*v) if probability else v
            ax.plot(x,trans(np.exp(loglam)),color=color,label=name,lw=2)
            ax.plot(a,trans(C.LAM),'o',color=color,ms=3)
            ax.plot(tail,trans(lam_tail),'--',color=color)
            ax.plot(tail[-1],trans(lam_tail[-1]),'x',color=color)
        ax.set(xlabel='Reference PGA, IM [g]',xlim=(0,1.3),
               title='Seismic hazard curves and assumed upper tails')
        if probability:
            ax.set(ylabel='Exceedance probability in 100 years [-]',ylim=(0,1))
        else:
            ax.set(ylabel='Annual exceedance frequency [1/year]',yscale='log')
        ax.legend(ncol=2)
        save(fig,'04_hazard_probability' if probability else '04_hazard_rate')
    fig,(a,b) = plt.subplots(1,2,figsize=(10,4))
    n = np.arange(1,11)
    a.bar(n,100*C.H,color=HC[1])
    a.set(title='Scenario interval probabilities',xlabel='Scenario',
          ylabel='100-year interval probability [%]')
    for (name,_),color in zip(C.CURVES.items(),HC):
        im,_ = C.hazard(name)
        b.plot(n,im,'o-',label=name,color=color)
    b.set(title='Representative intensities',xlabel='Scenario',ylabel='PGA [g]')
    b.legend(fontsize=8); a.set_xticks(n); b.set_xticks(n)
    save(fig,'05_hazard_scenarios')


def response_figures(r):
    im = r.PGA.to_numpy()
    fig,(a,b) = plt.subplots(1,2,figsize=(10,4.2),
                            gridspec_kw={'width_ratios':[2,1]})
    a.fill_between(im,0,r.p95,alpha=.12,color=RED,label='5th–95th percentile')
    a.plot(im,r['mean'],'o-',color=RED,label='Mean EDP')
    a.plot(im,r['median'],'s--',color=GREY,label='Median EDP')
    for i,row in enumerate(r.itertuples()):
        x = row.PGA
        y = np.linspace(.001,gamma.ppf(.995,row.shape,scale=row.scale),300)
        pdf = gamma.pdf(y,row.shape,scale=row.scale)
        dx = min(im[i]-im[max(i-1,0)] or im[1]-im[0],
                 im[min(i+1,9)]-im[i] or im[-1]-im[-2])
        a.fill_betweenx(y,x,x+.65*dx*pdf/pdf.max(),color=GREY,alpha=.34)
    a.set(title='Response and positive Gamma PDFs at representative PGA',
          xlabel='PGA [g]',ylabel='EDP [mm]')
    a.legend(fontsize=8)
    b.plot(im,r.p0,'o-',color=HC[1])
    b.set(title='Probability mass at zero',xlabel='PGA [g]',ylabel='P(EDP = 0)',
          ylim=(0,1))
    fig.text(.48,.005,'PDF widths individually scaled; positive responses only.',
             ha='center',fontsize=8)
    fig.subplots_adjust(bottom=.18)
    save(fig,'06_response_pdf')
    fig,ax = plt.subplots(figsize=(8,4.7))
    e = np.r_[0,np.geomspace(.001,150,500)]
    for row in r.itertuples():
        f = row.p0+(1-row.p0)*gamma.cdf(e,row.shape,scale=row.scale)
        line, = ax.plot(e,f,label=f'H{row.scenario}: {row.PGA:.4f} g')
        ax.plot([0,0],[0,row.p0],color=line.get_color(),lw=1.5)
    ax.set(title='Conditional mixed Gamma CDFs',xlabel='EDP [mm]',
           ylabel='P(EDP ≤ edp | im)',ylim=(0,1),xlim=(0,80))
    ax.legend(ncol=2,fontsize=8)
    save(fig,'07_response_cdf')
    fig,ax = plt.subplots(figsize=(7,4))
    s = C.sample()
    ax.hist(s['m'],bins=65,density=True,color=HC[1],edgecolor='white')
    ax.set(title='Initial shear resistance margin | stable samples',
           xlabel='Margin [MPa]',ylabel='Probability density [1/MPa]')
    save(fig,'supp_initial_stability')


def damage_figure():
    fig,(a,b) = plt.subplots(1,2,figsize=(9,3.8))
    a.plot(np.arange(1,5),C.MED,'s-',color=RED)
    a.set(title='Representative EDP values',ylabel='Median [mm]',
          xticks=np.arange(1,5),xticklabels=['DS1','DS2','DS3','DS4'])
    e = np.geomspace(.5,180,500)
    for i,t in enumerate(C.MED,1):
        b.semilogx(e,ndtr(np.log(e/t)/C.BETA),color=DSC[i],
                    label=f'DS{i}',lw=2)
    b.set(title='Lognormal damage functions',xlabel='EDP [mm]',
          ylabel='P(DS ≥ DS_i | edp)',ylim=(0,1.02))
    b.legend()
    save(fig,'08_damage_functions')


def dense_response(s):
    # Direct evaluation, no arbitrary smoothing of fragility.
    x = np.unique(np.r_[np.linspace(0,1.25,251),C.hazard()[0]])
    frames = []
    for alpha in [.7,.4]:
        f = np.array([C.fragility(C.response(im,s,alpha)[1]) for im in x])
        p = C.damage_probs(f)
        d = pd.DataFrame(dict(PGA=x,alpha=alpha,Ve=p@C.COST/C.E,
                              Vf=p@C.TIME/C.TREF))
        for i in range(4):
            d[f'F{i+1}'] = f[:,i]
        for i in range(5):
            d[f'DS{i}'] = p[:,i]
        frames.append(d)
    dense = pd.concat(frames,ignore_index=True)
    dense.to_csv(C.OUT/'dense_curves.csv',index=False)
    return dense


def vulnerability_figures(dense,base):
    d = dense[dense.alpha==.7]
    fig,ax = plt.subplots(figsize=(7.5,4.5))
    for i in range(1,5):
        ax.plot(d.PGA,d[f'F{i}'],color=DSC[i],label=f'DS{i}+',lw=2)
        ax.plot(base.PGA,base[f'F{i}'],'o',color=DSC[i],ms=3)
    ax.set(title='Empirical fragility curves',xlabel='PGA [g]',ylabel='F_i(im)')
    ax.legend(); save(fig,'09_fragility')
    fig,ax = plt.subplots(figsize=(7.5,4.5))
    for i in range(5):
        ax.plot(d.PGA,d[f'DS{i}'],color=DSC[i],label=f'DS{i}',lw=2)
    ax.set(title='Individual damage-state probabilities',xlabel='PGA [g]',
           ylabel='P(DS = DS_i | im)',ylim=(0,1))
    ax.legend(); save(fig,'10_damage_probabilities')
    fig,axes = plt.subplots(1,2,figsize=(9,3.8))
    for ax,key,title in zip(axes,['Ve','Vf'],['Economic','Functional']):
        ax.plot(d.PGA,d[key],color=RED,lw=2,label='V(im)')
        ax.plot(base.PGA,base[key],'o',color=RED,label='V_k',ms=4)
        ax.set(title=title+' vulnerability',xlabel='PGA [g]',ylabel='V [-]')
        ax.legend()
    save(fig,'11_vulnerability')
    fig,axes = plt.subplots(1,2,figsize=(10,4))
    for ax,key,unit,title in zip(axes,['Re','Rf'],['EUR','days'],
                                 ['Economic','Functional']):
        ax.bar(base.scenario,base[key],color=RED)
        ax.set(title=title+' risk contributions',xlabel='Scenario',
               ylabel=f'Expected loss in 100 years [{unit}]')
        ax.set_xticks(np.arange(1,11))
    save(fig,'12_risk_contributions')


def sensitivity_figures(d):
    for j,key,unit in [(13,'economic','EUR'),(14,'functional','days')]:
        col = key+'_100'; v = d.iloc[0][col]
        sub = d[~d.group.isin(['Baseline','Combined','Exposure'])]
        g = sub.groupby('group')[col].agg(['min','max'])
        g['min'] = np.minimum(g['min'],v); g['max'] = np.maximum(g['max'],v)
        g = g.assign(span=g['max']-g['min']).sort_values('span')
        fig,ax = plt.subplots(figsize=(8.5,5))
        y = np.arange(len(g))
        ax.barh(y,v-g['min'],left=g['min'],label='Below baseline',color=HC[1])
        ax.barh(y,g['max']-v,left=v,label='Above baseline',color=RED)
        ax.axvline(v,ls='--',color=GREY,label='Baseline')
        ax.set(yticks=y,yticklabels=g.index,title=key.capitalize()+' risk sensitivity',
               xlabel=f'Expected loss in 100 years [{unit}]')
        ax.legend(fontsize=8); save(fig,f'{j:02d}_{key}_tornado')
        sel = d.set_index('case').loc[['P2.5','P16','Baseline','P84','P97.5',
                     'Exposure = DS4 cost proxy','Combined adverse stress test']]
        fig,ax = plt.subplots(figsize=(8.5,4.5))
        vals = sel[key+'_util_pct']; bars = ax.barh(sel.index,vals,color=HC[1])
        ax.axvline(100,ls='--',color=RED,label='Tolerability limit')
        ax.bar_label(bars,fmt='%.2f%%',padding=3,fontsize=9)
        ax.set(title=key.capitalize()+' risk evaluation',
               xlabel='Case-specific tolerable risk utilised [%]',
               xlim=(0,max(110,vals.max()*1.25)))
        ax.legend(); save(fig,f'{j+2:02d}_{key}_evaluation')


def treatment_schematic():
    fig,axes = plt.subplots(2,1,figsize=(8,5))
    for ax,treated in zip(axes,[False,True]):
        ax.set(xlim=(0,10),ylim=(0,3)); ax.axis('off')
        ax.add_patch(Rectangle((0,0),10,3,fc='#e9e3d6',ec='none'))
        ax.plot([4.4,6.1],[0,3],color='#9a5d43',lw=7,alpha=.5)
        xs = np.array([.3,3.8,4.6,5.4,6.2,9.7])
        yy = np.array([1.3,1.3,1.35,1.5,1.65,1.65]) if treated else \
             np.array([1.3,1.3,1.3,1.9,1.9,1.9])
        ax.plot(xs,yy,lw=24,color=GREY,solid_capstyle='butt')
        ax.plot(xs,yy,lw=15,color='white',solid_capstyle='butt')
        ax.plot(xs,yy-.05,color=HC[1],lw=2)
        if treated:
            for x in [3.8,4.6,5.4,6.2]:
                y = np.interp(x,xs,yy)
                ax.plot([x,x],[y-.24,y+.24],color='#357b65',lw=3)
            ax.text(5,.4,'Flexible joints and adapted track support',ha='center')
        ax.set_title('Articulated lining (treated)' if treated else
                     'Continuous lining (original)')
    fig.suptitle('Deformation accommodation: schematic, not to scale')
    save(fig,'17_treatment_schematic')


def treatment_figures(dense,summary):
    fig,axes = plt.subplots(2,2,figsize=(9,6.5))
    for i,ax in enumerate(axes.flat,1):
        for alpha,style,label in [(.7,'-','Original'),(.4,'--','Treated')]:
            d = dense[dense.alpha==alpha]
            ax.plot(d.PGA,d[f'F{i}'],style,color=DSC[i],label=label,lw=2)
        ax.set(title=f'DS{i}+ fragility',xlabel='PGA [g]',ylabel='F_i(im)')
        ax.legend(fontsize=8)
    save(fig,'18_treatment_fragility')
    for j,key,unit,tol in [(19,'economic','EUR',450000),
                           (20,'functional','days',36.5)]:
        fig,ax = plt.subplots(figsize=(9,4.8))
        col = key+'_100'; labels = list(C.CURVES)+['Combined adverse']
        original = summary.iloc[[0,2,4,6,8,10]][col].to_numpy()
        treated = summary.iloc[[1,3,5,7,9,11]][col].to_numpy()
        x = np.arange(6)
        ax.bar(x-.19,original,.38,label='Original',color=GREY)
        ax.bar(x+.19,treated,.38,label='Treated',color=HC[1])
        ax.axhline(tol,ls='--',color=RED,label='Baseline tolerance')
        if key=='economic':
            ax.axhline(.1*C.COST[-1],ls=':',color=GREY,label='Alternative tolerance')
        ax.set(title=key.capitalize()+' risk treatment effectiveness',yscale='log',
               ylabel=f'Expected loss in 100 years [{unit}]',xticks=x,xticklabels=labels)
        ax.legend(fontsize=8); save(fig,f'{j:02d}_{key}_treatment')
    fig,axes = plt.subplots(1,2,figsize=(9,3.8))
    for ax,key,title in zip(axes,['Ve','Vf'],['Economic','Functional']):
        for alpha,style in [(.7,'-'),(.4,'--')]:
            d = dense[dense.alpha==alpha]
            ax.plot(d.PGA,d[key],style,label=f'alpha={alpha}',lw=2)
        ax.set(title=title+' vulnerability after treatment',xlabel='PGA [g]',
               ylabel='V [-]'); ax.legend()
    save(fig,'supp_treated_vulnerability')


def main():
    r = pd.read_csv(C.OUT/'response.csv').query("curve=='Mean'")
    base = pd.read_csv(C.OUT/'scenarios.csv').query("curve=='Mean' and alpha==0.7")
    source_figures(); mechanism(); hazard_figures(); response_figures(r)
    damage_figure()
    dense = dense_response(C.sample())
    vulnerability_figures(dense,base)
    sensitivity_figures(pd.read_csv(C.OUT/'sensitivity.csv'))
    treatment_schematic()
    treatment_figures(dense,pd.read_csv(C.OUT/'treatment.csv'))
    print('Figures saved in',FIG)


if __name__=='__main__':
    main()
