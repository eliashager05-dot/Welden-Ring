import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath='D:/WeldenRing_Cache/bau/manny.fbx')
me=[o for o in bpy.data.objects if o.type=='MESH'][0]; print('WRI',[ (o.name,o.type,tuple(o.scale)) for o in bpy.data.objects][:6],len(me.data.vertices))
V=np.array([me.matrix_world@v.co for v in me.data.vertices]); G=[g.name for g in me.vertex_groups]; W=np.zeros((len(V),len(G)),np.float32)
for i,v in enumerate(me.data.vertices):
    for g in v.groups: W[i,g.group]=g.weight
F=np.array([list(p.vertices)[:3] for p in me.data.polygons]); np.savez('D:/WeldenRing_Cache/bau/manny.npz',V=V,W=W,G=np.array(G),F=F); print('WRI',V.min(0),V.max(0),len(F))
