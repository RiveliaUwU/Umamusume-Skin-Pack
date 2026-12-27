from hands132 import bounds,uv
from finger133 import *
def patch(f):
 e,o,m,b,a,data,v,w,i=read(f)
 p=v[:,:3].astype(float);n=len(p)
 t=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').astype(int).reshape(-1,3)
 _,g=np.unique(p.round(6),axis=0,return_inverse=True)
 # Left supporting thumb only. Keep the cuff, trigger hand and other digits intact.
 finger=np.isin(i[:,0],[5,6,7])
 root=a[5,:3,3]
 palm=(i[:,0]==4)&(np.linalg.norm(p-root,axis=1)<.041)&(p[:,1]<-.437)
 assert finger.any()
 along=unit(a[7,:3,3]-root)
 togrip=a[12,:3,3]-a[7,:3,3]
 toward=unit(togrip-along*(along@togrip))
 s=(p-root)@along
 depth=(p-root)@toward
 def ramp(x):
  x=np.clip(x,0,1);return x*x*(3-2*x)
 # Gradual opposition at the base, softer bend at the distal joint.
 angle=np.deg2rad(6.5)*ramp((s+.005)/.057)-np.deg2rad(4)*ramp((s-.044)/.043)
 displacement=.0058*ramp((s+.005)/.09)
 shift=displacement[:,None]*toward-((depth*angle)+.0016*ramp(s/.09))[:,None]*along
 shift*=np.where(finger,1.,np.where(palm,.4,0.))[:,None]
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
 disp=((diff*ns[r]).sum(1)[:,None]*ns[r]-(diff*ns[l]).sum(1)[:,None]*ns[l])*.085
 disp*=np.minimum(1,.0007/np.linalg.norm(disp,axis=1,keepdims=True).clip(1e-10))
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
 # Fair the angular outline across welded texture seams; limit shrinkage.
 from scipy.sparse import coo_matrix
 frozen=verts[:,:3].astype(float)
 active=np.r_[region[g],np.ones(len(l),bool)]
 pairs=groups[result];src=pairs.ravel();dst=np.roll(pairs,1,1).ravel()
 G=groups.max()+1
 _,take=np.unique(groups,return_index=True)
 v0=frozen[take];pos=v0.copy()
 adj=coo_matrix((np.ones(len(src)),(src,dst)),shape=(G,G)).tocsr()
 adj=adj+adj.T;adj.setdiag(0);adj.eliminate_zeros()
 rows,cols=adj.nonzero()
 adj.data[:]=1/np.maximum(np.linalg.norm(pos[rows]-pos[cols],axis=1),.0004)
 den=np.asarray(adj.sum(1)).clip(1)
 for it in range(4):
  relax=adj@pos/den-pos
  pos+=.40*relax*active[take,None]
 delta=pos-v0
 delta*=np.minimum(1,.00135/np.maximum(np.linalg.norm(delta,axis=1,keepdims=True),1e-10))
 for it in range(12):
  candidate=frozen+delta[groups]
  norm,fn=normals(candidate,result,groups)
  bad=((fn*face[orig]).sum(1)<.3)&(np.linalg.norm(face[orig],axis=1)>.9)
  if not bad.any():break
  delta[np.unique(groups[result[bad]])]*=.45
 assert not bad.any()
 verts[:,:3]=candidate
 # Blend adjacent thumb bone influences around the two joints only.
 allowed=((I>=4)&(I<=7))|(W==0)
 sel=active&allowed.all(1)&np.isin(I[:,0],[5,6,7])
 dense=np.zeros((len(verts),len(b)));np.add.at(dense,(np.arange(len(verts))[:,None],I),W)
 base=dense[take,4:8]
 blended=.62*base+.38*(adj@base/den)
 target=blended[groups[sel]]
 order=(-target).argsort(1)
 W[sel]=np.take_along_axis(target/target.sum(1,keepdims=True),order,1)
 I[sel]=order+4
 assert np.array_equal(verts[:n][~region[g]],v[~region[g]])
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
 (Path('sk135')/f.relative_to('sk134')).write_bytes(e.file.save(packer='lz4'))
 print(f.stem,n,len(verts),len(result),step,round(np.linalg.norm(disp,axis=1).mean()*1000,3))
if __name__=='__main__':
 shutil.copytree('sk134','sk135',dirs_exist_ok=True)
 for f in sorted(Path('sk134').rglob('*hand.bundle')):patch(f)
