"""Only saved fields and CSV data. No interpolation of particle trajectories."""
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter
from shapes import boundary
from verify import D,read,shape,finalists,values
ink='#172c38'
blue='#006ca8'
red='#bc4826'
plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':ink,
                     'xtick.color':ink,'ytick.color':ink,'font.size':11})
def snapshot(ax,u):
    with np.load(D/'replays'/f'gate_0.5_{u}.npz') as z:
        j=np.where(z['ms']==240)[0][0]
        a=z['particles'][slice(*z['offsets'][j:j+2])]
        x,y=boundary(z['parameters'])
    ax.fill(np.r_[x,-28],np.r_[y,16],color='#c7d0cf')
    ax.plot(x,y,color=ink,lw=1.3)
    ax.scatter(*a[:,:2].T,s=22,color=blue,lw=0)
    ax.axhline(10,color=red,lw=1,ls='--')
    ax.text(-9.7,9.3,'10 мм',color=red)
    ax.set(xlim=(-10,20),ylim=(13,-5),aspect='equal')
    ax.axis('off')
    ax.set_title(f'Classic teapot    /    {u:.2f} м/с    /    15°',loc='left',size=13,weight='bold')
def plot():
    rows=read('runs')
    profiles={p['profile']:p for p in read('profiles')}
    ids=finalists(rows)
    test=[r for r in rows if r['condition'].startswith('V')]
    fig,axes=plt.subplots(2,2,figsize=(11.6,8.5))
    fig.subplots_adjust(left=.075,bottom=.092,top=.855,right=.97,wspace=.25,hspace=.41)
    fig.text(.073,.952,'Вода у стенки и свободная струя',fontsize=20,weight='bold')
    fig.text(.075,.915,'Базовый носик на 240 мс. Каждая точка в верхнем ряду — частица воды.',fontsize=11)
    for ax,u in zip(axes[0],[.14,.8]):snapshot(ax,u)
    ax,bx=axes[1]
    ax.set_title('Доля у стенки в 120 новых парах',loc='left',size=13,weight='bold',pad=13)
    bx.set_title('Профили финалистов',loc='left',size=13,weight='bold',pad=13)
    for k,color,marker,lab in zip(ids,[blue,red],['o','x'],['эталон','кандидат']):
        rr=[r for r in test if r['profile']==k]
        ax.scatter([float(r['speed_m_s']) for r in rr],values(test,k),
                   s=23,marker=marker,color=color,alpha=.7,label=k+'  '+lab)
        x,y=boundary(shape(profiles[k]))
        bx.plot(x,y,color=color,lw=2,label=k)
    ax.set(xlabel='Скорость на входе, м/с',ylim=(-.06,1.06),xlim=(.115,.825))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc='center right',frameon=False)
    bx.set(xlabel='x, мм',ylabel='Глубина, мм',xlim=(-6,9),ylim=(11,-1),aspect='equal')
    bx.axhline(10,color=ink,lw=1,ls='--')
    bx.legend(frameon=False,loc='center left')
    for a in [ax,bx]:
        a.set_axisbelow(True)
        a.grid(color='#e1e6e9')
        a.spines[['top','right']].set_visible(False)
    fig.savefig(D/'summary.png',dpi=150)
if __name__=='__main__':plot()

