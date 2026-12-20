"""Post hoc time sensitivity only. Never used to select or to replace runs."""
from verify import D,read,check_counts,shape
from search import save,run,wall
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import time

def change(a):
    x=a.reshape(2,-1,2).sum(axis=1)
    f=x[:,1]/x.sum(axis=1)
    return abs(f[0]-f[1])
def flagged(rows):
    return [r for r in rows if change(check_counts(r)[40:])>.1]

def study():
    start=time.time()
    cpu=time.process_time()
    profiles={p['profile']:shape(p) for p in read('profiles')}
    checks=flagged(read('runs'))
    def task(r):
        pid=r['profile']
        a,t=run(profiles[pid],float(r['speed_m_s']),float(r['tilt_deg']),T=640)
        assert np.array_equal(a[:80],check_counts(r))
        free,wet=map(int,a[80:].sum(axis=0))
        return dict(profile=pid,condition=r['condition'],seconds=t,late_fraction=wet/(wet+free),
            attached_late=' '.join(map(str,a[80:,1])),free_late=' '.join(map(str,a[80:,0])))
    with ThreadPoolExecutor(5) as pool:
        rows=[]
        for pid in dict.fromkeys(r['profile'] for r in checks):
            wall(profiles[pid])
            rows.extend(pool.map(task,[r for r in checks if r['profile']==pid]))
            print('checked',len(rows),flush=True)
    save('windows',rows)
    save('windows_time',[dict(wall_s=time.time()-start,cpu_s=time.process_time()-cpu)])
if __name__=='__main__':study()
