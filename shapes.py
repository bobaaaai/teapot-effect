"""Coordinates in mm. Positive y points down in the spout frame."""
import numpy as np
from scipy.spatial import cKDTree
from functools import lru_cache

# arc radius, turn in degrees, arc-end projection, relief depth
REFS = {"Classic teapot":(4,90,0,0), "Wide pitcher":(2.5,83,1,0),
        "Measuring jug":(0.6,95,1.4,0), "Gooseneck kettle":(1.3,88,0.3,0),
        "V-notch coffee pot":(0.4,98,1.1,0.15), "Mug rim":(5,90,0.2,0)}

def boundary(shape):
    r,a,h,g=shape
    a=np.deg2rad(a)
    x0=h-r*np.sin(a)
    u=np.linspace(0,a,1601)
    x=x0+r*np.sin(u)
    y=r*(1-np.cos(u))
    t=np.linspace(0,1,2401)[1:]
    L=9.6-y[-1]
    # Hermite blend to a common vertical wall, optional smooth recess
    X=h*(1-t)**2*(1+2*t)+L/np.tan(a)*t*(1-t)**2-g*16*(t*(1-t))**2
    return (np.r_[np.linspace(-28,x0,7001)[:-1],x,X,np.zeros(1200)],
            np.r_[np.zeros(7000),y,y[-1]+L*t,np.linspace(9.605,15.6,1200)])

@lru_cache(maxsize=6)
def wall(shape):
    x,y=boundary(shape)
    dx,dy=np.gradient(x),np.gradient(y)
    norm=np.hypot(dx,dy)
    yy,xx=np.mgrid[-2:14.01:.05,-8:10.01:.05]
    _,i=cKDTree(np.c_[x,y]).query(np.c_[xx.ravel(),yy.ravel()])
    nx,ny=dy[i]/norm[i],-dx[i]/norm[i]
    d=(xx.ravel()-x[i])*nx+(yy.ravel()-y[i])*ny
    return np.ascontiguousarray(np.c_[d,nx,ny],dtype='f')


