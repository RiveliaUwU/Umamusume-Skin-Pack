from geom import *
import os
from pose import pose
root=Path(os.environ.get('BUNDLES','base'))
mode=os.getenv('POSE','T')
new=os.getenv('NEW')=='1'
names=sorted(x.name for x in root.iterdir() if x.is_dir())
def get(n,part):return read(next((root/n).rglob(n+'_'+part+'.bundle')))
def uv(data,v):return np.frombuffer(data,'<f4',count=len(v)*4,offset=(40*len(v)+15)//16*16).reshape(-1,4)
import moderngl as gl,sys
from PIL import Image
from scipy.spatial.transform import Rotation
ctx=gl.create_standalone_context(backend='egl')
fb=ctx.simple_framebuffer((1080,1200),4);fb.use();ctx.enable(gl.DEPTH_TEST)
shader=ctx.program(vertex_shader="""#version 330
in vec3 p;in vec2 uv;in vec3 norm;out vec2 st;out vec3 n;
void main(){gl_Position=vec4(p.x/1.018,(p.z-1.00)/1.131,p.y,1);st=vec2(uv.x,1-uv.y);n=norm;}""",fragment_shader="""#version 330
in vec2 st;in vec3 n;uniform sampler2D tex;out vec4 color;
void main(){vec4 c=texture(tex,st);if(c.a<0.42) discard;float l=dot(normalize(n),normalize(vec3(-.4,-.78,.52)));color=vec4(c.rgb*(.86+.18*max(0.,l)),1.);}""")
for name in sys.argv[1:] or names:
 fb.clear(0,0,0,0)
 for part in ['lower','upper','head']:
  e,o,m,b,a,data,v,w,i=get(name,part)
  p=v[:,:3].astype(float);norm=v[:,3:6].copy()
  pos,rr=pose(a,mode)

  scale=np.ones(58)
  if new:
   q=np.loadtxt(name+mode+'.out')
   pos=q[:,:3];rr=Rotation.from_quat(q[:,3:7]).as_matrix();scale=q[:,7]
  p=(w[:,:,None]*(np.einsum('nkij,nkj->nki',rr[i],p[:,None,:]-a[i,:3,3])*scale[i,None]+pos[i])).sum(1)
  norm=(w[:,:,None]*np.einsum('nkij,nj->nki',rr[i],norm)).sum(1)
  print(name,part,p.min(0).round(3),p.max(0).round(3))
  R=Rotation.from_euler('z',float(os.environ.get('ANGLE','0')),degrees=True).as_matrix()
  arr=np.c_[p@R.T,uv(data,v)[:,:2],norm@R.T].astype('f')
  buf=ctx.buffer(arr.tobytes());ix=ctx.buffer(bytes(m.m_IndexBuffer))
  vao=ctx.vertex_array(shader,[(buf,'3f 2f 3f','p','uv','norm')],ix,index_element_size=2)
  smr=next(q.read() for q in e.objects if q.type.name=='SkinnedMeshRenderer')
  for sub,mat in zip(m.m_SubMeshes,smr.m_Materials,strict=True):
   img=next(y.m_Texture.deref().read().image for x,y in mat.deref().read().m_SavedProperties.m_TexEnvs if x=='_MainTex').convert('RGBA')
   tex=ctx.texture(img.size,4,img.tobytes());tex.use();vao.render(vertices=sub.indexCount,first=sub.firstByte//2);tex.release()
  vao.release();buf.release();ix.release()
 Image.frombytes('RGBA',fb.size,fb.read(components=4),'raw','RGBA',0,-1).save('renders/'+name+mode+('new' if new else 'old')+'.png')
