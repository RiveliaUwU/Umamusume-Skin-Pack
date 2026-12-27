from hands132 import *
import zipfile
base=next(Path('out').rglob('ModUmamusumeSkin'))
with zipfile.ZipFile('UmaSkin-SPT5-1.3.3.zip') as prev,zipfile.ZipFile('UmaSkin-SPT5-1.3.4-Test.zip') as z:
 assert sum(p.endswith('.bundle') for p in prev.namelist())==40
 assert all(z.read(p)==prev.read(p) for p in prev.namelist() if p.endswith('.bundle'))
 assert z.read(next(p for p in z.namelist() if p.endswith('.dll'))).find('1.3.4'.encode('utf-16le'))>0
cabs=set()
for f in (base/'bundles').rglob('*.bundle'):
 if not f.stem.startswith(('goldship','staygold')):continue
 e,o,m,b,a,data,v,w,i=read(f)
 cab=next(iter(e.file.files));assert cab not in cabs;cabs.add(cab)
 assert np.isfinite(v).all() and np.isfinite(uv(data,v)).all() and np.allclose(w.sum(1),1) and w.min()>=0 and i.min()>=0 and i.max()<len(a)
 t=np.frombuffer(bytes(m.m_IndexBuffer),'<u2')
 assert len(np.unique(t))==len(v) and t.max()<len(v)
 ab=next(x.read() for x in e.objects if x.type.name=='AssetBundle')
 assert ab.m_AssetBundleName==f.name and ab.m_Container[0][0].endswith('/'+f.stem+'.prefab')
 r=next(q.read() for q in e.objects if q.type.name=='SkinnedMeshRenderer')
 assert len(r.m_Materials)==len(m.m_SubMeshes)
 assert r.m_Mesh.deref().read().m_Name==f.stem+'_mesh'
 for mat in r.m_Materials:
  tex=next(y.m_Texture.deref().read() for x,y in mat.deref().read().m_SavedProperties.m_TexEnvs if x=='_MainTex')
  assert tex.m_Name.startswith(f.stem.split('_')[0]) and tex.image.width>1
 print(f.name,cab,len(v))
assert len(cabs)==8
