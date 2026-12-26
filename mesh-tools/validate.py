from geom import *
from scipy.spatial.transform import Rotation
def test(f):
 e,o,m,b,a,data,v,w,i=read(f)
 assert np.isfinite(v).all() and (w>=0).all() and np.allclose(w.sum(1),1) and i.max()<len(a)
 tri=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
 ed=np.unique(np.sort(np.vstack([tri[:,[0,1]],tri[:,[0,2]],tri[:,[1,2]]]),1),axis=0)
 finger=np.array(['Digit' in s for s in b])[i[:,0]]
 ed=ed[finger[ed].any(1)]
 def lens(x):return np.linalg.norm(x[ed[:,0]]-x[ed[:,1]],axis=1)
 orig=lens(v[:,:3])
 out=[]
 for angle in [-30,35,60]:
  T=np.tile(np.eye(4),(len(b),1,1))
  for start in [22,43]:
   for k in range(5):
    M=np.eye(4)
    for r in range(3):
     j=start+k*3+r
     assert (i[:,0]==j).any()
     R=np.eye(4);R[:3,:3]=Rotation.from_euler('z',angle*[.65,1,.62][r]*(.5 if k==0 else 1),degrees=True).as_matrix()
     M=M@a[j]@R@np.linalg.inv(a[j]);T[j]=M
  x=(np.einsum('nkij,nj->nki',T[i,:,:],np.c_[v[:,:3],np.ones(len(v))])*w[:,:,None]).sum(1)
  assert np.isfinite(x).all()
  out.append(np.percentile(abs(lens(x)-orig)*1000,99))
 return np.round(out,2),m,v
for f in Path('corrected').rglob('*upper.bundle'):
 x,m,v=test(f);y,m0,v0=test(Path(*f.parts[1:]))
 assert m.m_IndexBuffer==m0.m_IndexBuffer and m.m_BindPose==m0.m_BindPose and len(v)==len(v0)
 print(f.stem,y,x)
