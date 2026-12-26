from geom import *
import shutil
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True).clip(1e-12)
def normals(p,t,g):
 x=p[t];n=unit(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]))
 out=np.zeros((g.max()+1,3))
 for j in range(3):
  u=unit(x[:,(j+1)%3]-x[:,j]);v=unit(x[:,(j+2)%3]-x[:,j])
  angle=np.arccos(np.clip((u*v).sum(1),-1,1))
  np.add.at(out,g[t[:,j]],angle[:,None]*n)
 return unit(out[g]),n
def patch(f):
 e,o,m,b,a,data,v,w,i=read(f)
 p=v[:,:3].astype(float)
 tri=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
 _,g=np.unique(p.round(6),axis=0,return_inverse=True)
 finger=np.array(['Digit' in s for s in b])[i[:,0]]
 if not finger.any():return
 orig,face=normals(p,tri,g)
 delta=np.zeros_like(p)
 for side in ['R','L']:
  for digit,ratio in [(1,.10),(2,.17 if side=='R' else .13)]:
   j=b.index('Base Human'+side+'Digit'+str(digit)+'1')
   idx=np.isin(i[:,0],[j,j+1,j+2])
   assert idx.any()
   root=a[j,:3,3]
   axis=unit(a[j+2,:3,3]-root)
   s=np.maximum(0,(p[idx]-root)@axis)
   fade=np.clip(s/.032,0,1)
   # Spread the flexion across each short finger instead of concentrating it at the tip.
   if digit==2:
    chain=np.array([j,j+1,j+2])
    active=np.flatnonzero(idx)[s>.030]
    old=np.column_stack([np.sum(w[active]*(i[active]==k),1) for k in chain])
    blend=old@np.array([[.99,.01,0],[.15,.84,.01],[0,.24,.76]])
    blend/=blend.sum(1,keepdims=True)
    order=(-blend).argsort(1)
    w[active,:3]=np.take_along_axis(blend,order,1)
    i[active,:3]=chain[order]
    w[active,3]=0;i[active,3]=0
   delta[idx]=-ratio*(s*fade)[:,None]*axis
 # Keep coincident UV seams welded.
 d=np.zeros((g.max()+1,3));np.add.at(d,g,delta)
 d=(d/np.bincount(g)[:,None])[g]
 pos=p+d
 new,n=normals(pos,tri,g)
 changed=np.linalg.norm(d,axis=1)>0
 valid=finger&(np.linalg.norm(new,axis=1)>.9)
 v[changed,:3]=pos[changed]
 norm=unit(.25*v[valid,3:6]+.75*new[valid])
 tan=v[valid,6:9].copy();tan=unit(tan-(tan*norm).sum(1)[:,None]*norm)
 v[valid,3:6]=norm;v[valid,6:9]=tan
 assert np.isfinite(v).all()
 sel=changed[tri].any(1)
 print(f.stem,'inverted',np.sum((face[sel]*n[sel]).sum(1)<0),'seam',sum(changed&~finger))
 m.m_VertexData.m_DataSize=bytes(data)
 o.save_typetree(m)
 (Path('sk133')/f.relative_to('sk132')).write_bytes(e.file.save(packer='lz4'))
if __name__=='__main__':
 shutil.copytree('sk132','sk133',dirs_exist_ok=True)
 for f in sorted(Path('sk132').rglob('*.bundle')):
  if f.stem.endswith(('_upper','_hand')):patch(f)
