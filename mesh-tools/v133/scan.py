from geom import *
def get(n,k):return read(next(Path('sk').rglob(n+'_'+k+'.bundle')))
names=sorted(f.stem[:-6] for f in Path('sk').rglob('*_upper.bundle'))
if __name__=='__main__':
 for n in names:
  for k in ['upper','hand','lower']:
   e,o,m,b,a,data,v,w,i=get(n,k)
   print(n,k,len(v),len(a),len(m.m_SubMeshes),np.sum(['Digit' in b[t] for t in i[:,0]]),v[:,:3].min(0).round(2),v[:,:3].max(0).round(2),[(q.read().m_Name) for q in e.objects if q.type.name=='Material'] if n=='oguricap' else '')
