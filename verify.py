"""Audit the archived dataset without loading the solver or rebuilding it."""
import os,random,json,csv
from pathlib import Path
from statistics import median,mean
import numpy as np
from design import (grid,validation,finalists,selected,rank,pairs,shape,
                    generate,SEED,TEST,SPEEDS,TILTS,valid)

D=Path(os.environ.get('TEAPOT_DATA','data'))
def read(name):
    with (D/(name+'.csv')).open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))

def check_counts(r):
    a=np.array([list(map(int,r[k+'_bins'].split())) for k in ('free','attached')]).T
    assert a.shape==(80,2) and a.min()>=0
    free,wet=map(int,a[40:].sum(axis=0))
    assert (wet,free)==(int(r['attached']),int(r['free']))
    assert wet/(wet+free)==float(r['fraction'])
    assert int(r['event'])==int(20*wet>wet+free)
    assert 0<float(r['seconds'])<1e5
    return a

def check_frames(name,r,p):
    with np.load(D/'replays'/(name+'.npz'),allow_pickle=False) as z:
        assert np.array_equal(z['ms'],np.arange(0,321,4))
        assert np.array_equal(z['counts'],check_counts(r))
        assert np.array_equal(z['parameters'],shape(p))
        assert z['spacing']==float(r['spacing_mm'])
        assert z['speed']==float(r['speed_m_s']) and z['tilt']==float(r['tilt_deg'])
        off,a=z['offsets'],z['particles']
        assert off.shape==(82,) and off[0]==0 and off[-1]==len(a) and min(np.diff(off))>0
        assert np.isfinite(a).all() and a.shape[1]==4

def values(rr,p):
    return [float(r['fraction']) for r in rr if r['profile']==p]

def report():
    if not __debug__:raise SystemExit('Run without -O')
    cfg=json.loads((D/'setup.json').read_text())
    print('Setup',cfg)
    assert (SEED,TEST,SPEEDS,TILTS)==tuple(cfg[k] for k in ['seed','validation_seed','speeds_m_s','tilt_deg'])
    for d,dt in zip(cfg['spacing_mm'],cfg['dt_ms']):
        a=np.load(D/f'drop{d}.npy')
        angle=2*np.degrees(np.arctan((d/2-a[:,1].min())/(d/2+abs(a[:,0]).max())))
        assert abs(angle-57)<5
        print('Drop',d,float(angle),'steps',round(320/dt))
    profiles={p['profile']:p for p in read('profiles')}
    rows=read('runs')
    gate=read('gate')
    transition=read('transition')
    refined=read('refined')
    assert len(profiles)==len(read('profiles'))==54 and len(rows)==888
    assert (len(gate),len(transition),len(refined))==(6,8,24)
    assert {(float(r['spacing_mm']),float(r['speed_m_s'])) for r in gate}=={(d,u) for d in [.5,.375] for u in [.14,.56,.8]}
    for r in gate+transition:
        assert float(r['tilt_deg'])==15 and r['profile']=='R1'
        print('Baseline',r['spacing_mm'],r['speed_m_s'],r['fraction'],r['attached'],r['free'])
        if float(r['speed_m_s'])==.14:assert float(r['fraction'])>.5
        if float(r['speed_m_s'])==.8:assert float(r['fraction'])<.01
    for r in gate:check_frames(r['condition'],r,profiles['R1'])
    screen=[r for r in rows if r['condition'].startswith('S')]
    test=[r for r in rows if r['condition'].startswith('V')]
    assert len(screen)==648 and len(test)==240
    def cases(rr,ids,cond,d):
        assert sorted((r['profile'],r['condition'],float(r['speed_m_s']),float(r['tilt_deg']),float(r['spacing_mm'])) for r in rr)==sorted((pid,c,u,b,d) for pid in ids for c,u,b in cond)
    assert {(float(r['speed_m_s']),float(r['spacing_mm'])) for r in transition}=={(u,d) for u in [.60,.62,.64,.66] for d in [.5,.375]}
    cases(screen,profiles,grid,.5)
    ref,gen=finalists(screen)
    cases(test,[ref,gen],validation(),.5)
    cases(refined,[ref,gen],grid,.375)
    for r in rows+gate+transition+refined:check_counts(r)
    rng=random.Random(SEED)
    genp={}
    for i in range(3):
        leaders=rank([r for r in screen if r['profile'] in genp])[:3]
        generate(genp,i,leaders,rng)
        print('Stage',i,'parents',leaders,'total',len(genp))
    for k,p in genp.items():
        assert {key:str(v) for key,v in p.items()}==profiles[k] and valid(shape(p))
    print('Range R',min(shape(p)[0] for p in genp.values()),max(shape(p)[0] for p in genp.values()))
    print('Screen',len(profiles),len(grid),len(screen),'validation',len(test),'total',len(rows))
    print('ID   median   mean   events   slow median   name   median %')
    for group in (screen,refined):
        for pid in dict.fromkeys(r['profile'] for r in group):
            assert [r['condition'] for r in group if r['profile']==pid]==[c for c,u,b in grid]
    for k in rank(screen):
        v=values(screen,k)
        print(k,median(v),mean(v),sum(x>.05 for x in v),median(v[:3]),profiles[k]['name'],format(100*median(v),'.2f'))
    for k in (ref,gen):
        print('Finalist',profiles[k])
        a=values(screen,k)
        b=values(refined,k)
        print('Screen',a,'fine',b,'fine median',median(b),'max gap',max(abs(x-y) for x,y in zip(a,b)))
        print('Slow',a[:3], 'refined',b[:3])
        v=values(test,k)
        print('Validation',k,'median',median(v),'mean',mean(v),'events',sum(x>.05 for x in v),'of',len(v))
    m,n=map(lambda k:median(values(test,k)),(ref,gen))
    sr,sg=values(screen,ref),values(screen,gen)
    i=max(range(len(grid)),key=lambda i:abs(sr[i]-sg[i]))
    print('Largest screening gap',grid[i],100*sr[i],100*sg[i])
    print('Events at minimum speed',sum(float(r['fraction'])>.05 for r in screen if r['speed_m_s']==str(min(SPEEDS))))
    print('Change (generated vs reference), pp',100*(n-m),'relative %',100*(n-m)/m if m else 'undefined')
    dif=[x for x,c in pairs(test+screen)]
    print('Generated wins/ties/losses',sum(x>0 for x in dif),dif.count(0),sum(x<0 for x in dif))
    print('Smallest speed: all attached',sum(min(values(screen,k)[:3])==1 for k in profiles),
          'all three events',sum(min(values(screen,k)[:3])>.05 for k in profiles))
    for k in (ref,gen):
        print('Screen median ties for',k,sum(median(values(screen,j))==median(values(screen,k)) for j in profiles if j[0]==k[0]))
    names=[(k,'S02') for k in profiles if k.startswith('R') or k==gen]
    names += [(k,c) for c in selected(rows) for k in (ref,gen)]
    for k,c in names:
        r=next(r for r in rows if r['profile']==k and r['condition']==c)
        check_frames(k+'_'+c,r,profiles[k])
        print('Replay',k,c,r['speed_m_s'],r['tilt_deg'],r['fraction'])
    print('Replays',len(names)+len(gate),'frames each',len(range(0,321,4)))
    for group in (screen,test):
        gaps=[]; ratios=[]
        for r in group:
            a=check_counts(r)[40:].reshape(2,20,2).sum(axis=1)
            assert a.sum(axis=1).min()>0
            v=a[:,1]/a.sum(axis=1)
            gaps.append(abs(v[1]-v[0]))
            ratios.append(a.sum()*.25/(3*float(r['speed_m_s'])*160))
        print('Window check n, median and max abs gap, >10pp, out/in min median max',
              len(group),median(gaps),max(gaps),sum(x>.1 for x in gaps),min(ratios),median(ratios),max(ratios))
    extended=read('windows')
    base={(r['profile'],r['condition']):r for r in rows}
    keys=set()
    for key,r in base.items():
        x=check_counts(r)[40:].reshape(2,20,2).sum(axis=1)
        if abs(x[0,1]/x[0].sum()-x[1,1]/x[1].sum())>.1:keys.add(key)
    assert len(extended)==len(keys) and keys=={(r['profile'],r['condition']) for r in extended}
    gaps=[]; flips=[]; late=[]
    for r in extended:
        b=base[r['profile'],r['condition']]
        a=np.array([list(map(int,r[k+'_late'].split())) for k in ('free','attached')]).T
        assert a.shape==(80,2) and a.min()>=0 and a.sum()>0
        f=float(a[:,1].sum()/a.sum())
        assert f==float(r['late_fraction'])
        gaps.append(abs(f-float(b['fraction'])))
        if (f>.05)!=bool(int(b['event'])):flips.append((r['profile'],r['condition']))
        x=a.reshape(2,40,2).sum(axis=1)
        late.append(abs(x[0,1]/x[0].sum()-x[1,1]/x[1].sum()))
    print('Extended 320-640 ms',len(extended),'median and max gap',median(gaps),max(gaps),
          'late halves >10pp',sum(x>.1 for x in late),'event flips',len(flips),flips)
    times=[read(k)[0] for k in ('timing','transition_time','refined_time','windows_time')]
    print('Timing',times,'CPU hours incl. diagnostics',sum(float(r['cpu_s']) for r in times)/3600)
    print('PASS')
if __name__=='__main__':report()
