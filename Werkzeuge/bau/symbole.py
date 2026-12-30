"""Symbole fuer die Anzeige: Schwert, Schild, Flasche, Krone, Grossschwert mit durchsichtigem Grund"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import bpy, numpy as np; from netz import *; import ruestung as R, architektur as A; from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = sc.render.resolution_y = 256; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .6, .8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .5
for n, f, me, ro in (('Metall', (.55, .57, .62), 1, .33), ('Gold', (.85, .55, .2), 1, .3), ('Leder', (.15, .07, .03), 0, .7), ('Glut', (1, .25, .03), 0, .3), ('Holz', (.25, .14, .07), 0, .8), ('Stoff', (.3, .03, .03), 0, .9), ('Stein', (.4, .4, .4), 0, .9), ('Kette', (.3, .3, .32), 1, .5), ('Wachs', (.8, .7, .5), 0, .5), ('Knochen', (.8, .7, .5), 0, .5)):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*f, 1); b.inputs['Metallic'].default_value = me; b.inputs['Roughness'].default_value = ro
    if n == 'Glut': b.inputs['Emission Color'].default_value = (1, .3, .04, 1); b.inputs['Emission Strength'].default_value = .9
for e, rz, en in ((50, 40, 5), (20, -120, 3), (70, 200, 2)): l = bpy.data.lights.new('s', 'SUN'); l.energy = en; o = bpy.data.objects.new('s', l); o.rotation_euler = (np.radians(90 - e), 0, np.radians(rz)); sc.collection.objects.link(o)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; sc.collection.objects.link(cam); sc.camera = cam
for name, f, mats, dreh_ in (('Schwert', R.TEILE['Schwert_frei'], R.MATS, 42), ('Schild', R.TEILE['Schild_frei'], R.MATS, 0), ('Flasche', A.Flasche, A.MATS, 12), ('Krone', R.TEILE['Krone'], R.MATS, 0), ('Grossschwert', R.TEILE['Grossschwert_frei'], R.MATS, 42)):
    N = f(); o = nach_blender(N, name, mats); V = np.array([v.co for v in o.data.vertices]); mi, ma = V.min(0), V.max(0); g = ma - mi; la = int(g.argmax())
    M = np.eye(3)
    if name in ('Schwert', 'Grossschwert'):  # laengste Achse nach oben, breiteste quer
        qu = int(np.argsort(g)[1]); du = 3 - la - qu; vz = 1 if abs(ma[la]) > abs(mi[la]) else -1; M = np.zeros((3, 3)); M[2, la] = vz; M[0, qu] = 1; M[1, du] = 1
    V = (V - (mi + ma) / 2) @ M.T; a = np.radians(dreh_); V = V @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]).T
    if np.linalg.det(M) < 0: o.data.flip_normals()
    o.data.vertices.foreach_set('co', V.astype(np.float32).ravel()); o.data.update(); e = .12 if name != 'Krone' else .35; v = -1 if name != 'Schild' else 1; d = Vector((0, v * np.cos(e), np.sin(e))); cam.location = d * 9; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); gr = V.max(0) - V.min(0); cam.data.ortho_scale = max(gr[0], gr[2]) * 1.08; sc.render.filepath = f'D:/WeldenRing_Cache/bau/tex/T_Sym_{name}.png'; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o); print('WRI', name)
