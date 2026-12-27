from hands132 import *
from finger133 import unit,normals
from scipy.sparse import coo_matrix
import shutil
shutil.copytree('sk132','sk133',dirs_exist_ok=True)
for f in Path("sk132").rglob('*hand.bundle'):
 e,o,m,b,a,data,v,w,i=read(f)
 p=v[:,:3].astype(float);t=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
 _,g=np.unique(p.round(6),axis=0,return_inverse=True)
 N=g.max()+1
 def weld(x):
  d=np.zeros((N,x.shape[1]));np.add.at(d,g,x);return d/np.bincount(g)[:,None]
 A=g[t].ravel();B=g[t[:,[1,2,0]]].ravel()
 G=coo_matrix((np.ones(len(A)),(A,B)),shape=(N,N)).tocsr();G=G+G.T;G.data[:]=1
 def avg(x):return (G@x)/np.asarray(G.sum(1)).clip(1)
 weights=np.zeros((len(v),40));np.add.at(weights,(np.arange(len(v))[:,None],i),w)
 W=weld(weights)
 mask=(i[:,0]%20>=4)|((i[:,0]%20==3)&(p[:,1]<-.39))
 D=np.zeros_like(p)
 for off in [0,20]:
  for j in range(off+5,off+20,3):
   for k in range(j,j+3):
    sel=i[:,0]==k
    axis=unit(a[min(j+2,k+1),:3,3]-a[max(j,k-1),:3,3])
    center=p[sel].mean(0)-a[k,:3,3]
    lateral=center-axis*(center@axis)
    D+=weights[:,k,None]*(-lateral)*min(.50,.004/max(1e-8,np.linalg.norm(lateral)))
 d=weld(D)
 for _ in range(3):d=.6*d+.4*avg(d)
 p[mask]+=d[g[mask]]
 blend=(.62*W+.38*avg(W))[g]
 ii=np.argsort(-blend,axis=1)[:,:4];ww=np.take_along_axis(blend,ii,1)
 i[mask]=ii[mask];w[mask]=(ww/ww.sum(1,keepdims=True))[mask]
 v[:,:3]=p
 m.m_VertexData.m_DataSize=bytes(data);o.save_typetree(m)
 (Path('sk133')/f.relative_to('sk132')).write_bytes(e.file.save(packer='lz4'))
