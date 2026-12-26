from grip135 import *
def measure(f):
 e,o,m,b,a,data,v,w,i=read(f)
 tri=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').astype(int).reshape(-1,3)
 sel=np.isin(i[:,0],[5,6,7])
 _,g=np.unique(v[:,:3].round(6),axis=0,return_inverse=True)
 ns,fn=normals(v[:,:3].astype(float),tri,g)
 edges={}
 ang=[]
 for k in np.flatnonzero(sel[tri].all(1)):
  for l,r in zip(tri[k],np.roll(tri[k],1)):
   key=tuple(sorted([g[l],g[r]]))
   if key in edges:ang.append(np.rad2deg(np.arccos(np.clip(fn[k]@edges[key],-1,1))))
   else:edges[key]=fn[k]
 return np.percentile(ang,[50,90,95]),v,w,i
for f in sorted(Path('sk135').rglob('*hand.bundle')):
 old,x,w,i=measure(Path('sk134')/f.relative_to('sk135'))
 new,y,z,j=measure(f)
 n=len(x);fixed=(i[:,0]>=8)|(i[:,0]<4)
 assert np.array_equal(x[fixed],y[:n][fixed]) and np.array_equal(w[fixed],z[:n][fixed]) and np.array_equal(i[fixed],j[:n][fixed])
 print(f.stem,old.round(1),new.round(1),np.linalg.norm(x[:,:3]-y[:n,:3],axis=1).max()*1000)
