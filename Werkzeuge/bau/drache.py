"""Der Drache: Netz, Knochen und Gewichte. blender -b -P drache.py -- [vorschau.png]
Kopf nach +x, Meter; ausgegeben wird in cm (Szeneneinheit), damit Unreal keine Skalierung am Wurzelknochen bekommt.
Bewegt wird er im Spiel vom Programm (WRDrache.cpp), darum gibt es keine Animationsdatei."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *
Z = 'D:/WeldenRing_Cache/bau/fbx/'; os.makedirs(Z, exist_ok=True); MATS = ('Haut', 'Flughaut', 'Horn', 'Glut'); HAUT, FLUG, HORN, GLUT = range(4)
# Name: (Eltern, Anfang, Ende)
B = {'becken': (None, (0, 0, 0), (1.2, 0, .1)), 'brust': ('becken', (1.2, 0, .1), (3.0, 0, .35)), 'hals1': ('brust', (3.0, 0, .35), (4.1, 0, .85)), 'hals2': ('hals1', (4.1, 0, .85), (5.1, 0, 1.25)), 'hals3': ('hals2', (5.1, 0, 1.25), (6.1, 0, 1.4)), 'kopf': ('hals3', (6.1, 0, 1.4), (7.9, 0, 1.05)), 'kiefer': ('kopf', (6.35, 0, 1.15), (7.7, 0, .8)),
     'schwanz1': ('becken', (0, 0, 0), (-1.7, 0, -.05)), 'schwanz2': ('schwanz1', (-1.7, 0, -.05), (-3.4, 0, -.1)), 'schwanz3': ('schwanz2', (-3.4, 0, -.1), (-5.1, 0, -.1)), 'schwanz4': ('schwanz3', (-5.1, 0, -.1), (-6.8, 0, -.05)), 'schwanz5': ('schwanz4', (-6.8, 0, -.05), (-8.6, 0, 0))}
for s, v in (('l', 1), ('r', -1)):
    p = lambda x, y, z: (x, v * y, z)
    B.update({f'schenkel_{s}': ('becken', p(.1, .55, -.25), p(.9, .95, -1.35)), f'wade_{s}': (f'schenkel_{s}', p(.9, .95, -1.35), p(-.25, .95, -2.2)), f'fuss_{s}': (f'wade_{s}', p(-.25, .95, -2.2), p(.45, .95, -2.5)), f'zehen_{s}': (f'fuss_{s}', p(.35, .95, -2.45), p(1.15, .95, -2.75)), f'daumen_{s}': (f'fuss_{s}', p(-.2, .95, -2.35), p(-.75, .95, -2.7)),
        f'arm_{s}': ('brust', p(2.5, .6, .75), p(1.5, 2.9, 1.25)), f'unterarm_{s}': (f'arm_{s}', p(1.5, 2.9, 1.25), p(3.1, 5.4, 1.35)), f'finger1_{s}': (f'unterarm_{s}', p(3.1, 5.4, 1.35), p(1.6, 11.6, 1.15)), f'finger2_{s}': (f'unterarm_{s}', p(3.1, 5.4, 1.35), p(-1.3, 10.0, 1.0)), f'finger3_{s}': (f'unterarm_{s}', p(3.1, 5.4, 1.35), p(-2.9, 7.0, .85))})
K = list(B); NR = {n: i for i, n in enumerate(K)}; P0 = {n: np.array(b[1], float) for n, b in B.items()}; P1 = {n: np.array(b[2], float) for n, b in B.items()}
ab = lambda P, a, b: np.linalg.norm(P - a - np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a), axis=1)
def nah(V, namen, e=5.):
    """Gewichte aus dem Abstand zu den Knochen"""
    W = np.zeros((len(V), len(K))); 
    for n in namen: W[:, NR[n]] = 1 / (ab(V, P0[n], P1[n]) + .03) ** e
    s = -np.sort(-W, 1)[:, 3:4]; W = np.where(W < s, 0, W); return W / W.sum(1, keepdims=True)
def koerper():
    seg = [((-8.6, 0, 0), (-6.8, 0, -.05), .03, .13), ((-6.8, 0, -.05), (-5.1, 0, -.1), .13, .22), ((-5.1, 0, -.1), (-3.4, 0, -.1), .22, .34), ((-3.4, 0, -.1), (-1.7, 0, -.05), .34, .50), ((-1.7, 0, -.05), (0, 0, 0), .50, .74), ((0, 0, 0), (1.3, 0, .05), .74, .86), ((1.3, 0, .05), (2.5, 0, .22), .86, .95), ((2.5, 0, .22), (3.2, 0, .5), .90, .60), ((3.2, 0, .5), (4.1, 0, .85), .58, .44), ((4.1, 0, .85), (5.1, 0, 1.25), .44, .36), ((5.1, 0, 1.25), (6.1, 0, 1.4), .36, .33)]
    def f(P):
        d = np.full(len(P), 9.)
        for a, b, r, q in seg: d = vereine(d, kapsel(P, a, b, r, q), .22)
        for v in (1, -1):
            d = vereine(d, kapsel(P, (.1, v * .42, -.2), (.9, v * .95, -1.35), .46, .24), .25); d = vereine(d, kapsel(P, (.9, v * .95, -1.35), (-.25, v * .95, -2.2), .23, .11), .10); d = vereine(d, kapsel(P, (-.25, v * .95, -2.2), (.35, v * .95, -2.45), .12, .13), .08)
            for y in (-.24, 0, .24): d = vereine(d, vereine(kapsel(P, (.30, v * .95 + y * .4, -2.45), (.80, v * .95 + y * 1.1, -2.42), .10, .085), kapsel(P, (.80, v * .95 + y * 1.1, -2.42), (1.08, v * .95 + y * 1.25, -2.66), .085, .06), .04), .05)
            d = vereine(d, kapsel(P, (-.2, v * .95, -2.32), (-.62, v * .95, -2.50), .10, .06), .06); d = vereine(d, kapsel(P, (2.4, v * .45, .55), (1.5, v * 2.9, 1.25), .42, .19), .3); d = vereine(d, kapsel(P, (1.5, v * 2.9, 1.25), (3.1, v * 5.4, 1.35), .18, .11), .1)
        rip = np.maximum(0, np.sin(P[:, 0] * 7.5)) * .035 * glatt(.2, .6, np.abs(P[:, 1])) * glatt(-.4, .4, P[:, 0]) * glatt(3, 2.4, P[:, 0]); return d + rip
    def kopf(P):
        d = vereine(ellipsoid(P, (6.35, 0, 1.45), (.55, .36, .34)), kapsel(P, (6.6, 0, 1.38), (7.85, 0, 1.12), .27, .15), .18)
        for v in (1, -1): d = vereine(d, kapsel(P, (6.3, v * .24, 1.66), (6.95, v * .22, 1.52), .09, .06), .08); d = vereine(d, kapsel(P, (6.95, v * .15, 1.50), (7.8, v * .10, 1.24), .05, .05), .05); d = np.maximum(d, -ellipsoid(P, (6.78, v * .34, 1.47), (.13, .09, .07))); d = np.maximum(d, -ellipsoid(P, (7.93, v * .09, 1.22), (.07, .04, .04)))
        return np.maximum(d, np.where(P[:, 0] > 6.35, 1.13 - (P[:, 0] - 6.4) * .055 - P[:, 2], -9))
    kie = lambda P: np.maximum(vereine(kapsel(P, (6.3, 0, 1.12), (7.72, 0, .88), .23, .11), kapsel(P, (6.2, 0, 1.25), (6.6, 0, 1.08), .24, .2), .1), P[:, 2] - (1.09 - (P[:, 0] - 6.4) * .085))
    N = huelle(f, (-8.8, -5.7, -3), (6.6, 5.7, 2.2), 330); N.rauh(.022, 5, 4, 2); N.V += N.normalen() * (.014 * np.abs(rausch(N.V, 9, 5)))[:, None]
    W = nah(N.V, [n for n in K if n not in ('kopf', 'kiefer') and 'finger' not in n]); s = np.abs(N.V[:, 1])   # Fluegel und Beine einer Seite greifen nicht auf die andere
    for n in K:
        if n[-2:] in ('_l', '_r'): W[np.where((N.V[:, 1] > 0) != (n[-1] == 'l'))[0], NR[n]] = 0
    W /= W.sum(1, keepdims=True); N.C[:, 1] = glatt(.2, .7, rausch(N.V, 3, 8)) * .6
    T = [(N, W)]; fest = lambda M, n: T.append((M, np.eye(len(K))[np.full(len(M.V), NR[n])]))
    Ko = huelle(kopf, (5.6, -.5, .7), (8.15, .5, 2.0), 150).rauh(.012, 8, 4, 3); fest(Ko, 'kopf'); fest(huelle(kie, (5.8, -.4, .6), (8.0, .4, 1.4), 110).rauh(.010, 8, 4, 4), 'kiefer')
    for v in (1, -1):
        fest(kugel(.075, 14, GLUT).schieb(6.79, v * .285, 1.47), 'kopf'); t = np.linspace(0, 1, 18)
        for a, l, b, r in ((.22, 1.5, .55, .12), (.28, .85, .15, .08), (.26, .55, -.25, .06)): fest(rohr(np.c_[6.15 - l * t, v * (a + .28 * np.sin(t * 2.2)), 1.68 - .25 * (r < .1) + b * t + .22 * l * t ** 2.5], r, 10, HORN, skal=(1 - t) ** .8 * (1 + .12 * np.sin(t * 60)) + .03), 'kopf')
        for i in range(9): x = 6.75 + i * .125; h = .16 if i in (7, 4) else .09; fest(rohr([(x, v * (.215 - .012 * i), 1.14 - .02 * i), (x + .01, v * (.22 - .012 * i), 1.14 - .02 * i - h)], .026, 6, HORN, skal=[1, .1]), 'kopf'); fest(rohr([(x - .05, v * (.17 - .010 * i), 1.03 - .024 * i), (x - .04, v * (.175 - .010 * i), 1.03 - .024 * i + h)], .022, 6, HORN, skal=[1, .1]), 'kiefer')
    # Rueckenstacheln
    ax = np.array([s[0] for s in seg] + [seg[-1][1]], float); rr = np.array([s[2] for s in seg] + [.33])
    for x in np.r_[np.linspace(-8.0, 5.9, 46)]:
        z = np.interp(x, ax[:, 0], ax[:, 2]) + np.interp(x, ax[:, 0], rr); h = .13 + .30 * np.interp(x, [-8, -3, 1.5, 3.4, 6], [.1, .6, 1, 1, .5]); M = rohr([(x + .05, 0, z - .06), (x - .04, 0, z + h * .5), (x - h * .7, 0, z + h)], .085 * (h / .4) + .02, 6, HORN, skal=[1, .6, .05]); T.append((M, nah(np.tile([[x, 0, z - .3]], (len(M.V), 1)), [n for n in K if n[:4] in ('beck', 'brus', 'hals', 'schw')], 8.)))
    for s, v in (('l', 1), ('r', -1)):
        for y in (-.24, 0, .24): fest(rohr([(1.02, v * .95 + y * 1.25, -2.62), (1.22, v * .95 + y * 1.3, -2.74), (1.28, v * .95 + y * 1.3, -2.98)], .065, 8, HORN, skal=[1, .7, .05]), f'zehen_{s}')
        fest(rohr([(-.58, v * .95, -2.48), (-.80, v * .95, -2.60), (-.84, v * .95, -2.84)], .055, 8, HORN, skal=[1, .7, .05]), f'daumen_{s}'); fest(rohr([(3.1, v * 5.4, 1.35), (3.45, v * 5.5, 1.5), (3.55, v * 5.45, 1.22)], .075, 8, HORN, skal=[1, .7, .05]), f'unterarm_{s}')
        for j, r in ((1, .085), (2, .07), (3, .06)): n = f'finger{j}_{s}'; t = np.linspace(0, 1, 16)[:, None]; fest(rohr(P0[n] + (P1[n] - P0[n]) * t + np.c_[t * 0, t * 0, .28 * np.sin(t * pi)], r, 8, HAUT, skal=np.linspace(1, .22, 16)), n)
        # Flughaut: Faecher zwischen den Strahlen, Rand zwischen den Spitzen eingezogen und zerschlissen
        strahl = lambda n: lambda t: P0[n] + (P1[n] - P0[n]) * t[:, None] + np.c_[t * 0, t * 0, .28 * np.sin(t * pi)]
        h = np.array([3.1, v * 5.4, 1.35]); e = np.array([1.5, v * 2.9, 1.25]); sch = np.array([2.3, v * .6, .75]); hi = np.array([-1.5, v * .42, .12]); el = lambda t: np.where(t[:, None] < .5, sch + (e - sch) * t[:, None] * 2, e + (h - e) * (t[:, None] * 2 - 1))
        def haut(A_, B_, wa, wb, nu=34, nv=26, ein=.16, tief=.25):
            t = np.linspace(0, 1, nu); q = np.linspace(0, 1, nv); a, b = A_(t), B_(t); V = np.stack([a + (b - a) * k - 0 for k in q], 1); T_, Q = np.meshgrid(t, q, indexing='ij'); o = A_(np.zeros(1))[0]; f_ = 1 - ein * np.sin(Q * pi) * T_ ** 2 - .03 * np.abs(np.sin(Q * 19)) * T_ ** 6; V = o + (V - o) * f_[..., None]; V[..., 2] -= tief * np.sin(Q * pi) * np.sin(T_ * pi * .8)
            W = (wa(t)[:, None] * (1 - q)[None, :, None] + wb(t)[:, None] * q[None, :, None]).reshape(-1, len(K)); M = flaeche(V, M=FLUG); M.C[:, 0] = 1 - .5 * np.sin(Q.ravel() * pi) * T_.ravel(); M.C[:, 1] = (glatt(.12, 0, np.minimum(Q, 1 - Q)) * .8).ravel(); U = M.kopie().dreh_um(); n_ = M.normalen(); M.V += n_ * .006; U.V -= n_ * .006; T.append((M, W)); T.append((U, W))
        eins = lambda n: lambda t: np.eye(len(K))[np.full(len(t), NR[n])]
        haut(strahl(f'finger1_{s}'), strahl(f'finger2_{s}'), eins(f'finger1_{s}'), eins(f'finger2_{s}')); haut(strahl(f'finger2_{s}'), strahl(f'finger3_{s}'), eins(f'finger2_{s}'), eins(f'finger3_{s}'))
        # letzte Bahn: vom dritten Strahl zur Flanke; oben entlang des Arms
        r_ = np.linspace(0, 1, 40); q = np.linspace(0, 1, 40); V = np.zeros((40, 40, 3)); W = np.zeros((40, 40, len(K))); f3 = strahl(f'finger3_{s}')(r_); fl = sch + (hi - sch) * r_[:, None]; o = el(1 - q)
        for j, k in enumerate(q):
            rand = f3[-1] * (1 - k) + hi * k; rand = rand + (np.array([1.2, v * 2.2, .9]) - rand) * .26 * np.sin(k * pi); V[:, j] = o[j] + (rand - o[j]) * r_[:, None]; V[:, j, 2] -= .28 * np.sin(k * pi) * np.sin(r_ * pi * .8)
        V[:, 0] = f3; W = nah(V.reshape(-1, 3), [f'unterarm_{s}', f'arm_{s}', 'becken', 'brust', f'finger3_{s}'], 3.); T.append((flaeche(V, M=FLUG), W)); M = T[-1][0]; n_ = M.normalen(); U = M.kopie().dreh_um(); M.V += n_ * .006; U.V -= n_ * .006; T.append((U, W))
    return summe([a for a, _ in T]), np.vstack([w for _, w in T])
if __name__ == '__main__':
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    N, W = koerper(); N.UV = kasten_uv(N, .45); print('WRI Drache', len(N.V), len(N.F), N.V.min(0).round(1), N.V.max(0).round(1), flush=True)
    f = 1 if a else 100; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1 / f; N.V *= f
    ar = bpy.data.objects.new('Armature', bpy.data.armatures.new('Armature')); sc.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
    for n, (e, p, q) in B.items(): b = ar.data.edit_bones.new(n); b.head = np.array(p) * f; b.tail = np.array(q) * f; b.parent = ar.data.edit_bones[e] if e else None
    bpy.ops.object.mode_set(mode='OBJECT'); o = nach_blender(N, 'SKM_Drache', MATS)
    for j, n in enumerate(K):
        g = o.vertex_groups.new(name=n); w = np.round(W[:, j] * 40) / 40
        for k in np.unique(w[w > 0]): g.add(np.flatnonzero(w == k).tolist(), float(k), 'REPLACE')
    o.parent = ar; m = o.modifiers.new('Armature', 'ARMATURE'); m.object = ar
    if a:
        from mathutils import Vector; import math
        for n, fa in dict(Haut=(.2, .19, .2), Flughaut=(.35, .12, .1), Horn=(.7, .65, .55), Glut=(1, .3, .05)).items(): bpy.data.materials[n].diffuse_color = (*fa, 1)
        for n, w in (('arm_l', 28), ('unterarm_l', 12), ('arm_r', -20), ('hals2', 0)): b = ar.pose.bones[n]; b.rotation_mode = 'XYZ'; b.matrix = __import__('mathutils').Matrix.Translation(b.matrix.translation) @ __import__('mathutils').Matrix.Rotation(math.radians(w), 4, 'X') @ __import__('mathutils').Matrix.Translation(-b.matrix.translation) @ b.matrix; bpy.context.view_layer.update()
        sc.render.engine = 'BLENDER_WORKBENCH'; s = sc.display.shading; s.light = 'STUDIO'; s.color_type = 'MATERIAL'; s.show_cavity = True; s.show_shadows = True; s.show_backface_culling = True; sc.render.resolution_x = 960; sc.render.resolution_y = 540; sc.world = bpy.data.worlds.new('w'); ar.hide_render = True; c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.angle = 1.1
        for i, (O, Bl) in enumerate((((15, -9, 5), (1, 0, 0)), ((3, -14, -5), (0, 0, 0)), ((9.5, -2.8, 2), (6.4, 0, 1.2)), ((-4, 5, 16), (0, 0, 0)))): c.location = O; c.rotation_euler = (Vector(Bl) - Vector(O)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{a[0]}_{i}.png'; bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); ar.select_set(True); bpy.context.view_layer.objects.active = ar
        bpy.ops.export_scene.fbx(filepath=Z + 'SKM_Drache.fbx', use_selection=True, object_types={'MESH', 'ARMATURE'}, axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False, colors_type='LINEAR', use_armature_deform_only=False); print('WRI Drache geschrieben', os.path.getsize(Z + 'SKM_Drache.fbx'))
