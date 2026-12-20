"""Additional resolution checks excluded from selection."""
from search import D,save,run,row,classic
from design import finalists,shape
import csv,time
def check():
    cpu=time.process_time()
    start=time.time()
    rows=[]
    for u in [.60,.62,.64,.66]:
        for d in [.5,.375]:
            a,t=run(classic,u,15,d,T=320)
            rows.append(row('R1',f'T{round(u*100)}',u,15,d,a,t))
            print(u,d,rows[-1]['fraction'],flush=True)
    save('transition',rows)
    save('transition_time',[dict(wall_s=time.time()-start,cpu_s=time.process_time()-cpu)])

def refine():
    cpu=time.process_time()
    start=time.time()
    profiles={p['profile']:p for p in csv.DictReader((D/'profiles.csv').open())}
    runs=list(csv.DictReader((D/'runs.csv').open()))
    rows=[]
    for pid in finalists(runs):
        for r in runs:
            if r['profile']!=pid or not r['condition'].startswith('S'):continue
            u,b=float(r['speed_m_s']),float(r['tilt_deg'])
            a,t=run(shape(profiles[pid]),u,b,.375,T=320)
            rows.append(row(pid,r['condition'],u,b,.375,a,t))
            print(pid,r['condition'],rows[-1]['fraction'],flush=True)
    save('refined',rows)
    save('refined_time',[dict(wall_s=time.time()-start,cpu_s=time.process_time()-cpu)])
if __name__=='__main__':
    check()
    refine()
