"""Bildstreifen von Osric: blender -b -P osric_schau.py -- aus.png Clip:n[:winkel[:von-bis]] ...  Haut mit den Gewichten der naechsten Puppenpunkte"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import bpy, json, numpy as np; from netz import *; import skelett as S, ruestung as Rr, osric as O; from mathutils import Matrix, Vector, kdtree
a = sys.argv[sys.argv.index('--') + 1:]; AN = json.load(open('D:/WeldenRing_Cache/bau/anim_O%s.json' % os.environ.get('PROBE', '')))['clips']; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; PX = int(os.environ.get('PX', 330)); sc.render.engine = 'BLENDER_WORKBENCH'; s = sc.display.shading; s.light = 'STUDIO'; s.color_type = 'MATERIAL'; s.show_cavity = True; s.show_shadows = True; sc.render.resolution_x = sc.render.resolution_y = PX
for n, f in dict(Haut=(.16, .13, .12), Fell=(.13, .115, .11), Maehne=(.30, .29, .29), Mantel=(.05, .08, .17), Leder=(.20, .12, .07), Glut=(.9, .10, .03), Eisen=(.24, .25, .28), Mond=(.05, .62, .66), Gravur=(.55, .98, .95), Maul=(.35, .06, .06), Auge=(.75, .95, .9), Knochen=(.62, .57, .46), Stein=(.5, .5, .48)).items(): m = bpy.data.materials.new(n); m.diffuse_color = (*f, 1)
ca = 'D:/WeldenRing_Cache/tmp/osric_leib.npz'
if os.path.exists(ca) and os.path.getmtime(ca) > os.path.getmtime(O.__file__): d = np.load(ca); L = Netz(d['V'], d['F'], d['C'], d['M']); Ge = d['G']
else:
    L = O.TEILE['Osric_Leib'](); k = kdtree.KDTree(len(Rr.MV)); [k.insert(v, i) for i, v in enumerate(Rr.MV)]; k.balance(); Ge = np.zeros((len(L.V), Rr.MW.shape[1]))
    for i, v in enumerate(L.V):
        for _, j, e in k.find_n(v, 3): Ge[i] += Rr.MW[j] / (e + .002)
    Ge /= Ge.sum(1, keepdims=True); np.savez(ca, V=L.V, F=L.F, C=L.C, M=L.M, G=Ge)
ko = nach_blender(L, 'leib', O.MATS); V0 = L.V * [1, -1, 1] * 100; GI = [S.NR.get(g, 0) for g in Rr.MG]; TE = []
for n in ('Osric_Kopf', 'Osric_Kiefer'): TE.append((nach_blender(Rr.in_knochen(O.TEILE[n](), 'head'), n, O.MATS), 'head'))
SW = nach_blender(O.TEILE['Osric_Schwert'](), 'schwert', O.MATS); nach_blender(flaeche(np.array([[[-9, -9, 0], [-9, 9, 0]], [[9, -9, 0], [9, 9, 0]]], float)), 'boden', ['Stein'])
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; Rei = []
def setz(o, w): x, y, z, ww = w[3:]; M = np.eye(4); M[:3, :3] = np.array([S.qv(w[3:], e) for e in np.eye(3)]).T; F = np.diag([1, -1, 1]); M[:3, :3] = F @ M[:3, :3] @ F; M[:3, 3] = w[:3] * [1, -1, 1] / 100; o.matrix_world = Matrix(M.tolist())
for t in a[1:]:
    q = t.split(':'); A = np.array(AN[q[0]]['bilder']); n = int(q[1]); w = np.radians(float(q[2]) if len(q) > 2 else 125); rei = []; von, bis = (float(x) for x in q[3].split('-')) if len(q) > 3 else (0, 1); mit = q[0][2] == 'S' and q[0][3].isupper() or q[0] in ('O_Tod', 'O_Aufstehen')
    for i in np.linspace(von * (len(A) - 1), bis * (len(A) - 1), n).round().astype(int):
        P = A[i].copy(); P[0, :2] = 0; W = S.fk(P); V = np.zeros_like(V0)
        for g in range(len(GI)):
            j = GI[g]; m_ = Ge[:, g] > 1e-3
            if m_.any(): V[m_] += Ge[m_, g:g + 1] * (S.qv(W[j, 3:], S.qv(S.qk(S.RW[j, 3:]), V0[m_] - S.RW[j, :3])) + W[j, :3])
        ko.data.vertices.foreach_set('co', (V * [1, -1, 1] / 100).astype(np.float32).ravel()); ko.data.update(); SW.hide_render = not mit; setz(SW, W[S.NR['weapon_r']])
        for o, b in TE: setz(o, W[S.NR[b]])
        e = .15; d = Vector((np.sin(w) * np.cos(e), np.cos(w) * np.cos(e), np.sin(e))); cam.location = Vector((0, 0, .85 + max(0, W[S.NR['pelvis'], 2] / 100 - 1))) + d * 8; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = float(os.environ.get('WEIT', 2.6)); p = f'D:/WeldenRing_Cache/tmp/sa_{os.getpid()}.png'; sc.render.filepath = p; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(p); rei.append(np.array(im.pixels[:]).reshape(PX, PX, 4)[::-1, :, :3]); bpy.data.images.remove(im)
    Rei.append(np.hstack(rei))
m = max(r.shape[1] for r in Rei); png(a[0], np.vstack([np.pad(r, ((0, 0), (0, m - r.shape[1]), (0, 0))) for r in Rei])); print('WRI ok')
