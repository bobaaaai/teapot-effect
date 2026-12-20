"""Deterministic design, geometry constraints and scoring. No solver required."""
import random
from statistics import median,mean
import numpy as np
from shapes import REFS,boundary
SPEEDS=[.14,.36,.56,.8]
TILTS=[0,15,30]
SEED,TEST=78131,94907
grid=[(f'S{i*3+j+1:02}',u,b) for i,u in enumerate(SPEEDS) for j,b in enumerate(TILTS)]
fields=['radius_mm','turn_deg','projection_mm','relief_mm']
bounds=[(.2,5),(72,115),(0,5),(0,1.8)]

def validation():
    r=random.Random(TEST)
    return [(f'V{i+1:03}',r.uniform(.14,.8),r.uniform(0,30)) for i in range(120)]

def valid(s):
    if not all(l<=v<=h for v,(l,h) in zip(s,bounds)):return False
    x,y=boundary(s)
    # Continuous backing of the entire flat channel floor through the first 2 mm.
    x0=s[2]-s[0]*np.sin(np.radians(s[1]))
    return min(np.interp(2,y,x),x[(y>0)&(y<2)].min())>=x0 and x[y>=2].min()>=-6

def generate(profiles,stage,leaders,rng):
    def add(pid,name,parent,s):
        assert valid(s)
        profiles[pid]=dict(profile=pid,name=name,stage=stage,parent=parent,**dict(zip(fields,s)))
    if not stage:
        for i,(name,s) in enumerate(REFS.items()):add(f'R{i+1}',name,'',s)
    used={shape(p) for p in profiles.values()}
    for j in range(12 if stage else 24):
        parent=leaders[j//4] if stage else ''
        for _ in range(10000):
            if not stage:
                s=[rng.uniform(l,h) for l,h in bounds]
                if j==0:s[0]=.2
                if j%3==0:s[3]=0
            else:
                s=[v+rng.gauss(0,w/stage) for v,w in zip(shape(profiles[parent]),(.65,7,.9,.42))]
                s[3]=max(0,s[3])
            s=tuple(round(v,4) for v in s)
            if s not in used and valid(s):break
        else: raise RuntimeError('No valid perturbation')
        pid=f'G{len(used)-5:02}'
        add(pid,pid,parent,s)
        used.add(s)

def shape(p):return tuple(float(p[k]) for k in fields)

def rank(rows):
    by={}
    for r in rows:
        if r['condition'].startswith('S'):
            by.setdefault(r['profile'],[]).append(float(r['fraction']))
    return sorted(by,key=lambda k:(median(by[k]),mean(by[k]),k))

def finalists(rows):
    order=rank(rows)
    return tuple(next(k for k in order if k.startswith(c)) for c in 'RG')

def pairs(rows):
    ref,gen=finalists(rows)
    table={(r['profile'],r['condition']):float(r['fraction']) for r in rows}
    return sorted((table[ref,c]-table[gen,c],c) for c,_,_ in validation())

def selected(rows):
    order=pairs(rows)
    return [order[k][1] for k in (0,59,119)]

