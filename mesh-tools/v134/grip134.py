from hands132 import bounds,uv
from finger133 import *
def patch(f):
 e,o,m,b,a,data,v,w,i=read(f)
 p=v[:,:3].astype(float);n=len(p)
 t=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').astype(int).reshape(-1,3)
 _,g=np.unique(p.round(6),axis=0,return_inverse=True)
 finger=i[:,0]%20>=5
 palm=(i[:,0]%20==4)&(p[:,1]<-.442)
 shift=np.zeros_like(p)
 for off in [0,20]:
  # Move towards the inside of the grip, using the local palm and thumb axes.
  inward=unit(a[off+13,:3,3]-a[off+11,:3,3])
  inward=unit(inward-a[off+11,:3,0]*(inward@a[off+11,:3,0]))
  for digit in range(5):
   j=off+5+3*digit
   s=np.isin(i[:,0],[j,j+1,j+2])
   direction=inward if digit else unit(a[off+12,:3,3]-a[off+7,:3,3])
   u=np.clip(np.linalg.norm(p[s]-a[j,:3,3],axis=1)/.082,0,1)
   shift[s]=u[:,None]**2*(3-2*u[:,None])*direction*(.0038 if off==0 else .002)
 d=np.zeros((g.max()+1,3));np.add.at(d,g,shift)
 p+=(d/np.bincount(g)[:,None])[g]
 ns,face=normals(p,t,g)
 ed=np.sort(np.stack([t,np.roll(t,-1,axis=1)],axis=-1),axis=-1)
 edges,rev=np.unique(ed.reshape(-1,2),axis=0,return_inverse=True)
 # Subdivide all edges in the hand region, sharing new vertices.
 region=np.zeros(len(d),bool);region[g[finger|palm]]=True
 keep=region[g[edges]].any(1)
 ids=np.full(len(edges),-1);ids[keep]=np.arange(keep.sum())+n
 mids=ids[rev].reshape(-1,3)
 l,r=edges[keep].T
 diff=p[r]-p[l]
 disp=((diff*ns[r]).sum(1)[:,None]*ns[r]-(diff*ns[l]).sum(1)[:,None]*ns[l])*.112
 disp*=np.minimum(1,.00145/np.linalg.norm(disp,axis=1,keepdims=True).clip(1e-10))
 verts=np.vstack((v,(v[l]+v[r])*.5))
 verts[:n,:3]=p
 mid=(p[l]+p[r])*.5
 tex=uv(data,v);tex=np.vstack((tex,(tex[l]+tex[r])*.5))
 weights=np.zeros((n,len(b)));np.add.at(weights,(np.arange(n)[:,None],i),w)
 z=(weights[l]+weights[r])*.5;ind=(-z).argsort(1)[:,:4]
 val=np.take_along_axis(z,ind,1)
 W=np.vstack((w,val/val.sum(1,keepdims=True)));I=np.vstack((i,ind))
 result=[];orig=[];sizes=[]
 for k,(abc,xyz) in enumerate(zip(t,mids)):
  count=sum(xyz>=0)
  if count==0:parts=[abc]
  elif count==3:
   A,B,C=abc;X,Y,Z=xyz
   parts=[[A,X,Z],[X,B,Y],[Z,Y,C],[X,Y,Z]]
  else:
   turn=np.flatnonzero(xyz>=0 if count==1 else xyz<0)[0]
   A,B,C=np.roll(abc,-turn);X,Y,Z=np.roll(xyz,-turn)
   parts=[[A,X,C],[X,B,C]] if count==1 else [[A,B,Y],[A,Y,Z],[Y,C,Z]]
  result.extend(parts);orig.extend([k]*len(parts))
  if k+1==m.m_SubMeshes[0].indexCount//3:sizes.append(len(result))
 result=np.asarray(result);orig=np.asarray(orig)
 for step in range(10):
  verts[n:,:3]=mid+disp
  _,groups=np.unique(verts[:,:3].round(6),axis=0,return_inverse=True)
  norm,fn=normals(verts[:,:3].astype(float),result,groups)
  bad=((fn*face[orig]).sum(1)<.25)&(np.linalg.norm(face[orig],axis=1)>.9)
  if not bad.any():break
  q=np.unique(result[bad]);q=q[q>=n]-n
  disp[q]*=.4
 assert not bad.any()
 mask=np.r_[region[g],np.ones(len(l),bool)]&(np.linalg.norm(norm,axis=1)>.9)
 verts[mask,3:6]=norm[mask]
 tan=verts[mask,6:9].copy();tan-=norm[mask]*(tan*norm[mask]).sum(1)[:,None]
 small=np.linalg.norm(tan,axis=1)<.001
 if small.any():
  nn=norm[mask][small];tan[small]=np.cross(nn,np.eye(3)[np.argmin(abs(nn),axis=1)])
 verts[mask,6:9]=unit(tan);verts[n:,9]=v[l,9]
 assert len(verts)<65535
 ix=b''
 for sub,arr in zip(m.m_SubMeshes,np.split(result,sizes),strict=True):
  sub.firstByte=len(ix);sub.indexCount=arr.size;sub.firstVertex=int(arr.min());sub.vertexCount=int(arr.max()-arr.min()+1)
  bounds(sub.localAABB,verts[arr.ravel(),:3]);ix+=arr.astype('<u2').tobytes()
 m.m_IndexBuffer=ix;bounds(m.m_LocalAABB,verts[:,:3])
 for j,box in enumerate(m.m_BonesAABB):
  sel=((I==j)&(W>0)).any(1)
  if not sel.any():continue
  pp=(np.c_[verts[sel,:3],np.ones(sel.sum())]@np.linalg.inv(a[j]).T)[:,:3]
  for k,key in enumerate('xyz'):
   setattr(box.m_Min,key,float(pp[:,k].min()-.002));setattr(box.m_Max,key,float(pp[:,k].max()+.002))
 buf=verts.astype('<f4').tobytes();buf+=bytes(-len(buf)%16)+tex.astype('<f4').tobytes()+np.hstack([W.astype('<f4'),I.astype('<i4').view('<f4')]).tobytes()
 m.m_VertexData.m_VertexCount=len(verts);m.m_VertexData.m_DataSize=buf;o.save_typetree(m)
 (Path('sk134')/f.relative_to('sk133')).write_bytes(e.file.save(packer='lz4'))
 print(f.stem,n,len(verts),len(result),step,round(np.linalg.norm(disp,axis=1).mean()*1000,3))
if __name__=='__main__':
 shutil.copytree('sk133','sk134',dirs_exist_ok=True)
 for f in sorted(Path('sk133').rglob('*hand.bundle')):patch(f)
