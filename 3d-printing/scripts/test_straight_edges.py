"""Behavior checks for declared straight runs, including a closed serrated outline."""
import numpy as np
from straight_edges import measure_run
box=np.array([[0,-2],[5,-2],[5,102],[0,102]])
assert measure_run([box],[5,0],[5,100],search_mm=.5)['pass']
y=np.linspace(-2,102,10000);edge=5+.08*np.sin(y*4)
serrated=np.r_[np.c_[edge,y],[[0,102],[0,-2]]]
assert not measure_run([serrated],[5,0],[5,100],search_mm=.5)['pass']
assert not measure_run([box],[8,0],[8,100],search_mm=.5)['pass'], 'missing edge must fail'
# Dense straight geometry and rotated/sloped straight runs still pass.
angle=.63;R=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
assert measure_run([box@R.T],np.array([5,0])@R.T,np.array([5,100])@R.T,search_mm=.5)['pass']
print('PASS: straight, dense serrated, missing boundary and rotated contracts')
