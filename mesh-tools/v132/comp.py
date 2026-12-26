from scan import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def comps(v,m):
 t=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
 _,iv=np.unique(v[:,:3].round(5),axis=0,return_inverse=True)
 ed=iv[t];x=coo_matrix((np.ones(ed.size),(ed.flatten(),np.roll(ed,1,1).flatten())),shape=(iv.max()+1,)*2)
 return connected_components(x,directed=False)[1][iv]
if __name__=='__main__':
 for n in names:
  e,o,m,b,a,data,v,w,i=get(n,'upper')
  c=comps(v,m)
  print(n,[(int(j),len(v[c==j]),np.round(v[c==j,1].max()*1000).item()) for j in np.unique(c[(i[:,0]>=22)&(i[:,0]<=36)])])
