from refit import *
from pose import pose
from roster import skins
def apply(src,dest,part,skin):
 _,_,_,headshift,lift,sleeve=skins[skin]
 e,o,m,b,a,data,v,w,i=read(src)
 orig=v[:,:3].astype(float)
 if part=='upper':
  pos,rr=pose(a,'T')
  armWeight=(w*(i>=16)).sum(1)
  M=(w[:,:,None,None]*rr[i]).sum(1)
  off=(w[:,:,None]*(pos[i]-np.einsum('nkij,nkj->nki',rr[i],a[i,:3,3]))).sum(1)
 def deform(p):
  x,y,z=p.T
  q=p.copy()
  if part=='head':
   pivot=np.array([.001,.02,1.675])
   return p+((p-pivot)*[.112,.082,.083]+[0,0,-.008])*headshift*ramp((z-1.29)/.26)[:,None]
  if part=='upper':
   t=np.einsum('nij,nj->ni',M,p)+off
   u=abs(t[:,0])
   arm=ramp((u-.125)/.085)
   wrist=1-ramp((u-.59)/.098)
   if skin!='oguricap':
    arm=arm*ramp(armWeight/.9)
   alpha=arm*wrist*sleeve
   # Restore the width of the sleeve after the visual skeleton contracts.
   dz=(t[:,2]-1.476)*.118
   dz+=.017*np.exp(-((u-.348)/.072)**2)+.004*np.exp(-((u-.245)/.074)**2)-.003*np.exp(-((u-.476)/.055)**2)
   dy=(t[:,1]-.046)*.105
   disp=np.c_[u*0,dy,dz]*alpha[:,None]
   q+=np.linalg.solve(M,disp[:,:,None])[:,:,0]
  else:arm=0
  # Identical field at the waist seam and no change to the soles.
  q[:,2]+=lift*ramp((z-.985)/.146)*(1-ramp((z-1.23)/.215))*(1-arm)
  q[:,0]+=x*.054*(lift/.039)*ramp((z-.9)/.22)*(1-ramp((z-1.34)/.14))*(1-arm)
  return q
 new=deform(orig)
 # Inverse transpose transports the original, authored split normals.
 J=np.stack([(deform(orig+axis)-deform(orig-axis))/.00002 for axis in np.eye(3)*.00001],axis=2)
 assert np.linalg.det(J).min()>.12
 v[:,:3]=new
 v[:,3:6]=unit(np.linalg.solve(J.transpose(0,2,1),v[:,3:6,None])[:,:,0])
 tan=np.einsum('nij,nj->ni',J,v[:,6:9])
 v[:,6:9]=unit(tan-(tan*v[:,3:6]).sum(1,keepdims=True)*v[:,3:6])
 ix=np.frombuffer(bytes(m.m_IndexBuffer),'<u2')
 box(m.m_LocalAABB,new)
 for sub in m.m_SubMeshes:
  t=ix[sub.firstByte//2:sub.firstByte//2+sub.indexCount];box(sub.localAABB,new[t])
 for j,bb in enumerate(m.m_BonesAABB):
  sel=((i==j)&(w>0)).any(1)
  if not sel.any():continue
  pp=(np.c_[new[sel],np.ones(sel.sum())]@np.linalg.inv(a[j]).T)[:,:3]
  for k,key in enumerate('xyz'):
   setattr(bb.m_Min,key,float(pp[:,k].min()-.003));setattr(bb.m_Max,key,float(pp[:,k].max()+.003))
 m.m_VertexData.m_DataSize=bytes(data);o.save_typetree(m)
 for obj in e.objects:
  if obj.type.name=='SkinnedMeshRenderer':
   smr=obj.read()
   for key in 'xyz':
    setattr(smr.m_AABB.m_Extent,key,getattr(smr.m_AABB.m_Extent,key)+.065)
   obj.save_typetree(smr)
 dest.write_bytes(e.file.save(packer='lz4'))

def build(skin):
 for part in ['head','upper','lower','hand']:
  f=next((Path('base')/skin).rglob(skin+'_'+part+'.bundle'))
  out=Path('bundles')/f.relative_to('base')
  out.parent.mkdir(exist_ok=True,parents=True)
  if part=='hand':shutil.copyfile(f,out);continue
  if skin=='oguricap' and part=='upper':
   from oguri import patch
   patch(f,out);f=out
  apply(f,out,part,skin)
  _,_,M,B,A,D,V,W,I=read(out)
  _,_,m,b,a,d,v,w,i=read(next((Path('base')/skin).rglob(out.name)))
  assert np.isfinite(V).all() and np.array_equal(i,I) and np.array_equal(w,W)
  assert m.m_IndexBuffer==M.m_IndexBuffer and np.array_equal(a,A) and b==B
  assert d[len(v)*40:]==D[len(V)*40:]
 print(skin,'validated',flush=True)
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(3) as pool:list(pool.map(build,sys.argv[1:] or skins))
