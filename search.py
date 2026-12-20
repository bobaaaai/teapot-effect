"""Run from the root with the compiled library. Refuses to overwrite a study."""
import csv,os,time,tempfile,random,shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from design import (grid,validation,generate,rank,finalists,selected,shape,SEED)
from engine import run,frames,classic,wall

D=Path(os.environ.get('TEAPOT_DATA','data'))
R=D/'replays'
def save(name,rows):
    with (D/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        out=csv.DictWriter(f,fieldnames=rows[0])
        out.writeheader()
        out.writerows(rows)

def replay(name,s,u,b,d=.5):
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'snap.bin'
        a,t=run(s,u,b,d,T=320,path=path)
        fr=list(frames(path))
        assert len(fr)==81
        np.savez_compressed(R/(name+'.npz'),particles=np.concatenate(fr),
            offsets=np.cumsum([0]+[len(q) for q in fr]),ms=np.arange(0,321,4),
            parameters=s,spacing=d,speed=u,tilt=b,counts=a)
    return a,t

def row(pid,c,u,b,d,a,t):
    free,wet=map(int,a[40:].sum(axis=0))
    f=wet/(free+wet)
    return dict(profile=pid,condition=c,speed_m_s=u,tilt_deg=b,spacing_mm=d,
        fraction=f,event=int(f>.05),seconds=round(t,7),attached=wet,free=free,
        attached_bins=' '.join(map(str,a[:,1])),free_bins=' '.join(map(str,a[:,0])))

def gate():
    rows=[]
    for d in [.5,.375]:
        path=D/f'drop{d}.bin'
        run(None,d=d,path=path,T=240)
        a=list(frames(path))[-1]
        path.unlink()
        np.save(D/f'drop{d}.npy',a)
        angle=2*np.degrees(np.arctan((d/2-a[:,1].min())/(d/2+abs(a[:,0]).max())))
        print('drop',d,angle,flush=True)
        if abs(angle-57)>5:raise ValueError('Young angle')
        for u in [.14,.56,.8]:
            name=f'gate_{d}_{u}'
            a,t=replay(name,classic,u,15,d)
            r=row('R1',name,u,15,d,a,t)
            print(name,r['fraction'],r['attached'],r['free'],flush=True)
            rows.append(r)
            save('gate',rows)
            if (u==.14 and r['fraction']<=.5) or (u==.8 and r['fraction']>=.01):
                raise ValueError('Failed sanity gate')

def study():
    start=time.time()
    cpu=time.process_time()
    R.mkdir(exist_ok=True,parents=True)
    if (D/'runs.csv').exists():raise FileExistsError('Set TEAPOT_DATA to an empty folder')
    if not (D/'setup.json').exists():
        shutil.copyfile('data/setup.json',D/'setup.json')
    gate()
    rng=random.Random(SEED)
    profiles={}
    runs=[]
    def task(args):
        pid,s,(c,u,b)=args
        a,t=run(s,u,b,T=320)
        return row(pid,c,u,b,.5,a,t)
    with ThreadPoolExecutor(int(os.environ.get('WORKERS',6))) as pool:
        for stage in range(4):
            if stage<3:
                last=len(profiles)
                generate(profiles,stage,rank(runs)[:3],rng)
                save('profiles',list(profiles.values()))
                ids=list(profiles)[last:]
                cases=grid
            else:
                ids=finalists(runs)
                cases=validation()
            print('stage',stage,ids,flush=True)
            for pid in ids:
                s=shape(profiles[pid])
                wall(s)
                jobs=[(pid,s,case) for case in cases]
                for r in pool.map(task,jobs):
                    runs.append(r)
                    if len(runs)%60==0:save('runs',runs)
                save('runs',runs)
                print(len(runs),pid,round(time.time()-start,1),rank(runs)[:3],flush=True)
    ref,gen=finalists(runs)
    requests=[(pid,'S02') for pid in [k for k in profiles if k.startswith('R')]+[gen]]
    requests += [(pid,c) for c in selected(runs) for pid in (ref,gen)]
    for pid,c in requests:
        r=next(r for r in runs if r['profile']==pid and r['condition']==c)
        a,_=replay(pid+'_'+c,shape(profiles[pid]),r['speed_m_s'],r['tilt_deg'])
        for j,k in enumerate(['free_bins','attached_bins']):
            assert np.array_equal(a[:,j],np.fromstring(r[k],sep=' ',dtype=int))
    save('timing',[dict(start_unix=start,wall_s=time.time()-start,cpu_s=time.process_time()-cpu)])
    print('complete',ref,gen,selected(runs),flush=True)

if __name__=='__main__':study()
