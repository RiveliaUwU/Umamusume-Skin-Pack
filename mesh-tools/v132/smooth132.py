from comp import *
from scipy.sparse import csr_matrix
def smoothhand(m,v,i,w):
 t=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
 _,iv=np.unique(v[:,:3].round(5),axis=0,return_inverse=True)
 ed=iv[t];x=coo_matrix((np.ones(ed.size),(ed.flatten(),np.roll(ed,1,1).flatten())),shape=(iv.max()+1,)*2).tocsr()
 x=x+x.T;x.data[:]=1
 W=np.zeros((len(v),58));np.add.at(W,(np.arange(len(v))[:,None],i),w)
 z=np.zeros((x.shape[0],58));np.add.at(z,iv,W)
 z/=z.sum(1,keepdims=True)
 for _ in range(2):
  y=x@z;z=.50*z+.50*y/y.sum(1,keepdims=True).clip(1)
 for start in [22,43]:
  for digit in range(5):
   j=start+digit*3
   mask=(i[:,0]>=j)&(i[:,0]<j+3)
   ix=np.array([start-1,j,j+1,j+2])
   blend=(W[mask]*.20+z[iv[mask]]*.80)[:,ix]
   order=(-blend).argsort(1)
   w[mask]=np.take_along_axis(blend/blend.sum(1,keepdims=True),order,1)
   i[mask]=ix[order]
