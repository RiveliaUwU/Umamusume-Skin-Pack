"""Rebuild just the helmet channel on RC1 heads. Neutral geometry remains identical."""
from models import *
def shape(f,out):
 e,o,m,b,a,data,v,w,i=read(f)
 x,y,z=v[:,:3].astype(float).T;ax=abs(x)
 r=next(q for q in e.objects if q.type.name=='SkinnedMeshRenderer').read()
 t=m.m_Shapes
 masks={}
 for sub,mat in zip(m.m_SubMeshes,r.m_Materials):
  k=mat.deref().read().m_Name.split('_')[-2];mask=np.zeros(len(v),bool);mask[np.frombuffer(bytes(m.m_IndexBuffer),'<u2',offset=sub.firstByte,count=sub.indexCount)]=True
  masks[k]=mask
 hair=masks['hair'];face=masks['face'];eye=masks['eye']
 mid=.5*(z[eye].min()+z[eye].max())
 h=z-mid
 # Tuck the cap and temple locks, keep the visible fringe, ear tips and ponytail.
 heavy=f.stem.split('_')[0] in ('oguricap','tokaiteio','inarione','hishiamazon','daiwascarlet','goldship','tmoperao')
 rear=ramp((y+.065)/.12)
 lower=ramp((h-.018+rear*.066)/.046)
 upper=1-ramp((h-.127)/.049)
 tail=1-ramp((y-.128)/.092)
 shell=hair*lower*upper*tail*(1-ramp((ax-.142)/.089))
 # Project only the outer hair into a rounded inner liner in head coordinates.
 rx=.094 if heavy else .096
 ry=.112
 rz=.099
 radius=np.sqrt((x/rx)**2+((y-.004)/ry)**2+(np.maximum(h-.009,0)/rz)**2)
 shrink=np.clip(1-1/np.maximum(radius,1),0,.46)
 k=shell*np.maximum(shrink,.045)
 dx=-x*k;dy=-(y-.004)*k;dz=-np.maximum(h-.009,0)*k
 dx=np.clip(dx,-.052,.052);dy=np.clip(dy,-.052,.052);dz=np.maximum(dz,-.044)
 # Small amount of clearance at the crown without moving facial features.
 crown=face*ramp((h-.048)/.053)
 dz-=crown*np.maximum(0,h-.097)*.70
 dx-=crown*x*.035
 delta=np.stack((dx,dy,dz),1);ind=np.flatnonzero(np.linalg.norm(delta,axis=1)>1.e-6)
 idx=next(c.frameIndex for c in t.channels if c.name=='UMA_Helmet')
 sh=t.shapes[idx];begin=sh.firstVertex;count=sh.vertexCount
 assert len(ind)>0 and np.isfinite(delta).all() and not np.any(delta[eye])
 assert not np.any(delta[hair&(h>.18)])
 t.vertices[begin:begin+count]=[Delta(index=int(j),normal=V(),tangent=V(),vertex=V(*map(float,delta[j]))) for j in ind]
 sh.vertexCount=len(ind)
 for later in t.shapes[idx+1:]:later.firstVertex+=len(ind)-count
 assert sum(s.vertexCount for s in t.shapes)==len(t.vertices)
 o.save_typetree(m);out.parent.mkdir(exist_ok=True,parents=True);out.write_bytes(e.file.save(packer='lz4'))
 new=read(out)[2]
 assert bytes(new.m_VertexData.m_DataSize)==bytes(m.m_VertexData.m_DataSize)
 assert new.m_Shapes.shapes[idx].vertexCount==len(ind)
 print(f.stem,len(ind),np.round(np.abs(delta).max(0)*1000,1),flush=True)
if __name__=='__main__':
 root=Path(sys.argv[1])
 for f in root.rglob('*head.bundle'):shape(f,Path(sys.argv[2])/f.relative_to(root))
