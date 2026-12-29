from geom import *
from UnityPy.classes import MeshBlendShape as Shape,MeshBlendShapeChannel as Channel,BlendShapeVertex as Delta,Vector3f as V
import zlib,sys
def ramp(x):
 t=np.clip(x,0,1);return t*t*(3-2*t)
def bake(f,dest):
 e,o,m,b,a,data,v,w,i=read(f)
 p=v[:,:3].astype(float);x,y,z=p.T;ax=abs(x)
 smr=next(q for q in e.objects if q.type.name=='SkinnedMeshRenderer');r=smr.read()
 t=m.m_Shapes;assert not t.channels
 masks={}
 for sub,mat in zip(m.m_SubMeshes,r.m_Materials):
  k=mat.deref().read().m_Name.split('_')[-2];mask=np.zeros(len(v),bool);mask[np.frombuffer(bytes(m.m_IndexBuffer),'<u2',offset=sub.firstByte,count=sub.indexCount)]=True
  masks[k]=mask
 def add(name,dx=0,dy=0,dz=0):
  d=np.stack(np.broadcast_arrays(dx,dy,dz,x)[:3],1)
  inds=np.where(np.linalg.norm(d,axis=1)>1e-6)[0]
  assert len(inds)>0 and np.isfinite(d).all(),(f,name)
  t.channels.append(Channel(frameCount=1,frameIndex=len(t.shapes),name=name,nameHash=zlib.crc32(name.encode())))
  t.shapes.append(Shape(firstVertex=len(t.vertices),hasNormals=False,hasTangents=False,vertexCount=len(inds)))
  t.fullWeights.append(100.)
  t.vertices.extend(Delta(index=int(j),normal=V(),tangent=V(),vertex=V(*map(float,d[j]))) for j in inds)
 if '_head.' in f.name:
  eyes=masks['eye'];face=masks['face'];hair=masks['hair']
  mid=(z[eyes].max()+z[eyes].min())/2;h=np.ptp(z[eyes])*.5
  cx=(ax[eyes].min()+ax[eyes].max())*.5
  limit=ax[eyes].max()
  region=(eyes|face)*ramp((-y-.042)/.028)*ramp((ax-.002)/.014)*ramp((limit+.021-ax)/.017)
  target=mid-h*.32+(.004*((ax-cx)/.025)**2)
  close=region*ramp((h+.025-abs(z-mid))/.021)
  add('UMA_Blink',dz=(target-z)*close*.97,dy=eyes*.006)
  mouth=z[face].min()+.042
  lift=face*ramp((-y-.065)/.024)*np.exp(-((z-mouth)/.014)**2-((ax-.017)/.012)**2)
  add('UMA_Smile',dx=np.sign(x)*lift*.002,dz=lift*.0038+region*ramp((.02-abs(z-mid+h))/.015)*.002)
  ears=hair*ramp((z-mid-.117)/.115)*ramp((ax-.015)/.025)*ramp((.16-ax)/.045)
  add('UMA_Ears',dx=np.sign(x)*ears*.013,dy=ears*.023,dz=-ears*.004)
  strand=hair*np.maximum(ramp((mid+.025-z)/.41),ramp((y-.06)/.24))*(1-ramp((z-mid-.05)/.07))
  add('UMA_Hair',dx=strand*.063,dy=strand*x*.09)
  add('UMA_HairBack',dy=strand*.048,dz=strand*.012)
 elif '_lower.' in f.name:
  tail=masks['tail'];taper=tail*ramp((z[tail].max()-z)/max(.15,np.ptp(z[tail])))
  add('UMA_Tail',dx=.155*taper)
  add('UMA_TailLift',dy=.079*taper,dz=.045*taper)
 elif '_upper.' in f.name:
  torso=(w*((i>=11)&(i<=14))).sum(1)
  fit=torso*ramp((z-1.20)/.09)*ramp((1.62-z)/.085)*ramp((.242-ax)/.075)
  # Negative Y faces forward. Preserve the neck, sleeves and lower hem.
  # Leave loose cape panels and distant fabric outside the fitting zone.
  close=ramp((.305-abs(y))/.135)
  fit*=close
  front=ramp((.04-y)/.085)
  upper=close*torso*ramp((z-1.10)/.12)*ramp((1.64-z)/.08)*ramp((.241-ax)/.067)
  add('UMA_Fit',dx=-x*.10*upper,dy=-y*(.105+.052*front)*upper)
  # Taper around the back panel, with a much smaller adjustment under each strap.
  strap=ramp((ax-.038)/.048)*ramp((.186-ax)/.046)*ramp((z-1.30)/.17)
  pack=upper*((1-front)*.132+front*strap*.075)
  add('UMA_Pack',dx=-x*.36*pack,dy=-y*pack)
  # Chest rigs leave the lower waist alone.
  web=fit*ramp((z-1.20)/.105)*(.3+.70*front)
  add('UMA_Webbing',dx=-x*.10*web,dy=-y*.14*web)
 else:
  # Smooth skinning transitions only across neighboring joints of the same finger.
  old=w.copy();ids=i.copy();changes=0
  for base in (0,20):
   for j in range(base+5,base+20):
    k=j-1 if (j-base-5)%3 else base+4
    axis=a[j,:3,3]-a[k,:3,3];axis/=max(np.linalg.norm(axis),1e-7)
    dist=(p-a[j,:3,3])@axis
    for u in np.flatnonzero(np.isin(ids[:,0],[j,k])&(abs(dist)<.009)&(np.linalg.norm(p-a[j,:3,3],axis=1)<.013)):
     if k==base+4 and ids[u,0]==k:continue
     mix=.22*(1-abs(dist[u])/.009)
     weights={int(bone):float(q)*(1-mix) for bone,q in zip(ids[u],old[u]) if q>0}
     q=ramp(.5+dist[u]/.018)
     for bone,alpha in [(k,1-q),(j,q)]:weights[bone]=weights.get(bone,0)+mix*alpha
     pairs=sorted(weights.items(),key=lambda x:-x[1])[:4]
     w[u]=0;i[u]=0
     for l,(bone,weight) in enumerate(pairs):w[u,l]=weight;i[u,l]=bone
     w[u]/=w[u].sum();changes+=1
  assert changes and np.allclose(w.sum(1),old.sum(1),atol=.001)
  m.m_VertexData.m_DataSize=bytes(data)
  print(f.stem,'joints',changes,flush=True)
 if t.channels:
  r.m_BlendShapeWeights=[0.]*len(t.channels)
  for key in 'xyz':setattr(r.m_AABB.m_Extent,key,getattr(r.m_AABB.m_Extent,key)+.18)
  smr.save_typetree(r)
 o.save_typetree(m);dest.parent.mkdir(exist_ok=True,parents=True);dest.write_bytes(e.file.save(packer='lz4'))
 test=read(dest)[2];assert len(test.m_Shapes.channels)==len(t.channels)
if __name__=='__main__':
 root=Path(sys.argv[1])
 for f in sorted(root.rglob('*.bundle')):
  if not sys.argv[3:] or f.stem.split('_')[0] in sys.argv[3:]:bake(f,Path(sys.argv[2])/f.relative_to(root))
