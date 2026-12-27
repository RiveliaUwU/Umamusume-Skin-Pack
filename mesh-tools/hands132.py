from smooth132 import *
import shutil
def tris(m):return np.frombuffer(bytes(m.m_IndexBuffer),'<u2',count=m.m_SubMeshes[0].indexCount).reshape(-1,3)
def put(n,part,e):
 path=next(Path('sk132').rglob(n+'_'+part+'.bundle'))
 path.write_bytes(e.file.save(packer='lz4'))
def bounds(box,P):
 lo=P.min(0)-.002;hi=P.max(0)+.002
 for j,k in enumerate('xyz'):
  setattr(box.m_Center,k,float((hi[j]+lo[j])/2));setattr(box.m_Extent,k,float((hi[j]-lo[j])/2))
def uv(data,v):return np.frombuffer(data,'<f4',count=len(v)*4,offset=(40*len(v)+15)//16*16).reshape(-1,4)
def build(n):
 E,O,M,B,A,D,V,W,I=get(n,'hand')
 tach=n=='agnestachyon'
 e,o,m,b,a,data,v,w,i=get('oguricap' if tach else n,'upper')
 if False:
  smoothhand(m,v,i,w)
  m.m_VertexData.m_DataSize=bytes(data);o.save_typetree(m);put(n,'upper',e)
 lut=np.array([B.index(q) if q in B else -1 for q in b])
 assert np.max(abs(a[[b.index(q) for q in B]]-A))<.001
 t=tris(m)
 if tach:
  c=comps(v,m);sel=np.isin(c,np.unique(c[np.isin(i[:,0], [22,43])]))
  t=t[sel[t].all(1)]
  obj=next(q for q in E.objects if q.type.name=='Texture2D' and q.read().m_Name.endswith('_grip'))
  tex=next(q.read() for q in e.objects if q.type.name=='Texture2D' and q.read().m_Name.endswith('_body'))
  tex.m_Name=obj.read().m_Name;obj.save_typetree(tex)
 else:
  sel=lut[i[:,0]]>=0
  t=t[sel[t].all(1)]
  # Both parts use the same costume texture.
  smr=next(q for q in E.objects if q.type.name=='SkinnedMeshRenderer');r=smr.read()
  assert r.m_Materials[0].deref().read().m_Name.endswith('body_0')
  r.m_Materials[1]=r.m_Materials[0];smr.save_typetree(r)
  obj=next(q for q in E.objects if q.type.name=='Texture2D' and q.read().m_Name.endswith('_grip'))
  tex=next(q.read() for q in E.objects if q.type.name=='Texture2D' and q.read().m_Name.endswith('_body'))
  tex.m_Name=obj.read().m_Name;obj.save_typetree(tex)
 ids,inv=np.unique(t,return_inverse=True);tri=inv.reshape(-1,3)
 p=v[ids].copy();u=uv(data,v)[ids].copy();ind=lut[i[ids]];wt=w[ids].copy()
 ind[ind<0]=np.broadcast_to(ind[:,0,None],ind.shape)[ind<0]
 assert ind.min()>=0
 if tach:
  # Narrow the hidden forearm inside the original first-person cuff.
  alpha=np.clip((p[:,1]+.425)/.035,0,1)
  for j in [0,2]:
   ref=(.385*np.sign(p[:,0])+.001 if j==0 else 1.387)
   p[:,j]+=(ref-p[:,j])*alpha*.39
  s=M.m_SubMeshes[0].vertexCount
  groups=[tris(M).copy(),tri+s]
  p=np.vstack([V[:s],p]);u=np.vstack([uv(D,V)[:s],u]);wt=np.vstack([W[:s],wt]);ind=np.vstack([I[:s],ind])
 else:
  wrist=np.isin(ind[:,0]%20,np.arange(4,20))[tri].any(1)
  groups=[tri[~wrist],tri[wrist]]
  if n=='inarione':
   # Limit the wide hanging cuffs in the weapon camera only.
   mask=np.isin(ind[:,0]%20,[1,2,3])
   alpha=np.clip((-p[:,1]-.20)/.16,0,1)*mask
   for j in [0,2]:
    ref=(.38*np.sign(p[:,0])+.001 if j==0 else 1.387)
    delta=p[:,j]-ref
    p[:,j]-=alpha*(delta-np.clip(delta,-.060,.060))*.83
   p[:,1]+=alpha*np.maximum(-p[:,1]-.397,0)*.78
 ixdata=b''
 for sub,g in zip(M.m_SubMeshes,groups,strict=True):
  sub.firstByte=len(ixdata);sub.indexCount=g.size;sub.firstVertex=int(g.min());sub.vertexCount=int(g.max()-g.min()+1)
  bounds(sub.localAABB,p[g.ravel(),:3]);ixdata+=g.astype('<u2').tobytes()
 M.m_IndexBuffer=ixdata
 bounds(M.m_LocalAABB,p[:,:3])
 for j,box in enumerate(M.m_BonesAABB):
  sel=((ind==j)&(wt>0)).any(1)
  if not sel.any():continue
  pp=(np.c_[p[sel,:3],np.ones(sel.sum())]@np.linalg.inv(A[j]).T)[:,:3]
  for k,key in enumerate('xyz'):
   setattr(box.m_Min,key,float(pp[:,k].min()-.002));setattr(box.m_Max,key,float(pp[:,k].max()+.002))
 buf=p.astype('<f4').tobytes();buf+=bytes(-len(buf)%16)+u.astype('<f4').tobytes()+np.hstack([wt.astype('<f4'),ind.astype('<i4').view('<f4')]).tobytes()
 M.m_VertexData.m_VertexCount=len(p);M.m_VertexData.m_DataSize=buf;O.save_typetree(M);put(n,'hand',E)
 print(n,len(V),len(p))
if __name__=='__main__':
 shutil.copytree('sk','sk132',dirs_exist_ok=True)
 for name in names:build(name)
