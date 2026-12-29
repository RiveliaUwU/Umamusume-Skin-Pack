"""Append RC channels to existing 1.5.0 beta 4 bundles, preserving all prior channels."""
from models import *
def extend(f,out):
 e,o,m,b,a,data,v,w,i=read(f)
 x,y,z=v[:,:3].astype(float).T;ax=abs(x)
 smr=next(q for q in e.objects if q.type.name=='SkinnedMeshRenderer');r=smr.read()
 t=m.m_Shapes;old=len(t.channels)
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
  mid=(z[eyes].max()+z[eyes].min())*.5
  scale=(mid-min(z[face]))/.107
  # The densest part of the central lip loops is the neutral closing line.
  chin=min(z[face]); est=chin+.036*scale
  zone=face&(ax<.011)&(y<-.079)&(abs(z-est)<.013)
  lip=np.median(z[zone]) if zone.sum()>6 else est
  lower=ramp((lip+.001-z)/.004)
  jaw=face*ramp((-y-.052)/.036)*ramp((.045-ax)/.034)*ramp((.021+lip-z)/.019)
  lips=face*ramp((-y-.065)/.026)*np.exp(-((z-lip)/.010)**2-(ax/.019)**2)
  add('UMA_Talk',dx=-x*lips*.10,dy=lips*.0009,dz=-.0068*lower*jaw+.0016*lips*(1-lower))
  add('UMA_Focus',dz=-.0038*face*ramp((-y-.045)/.03)*np.exp(-((z-mid-.027)/.017)**2-((ax-.025)/.023)**2)-.003*lips*(ax/.018))
  add('UMA_LookX',dx=eyes*.0041,dy=-np.sign(x)*eyes*.00055)
  add('UMA_LookY',dz=eyes*.0025)
  cap=hair*ramp((z-mid+.022)/.088)*ramp((mid+.205-z)/.060)*ramp((.22-y)/.08)
  add('UMA_Helmet',dx=-x*cap*.105,dy=-y*cap*.115,dz=-cap*.016)
  loose=hair*ramp((mid-.04-z)/.22)*ramp((y-.015)/.09)
  add('UMA_ClearPack',dy=loose*.058,dz=loose*.031)
  print(f.stem,'mouth above chin',round((lip-chin)*1000,1),flush=True)
 else:
  torso=(w*((i>=11)&(i<=14))).sum(1)
  breath=torso*ramp((z-1.10)/.24)*ramp((1.57-z)/.11)*ramp((.22-ax)/.09)*ramp((.1-y)/.15)
  add('UMA_Breathe',dx=x*.014*breath,dy=-.005*breath,dz=.0028*breath)
 r.m_BlendShapeWeights=[0.]*len(t.channels)
 smr.save_typetree(r);o.save_typetree(m)
 out.parent.mkdir(exist_ok=True,parents=True);out.write_bytes(e.file.save(packer='lz4'))
 test=read(out)[2];assert len(test.m_Shapes.channels)==old+(6 if '_head.' in f.name else 1)
 assert len(test.m_Shapes.fullWeights)==len(test.m_Shapes.channels)
if __name__=='__main__':
 root=Path(sys.argv[1])
 for f in sorted(root.rglob('*.bundle'),key=lambda f:('oguri' not in f.name,str(f))):
  if f.stem.endswith(('_head','_upper')):extend(f,Path(sys.argv[2])/f.relative_to(root))
