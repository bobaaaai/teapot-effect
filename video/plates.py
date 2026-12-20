from pathlib import Path
import numpy as np
from shapes import boundary
import json,shutil,subprocess,sys,os
work=Path('video/work')
work.mkdir(exist_ok=True)
def build(names):
    params={}
    for pid,file in [('R1','R1_S02'),('G46','G46_V062')]:
        with np.load('data/replays/'+file+'.npz') as z:
            x,y=boundary(z['parameters'])
            ix=np.where((np.arange(len(x))>=7000)&(y<=5.2))[0][::64]
            params[pid]=dict(tilt=float(z['tilt']),contour=np.c_[x[ix],y[ix]].tolist())
    (work/'studio.json').write_text(json.dumps(params))
    exe=os.environ.get('BLENDER') or shutil.which('blender') or r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
    with open(work/'blender.log','w') as f:
        subprocess.run([exe,'-b','--factory-startup','--python-exit-code','1','-P','video/studio.py','--',*names],stdout=f,stderr=subprocess.STDOUT,check=True)
if __name__=='__main__':build(sys.argv[1:])
