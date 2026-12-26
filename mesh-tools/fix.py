from geom import *
from scipy.spatial.transform import Rotation
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True).clip(1e-10)
def rot(x,y):
 x=unit(x);y=unit(y);axis=np.cross(x,y)
 return Rotation.from_rotvec(unit(axis)*np.arccos(np.clip(x@y,-1,1))).as_matrix()
def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
base=np.array([[[-353,-454,1395],[-339,-472,1398],[-324,-500,1397],[-306,-510,1419]],
[[-375,-506,1410],[-372,-540,1407],[-366,-560,1401],[-376,-584,1409]],
[[-393,-503,1394],[-390,-544,1389],[-383,-563,1380],[-392,-591,1384]],
[[-407,-499,1379],[-405,-534,1368],[-398,-549,1356],[-412,-575,1355]],
[[-414,-490,1357],[-412,-514,1349],[-407,-524,1339],[-416,-542,1336]]],float)
def patch(f):
 e,o,m,b,a,data,v,w,i=read(f)
 p=v[:,:3].astype(float)*1000;new=p.copy();norm=v[:,3:6].astype(float);tan=v[:,6:9].astype(float)
 mx=[];prior=[]
 for off in [0,21]:
  for num in range(5):
   j=22+off+3*num
   assert b[j].endswith('Digit'+str(num+1)+'1')
   idx=(i[:,0]==j+2)&(w[:,0]>.95)
   if not idx.any():continue
   src=base[num].copy()
   if off:src[:,0]=2-src[:,0];src[:,1:]+=.5
   dst=a[j:j+3,:3,3]*1000
   # Estimate local rig scale from the two bend rings.
   for r in [1,2]:
    ring=((i==j+r)&(w>0)).any(1)&((i==j+r-1)&(w>0)).any(1)
    if ring.sum()>=5:
     delta=(p[ring].mean(0)-src[r]).clip(-4,4)
     src[r]+=delta
     if r==2:src[3]+=delta
   d=np.vstack((dst,dst[2]-a[j+2,:3,0]*[26,24,26,24,19][num]))
   for r in range(3):
    wt=np.sum((i==j+r)*w,axis=1);sel=wt>0
    x=src[r+1]-src[r];y=d[r+1]-d[r];R=rot(x,y)
    dif=p[sel]-src[r];u=unit(x)
    pos=d[r]+dif@R.T+np.outer(dif@u,y/np.linalg.norm(x)-R@u)
    alpha=wt[sel,None]
    new[sel]+=alpha*(pos-p[sel])
    for result,orig in [(norm,v[:,3:6]),(tan,v[:,6:9])]:
     result[sel]+=alpha*(orig[sel]@R.T-orig[sel])
   mx.append(np.linalg.norm(new[idx].mean(0)-d[2]))
   prior.append(np.linalg.norm(p[idx].mean(0)-d[2]))
 if not mx:return
 # Correct finger-web vertices assigned to adjacent finger chains.
 from scipy.interpolate import RBFInterpolator
 for off in [0,21]:
  left=21+off;start=left+1
  bones=np.arange(start,start+15).reshape(5,3)
  ix=np.flatnonzero((i[:,0]>=left)&(i[:,0]<=left+15))
  src=base.copy()
  if off:src[:,:,0]=2-src[:,:,0];src[:,:,1:]+=.5
  scale=np.clip((np.median(p[i[:,0]==start+8,1])+419)/(-582+419),.95,1.04)
  src[:,:,1]=(src[:,:,1]+419)*scale-419
  dst=a[bones,:3,3]*1000
  palm=a[left,:3,3]*1000
  control=np.vstack((src[:,:2].reshape(-1,3),palm,palm+[0,0,30],palm+[0,0,-30],palm+[30,0,0],palm+[-30,0,0]))
  change=np.vstack(((dst[:,:2]-src[:,:2]).reshape(-1,3),np.zeros((5,3))))
  warp=RBFInterpolator(control,change,smoothing=3,kernel='thin_plate_spline')
  points=p[ix]
  dist=[]
  for line in src:
   u=line[1:]-line[:-1];dif=points[:,None]-line[:-1]
   proj=(dif*u).sum(2)/(u*u).sum(1)
   dist.append(np.linalg.norm(dif-u*proj.clip(0,1)[:,:,None],axis=-1).min(1))
  close=np.argmin(dist,axis=0)
  first=(i[ix,0]-start)//3
  bad=(first>=0)&(first!=close)&((i[ix,0]-start)%3==0)&(points[:,1]<-495)&(close>0)&(first>0)
  for loc in np.flatnonzero(bad):
   k=ix[loc];i[k]=[bones[close[loc],0],0,0,0];w[k]=[1,0,0,0]
  ratio=smooth((src[close,1,1]-points[:,1]+12)/18)
  ratio[bad]=0
  fall=smooth((-points[:,1]-424)/40)
  mapped=points+warp(points)*fall[:,None]
  new[ix]=mapped+(new[ix]-mapped)*ratio[:,None]
 sel=np.linalg.norm(new-p,axis=1)>1e-5
 tri=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
 tri=tri[sel[tri].any(1)]
 ed=np.unique(np.sort(np.vstack([tri[:,[0,1]],tri[:,[0,2]],tri[:,[1,2]]]),1),axis=0)
 def lens(p):return np.linalg.norm(p[ed[:,0]]-p[ed[:,1]],axis=1)
 ratio=lens(new)/lens(p).clip(.01)
 print(f.stem,'tip',round(np.mean(prior),1),round(np.mean(mx),1),'edges',np.percentile(ratio,[1,50,99,100]).round(2),'longest',round(max(lens(new)),1))
 v[sel,:3]=new[sel]/1000;v[sel,3:6]=unit(norm[sel]);v[sel,6:9]=unit(tan[sel])
 if f.stem.startswith('tamamocross'):
  # Let the jacket hem follow the hips, with a smooth transition to the spine.
  t=(p[:,2]<1220)&(i[:,0]==12)&(abs(p[:,0])<250)
  z=p[t,2];lo=smooth((z-990)/165);hi=smooth((z-1080)/140)
  weights=np.stack([(1-lo)*(1-hi),lo*(1-hi),hi,np.zeros_like(z)],1)
  order=(-weights).argsort(1)
  w[t]=np.take_along_axis(weights,order,1);i[t]=np.array([0,11,12,0])[order]
 for box in (m.m_LocalAABB,m.m_SubMeshes[0].localAABB):
  for k,key in enumerate('xyz'):
   setattr(box.m_Extent,key,float(max(getattr(box.m_Extent,key),abs(v[:,k]-getattr(box.m_Center,key)).max()+.002)))
 m.m_VertexData.m_DataSize=bytes(data)
 o.save_typetree(m)
 out=Path('corrected')/f;out.parent.mkdir(exist_ok=True,parents=True)
 out.write_bytes(e.file.save(packer='lz4'))
for f in Path('SPT_Runtime').rglob('*upper.bundle'):patch(f)
