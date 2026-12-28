"""Rebuild 1.4.0 from a clean 1.3.5 bundle tree. No rig or first-person changes."""
from geom import read,Path,np
from scipy.interpolate import PchipInterpolator
import shutil,sys
# Waist lift (mm), head scale, torso width, palm correction, sleeve taper.
profiles={
'goldship':(51,1.035,.938,.18,.065),
'staygold':(53,1.055,.938,.18,.065),
'agnestachyon':(33,1.045,.975,.12,.045),
'daiwascarlet':(34,1.04,.97,.105,.045),
'hishiamazon':(29,1.035,.986,.105,.04),
'inarione':(38,1.055,.978,.115,.025),
'naritabrian':(32,1.04,.973,.105,.04),
'oguricap':(34,1.04,.974,.105,.04),
'symbolirudolf':(31,1.035,.977,.105,.045),
'tamamocross':(38,1.055,.972,.115,.045),
'tmoperao':(34,1.04,.974,.105,.04),
'tokaiteio':(37,1.05,.971,.11,.04)}
def ramp(t):
 t=np.clip(t,0.,1.);return t*t*(3.-2.*t)
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)
def box(bb,p):
 lo=p.min(0)-.003;hi=p.max(0)+.003
 for j,k in enumerate('xyz'):
  setattr(bb.m_Center,k,float((hi[j]+lo[j])/2))
  setattr(bb.m_Extent,k,float((hi[j]-lo[j])/2))
def rebuild(path,dest,skin,part):
 e,o,m,b,a,data,v,w,i=read(path)
 assert len(b)==58 and m.m_Name==skin+'_'+part+'_mesh'
 orig=v[:,:3].astype(float)
 lift,hs,width,short,taper=profiles[skin]
 duo=skin in ('goldship','staygold')
 lift/=1000.
 # Restore the vertical compression of the original conversion, keeping soles fixed.
 knots=[-.15,.08,.56,1.01,1.155,1.33,1.49,1.56,1.63,2.35]
 dz=np.array([0,0,.88,1,.55,.27,.04,.04,.04,.04])*lift
 height=PchipInterpolator(knots,dz)
 def deform(p):
  x,y,z=p.T
  q=p.copy()
  if part=='head':
   # Hair tips stay close to the back of the costume. Preserve face aspect ratio.
   pivot=np.array([.001,.020,1.59])
   return p+(p-pivot)*(hs-1)*ramp((z-1.1)/.42)[:,None]+[0,0,.005]
  # Same continuous mapping on both sides of the top/bottom cut.
  side=np.where(x<0,-1.,1.)
  lateral=abs(x)
  arm=ramp((lateral-.118)/.145)*ramp((1.58-z)/.165+.39)*ramp((z-1.02)/.22)*ramp((.235-y)/.17)
  core=(1.-arm)*ramp((z-.10)/.85)*(1.-ramp((z-1.40)/.16))
  q[:,0]+=x*(width-1)*core
  q[:,2]+=height(z)*(1-arm)
  # Reduce blocky upper arm width while keeping the elbow and weapon grips anchored.
  for j,sg in [(17,-1),(38,1)]:
   A,B,C=a[[j,j+1,j+4],:3,3]
   def radial(u,t):
    d=t-u
    f=((p-u)@d)/(d@d)
    center=u+f[:,None]*d
    return p-center,f
   r1,t1=radial(A,B);r2,t2=radial(B,C)
   blend=ramp((t1-.68)/.49)[:,None]
   delta=r1*(1-blend)+r2*blend
   plane=np.linalg.norm(delta,axis=1)
   gate=arm*(side==sg)*ramp((t1+.16)/.5)*(1-ramp((plane-.074)/.10))
   q-=delta*(taper*gate*(1-ramp((t2-.75)/.3)))[:,None]
   # Use the wrist pivot for distal length, a much smaller adjustment at the palm.
   axis=a[j+11,:3,3]-C;axis/=np.linalg.norm(axis)
   along=(p-C)@axis
   radius=p-C-along[:,None]*axis
   weight=(side==sg)*ramp((along+.035)/.117)*ramp((-y-.315)/.12)
   factor=short*(.22+.78*ramp((along-.038)/.147))
   if not duo and skin!="agnestachyon":
    factor=short*.14*ramp((along-.167)/.046)
    weight*=ramp((along-.167)/.046)
   q-=weight[:,None]*(axis*(factor*along)[:,None]+radius*(short*.47))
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
 print(skin,part,len(v),round(np.linalg.norm(new-orig,axis=1).max()*1000,1),flush=True)
if __name__=='__main__':
 root=Path(sys.argv[1]);out=Path('bundles')
 assert root.resolve()!=out.resolve()
 for skin in sys.argv[2:] or profiles:
  for part in ('head','upper','lower','hand'):
   f=next((root/skin).rglob(skin+'_'+part+'.bundle'))
   target=out/f.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True)
   if part=='hand':shutil.copyfile(f,target)
   else:rebuild(f,target,skin,part)
