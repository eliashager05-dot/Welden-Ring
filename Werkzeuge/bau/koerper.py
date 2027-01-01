"""Nackter Koerper des Ritters: die Gliederpuppe aufgeblasen, zu einer Haut verschmolzen, geglaettet, mit Muskeln. blender -b -P koerper.py
Ausgabe SM_J_Haut.fbx in der Haltung der Puppe; einbau.py (Teil nackt) uebertraegt die Knochengewichte und macht daraus SKM_Nackt"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import ruestung as RR, bpy; from ruestung import *
TEILE = {}
def kapselnetz(a, b, r1, r2): a, b = np.array(a, float), np.array(b, float); m = (a + b) / 2; r = max(r1, r2); N = huelle(lambda P: kapsel(P, a, b, r1, r2), np.minimum(a, b) - r * 1.2, np.maximum(a, b) + r * 1.2, 40); return N
def kanten(G): E = np.sort(np.vstack([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]), 1); E = np.unique(E, axis=0); return E[E[:, 0] != E[:, 1]]
def lapl(E, n):
    grad = np.bincount(E.ravel(), minlength=n)[:, None] + 1e-9
    return lambda X: np.stack([np.bincount(E[:, 0], X[E[:, 1], c], n) + np.bincount(E[:, 1], X[E[:, 0], c], n) for c in range(3)], -1) / grad - X
def arm_hand(V): return glatt(-.03, .05, (np.c_[np.abs(V[:, 0]), V[:, 1:]] - P('hand_l')) @ UARM.d) * (np.abs(V[:, 0]) > .38)
def durch(o, *mods):
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    for t, w in mods:
        m = o.modifiers.new('m', t)
        for k, v in w.items(): setattr(m, k, v)
        bpy.ops.object.modifier_apply(modifier=m.name)
def lies(o): me = o.data; me.calc_loop_triangles(); V = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', V); F = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', F); return V.reshape(-1, 3), F.reshape(-1, 3)
def haut():
    F = np.load('D:/WeldenRing_Cache/bau/manny.npz')['F']; V = RR.MV.copy(); k = np.round(V / 2e-5).astype(np.int64); _, idx, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); G = inv.ravel()[F]; V = V[idx]; N = Netz(V, G); AUF = .013; V = V + N.normalen() * (AUF * (1 - arm_hand(V)))[:, None] * np.where(V[:, 2:] < .09, .25, 1)
    hals = [kapselnetz((0, .016, 1.40), (0, .014, 1.566), .068, .060)] + [kapselnetz((v * .01, .022, 1.515), (v * .150, .022, 1.452), .046, .040) for v in (-1, 1)] + [kapselnetz((v * .02, -.012, 1.462), (v * .15, .005, 1.462), .020, .022) for v in (-1, 1)]; o = nach_blender(summe([Netz(V, G)] + hals), 'haut'); durch(o, ('REMESH', dict(mode='VOXEL', voxel_size=.0042))); V, G = lies(o); bpy.data.objects.remove(o)
    E = kanten(G); n = len(V); L = lapl(E, n); fern = arm_hand(V); fest = np.clip(1 - .8 * fern - .5 * (V[:, 2] < .10), 0, 1)[:, None]; U = V.copy()
    for i in range(170): U += .62 * L(U) * fest; U -= .633 * L(U) * fest
    naht = np.exp(-((np.abs(U[:, 0]) - .185) / .035) ** 2) * glatt(1.16, 1.22, U[:, 2]) * (1 - fern) + np.exp(-((U[:, 2] - .105) / .022) ** 2) + np.exp(-((np.hypot(U[:, 0], U[:, 1]) - .10) / .07) ** 2) * glatt(1.40, 1.44, U[:, 2])
    for i in range(90): U += .6 * L(U) * np.clip(naht, 0, 1)[:, None]
    nn = Netz(U, G).normalen(); U = U - nn * (AUF * .86 * (1 - fern) * np.where(U[:, 2] < .09, .25, 1))[:, None]; nn = Netz(U, G).normalen(); Q = np.c_[np.abs(U[:, 0]), U[:, 1:]]; x, y, z = Q.T; v = np.clip(-nn[:, 1], 0, 1); h = np.clip(nn[:, 1], 0, 1); rumpf = glatt(.215, .16, x); g = lambda c, s: np.exp(-(((x - c[0]) / s[0]) ** 2 + ((z - c[1]) / s[1]) ** 2))
    d = v * .013 * g((.078, 1.335), (.062, .045)) - v * .0045 * np.exp(-(x / .012) ** 2) * glatt(1.0, 1.05, z) * glatt(1.43, 1.38, z) - v * .006 * g((.085, 1.272), (.055, .010)) + v * .004 * g((.10, 1.455), (.06, .008))
    for zz in (1.215, 1.150, 1.085): d += v * .005 * g((.036, zz), (.024, .023))
    d += h * .009 * g((.085, 1.36), (.055, .075)) - h * .007 * np.exp(-(x / .014) ** 2) * glatt(.97, 1.02, z) * glatt(1.48, 1.42, z) + h * .007 * g((.042, 1.10), (.020, .10)); d *= rumpf
    def laengs(a, b, t, br, wo, ho): a, b = P(a), P(b); e = b - a; l = np.linalg.norm(e); q = Q - a; s_ = q @ e / l / l; r_ = np.linalg.norm(q - np.outer(s_ * l, e / l), axis=1); return ho * np.exp(-((s_ - t) / br) ** 2) * glatt(.14, .11, r_) * np.clip(nn[:, 1] * wo + .25, 0, 1)
    d += laengs('upperarm_l', 'lowerarm_l', .55, .22, -1, .009) + laengs('upperarm_l', 'lowerarm_l', .45, .24, 1, .008) + laengs('lowerarm_l', 'hand_l', .25, .24, 0, .014) + laengs('calf_l', 'foot_l', .27, .20, 1, .012) + laengs('thigh_l', 'calf_l', .55, .28, -1, .009) + laengs('thigh_l', 'calf_l', .50, .28, 1, .007)
    d += .004 * np.exp(-((z - .50) / .035) ** 2) * v  # Knie
    zeh = glatt(-.155, -.19, y) * glatt(.10, .05, z); tx = x - P('ball_l')[0] - .012 * (y + .14) / -.1
    for c in (-.022, .002, .022, .040): d -= .012 * zeh * np.exp(-((tx - c) / .0035) ** 2)
    U = U + nn * (d * (1 - fern))[:, None]
    for i in range(5): U += .45 * L(U) * fest
    o = nach_blender(Netz(U, G), 'haut'); durch(o, ('DECIMATE', dict(ratio=min(1, 52000 / len(G))))); V, G = lies(o); bpy.data.objects.remove(o); m_ = V[G].mean(1); G = G[(m_[:, 2] < 1.528) | ((m_[:, 2] < 1.60) & (np.hypot(m_[:, 0], m_[:, 1] - .014) < .058))]; nutz = np.unique(G); nr = np.zeros(len(V), int); nr[nutz] = np.arange(len(nutz)); return Netz(V[nutz], nr[G], None, METALL)
TEILE['Neu'] = haut
def leib(): F = np.load('D:/WeldenRing_Cache/bau/manny.npz')['F']; V = RR.MV; G = F[V[F][:, :, 2].max(1) < 1.545]; nutz = np.unique(G); nr = np.zeros(len(V), int); nr[nutz] = np.arange(len(nutz)); return Netz(V[nutz], nr[G], None, METALL)
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n, f in (('SM_J_Haut', haut), ('SM_J_Leib', leib)): N = f(); N.UV = kasten_uv(N, 1.2); fbx(nach_blender(N, n, MATS), Z + n + '.fbx'); print('WRI', n, len(N.V), len(N.F), N.V.min(0).round(3), N.V.max(0).round(3))
