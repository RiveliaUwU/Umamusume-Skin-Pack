import numpy as np
from scipy.spatial.transform import Rotation
def rot(x,y):
 x=x/np.linalg.norm(x);y=y/np.linalg.norm(y)
 c=np.cross(x,y)
 return Rotation.from_rotvec(c/np.linalg.norm(c)*np.arccos(np.clip(x@y,-1,1))).as_matrix()
def pose(a,mode):
 p=a[:,:3,3].copy();r=np.tile(np.eye(3),(58,1,1))
 for j,sg in [(17,-1),(38,1)]:
  A,B,C=p[[j,j+1,j+4]]
  if mode=='T':
   # Orthogonal projection, extended arm and palm down.
   R=rot(B-A,[sg,0,0])
   S=rot(C-B,[sg,0,0])
   T=rot(p[j+11]-C,[sg,0,0])
   thumb=T@(p[j+6]-C)
   angle=np.arctan2(thumb[2],-thumb[1])
   T=Rotation.from_euler('x',angle).as_matrix()@T
  else:
   R=Rotation.from_euler('y',sg*9,degrees=True).as_matrix()@Rotation.from_euler('xz',[64,-sg*6],degrees=True).as_matrix()
   S=T=R
  r[j]=R;r[j+1:j+4]=S;r[j+4:j+20]=T
  p[j+1:j+4]=(p[j+1:j+4]-B)@S.T+A+R@(B-A)
  p[j+4:j+20]=(p[j+4:j+20]-C)@T.T+A+R@(B-A)+S@(C-B)
  if mode=='T':
   l=1 if j==17 else 6
   hip=p[l].copy()
   U=rot(p[l+3]-hip,[sg*.006,.045,-.9])
   p[l:l+5]=(p[l:l+5]-hip)@U.T+hip;r[l:l+5]=U
 return p,r
