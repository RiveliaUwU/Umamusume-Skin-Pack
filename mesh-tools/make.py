from hands132 import *
from finger133 import unit,normals
from PIL import Image
import uuid
def ramp(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
def gen(n):
 d=np.load(n+'.npz');src=d['v'];sw=d['w'];tri=d['tri'];mat=d['mat'];uvs=d['uv']
 bones={q[0]:np.array(q[1:],float) for q in map(str.split,open(n+'.bones'))}
 a=read(next(Path('out').rglob('oguricap_upper.bundle')))[4];target=a[:,:3,3]
 scale=1.61/bones['Head'][2];P=src*scale;P[:,1]-=.039
 z=P[:,2].copy()
 P[:,2]=np.interp(z,[0,.15,.62,1.07,1.18,1.5,1.61,2.2],[0,.14,.56,1.01,1.155,1.49,1.618,2.208])
 P[:,0]*=1.09
 W=np.zeros((len(P),58));tops={'Hip':0,'Waist':11,'Spine':12,'Chest':13,'Neck':14,'Head':15}
 for j,key in enumerate(d['b']):
  k=tops.get(key,15)
  if key.startswith(('Sp_Hi','Sp_Wa')):k=0
  if key.startswith('Sp_Ch'):k=13
  for side,r,h in [('R',1,17),('L',6,38)]:
   if not key.endswith('_'+side):
    if key.startswith('Sp_Kn') and '_'+side+'_' in key:k=r+2
    if key.startswith('Sp_Th') and '_'+side+'_' in key:k=r
    continue
   part=key.split('_')[0]
   k=dict(Thigh=r,Knee=r+2,Ankle=r+3,Toe=r+4,Shoulder=h-1,Arm=h,ShoulderRoll=h,Elbow=h+1,ArmRoll=h+3,Wrist=h+4).get(part,k)
   for l,digit in enumerate(['Thumb','Index','Middle','Ring','Pinky']):
    if part==digit:k=h+4+l*3+int(key.split('_')[1])
  W[:,k]+=sw[:,j]
 W/=W.sum(1,keepdims=True)
 headmat=2 if n=='goldship' else 6
 head=np.unique(tri[(mat>=headmat)&(mat<mat.max())]);W[head]=0;W[head,15]=1
 P[head]=(src[head]-bones['Head'])*scale+[0,.02,1.618]
 for side,sg,r,h in [('R',-1,1,17),('L',1,6,38)]:
  leg=W[:,r:r+5].sum(1)
  P[:,0]+=sg*leg*np.interp(z,[0,.15,.62,1.04],[.124,.116,.061,.008])
  P[:,1]+=leg*np.interp(z,[0,.15,.62,1.04],[-.016,.005,-.033,0])
  sk=np.array([('Skirt' in q or 'Jacket' in q) for q in d['b']])
  skirt=sw[:,sk].sum(1)*ramp((1.08-z)/.41)*ramp(sg*P[:,0]/.09)
  P[:,0]+=sg*.061*skirt
  alpha=.58*skirt
  W*=1-alpha[:,None];W[:,r]+=alpha
  arm=W[:,h:h+20].sum(1)
  shoulder,elbow,wrist=[bones[k+'_'+side] for k in ['Arm','Elbow','Wrist']]
  ang=sg*src[:,0]
  start,mid,end=sg*np.array([shoulder[0],elbow[0],wrist[0]])
  A,B,C=target[[h,h+1,h+4]]
  # map outstretched limbs into the game's bent rest pose
  def frame(F,guide):
   x=unit(F);y=unit(guide-x*(guide@x));return np.column_stack((x,y,np.cross(x,y)*sg))
  guide=np.array([sg*.64,0.,-.77])
  R=frame(B-A,np.array([sg*.65,.72,-.35]))
  S=frame(C-B,guide)
  T=frame(target[h+11]-C,guide)
  def place(orig,dest,rot,factor,width):
   q=src-orig;q[:,0]*=sg*factor;q[:,1:]*=width
   return q@rot.T+dest
  def mix(x,y,t):return x+(y-x)*t[:,None]
  up=place(shoulder,A,R,np.linalg.norm(B-A)/(mid-start),scale*1.10)
  fore=place(elbow,B,S,np.linalg.norm(C-B)/(end-mid),scale*1.13)
  palm=place(wrist,C,T,1.43*scale,1.26*scale)
  moves=np.zeros_like(P)
  for l,digit in enumerate(['Thumb','Index','Middle','Ring','Pinky']):
   for u in range(3):
    key=digit+'_0'+str(u+1)+'_'+side
    q=bones[key]-wrist;q[0]*=sg*1.43*scale;q[1:]*=1.26*scale
    j=h+5+l*3+u
    moves+=W[:,j,None]*(target[j]-C-T@q)
  palm+=moves*.79
  Q=mix(up,fore,ramp((ang-mid+.04/scale)*scale/.08))
  Q=mix(Q,palm,ramp((ang-end+.04/scale)*scale/.05))
  P=mix(P,Q,arm)
  mask=(ang>start*.6)&(ang<start*1.6)&(W[:,h-1]>.2)
  P[mask,0]+=sg*.019*W[mask,h-1]
 # lock duplicated seam vertices
 _,g=np.unique(src.round(6),axis=0,return_inverse=True)
 def weld(q):
  out=np.zeros((g.max()+1,q.shape[1]));np.add.at(out,g,q);return (out/np.bincount(g)[:,None])[g]
 P=weld(P);W=weld(W)
 I=(-W).argsort(1)[:,:4];W=np.take_along_axis(W,I,1);W/=W.sum(1,keepdims=True)
 ns,_=normals(P,tri,g);bad=np.linalg.norm(ns,axis=1)<.1;ns[bad]=[0,-1,0]
 body=mat<headmat;top=body&(z[tri].mean(1)>1.18)
 masks={'upper':[top],'lower':[body&~top,mat==mat.max()],'head':[(mat>=headmat)&(mat<mat.max()-3)|(mat==mat.max()-1),mat==mat.max()-3,mat==mat.max()-2],'hand':[]}
 assert np.all(np.sum([x for parts in masks.values() for x in parts],0)==1)
 for part,groups in masks.items():
  f=next(Path('out').rglob('oguricap_'+part+'.bundle'))
  e,o,m,b,bind,*_=read(f)
  for obj in e.objects:
   if obj.type.name=='Texture2D':
    tex=obj.read();kind=tex.m_Name.split('_')[-1]
    if 'unused' in tex.m_Name:continue
    pattern=dict(face='*face_diff*',body='*bdy*diff*',grip='*bdy*diff*',eye='*eye0*',hair='*hair_diff*',tail='*tail*diff*')[kind]
    img=Image.open(next(Path(n+'/textures').glob(pattern))).convert('RGBA')
    tex.set_image(img,target_format=4);obj.save_typetree(tex)
  if groups:
   ids=np.concatenate([tri[x] for x in groups]).ravel();uvv=np.vstack([uvs[x] for x in groups]).reshape(-1,2)
   _,idx,inv=np.unique(np.c_[ids,uvv],axis=0,return_index=True,return_inverse=True)
   ids=ids[idx];u=uvv[idx];t=inv.reshape(-1,3)
   p=P[ids];nn=ns[ids];w=W[ids];i=I[ids]
   qa,qb,qc=p[t].transpose(1,0,2);ua,ub,uc=u[t].transpose(1,0,2)
   du=ub-ua;dv=uc-ua;det=du[:,0]*dv[:,1]-du[:,1]*dv[:,0]
   tan=np.zeros_like(p);flip=np.zeros(len(p))
   tg=unit(((qb-qa)*dv[:,1,None]-(qc-qa)*du[:,1,None])*np.sign(det)[:,None])
   for col in t.T:np.add.at(tan,col,tg);np.add.at(flip,col,np.sign(det))
   tan-=nn*(nn*tan).sum(1,keepdims=True);small=np.linalg.norm(tan,axis=1)<1e-6
   tan[small]=np.cross(nn[small],np.eye(3)[np.argmin(abs(nn[small]),axis=1)])
   verts=np.c_[p,nn,unit(tan),np.where(flip<0,-1,1)]
   off=0
   for sub,sel in zip(m.m_SubMeshes,groups,strict=True):
    sub.firstByte=off*6;sub.indexCount=int(sel.sum()*3);arr=t[off:off+sel.sum()];off+=sel.sum()
    sub.firstVertex=int(arr.min());sub.vertexCount=int(arr.max()-arr.min()+1);bounds(sub.localAABB,p[arr.ravel()])
   bounds(m.m_LocalAABB,p);m.m_IndexBuffer=t.astype('<u2').tobytes()
   for j,box in enumerate(m.m_BonesAABB):
    sel=((i==j)&(w>0)).any(1)
    if not sel.any():continue
    pp=(np.c_[p[sel],np.ones(sel.sum())]@np.linalg.inv(bind[j]).T)[:,:3]
    for k,key in enumerate('xyz'):
     setattr(box.m_Min,key,float(pp[:,k].min()-.002));setattr(box.m_Max,key,float(pp[:,k].max()+.002))
   buf=verts.astype('<f4').tobytes();buf+=bytes(-len(buf)%16)+np.c_[u,u].astype('<f4').tobytes()+np.hstack([w.astype('<f4'),i.astype('<i4').view('<f4')]).tobytes()
   m.m_VertexData.m_VertexCount=len(p);m.m_VertexData.m_DataSize=buf;o.save_typetree(m)
   print(n,part,len(p),len(t),np.linalg.norm(qa-qb,axis=1).max())
  dest=Path('sk')/n/f.parent.name/f.name.replace('oguricap',n);dest.parent.mkdir(exist_ok=True,parents=True)
  cab=next(iter(e.file.files));newcab='CAB-'+uuid.uuid5(uuid.NAMESPACE_URL,'rivalia/'+n+'/'+part).hex
  raw=e.file.save(packer='none');assert b'oguricap' in raw
  dest.write_bytes(raw.replace(b'oguricap',n.encode()).replace(cab.encode(),newcab.encode()))
  ed=UnityPy.load(str(dest));dest.write_bytes(ed.file.save(packer='lz4'))
for n in ['goldship','staygold']:gen(n)
