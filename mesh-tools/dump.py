import bpy,glob,numpy as np
for name in ['goldship','staygold']:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath=glob.glob(name+'/source/*fbx')[0],use_anim=False)
 for o in bpy.context.scene.objects:
  if o.type=='ARMATURE':
   print('ARM',o.name,len(o.data.bones))
   with open(name+'.bones','w') as f:
    for b in o.data.bones:print(b.name,*np.round(o.matrix_world@b.head_local,4),file=f)
  if o.type=='MESH':
   print('MESH',o.name,len(o.data.vertices),len(o.vertex_groups),[m.name for m in o.data.materials],np.round(o.dimensions,3),[u.name for u in o.data.uv_layers])
   m=o.data;m.calc_loop_triangles()
   V=np.array([o.matrix_world@v.co for v in m.vertices])
   W=np.zeros((len(V),len(o.vertex_groups)))
   for v in m.vertices:
    for g in v.groups:W[v.index,g.group]=g.weight
   tri=np.array([t.vertices[:] for t in m.loop_triangles]);mat=np.array([t.material_index for t in m.loop_triangles])
   uv=np.array([[m.uv_layers[0].data[l].uv[:] for l in t.loops] for t in m.loop_triangles])
   np.savez(name+'.npz',v=V,w=W,b=[q.name for q in o.vertex_groups],tri=tri,mat=mat,uv=uv)
