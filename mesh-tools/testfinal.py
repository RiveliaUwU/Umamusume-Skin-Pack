from hands132 import *
from flex import test
from scipy.spatial import cKDTree
for n in names:
 def part(k):return next(Path('better').rglob(n+'_'+k+'.bundle'))
 e,o,m,b,a,data,v,w,i=read(part('hand'))
 assert np.isfinite(v).all() and np.isfinite(uv(data,v)).all() and np.allclose(w.sum(1),1) and w.min()>=0 and i.min()>=0 and i.max()<len(a)
 t=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
 assert len(np.unique(t))==len(v) and t.max()<len(v)
 assert all((i[:,0]==j).any() for j in range(40) if j%20>=5)
 r=next(q.read() for q in e.objects if q.type.name=='SkinnedMeshRenderer')
 for mat in r.m_Materials:
  z=mat.deref().read()
  tex=next(y.m_Texture.deref().read() for x,y in z.m_SavedProperties.m_TexEnvs if x=='_MainTex')
  assert tex.m_Width==1024 and len(tex.image_data)==4194304
 for sub in m.m_SubMeshes:
  g=np.frombuffer(bytes(m.m_IndexBuffer),'<u2',offset=sub.firstByte,count=sub.indexCount)
  assert g.min()==sub.firstVertex and g.max()-g.min()+1==sub.vertexCount
 for k in ('lower','upper'):
  E,O,M,B,A,D,V,W,I=read(part(k));assert np.isfinite(V).all() and np.allclose(W.sum(1),1)
  if k=='lower':L=V.copy();lw=W.copy();li=I.copy()
 def mask(P):
  x,y,z=P[:,:3].T;return (abs(x)<.155)&(abs(y)<.15)&(z>.95)&(z<1.32)
 s=mask(V);l=mask(L);dist,ix=cKDTree(L[l,:3]).query(V[s,:3])
 def weights(i,w):
  out=np.zeros((len(i),58));np.add.at(out,(np.arange(len(i))[:,None],i),w);return out
 wd=abs(weights(I[s],W[s])-weights(li[l],lw[l])[ix]).sum(1)
 assert sum(dist<.0001)>0 and wd[dist<.0001].max()<.01
 print(n,'waist pairs',sum(dist<.0001),'finger stretch',test(part('upper'))[0] if n!='agnestachyon' else 'sleeve', 'max edge',np.linalg.norm(v[t[:,0],:3]-v[t[:,1],:3],axis=1).max())
