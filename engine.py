import ctypes as c
from pathlib import Path
import numpy as np
from shapes import wall,REFS
import time,os
dll=c.CDLL(str(Path(__file__).with_name('solver.dll' if os.name=='nt' else 'solver.so').resolve()))
dll.simulate.argtypes=[c.c_void_p,c.c_void_p,c.c_void_p,c.c_char_p]
classic=REFS['Classic teapot']
def run(shape=classic,U=.12,tilt=0,d=.5,adh=2.36,art=.16,T=240,path=None,dt=None):
    if dt is None: dt=.04 if d==.5 else .025
    if d not in (.5,.375) or dt!=(.04 if d==.5 else .025) or T not in (240,320,640):
        raise ValueError("Unsupported resolution or time window")
    p=np.array([d,dt,U,tilt,adh,art,round(T/dt),round(4/dt)],float)
    a=np.zeros((T//4,2),np.int32)
    m=wall(shape) if shape else None
    t=time.perf_counter()
    code=dll.simulate(m.ctypes.data if shape else None,p.ctypes.data,a.ctypes.data,os.fsencode(path) if path else None)
    if code: raise RuntimeError((code,shape,U,tilt,d))
    return a,time.perf_counter()-t

def frames(path):
    with open(path,'rb') as f:
        while (b:=f.read(4)):
            n=int.from_bytes(b,'little')
            yield np.frombuffer(f.read(n*16),'<f4').reshape(n,4)

