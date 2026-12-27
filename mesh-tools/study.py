from geom import *
for name in ['oguricap','goldship']:
 e,o,m,b,a,data,v,w,i=read(next(Path('../../duo/out').rglob(name+'_hand.bundle')))
 p=v[:,:3]*1000
 print(name)
 for k in range(455,571,5):
  sel=(abs(p[:,1]+k)<3)&np.isin(i[:,0],[5,6,7])
  if sel.any():print(k,p[sel][:,[0,2]].mean(0).round(1),p[sel][:,[0,2]].std(0).round(1),np.round([np.sum((i[sel]==j)*w[sel])/sel.sum() for j in [4,5,6,7]],2))
