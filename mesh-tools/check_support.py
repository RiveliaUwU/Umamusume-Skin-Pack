"""Compare extracted 1.3.4 and 1.3.5 models in synthetic poses."""
from geom import read
import numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation
import sys

def stats(f):
    e,o,m,b,a,data,v,w,i=read(f)
    assert np.isfinite(v).all() and np.isfinite(w).all() and w.min()>=0 and np.allclose(w.sum(1),1)
    assert i.min()>=0 and i.max()<len(b)
    t=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
    edges=np.unique(np.sort(np.c_[t.ravel(),np.roll(t,1,axis=1).ravel()],axis=1),axis=0)
    thumb=np.isin(i[:,0],[5,6,7])[edges].any(1)
    hand=np.isin(i[:,0],np.arange(4,20))[edges].any(1)
    def lengths(p):return np.linalg.norm(p[edges[:,0]]-p[edges[:,1]],axis=1)
    base=lengths(v[:,:3]);measure=[]
    for axis in ['z','y']:
        for angle in [-30,35,60]:
            transforms=np.tile(np.eye(4),(len(a),1,1))
            for digit in range(5):
                chain=np.eye(4)
                for k in range(3):
                    j=5+3*digit+k
                    R=np.eye(4)
                    R[:3,:3]=Rotation.from_euler(axis,angle*[.65,1,.62][k]*(.5 if digit==0 else 1),degrees=True).as_matrix()
                    chain=chain@a[j]@R@np.linalg.inv(a[j])
                    transforms[j]=chain
            p=(np.einsum('nkij,nj->nki',transforms[i],np.c_[v[:,:3],np.ones(len(v))])*w[:,:,None]).sum(1)
            diff=abs(lengths(p)-base)*1000
            measure.append([np.percentile(diff[mask],99) for mask in [thumb,hand]])
    return np.array(measure),v,w,i,t,m

for n in ['goldship','staygold']:
    raw,new=[stats(next(Path(d).rglob(n+'_hand.bundle'))) for d in sys.argv[1:]]
    s,v,w,i,t,m=raw
    fixed=i[:,0]>=20
    fixed[t[:m.m_SubMeshes[0].indexCount//3]]=True
    for old,updated in zip(raw[1:4],new[1:4]):
        assert np.array_equal(old[fixed],updated[fixed])
    assert np.array_equal(t,new[4])
    def normals(p):
        x,y,z=p[t,:3].astype(float).transpose(1,0,2)
        return np.cross(y-x,z-x)
    assert not ((normals(v)*normals(new[1])).sum(1)<-1e-17).any()
    print(n,np.round(np.c_[s,new[0]],2))
    print("mean",s.mean(0),new[0].mean(0))
