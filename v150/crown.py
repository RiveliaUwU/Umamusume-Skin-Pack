"""Refine the RC2 UMA_Helmet channel only. Dimensions in model metres."""
from models import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def shape(f,out):
 e,o,m,b,a,data,v,w,i=read(f)
 x,y,z=v[:,:3].astype(float).T;ax=abs(x)
 r=next(q for q in e.objects if q.type.name=='SkinnedMeshRenderer').read()
 t=m.m_Shapes
 mats={}
 for sub,mat in zip(m.m_SubMeshes,r.m_Materials):
  k=mat.deref().read().m_Name.split('_')[-2]
  mats[k]=np.frombuffer(bytes(m.m_IndexBuffer),'<u2',offset=sub.firstByte,count=sub.indexCount)
 mid=(z[mats['eye']].min()+z[mats['eye']].max())*.5
 h=z-mid
 a,b,c=mats['hair'].reshape(-1,3).T
 _,labels=connected_components(coo_matrix((np.ones(len(a)*2),(np.r_[a,b],np.r_[b,c])),shape=(len(x),len(x))),directed=False)
 hair=np.zeros(len(v),bool);hair[mats['hair']]=True
 # Group ear shells and attached ornaments independently from the scalp.
 lo=np.full(len(v),np.inf);hi=np.full(len(v),-np.inf)
 np.minimum.at(lo,labels,h);np.maximum.at(hi,labels,h)
 ear=hair&(lo[labels]>.105)&(hi[labels]>.202)
 pony=hair&(hi[labels]>.225)&(lo[labels]<-.2)&(y>.085)
 idx=next(c.frameIndex for c in t.channels if c.name=='UMA_Helmet')
 sh=t.shapes[idx];begin=sh.firstVertex;count=sh.vertexCount
 delta=np.zeros((len(v),3))
 for d in t.vertices[begin:begin+count]:delta[d.index]=[d.vertex.x,d.vertex.y,d.vertex.z]
 baseline=delta.copy()
 # Keep the transition away from the brow and taper it toward loose hair.
 central=(1-ramp((ax-.112)/.074))*(1-ramp((y-.140)/.085))*(1-ramp((-y-.111)/.062))
 layer=hair*central*ramp((h-.060)/.061)*(~ear)*(1-pony*ramp((y-.086)/.048))
 # Round the crown down continuously instead of releasing the topmost locks.
 width=.096;depth=.113
 rho=np.sqrt((x/width)**2+((y-.005)/depth)**2+(np.maximum(h-.009,0)/.096)**2)
 shrink=np.clip(1-1/np.maximum(rho,1),0,.66)
 projection=np.stack([-x*shrink,-(y-.005)*shrink,-np.maximum(h-.009,0)*shrink],axis=1)
 for j in range(3):
  target=np.where(abs(projection[:,j])>abs(delta[:,j]),projection[:,j],delta[:,j])
  delta[:,j]+=layer*(target-delta[:,j])
 # Keep the tips and widen the root transition to prevent floating ears.
 start=np.maximum(.137,lo[labels]+.003)
 end=np.maximum(.215,start+.062)
 root=ear*(1-ramp((h-start)/(end-start)))
 delta[:,2]-=root*np.maximum(0,h+delta[:,2]-.090)
 delta[:,0]-=root*.075*x
 area=hair&~ear&~pony&(ax<.100)&(y>-.10)&(y<.107)&(h>.09)
 assert area.any()
 print(f.stem, int(ear.sum()),round(1000*max((h+baseline[:,2])[area]),1),round(1000*max((h+delta[:,2])[area]),1),flush=True)
 assert not np.any((delta-baseline)[~hair]) and not np.any((delta-baseline)[ear&(h>=end)])
 assert np.isfinite(delta).all()
 ind=np.flatnonzero(np.linalg.norm(delta,axis=1)>1.e-6)
 t.vertices[begin:begin+count]=[Delta(index=int(j),normal=V(),tangent=V(),vertex=V(*map(float,delta[j]))) for j in ind]
 sh.vertexCount=len(ind)
 for later in t.shapes[idx+1:]:later.firstVertex+=len(ind)-count
 assert sum(s.vertexCount for s in t.shapes)==len(t.vertices)
 o.save_typetree(m);out.parent.mkdir(exist_ok=True,parents=True);out.write_bytes(e.file.save(packer='lz4'))
 new=read(out)[2]
 assert bytes(new.m_VertexData.m_DataSize)==bytes(m.m_VertexData.m_DataSize)
 assert new.m_Shapes.shapes[idx].vertexCount==len(ind)
if __name__=='__main__':
 root=Path(sys.argv[1])
 for f in root.rglob('*head.bundle'):shape(f,Path(sys.argv[2])/f.relative_to(root))
