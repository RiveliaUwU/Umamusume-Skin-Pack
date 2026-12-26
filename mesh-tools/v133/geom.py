import UnityPy,glob,numpy as np
from pathlib import Path
def read(f):
 e=UnityPy.load(str(f))
 o=next(o for o in e.objects if o.type.name=='Mesh')
 m=o.read();paths=next(o.read_typetree()['_bonePaths'] for o in e.objects if o.type.name=='MonoBehaviour' and '_bonePaths' in o.read_typetree())
 b=[p.split('/')[-1] for p in paths]
 a=np.linalg.inv(np.array([[[getattr(q,f'e{i}{j}') for j in range(4)] for i in range(4)] for q in m.m_BindPose]))
 n=m.m_VertexData.m_VertexCount;data=bytearray(m.m_VertexData.m_DataSize)
 v=np.frombuffer(data,'<f4',count=10*n).reshape(n,10)
 w=np.frombuffer(data,'<f4',offset=len(data)-32*n).reshape(n,8)
 return e,o,m,b,a,data,v,w[:,:4],w.view('<i4')[:,4:]
if __name__=='__main__':
 for part in ('upper','hand'):
  e,o,m,b,a,data,v,w,i=read(next(Path('SPT_Runtime').rglob('tamamocross_'+part+'.bundle')))
  for j,name in enumerate(b):
   if ' R ' in name or 'RHand' in name:continue
   p=v[i[:,0]==j,:3]
   print(j,name,np.round(a[j,:3,3]*1000).astype(int),len(p),np.round(p.mean(axis=0)*1000).astype(int) if len(p) else '')
