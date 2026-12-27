from hands132 import *
from flex135 import test
from zipfile import ZipFile,ZIP_DEFLATED
root=Path('sk135')
fs=list(root.rglob('*_hand.bundle'));assert len(fs)==2
for f in fs:
 e,o,m,b,a,data,v,w,i=read(f)
 assert b[4]=='Base HumanLPalm'
 p=v[:,:3].astype(float)
 direction=-a[4,:3,1];direction/=np.linalg.norm(direction)
 assert direction[0]>.7 and direction[2]<-.6
 t=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
 sleeve=np.unique(t[:m.m_SubMeshes[0].indexCount//3])
 _,g=np.unique(p.round(6),axis=0,return_inverse=True)
 u=np.clip((-.421-p[:,1])/.052,0,1)
 u*= (i[:,0]>=4)&(i[:,0]<20)
 u[np.isin(g,g[sleeve])]=0
 alpha=np.zeros(g.max()+1);np.maximum.at(alpha,g,u)
 u=alpha[g];delta=.003*u*u*(3-2*u)
 v[:,:3]=p+delta[:,None]*direction
 assert delta.max()>.00299 and not delta[i[:,0]>=20].any()
 def normals(x):
  l,r,s=x[t].transpose(1,0,2);return np.cross(r-l,s-l)
 n0=normals(p);n1=normals(v[:,:3].astype(float))
 assert not ((n0*n1).sum(1)<-1e-16).any()
 for sub in m.m_SubMeshes:
  ids=np.frombuffer(bytes(m.m_IndexBuffer),'<u2',offset=sub.firstByte,count=sub.indexCount)
  bounds(sub.localAABB,v[ids,:3])
 bounds(m.m_LocalAABB,v[:,:3])
 for j,box in enumerate(m.m_BonesAABB):
  sel=((i==j)&(w>0)).any(1)
  if not (sel&(delta>0)).any():continue
  pp=(np.c_[v[sel,:3],np.ones(sel.sum())]@np.linalg.inv(a[j]).T)[:,:3]
  for k,key in enumerate('xyz'):
   setattr(box.m_Min,key,float(pp[:,k].min()-.002));setattr(box.m_Max,key,float(pp[:,k].max()+.002))
 m.m_VertexData.m_DataSize=bytes(data);o.save_typetree(m)
 f.write_bytes(e.file.save(packer='lz4'))
 flex,M,V=test(f)
 assert np.array_equal(V,v) and np.array_equal(V[sleeve,:3],p[sleeve]) and bytes(M.m_IndexBuffer)==bytes(m.m_IndexBuffer)
 print(f.stem,(delta>0).sum(),flex,flush=True)
