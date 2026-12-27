from hands132 import *
from flex import test
from flex135 import test as first
from scipy.sparse import coo_matrix
import shutil
shutil.copytree('sk135','better',dirs_exist_ok=True)
for f in Path("better").rglob('*.bundle'):
 if not f.stem.endswith(('_upper','_hand')):continue
 fps='hand' in f.stem
 e,o,m,b,a,data,v,w,i=read(f)
 tri=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').reshape(-1,3)
 _,g=np.unique(v[:,:3].round(6),axis=0,return_inverse=True)
 ed=g[tri];G=coo_matrix((np.ones(ed.size),(ed.flatten(),np.roll(ed,1,1).flatten())),shape=(g.max()+1,)*2).tocsr()
 G+=G.T;G.data[:]=1.
 W=np.zeros((len(v),len(a)));np.add.at(W,(np.arange(len(v))[:,None],i),w)
 z=np.zeros((G.shape[0],len(a)));np.add.at(z,g,W);z/=z.sum(1,keepdims=True)
 orig=z.copy()
 for _ in range(3 if not fps else 4):z=.32*z+.68*(G@z)/G.sum(1).A.clip(1)
 for start in ([5,25] if fps else [22,43]):
  for digit in range(5):
   j=start+digit*3;mask=(i[:,0]>=j)&(i[:,0]<j+3)
   ix=np.array([start-1,j,j+1,j+2])
   blend=(orig[g[mask]]*.14+z[g[mask]]*.86)[:,ix]
   order=(-blend).argsort(1)
   w[mask]=np.take_along_axis(blend/blend.sum(1,keepdims=True),order,1)
   i[mask]=ix[order]
 m.m_VertexData.m_DataSize=bytes(data);o.save_typetree(m)
 f.write_bytes(e.file.save(packer='lz4'))
 print(f.stem,(first if fps else test)(f)[0])
