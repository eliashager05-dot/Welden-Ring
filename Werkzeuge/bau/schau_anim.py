"""Bildstreifen: blender -b -P schau_anim.py -- aus.png Clip:n[:winkel] ..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import bpy, json, numpy as np; from netz import *; import skelett as S, ruestung as Rr; from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; AN = {}; PR = os.environ.get('PROBE', ''); [AN.update(json.load(open(f'D:/WeldenRing_Cache/bau/anim_{k}{PR}.json'))['clips']) for k in ([os.environ['DATEI']] if 'DATEI' in os.environ else {dict(E='L', Z='L').get(x[0], x[0]) for x in a[1:]})]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; PX = int(os.environ.get('PX', 330)); sc.render.engine = 'BLENDER_WORKBENCH'; s = sc.display.shading; s.light = 'STUDIO'; s.color_type = 'MATERIAL'; s.show_cavity = True; s.show_shadows = True; sc.render.resolution_x = sc.render.resolution_y = PX; sc.world = bpy.data.worlds.new('w')
for n, f in dict(Stein=(.5, .5, .48), Metall=(.42, .44, .5), Gold=(.7, .5, .2), Glut=(1, .3, .05), Stoff=(.5, .08, .08), Leder=(.3, .2, .12), Kette=(.25, .25, .28)).items(): m = bpy.data.materials.new(n); m.diffuse_color = (*f, 1)
Z = 'D:/WeldenRing_Cache/bau/fbx/'; KN = {a_.split(':')[0][0] for a_ in a[1:]}; TE = []
for n, b in Rr.ORT.items():
    if n[2:] == 'Schwert': (n[0] in KN) and TE.append((nach_blender(Rr.schwert_frei(n[0] == 'K'), n, Rr.MATS), 'weapon_r', n[0])); continue
    if n[0] in KN: N = Rr.TEILE[n](); N = N if n in Rr.HANDRAUM else Rr.in_knochen(N, b); TE.append((nach_blender(N, n, Rr.MATS), b, n[0]))
K = Rr.koerper(); ko = nach_blender(K, 'koerper', Rr.MATS); inv = S.RW.copy(); GI = [S.NR.get(g, 0) for g in Rr.MG]; V0 = Rr.MV * [1, -1, 1] * 100
if 'M' in KN:  # Gegner der Mauer: zweiter Buchstabe des Clips waehlt die Ausruestung, sonst der Ritter
    import feinde as Fe; ART = {'S': 'Schwert', 'P': 'Speer', 'B': 'Bogen', 'H': 'Gross'}; art = lambda n: ART.get(n[2]) if n[3].isupper() or n in ('M_Bogen',) else None
    for sa in {art(t.split(':')[0]) for t in a[1:]}:
        for n in (Fe.SATZ[sa] if sa else [x for x in Rr.ORT if x[:2] == 'R_' and x not in (('R_Schwert',) if 'SCHILD' in os.environ else ('R_Schild', 'R_Schwert'))]) + (['Schwert_frei'] if sa in (None, 'Schwert') else []):
            Q = Fe if n in Fe.TEILE else Rr; N = Q.TEILE[n](); b_ = 'weapon_r' if n.endswith('_frei') else Q.ORT[n]; N = N if n.endswith('_frei') or n in Q.HANDRAUM else Rr.in_knochen(N, b_); TE.append((nach_blender(N, n, Fe.MATS), b_, 'M' + (sa or '')))
if 'G' in KN:
    import gwen as Gw
    for n in Gw.TEILE:
        if n.startswith('Figur') or n[5:] in os.environ.get('OHNE', 'Zwilling').split(','): continue
        N = Gw.TEILE[n](); b_ = Gw.ORT[n]; TE.append((nach_blender(N if n in Gw.HANDRAUM or n in Gw.FREI else Rr.in_knochen(N, b_), n, Gw.MATS), b_, 'G'))
    for n, f in dict(Brokat=(.075, .085, .125), Borte=(.62, .50, .26), Spitze=(.86, .83, .78), Feder=(.10, .42, .36), Weste=(.10, .30, .30), Hut=(.07, .065, .065), Auge=(.02, .03, .03), Haar=(.80, .80, .82), Juwel=(.02, .50, .25), Kette=(.13, .10, .08), Haut=(.80, .69, .64), Silber=(.7, .7, .72), Stoff=(.13, .11, .14)).items(): bpy.data.materials[n].diffuse_color = (*f, 1)
for k_ in 'EZ':  # Ritter ohne Schild und Ritter mit dem Grossschwert
    if k_ in KN: TE += [(nach_blender(N_, k_ + n, Rr.MATS), b_, k_) for n, b_ in Rr.ORT.items() if n[:2] == 'R_' and n not in ('R_Schild', 'R_Schwert') for N_ in [Rr.in_knochen(Rr.TEILE[n](), b_)]] + [(nach_blender(Rr.schwert_frei(k_ == 'Z'), k_ + '_Klinge', Rr.MATS), 'weapon_r', k_)]
b = flaeche(np.array([[[-9, -9, 0], [-9, 9, 0]], [[9, -9, 0], [9, 9, 0]]], float)); nach_blender(b, 'boden', ['Stein'])
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; Rei = []
for t in a[1:]:
    q = t.split(':'); A = np.array(AN[q[0]]['bilder']); n = int(q[1]); w = np.radians(float(q[2]) if len(q) > 2 else 140); rei = []; von, bis = (float(x) for x in q[3].split('-')) if len(q) > 3 else (0, 1)
    for i in np.linspace(von * (len(A) - 1), bis * (len(A) - 1), n).round().astype(int):
        L = A[i].copy(); L[0, :2] = 0; W = S.fk(L); G = [q0 for q0 in range(len(Rr.MG)) if Rr.MW[:, q0].any()]; V = np.zeros_like(V0)
        for g in G: j = GI[g]; V += Rr.MW[:, g:g + 1] * (S.qv(W[j, 3:], S.qv(S.qk(S.RW[j, 3:]), V0 - S.RW[j, :3])) + W[j, :3])
        ko.data.vertices.foreach_set('co', (V * [1, -1, 1] / 100).astype(np.float32).ravel()); ko.data.update()
        for o, b_, k in TE:
            o.hide_render = k != (q[0][0] if q[0][0] != 'M' else 'M' + (art(q[0]) or '')); j = S.NR[b_]; x, y, z, ww = W[j, 3:]; M = np.eye(4); M[:3, :3] = np.array([S.qv(W[j, 3:], e) for e in np.eye(3)]).T; F = np.diag([1, -1, 1]); M[:3, :3] = F @ M[:3, :3] @ F; M[:3, 3] = W[j, :3] * [1, -1, 1] / 100; o.matrix_world = Matrix(M.tolist())
        z0 = W[S.NR['pelvis'], 2] / 100; e = .18; d = Vector((np.sin(w) * np.cos(e), np.cos(w) * np.cos(e), np.sin(e))); cam.location = Vector((0, 0, max(.85, z0 - .1))) + d * 8; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = 2.7 if q[0][0] in 'REZG' else 3.4; p = f'D:/WeldenRing_Cache/tmp/sa_{os.getpid()}.png'; sc.render.filepath = p; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(p); rei.append(np.array(im.pixels[:]).reshape(PX, PX, 4)[::-1, :, :3]); bpy.data.images.remove(im)
    Rei.append(np.hstack(rei))
m = max(r.shape[1] for r in Rei); png(a[0], np.vstack([np.pad(r, ((0, 0), (0, m - r.shape[1]), (0, 0))) for r in Rei])); print('WRI ok')
