"""Oguri Cap upper body, clean 1.4.0 input only."""
from refit import *
from scipy.spatial.transform import Rotation
from scipy.sparse import coo_matrix
def patch(src,out):
 e,o,m,b,a,data,v,w,i=read(src)
 assert m.m_Name=='oguricap_upper_mesh' and len(v)==6001
 p=v[:,:3].astype(float)
 f=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
 _,g=np.unique(p.round(6),axis=0,return_inverse=True)
 g=g.ravel()
 def weld(q):
  merged=np.zeros((g.max()+1,q.shape[1]));np.add.at(merged,g,q)
  return (merged/np.bincount(g)[:,None])[g]
 def shape(x):
  delta=np.zeros_like(x)
  for j,sg in [(17,-1),(38,1)]:
   A=a[j,:3,3]
   wt=(w*((i>=j)&(i<j+20))).sum(1)
   R=Rotation.from_euler('y',sg*9,degrees=True).as_matrix()@Rotation.from_euler('xz',[64,-sg*6],degrees=True).as_matrix()
   M=np.eye(3)+wt[:,None,None]*(R-np.eye(3))
   pos=A+np.einsum('nij,nj->ni',M,x-A)
   X,Y,Z=pos.T;X=X*sg
   cap=ramp((X-.088)/.086)*ramp((.14-abs(Y-.018))/.06)*ramp((Z-1.345)/.1)
   # Round the outside of the jacket, soften the high point near its piping.
   dx=cap*(.010*np.exp(-((Z-1.478)/.072)**2)-.002*np.exp(-((Z-1.524)/.027)**2))
   dz=cap*(-.007*np.exp(-((Z-1.534)/.045)**2))
   sleeve=ramp((X-.125)/.071)*ramp((.145-abs(Y-.019))/.065)*ramp((Z-1.04)/.12)
   # A broad arc instead of an abrupt change in direction at the elbow.
   elbow=np.exp(-((Z-1.224)/.11)**2)
   dx-=sleeve*(.026*elbow+.007*ramp((X-.218)/.059)*np.exp(-((Z-1.315)/.057)**2))
   dz+=sleeve*.006*elbow
   dy=sleeve*.008*elbow
   joint=np.c_[sg*dx,dy,dz]
   delta+=np.linalg.solve(M,joint[:,:,None])[:,:,0]
  return x+weld(delta)
 new=shape(p)
 # Smooth only the outer elbow contour across UV splits.
 idx=g[f];u=idx.flatten();t=np.roll(idx,1,1).flatten()
 graph=coo_matrix((np.ones(len(u)),(u,t)),shape=(g.max()+1,)*2).tocsr()
 graph+=graph.T;graph.data[:]=1
 mask=np.zeros(len(v))
 for j in [18,39]:
  d=np.linalg.norm(p-a[j,:3,3],axis=1)
  mask+=.16*(1-ramp((d-.05)/.055))
 mask=weld(mask[:,None])
 for _ in range(2):
  cent=np.zeros((graph.shape[0],3));np.add.at(cent,g,new)
  avg=graph@(cent/np.bincount(g)[:,None])/graph.sum(1).A.clip(1)
  new+=mask*(avg[g]-new)
 # Diffuse the displacement across small triangles, without flattening details.
 center=np.zeros((graph.shape[0],3));np.add.at(center,g,p);center/=np.bincount(g)[:,None]
 delta=np.zeros_like(center);np.add.at(delta,g,new-p);delta/=np.bincount(g)[:,None]
 r,c=graph.nonzero()
 wt=1/np.maximum(.003,np.linalg.norm(center[r]-center[c],axis=1))
 G=coo_matrix((wt,(r,c)),shape=graph.shape).tocsr()
 mobile=(np.linalg.norm(delta,axis=1)>1e-8)[:,None]
 for _ in range(5):
  delta+=.42*mobile*((G@delta)/G.sum(1).A.clip(1)-delta)
 # Preserve the hinge plane near each elbow when deeply flexed.
 for j in [18,39]:
  radius=np.linalg.norm(center-a[j,:3,3],axis=1)
  delta[:,1:]*=ramp((radius-.054)/.090)[:,None]
 new=p+delta[g]
 J=np.stack([(shape(p+ax)-shape(p-ax))/.00002 for ax in np.eye(3)*.00001],axis=2)
 assert np.linalg.det(J).min()>.28
 changed=np.linalg.norm(new-p,axis=1)>1e-7
 v[changed,:3]=new[changed]
 n=unit(np.linalg.solve(J.transpose(0,2,1),v[:,3:6,None])[:,:,0])
 tan=np.einsum('nij,nj->ni',J,v[:,6:9])
 v[changed,3:6]=n[changed]
 v[changed,6:9]=unit(tan-(tan*n).sum(1,keepdims=True)*n)[changed]
 box(m.m_LocalAABB,new)
 for sub in m.m_SubMeshes:
  ix=f.ravel()[sub.firstByte//2:sub.firstByte//2+sub.indexCount];box(sub.localAABB,new[ix])
 for j,bb in enumerate(m.m_BonesAABB):
  sel=((i==j)&(w>0)).any(1)
  if not sel.any():continue
  pp=(np.c_[new[sel],np.ones(sel.sum())]@np.linalg.inv(a[j]).T)[:,:3]
  for k,key in enumerate('xyz'):
   setattr(bb.m_Min,key,float(pp[:,k].min()-.003));setattr(bb.m_Max,key,float(pp[:,k].max()+.003))
 m.m_VertexData.m_DataSize=bytes(data);o.save_typetree(m)
 out.write_bytes(e.file.save(packer='lz4'))
 print(changed.sum(),np.max(np.linalg.norm(new-p,axis=1)),np.linalg.det(J).min())
if __name__=='__main__':
 path=Path('oguricap/clothing/oguricap_upper.bundle')
 patch(Path(sys.argv[1])/path,Path('bundles')/path)
