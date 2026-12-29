from geom import *
import sys
root=Path(sys.argv[1])
# Compare hand paths to the unmodified beta 4 upper body, across an artificial
# 3-phase mag reach / return and a simultaneous shoulder rotation.
for f in root.rglob('*upper.bundle'):
 old=read(Path(sys.argv[2])/f.relative_to(root))
 new=read(f)
 m=new[2];a=new[4];v,w,i=new[6:9]
 assert all(np.array_equal(old[k],new[k]) for k in [4,6,7,8])
 t=m.m_Shapes;assert t.channels[-1].name=='UMA_Breathe'
 sh=t.shapes[-1];delta=np.zeros_like(v[:,:3])
 for d in t.vertices[sh.firstVertex:sh.firstVertex+sh.vertexCount]:delta[d.index]=[d.vertex.x,d.vertex.y,d.vertex.z]
 hand=(w*((i>=20)&(i<=36)|(i>=41))).sum(1)>.6
 assert hand.any() and not delta[hand].any()
 for j in [17,38]:
  mask=hand&((i[:,0]>=j)&(i[:,0]<j+20))
  assert mask.any()
  poses=[]
  for t in np.linspace(0,1,25):
   angle=np.sin(np.pi*t)*(.92 if j==17 else .32)
   co,si=np.cos(angle),np.sin(angle)
   joint=a[j+1,:3,3]
   pos=(v[mask,:3]-joint)@np.array([[1,0,0],[0,co,si],[0,-si,co]])+joint
   poses.append(pos.mean(0))
  assert np.linalg.norm(poses[0]-poses[-1])<1e-5 and np.linalg.norm(poses[0]-poses[12])>.04
 print(f.stem,'unchanged wrists and hand paths',flush=True)
