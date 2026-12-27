"""Apply the 1.3.5 left-hand fix once to a fresh, unpacked 1.3.4 pack."""
from pathlib import Path
import argparse
import numpy as np
from scipy.sparse import coo_matrix
from scipy.interpolate import PchipInterpolator
from geom import read
from hands132 import bounds
from finger133 import normals, unit

def ramp(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def patch(f):
    e,o,m,b,a,data,v,w,i=read(f)
    p=v[:,:3].astype(float)*1000
    t=np.frombuffer(bytes(m.m_IndexBuffer),'<u2').astype(int).reshape(-1,3)
    _,g=np.unique(p.round(3),axis=0,return_inverse=True)
    n=g.max()+1
    def mean(x):
        z=np.zeros((n,x.shape[1]))
        np.add.at(z,g,x)
        return z/np.bincount(g)[:,None]
    edges=g[t];G=coo_matrix((np.ones(edges.size),(edges.flatten(),np.roll(edges,1,1).flatten())),shape=(n,n)).tocsr()
    G=G+G.T;G.data[:]=1
    def smooth(x,times):
        for _ in range(times):x=.53*x+.47*(G@x)/G.sum(1).A.clip(1)
        return x
    fixed=np.zeros(n,bool)
    fixed[g[t[:m.m_SubMeshes[0].indexCount//3]]]=True
    fixed[g[(i[:,0]>=20)|(p[:,1]>-423)]]=True
    W=np.zeros((len(v),40));np.add.at(W,(np.arange(len(v))[:,None],i),w)
    W=mean(W);P=mean(p);x,y,z=P.T;s=-y
    thumb=W[:,5:8].sum(1)
    region=smooth((thumb>.32).astype(float)[:,None],5)[:,0]
    k=ramp((s-424)/60)
    # Reduce the flare at the root and the long, sideways bend at the tip.
    def curve(ys,values):return PchipInterpolator(ys,values)(np.clip(s,ys[0],ys[-1]))
    knots=[440,470,490,505,520,540,555,565]
    tx=curve(knots,[-332,-328,-326,-326,-320,-311,-299,-294])
    tz=curve(knots,[1400,1403,1406,1406,1405,1404,1407,1411])
    newx=curve(knots,[-340,-336,-332,-329,-325,-319,-315,-313])
    newz=curve(knots,[1399,1401,1404,1405,1405,1403,1401,1400])
    D=np.column_stack((newx-tx-.19*(x-tx),.242*np.maximum(s-500,0),newz-tz-.26*(z-tz)))
    D*=region[:,None]*ramp((s-425)/42)[:,None]
    # Limit the adjustment to the thumb and its web.
    D+=region[:,None]*k[:,None]*np.array([0.,1.,-1.])
    D=smooth(D,5)
    D[fixed]=0
    # Smooth the thumb web and retain shared vertices across texture seams.
    q=P+D
    q+=(smooth(q,3)-q)*(.40*region[:,None])
    q[fixed]=P[fixed]
    original,face=normals(P,edges,np.arange(n))
    for step in range(120):
        ns,fn=normals(q,edges,np.arange(n))
        bad=((face*fn).sum(1)<.26)&(np.linalg.norm(face,axis=1)>.9)
        if not bad.any():break
        ix=np.unique(edges[bad])
        disp=q-P
        for tri in edges[bad]:
            q[tri]=P[tri]+disp[tri].mean(0)*.75+disp[tri]*.25
        q[fixed]=P[fixed]
    assert not bad.any()
    use=(~fixed)&(s>423)&(W[:,4:20].sum(1)>.2)
    # Distribute thumb flexion across adjacent phalanges.
    blend=smooth(W,14)
    H=W.copy()
    for start in [5]:
        sel=use&(W[:,start:start+3].sum(1)>.28)
        chain=np.array([4,start,start+1,start+2])
        tmp=(.28*W[sel]+.72*blend[sel])[:,chain]
        if start==5:
            l=-q[sel,1]
            c0=ramp((l-428)/75);c1=ramp((l-469)/52);c2=ramp((l-502)/47)
            target=np.column_stack([1-c0,c0*(1-c1),c0*c1*(1-c2),c0*c1*c2])
            tmp=.8*tmp+.2*target
            fraction=ramp((thumb[sel]-.28)/.24)[:,None]
            tmp=tmp*fraction+W[sel][:,chain]*(1-fraction)
        H[sel]=0;H[np.ix_(sel,chain)]=tmp/tmp.sum(1,keepdims=True)
    H2=smooth(H,3)
    H=H+(H2-H)*region[:,None]
    active=(use&(thumb>.28))[g]
    idx=(-H).argsort(1)[:,:4]
    vals=np.take_along_axis(H,idx,1)
    i[active]=idx[g[active]];w[active]=(vals/vals.sum(1,keepdims=True))[g[active]]
    delta=(q-P)[g]
    change=np.linalg.norm(delta,axis=1)>1e-6
    v[change,:3]=(p[change]+delta[change])/1000
    sel=change&(np.linalg.norm(ns[g],axis=1)>.9)
    norm=ns[g[sel]]
    v[sel,3:6]=norm
    tan=v[sel,6:9];v[sel,6:9]=unit(tan-norm*(tan*norm).sum(1,keepdims=True))
    bounds(m.m_LocalAABB,v[:,:3])
    for sub in m.m_SubMeshes:
        ids=np.frombuffer(bytes(m.m_IndexBuffer),'<u2',offset=sub.firstByte,count=sub.indexCount)
        bounds(sub.localAABB,v[ids,:3])
    for j,box in enumerate(m.m_BonesAABB):
        sel=((i==j)&(w>0)).any(1)
        if not sel.any() or j>=20:continue
        pp=(np.c_[v[sel,:3],np.ones(sel.sum())]@np.linalg.inv(a[j]).T)[:,:3]
        for h,key in enumerate('xyz'):
            setattr(box.m_Min,key,float(pp[:,h].min()-.002))
            setattr(box.m_Max,key,float(pp[:,h].max()+.002))
    m.m_VertexData.m_DataSize=bytes(data);o.save_typetree(m)
    f.write_bytes(e.file.save(packer='lz4'))
    print(f.stem,step,change.sum(),np.round(v[i[:,0]==7,:3].mean(0)*1000,1))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundles',type=Path)
    root=parser.parse_args().bundles
    for n in ['goldship','staygold']:
        patch(root/n/'clothing'/(n+'_hand.bundle'))
