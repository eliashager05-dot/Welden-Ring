"""Sunfyre, Teil 2: Schuppen einzeln gelegt, Netz ausgeduennt und abgewickelt, Bilder gerechnet, LODs und FBX geschrieben.
blender -b -P drache_haut.py -- schuppen netz bilder fluegel horn auge aus   (jede Stufe legt ihr Ergebnis nach drache/zw)
Jede Schuppe ist ein eigener Schild mit Ort, Richtung, Groesse und Farbe. Hoehe, Normale und Farbe werden je Bildpunkt aus den Schilden im Raum gerechnet, darum gibt es an den Naehten keine Bruecke im Muster."""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import bpy; from mathutils.kdtree import KDTree; from drache import *; ZW = Z + 'zw/'; TEX = Z + 'tex/'; os.makedirs(TEX, exist_ok=True); T0 = time.time()
PX = int(os.environ.get('PX', 4096)); FORM = os.environ.get('FORM', 'fein'); LODN = (int(os.environ.get('N0', 91000)), 32000, 9000)
def sage(*a): print('WRI', int(time.time() - T0), *a, flush=True)
def baum(P): k = KDTree(len(P)); [k.insert(p, i) for i, p in enumerate(P)]; k.balance(); return k
def naechste(k, P, n): return np.array([[i for _, i, _ in k.find_n(p, n)] for p in P], np.int32)
STREIF = .855; streif = lambda U: np.stack([STREIF + .0035 + U[..., 0] * .0282 + 0 * U[..., 1], .003 + .994 * U[..., 1]], -1) * 1.   # rechts im Schuppenbild fuenf Streifen fuer die Fluegelfinger
def lage(P):
    """Alles, was Groesse, Richtung und Farbe einer Schuppe bestimmt"""
    D = teile(P); s, a, _ = achse(P); x = X_VON_S(s); y = np.abs(P[:, 1]); phi = np.degrees(np.arctan2(a, y)); q = zu_kopf(P); m = np.minimum(D['rumpf'], D['kopf']); L = {}
    L['bein'] = glatt(-.10, .12, np.minimum(m, D['arm']) - D['bein']); L['arm'] = glatt(-.10, .14, np.minimum(m, D['bein']) - D['arm']); L['kopf'] = glatt(-.16, .04, q[:, 0]) * (P[:, 0] > 6.6) * (1 - L['arm']); L['x'] = x; L['phi'] = phi; L['q'] = q; Q = P * A(1, 0, 1) + np.abs(P) * A(0, 1, 0); L['Q'] = Q
    L['knie'] = _seg_l(Q, HU, KN_), _seg_l(Q, KN_, KNO); L['ell'] = _seg_l(Q, SCH, ELL), _seg_l(Q, ELL, HAG); return L
def _seg_l(P, a, b): d = b - a; return (P - a) @ d / (d @ d)
def bauchig(L): return glatt(-28, -52, L['phi']) * (1 - L['bein']) * (1 - L['arm']) * (1 - L['kopf'])
def groesse(P, L=None):
    L = L or lage(P); x, phi, Q, q = L['x'], L['phi'], L['Q'], L['q']; g = .80 * np.interp(x, [-9.2, -8, -6, -4, -1, 1, 2.5, 3.5, 5, 6.4, 7.1], [.018, .026, .036, .044, .054, .060, .066, .058, .046, .038, .032])
    g = g * (1 + .50 * glatt(50, 84, phi)); br = np.interp(x, [-9, -4, -1, .8, 2.2, 3.4, 4.2, 7], [.03, .07, .10, .15, .185, .16, .08, .05]); g = g + (np.maximum(br, g) - g) * glatt(5, -48, phi)
    h2, h1 = L['knie'][1], L['knie'][0]; b = np.where(h2 > .02, np.interp(h2, [0, .6, 1., 1.3], [.050, .040, .030, .027]), np.interp(h1, [0, 1], [.056, .050])); zehe = (Q[:, 2] < -2.44); b = np.where(zehe, np.where(Q[:, 2] < -2.585, .018, .022), b); g = g + (b - g) * L['bein']
    e1, e2 = L['ell']; a = np.where(e2 > .02, np.interp(e2, [0, .5, 1, 1.1], [.044, .038, .030, .026]), np.interp(e1, [0, .5, 1], [.058, .050, .044])); g = g + (a - g) * L['arm']
    u, y, v = q[:, 0], np.abs(q[:, 1]), q[:, 2]; k = np.interp(u, [-.2, .1, .5, .8, 1.2, 1.6, 1.85], [.036, .036, .029, .023, .020, .018, .015]); k = k * (1 + .35 * glatt(.10, .28, v) * glatt(.75, .3, u)); da = np.linalg.norm((np.stack([u, y, v], 1) - AUGE_M) * A(.8, 1, 1), axis=1); k = np.minimum(k, .010 + .16 * np.maximum(da - .06, 0)); k = np.minimum(k, np.where((u > .5) & (np.abs(v - lippe(u)) < .030), .017, 1)); g = g + (k - g) * L['kopf']
    return g
def richtung(P, L, n):
    """Spitze zeigt zum Schwanz, an Armen und Beinen nach aussen, am Kopf nach hinten"""
    s = S_VON_X(L['x']); t = -vorn(s); Q = L['Q']; v = np.sign(P[:, 1]); v[v == 0] = 1; sp = lambda d: d * np.stack([np.ones(len(P)), v, np.ones(len(P))], 1)
    b = np.where(L['knie'][1][:, None] > 0, eins(KNO - KN_), eins(KN_ - HU)); fu = Q[:, 2] < -2.42; b = np.where(fu[:, None], np.where((Q[:, 0] > -.10)[:, None], A(1, 0, -.1), A(-1, 0, -.1)), b); a = np.where(L['ell'][1][:, None] > 0, eins(HAG - ELL), eins(ELL - SCH))
    t = t * (1 - L['bein'] - L['arm']).clip(0)[:, None] + sp(b) * L['bein'][:, None] + sp(a) * L['arm'][:, None]; k = von_kopf(np.tile(A(-1, 0, .1), (1, 1)))[0] - K0; k = np.tile(k, (len(P), 1)); k[:, 1] = np.sign(P[:, 1]) * .25; t = t * (1 - L['kopf'])[:, None] + k * L['kopf'][:, None]
    t = t - n * (t * n).sum(1, keepdims=True); return eins(t)
def beide_f(P): return np.minimum(d_leib(P), 9)
def schuppen():
    q = np.load(ZW + f'form_{FORM}.npz'); V, JV = q['V'].astype(float), q['JV'].astype(float); rg = np.random.default_rng(1); C, G, ART = [], [], []   # ART 0 Schuppe, 1 Schild, 2 Querplatte
    def ring(x, phi):
        """Punkte auf der Haut bei x (n) und Winkel phi (n), linke Seite positiv"""
        s = S_VON_X(x); c = mitte(s); f = vorn(s); n = np.stack([-f[:, 2], 0 * s, f[:, 0]], 1); ph = np.radians(phi); d = np.stack([np.cos(ph), np.cos(ph), np.cos(ph)], 1) * A(0, 1, 0) + n * np.sin(ph)[:, None]; w = np.stack([np.interp(s, TS, TT[:, k]) for k in (1, 3)], 1).max(1); return c + d * w[:, None] * .97
    # Bauch: versetzte Schilde an Brust und Bauch, Querplatten an Kehle und Schwanz
    def umfang(x, a0, a1): f = np.radians(np.linspace(a0, a1, 24)); s = S_VON_X(np.array([x])); w, h = np.interp(s, TS, TT[:, 1])[0], np.interp(s, TS, TT[:, 3])[0]; return np.sum(np.hypot(np.diff(np.cos(f) * w), np.diff(np.sin(f) * h)))
    x = 6.95; z = 0
    while x > -8.7:
        hals = x > 4.15; schw = x < -1.1; l = np.interp(x, [-8.7, -4, -1, .8, 2.2, 3.4, 4.2, 7], [.05, .10, .13, .155, .19, .165, .115, .070])
        if hals or schw: # drei Platten je Reihe, die mittlere breit
            bo = umfang(x, -90, -40); mb = bo * 1.10
            for ph, br in ((-90, mb), (-58, bo * .62), (-122, bo * .62)): C.append(ring(np.array([x - (0 if ph == -90 else l * .5)]), np.array([ph]))); G.append([[l * 1.0, br]]); ART.append([2])
            x -= l * .86
        else:
            ph = -90.; k = 0; off = .5 * (z % 2); u = umfang(x, -90, -12); n = int(round(u / (l * .92))); 
            for i in range(-n, n + 1):
                f = (i + off) / max(n, 1); ab = abs(f)
                if ab > 1.02: continue
                gr = l * (1 - .42 * ab); C.append(ring(np.array([x + rg.normal(0, .008)]), np.array([-90 + 78 * np.sign(f) * ab ** .92 + rg.normal(0, .8)]))); G.append([[gr * 1.10, gr * 1.05]]); ART.append([1])
            x -= l * .70
        z += 1
    # Querplatten auf den Zehen und auf dem Oberarm
    for zeh in ZEH + [DAU]:
        for i in range(len(zeh) - 1):
            for k in np.linspace(.06, .94, 7 if i == 0 else 5):
                for v in (1, -1): C.append(((zeh[i] * (1 - k) + zeh[i + 1] * k) + A(0, 0, .07))[None] * A(1, v, 1)); G.append([[.032, .074]]); ART.append([2])
    for a, b, l0, l1, off in ((SCH, ELL, .15, .11, A(.05, 0, .20)), (ELL, HAG, .11, .07, A(0, 0, .16))):
        for k in np.linspace(.18 if a is SCH else .06, .95, 17 if a is SCH else 26):
            for v in (1, -1): C.append((a + (b - a) * k + off)[None] * A(1, v, 1)); g_ = l0 + (l1 - l0) * k; G.append([[g_ * 1.15, g_ * 1.5]]); ART.append([2])
    C = np.vstack(C); G = np.vstack(G); ART = np.concatenate(ART); C = auf_flaeche(d_leib, C, 6); D = teile(C); ok = (np.abs(ganz(D)) < .01) & ((ART == 2) & (np.minimum(D['bein'], D['arm']) < .05) | (np.minimum(D['bein'], D['arm']) > .02)) & ~((ART == 1) & (np.minimum(D['bein'], D['arm']) < .10) & (C[:, 2] > -.1)); C, G, ART = C[ok], G[ok], ART[ok]; sage('Platten', len(C))
    # Rest dicht gepackt: Punkte der Haut in zufaelliger Folge, jeder haelt Abstand nach seiner Groesse
    W = np.vstack([V, JV]); i = rg.permutation(len(W)); W = W[i]; ki = i >= len(V); g = groesse(W) * rg.uniform(.88, 1.14, len(W)); c0 = .03; gt = {}; PP = [tuple(p) for p in C]; RR = [max(a, b) for a, b in G]; HH = list(G); AA = list(ART); JJ = [False] * len(C); GB = list(G)
    def lege(j, p, r):
        lo = np.floor((np.array(p) - r) / c0).astype(int); hi = np.floor((np.array(p) + r) / c0).astype(int)
        for a in range(lo[0], hi[0] + 1):
            for b in range(lo[1], hi[1] + 1):
                for c in range(lo[2], hi[2] + 1): gt.setdefault((a, b, c), []).append(j)
    rad = [.5 * (a * b) ** .5 for a, b in G]
    for j, p in enumerate(PP): lege(j, p, rad[j] * 1.25)
    zl = np.floor(W / c0).astype(int); Wl = W.tolist(); gl = g.tolist(); zl = list(map(tuple, zl.tolist())); jl = ki.tolist()
    for p, r, z_, jj in zip(Wl, gl, zl, jl):
        frei = True; r2 = r * .5
        for j in gt.get(z_, ()):
            o = PP[j]; ab_ = (rad[j] + r2) * (.98 if AA[j] == 0 else .92)
            if (p[0] - o[0]) ** 2 + (p[1] - o[1]) ** 2 + (p[2] - o[2]) ** 2 < ab_ * ab_ and JJ[j] == jj: frei = False; break
        if frei: PP.append(tuple(p)); rad.append(r2); AA.append(0); JJ.append(jj); HH.append((r, r)); lege(len(PP) - 1, p, r2 + .034 if r < .07 else r2 * 2)
    C = np.array(PP); G = np.array(HH); ART = np.array(AA); J = np.array(JJ); sage('Schuppen', len(C), 'davon Kiefer', J.sum()); f = lambda P, j: d_kiefer(P) if j else d_leib(P)
    for r_ in range(5): # abstossen, bis sie gleichmaessig sitzen
        for j in (False, True):
            idx = np.flatnonzero(J == j); k = baum(C[idx]); nb = idx[naechste(k, C[idx], 8)[:, 1:]]; d = C[idx][:, None] - C[nb]; l = laenge(d); so = (.5 * (np.sqrt(G[idx].prod(1))[:, None] + np.sqrt(G[nb].prod(2))))[..., None]; st = np.where(ART[nb] > 0, 1.2, 1.)[..., None]; v = (d / np.maximum(l, 1e-6) * np.maximum(0, 1.06 - l / so) * st * so).sum(1) * .32; v[ART[idx] > 0] = 0; C[idx] = auf_flaeche(lambda P: f(P, j), C[idx] + v, 1)
    n = np.zeros_like(C); 
    for j in (False, True): n[J == j] = eins(grad(lambda P: f(P, j), C[J == j], .006))
    L = lage(C); t = richtung(C, L, n); w = rg.normal(0, .10, len(C)) * (ART == 0); b = np.cross(n, t); t = eins(t + b * w[:, None]); b = np.cross(n, t); ph = L['phi']
    np.savez(ZW + 'schuppen.npz', C=C, G=G, ART=ART, J=J, n=n, t=t, b=b, rnd=rg.random((len(C), 6)), phi=ph, x=L['x'], bein=L['bein'], arm=L['arm'], kopf=L['kopf'], u=L['q'][:, 0], v=L['q'][:, 2], fuss=L['Q'][:, 2] < -2.44); sage('Schuppen fertig', [int((ART == k).sum()) for k in range(3)])
class Schilde:
    def __init__(s, kiefer):
        q = np.load(ZW + 'schuppen.npz'); m = q['J'] == kiefer if not isinstance(kiefer, dict) else None; s.d = {k: q[k][m] for k in q.files} if m is not None else kiefer; s.C = s.d['C'].astype(np.float32); s.t = s.d['t'].astype(np.float32); s.b = s.d['b'].astype(np.float32); s.G = s.d['G'].astype(np.float32); s.A = s.d['ART']; s.R = s.d['rnd'].astype(np.float32); g = s.G.max(1)
        s.gr = np.flatnonzero(g > .085); s.kl = np.flatnonzero(g <= .085); s.kk = baum(s.C[s.kl]); s.kg = baum(s.C[s.gr]) if len(s.gr) else None
        s.H = np.where(s.A == 0, .17 * g, np.where(s.A == 1, .075 * g + .004, .10 * s.G[:, 0] + .002)).astype(np.float32)
    def nachbarn(s, P, nk=16, ng=7):
        a = s.kl[naechste(s.kk, P, nk)]; return np.c_[a, s.gr[naechste(s.kg, P, min(ng, len(s.gr)))]] if s.kg else a
    def hoehe(s, P, idx):
        """hoechste Schuppe ueber P: Hoehe, Nummer, Randnaehe, Lage laengs und quer"""
        P = P.astype(np.float32); d = P[:, None] - s.C[idx]; g = s.G[idx]; ar = s.A[idx]; x = np.einsum('ijk,ijk->ij', d, s.t[idx]) / (g[..., 0] * np.where(ar == 2, .62, np.where(ar == 1, .76, .82))); y = np.einsum('ijk,ijk->ij', d, s.b[idx]) / (g[..., 1] * np.where(ar == 2, .54, np.where(ar == 1, .61, .67))); ay = np.abs(y); xx = np.clip((x - .02) / 1.02, 0, 1)
        w = np.where(ar == 0, np.maximum(0, 1 - xx ** 1.75) ** .62, np.where(ar == 1, 1 - xx ** 1.7, np.maximum(0, 1 - xx ** 5) ** .5)); e = np.minimum(w - ay, np.minimum(x + 1.0, 1.04 - x)); H = s.H[idx]; r = s.R[idx]
        kiel = np.where(ar == 1, .22 * np.maximum(0, 1 - ay / .16) * glatt(-.5, .2, x), np.where(ar == 0, .16 * np.maximum(0, 1 - ay / .30), 0.)); h = H * (.34 + .52 * (x + 1) / 2 + .20 * (1 - np.minimum(ay, 1) ** 2) + kiel + .10 * r[..., 0]) * np.clip(e / .13, 0, 1) ** .55; h = np.where(e > 0, h, 0)
        j = h.argmax(1); z = np.arange(len(P)); return h[z, j], idx[z, j], e[z, j], x[z, j], y[z, j]
def verschiebe(V, F, kiefer):
    """grosse Platten wirklich ins Netz, kleine nur als Bild"""
    s = Schilde(kiefer); H = np.zeros(len(V))
    for i in np.array_split(np.arange(len(V)), max(1, len(V) // 60000)):
        idx = s.nachbarn(V[i], 8, 7); h, nr, *_ = s.hoehe(V[i], idx); H[i] = h * glatt(.040, .095, s.G[nr].max(1))
    N = Netz(V, F); return V + N.normalen() * (H * (1 - im_maul(V, kiefer)))[:, None]
def taubin(V, F, n, w=None):
    E = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0); z = np.bincount(E.ravel(), minlength=len(V))[:, None]
    for i in range(2 * n): S = np.stack([np.bincount(E[:, 0], V[E[:, 1], k], len(V)) + np.bincount(E[:, 1], V[E[:, 0], k], len(V)) for k in range(3)], 1) / z; V = V + (.5 if i % 2 == 0 else -.52) * (S - V) * (1 if w is None else w)
    return V
def dezimiere(V, F, ziel, schutz, name):
    N = Netz(V, F); o = nach_blender(N, name, ('M',)); g = o.vertex_groups.new(name='s'); q = np.round(schutz * 20) / 20
    for k in np.unique(q[q > 0]): g.add(np.flatnonzero(q == k).tolist(), float(k), 'REPLACE')
    bpy.context.view_layer.objects.active = o; m = o.modifiers.new('t', 'TRIANGULATE'); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ziel / (2 * len(F)); m.vertex_group = 's'; m.vertex_group_factor = 1.; m.invert_vertex_group = True; m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); X = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', X); T = np.zeros(len(me.polygons) * 3, np.int32); me.loops.foreach_get('vertex_index', T); bpy.data.meshes.remove(me); return X.reshape(-1, 3).astype(float), T.reshape(-1, 3)
def marken(P, n, kiefer):
    """Inseln der Abwicklung und Materialbereich je Flaeche"""
    s = (P[:, 1] >= 0).astype(int); q = zu_kopf(P)
    if kiefer: innen = im_maul(P, True) > .5; return np.where(innen, 1, 2 + s) + 900, np.full(len(P), KOPF)
    L = lage(P); mk = np.zeros(len(P), int); ma = np.zeros(len(P), int); x = L['x']; W = np.stack([.5 * np.ones(len(P)), L['bein'], L['arm']], 1).argmax(1); Q = L['Q']; bauch = (L['phi'] < -40) & (x > -8.6)
    ab = np.digitize(x, [-6.6, -4.8, -3.3, -2., -.8, .4, 1.6, 2.7, 3.6, 4.6, 5.7]); mk = np.where(bauch, 100 + np.digitize(x, [-6.2, -4.2, -2.5, -1, .3, 1.4, 2.3, 3.2, 4.2, 5.4]), 10 + ab * 2 + s); ma = np.where(bauch, BAUCH, SCHUPPEN)
    ko = q[:, 0] > -.10; ko &= P[:, 0] > 6.8; innen = im_maul(P, False) > .5; mk = np.where(ko, np.where(innen, 300, 301 + s), mk); ma = np.where(ko, KOPF, ma)
    b = W == 1; kn = L['knie']; oben = Q[:, 1] > np.where(kn[1] > 0, .89, .74); fuss = Q[:, 2] < -2.37; dz = np.stack([np.min([_ds(Q, z[i], z[i + 1]) for i in range(len(z) - 1)], 0) for z in ZEH + [DAU]], 1); ze = dz.argmin(1); bei = np.where(ze < 3, Q[:, 0] > .20, Q[:, 0] < -.13); fl = n[:, 2] > -.15; mb = np.where(fuss, np.where(bei, 20 + 2 * ze, 18) + fl, 2 * ((kn[1] > 0).astype(int) + (kn[1] > .5)) + oben); mk = np.where(b, 400 + s * 50 + mb, mk); ma = np.where(b, SCHUPPEN, ma)
    a = W == 2; e = L['ell']; vo = n[:, 2] > np.where(e[1] > 0, .0, -.05); ma = np.where(a, SCHUPPEN, ma); mk = np.where(a, 600 + s * 50 + np.where(e[1] > .97, 8, np.where(e[1] > 0, 4 + 2 * (e[1] > .5), 2 * (e[0] > .5))) + vo, mk); return mk, ma
def _ds(P, a, b): d = b - a; t = np.clip((P - a) @ d / (d @ d), 0, 1); return np.linalg.norm(P - a - t[:, None] * d, axis=1)
def mehrheit(mk, F, n=12):
    """einzelne Flaechen an die Marke ihrer Nachbarn angleichen, kleine Inseln aufloesen"""
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); f = np.tile(np.arange(len(F)), 3); E = np.sort(E, 1); o = np.lexsort((E[:, 1], E[:, 0])); E = E[o]; f = f[o]; g = np.flatnonzero((E[1:] == E[:-1]).all(1)); a, b = f[g], f[g + 1]; nb = np.full((len(F), 3), -1); z = np.zeros(len(F), int)
    for p, q in ((a, b), (b, a)):
        for i, j in zip(p, q):
            if z[i] < 3: nb[i, z[i]] = j; z[i] += 1
    nb = np.where(nb < 0, np.arange(len(F))[:, None], nb)
    for _ in range(n): m = mk[nb]; gl = (m[:, 0] == m[:, 1]) | (m[:, 0] == m[:, 2]); x = np.where(gl, m[:, 0], np.where(m[:, 1] == m[:, 2], m[:, 1], mk)); mk = np.where((m != mk[:, None]).sum(1) >= 2, x, mk)
    for _ in range(4): # Inseln unter 60 Flaechen
        p = np.arange(len(F)); gl = mk[a] == mk[b]; A_, B_ = a[gl], b[gl]
        while True:
            q = p.copy(); np.minimum.at(q, A_, p[B_]); np.minimum.at(q, B_, p[A_]); q = q[q]
            if (q == p).all(): break
            p = q
        gr = np.bincount(p, minlength=len(F))[p]; kl = gr < 60
        if not kl.any(): break
        rand = kl[:, None] & (mk[nb] != mk[:, None]) & (gr[nb] >= 60); i = np.flatnonzero(rand.any(1)); mk[i] = mk[nb[i, rand[i].argmax(1)]]
    return mk
def abwickeln(V, F, mk, ma):
    """je Materialbereich ein eigenes Bild"""
    UV = np.zeros((len(F), 3, 2))
    for m in np.unique(ma):
        i = np.flatnonzero(ma == m); u, inv = np.unique(F[i], return_inverse=True); f = inv.reshape(-1, 3); me = bpy.data.meshes.new('u'); me.from_pydata(V[u].tolist(), [], f.tolist()); o = bpy.data.objects.new('u', me); bpy.context.scene.collection.objects.link(o); me.uv_layers.new(name='UV'); bpy.context.view_layer.objects.active = o; o.select_set(True)
        E = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); E = np.sort(E.reshape(-1, 2), 1); k = E[:, 0].astype(np.int64) * len(u) + E[:, 1]; o_ = np.argsort(k); lo = np.full(len(E), 1 << 40); hi = np.full(len(E), -1)
        for a, b in ((0, 1), (1, 2), (2, 0)): e = np.sort(f[:, [a, b]], 1); j = o_[np.searchsorted(k[o_], e[:, 0].astype(np.int64) * len(u) + e[:, 1])]; np.minimum.at(lo, j, mk[i]); np.maximum.at(hi, j, mk[i])
        me.edges.foreach_set('use_seam', lo != hi); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', fill_holes=True, margin=.002, iterations=12, no_flip=True) if os.environ.get('SLIM', '1') == '1' else bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.002); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=.0025, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
        U = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', U); UV[i] = U.reshape(-1, 3, 2) * ([STREIF, 1] if m == SCHUPPEN else [1, 1]); fl = np.abs(np.cross(UV[i][:, 1] - UV[i][:, 0], UV[i][:, 2] - UV[i][:, 0])).sum() / 2; ar = np.linalg.norm(np.cross(V[F[i, 1]] - V[F[i, 0]], V[F[i, 2]] - V[F[i, 0]]), axis=1).sum() / 2; sage(MATS[m], len(i), 'Flaechen', round(ar, 1), 'm2, Bild gefuellt', round(fl, 2), 'Punkte je m', round((fl / ar) ** .5 * PX)); bpy.data.objects.remove(o)
    return UV
def kiefergewicht(X):
    """alles am Kiefer, nur die Zunge selbst an der Zunge: dieselbe Form wie in d_kiefer, vorn endet sie bei 1.50, sonst hebt sie das Kinn mit"""
    z = zu_kopf(X); u, y, a = z[:, 0], z[:, 1], z[:, 2] - lippe(np.maximum(z[:, 0], .3)) + .006; zg = quer(y, a + .062 - .016 * np.sin(np.clip(u, .3, 1.6) * 2.2), .062 * glatt(1.50, 1.15, u) + .008, .032 * (.4 + .6 * glatt(1.5, 1.2, u)), 2.)
    zu = glatt(.55, .80, u) * glatt(.012, .004, zg) * (u < 1.515); W = voll('kiefer', len(X)); W[:, NR['zunge']] = zu; W[:, NR['kiefer']] -= zu; return W
def gewichte_neu():
    """nur die Kiefergewichte in netz.npz neu setzen, Netz und Abwicklung bleiben"""
    q = dict(np.load(ZW + 'netz.npz')); k = q['K'].astype(bool); q['W'][k] = kiefergewicht(q['V'][k].astype(float)); np.savez(ZW + 'netz.npz', **q); sage('Zunge', int((q['W'][k][:, NR['zunge']] > .5).sum()), 'von', int(k.sum()))
def netz():
    q = np.load(ZW + f'form_{FORM}.npz'); T = []
    for V, F, kiefer, ziel in ((q['V'].astype(float), q['F'], False, LODN[0]), (q['JV'].astype(float), q['JF'], True, 8000)):
        V = taubin(V, F, 3); X = verschiebe(V, F, kiefer); sage('verschoben', len(V)); k = zu_kopf(V); L_ = lage(V) if not kiefer else None; sch = np.full(len(V), .2) if kiefer else np.clip(.0 + .22 * glatt(-.2, .3, k[:, 0]) * (V[:, 0] > 6.8) + .35 * glatt(.35, .12, np.linalg.norm(np.stack([k[:, 0], np.abs(k[:, 1]), k[:, 2]], 1) - AUGE_M, axis=1)) + .5 * glatt(.13, .06, np.linalg.norm(np.stack([k[:, 0], np.abs(k[:, 1]), k[:, 2]], 1) - A(1.66, .10, .11), axis=1)) + .30 * (V[:, 2] < -2.35) + .35 * glatt(.45, .25, np.linalg.norm(L_['Q'] - HAG, axis=1)), 0, 1)
        X, f = dezimiere(X, F, ziel, sch, 'd'); mk, ma = marken(X[f].mean(1), eins(np.cross(X[f[:, 1]] - X[f[:, 0]], X[f[:, 2]] - X[f[:, 0]])), kiefer); mk = mehrheit(mk, f); ma = np.where(mk >= 900, KOPF, np.where((mk >= 300) & (mk < 400), KOPF, np.where((mk >= 100) & (mk < 200), BAUCH, SCHUPPEN))); sage('ausgeduennt', len(X), len(f), 'Marken', len(np.unique(mk)))
        fu = (lambda P: d_kiefer(P)) if kiefer else d_leib; ns = eins(grad(fu, auf_flaeche(fu, X, 2), .010))
        if kiefer: W = kiefergewicht(X)
        else: W = grob(gewichte(X), np.c_[f, -np.ones(len(f), int)], 5)
        T.append((X, f, mk, ma, ns, W.astype(np.float32), np.full(len(X), kiefer)))
    o = len(T[0][0]); V = np.vstack([T[0][0], T[1][0]]); F = np.vstack([T[0][1], T[1][1] + o]); mk, ma = [np.concatenate([T[0][k], T[1][k]]) for k in (2, 3)]; UV = abwickeln(V, F, mk, ma); np.savez(ZW + 'netz.npz', V=V, F=F, M=ma, UV=UV, ns=np.vstack([T[0][4], T[1][4]]), W=np.vstack([T[0][5], T[1][5]]), K=np.concatenate([T[0][6], T[1][6]])); sage('Netz fertig')
# ---------------------------------------------------------------- Bilder
def raster(U, px):
    """Dreiecksnummer und Lage im Dreieck je Bildpunkt; Zeile 0 ist oben (v = 1)"""
    nr = np.full((px, px), -1, np.int32); ba = np.zeros((px, px, 2), np.float32); X = np.stack([U[..., 0] * px - .5, (1 - U[..., 1]) * px - .5], -1); lo = np.clip(np.floor(X.min(1)).astype(int), 0, px - 1); hi = np.clip(np.ceil(X.max(1)).astype(int), 0, px - 1)
    for i in range(len(U)):
        x0, y0 = lo[i]; x1, y1 = hi[i]; a, b, c = X[i]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-12: continue
        x = np.arange(x0, x1 + 1)[None] - a[0]; y = np.arange(y0, y1 + 1)[:, None] - a[1]; q = (x * (c[1] - a[1]) - y * (c[0] - a[0])) / d; r = (y * (b[0] - a[0]) - x * (b[1] - a[1])) / d; m = (q >= -.002) & (r >= -.002) & (q + r <= 1.002)
        if m.any(): s = nr[y0:y1 + 1, x0:x1 + 1]; t = ba[y0:y1 + 1, x0:x1 + 1]; s[m] = i; t[m] = np.stack([q, r], -1)[m]
    return nr, ba
def polster(B, m, n=12):
    """Rand der Inseln nach aussen fortsetzen; B Liste von Bildern"""
    m = m.copy()
    for _ in range(n):
        z = np.zeros(m.shape, np.float32); S = [np.zeros_like(b) for b in B]
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            k = np.roll(m, d, ax); z += k
            for s, b in zip(S, B): s += np.roll(b, d, ax) * (k if b.ndim == 2 else k[..., None])
        neu = ~m & (z > 0)
        for s, b in zip(S, B): b[neu] = s[neu] / (z[neu] if b.ndim == 2 else z[neu][:, None])
        m |= neu
    for b in B: b[~m] = b[m].mean(0) if m.any() else 0
def weich(b, m, r):
    """Kastenweichzeichner dreifach, nur ueber gueltige Punkte"""
    def k(a, ax): c = np.cumsum(np.insert(a, 0, 0, ax), ax, dtype=np.float64); n = a.shape[ax]; i = np.arange(n); hi = np.minimum(i + r + 1, n); lo = np.maximum(i - r, 0); return (np.take(c, hi, ax) - np.take(c, lo, ax)).astype(np.float32)
    f = m.astype(np.float32); b = b * f
    for _ in range(2): b = k(k(b, 0), 1); f = k(k(f, 0), 1); g = np.maximum(f, 1e-6); b = np.where(m, b / g, 0).astype(np.float32); f = m.astype(np.float32)
    return b
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
ganzes = {}
def alles():
    """LOD0 mit allen Anbauten als Dreiecke: V, F, UV, M, W; dazu Tangenten wie in Unreal (MikkTSpace)"""
    if ganzes: return ganzes
    q = np.load(ZW + 'netz.npz'); T = anbau(); N = summe([a for a, _ in T]); W = np.vstack([w for _, w in T]); d = N.F[:, 3] >= 0; F = np.vstack([N.F[:, :3], N.F[d][:, [0, 2, 3]]]); M = np.r_[N.M, N.M[d]]; U = np.vstack([N.UV[:, :3], N.UV[d][:, [0, 2, 3]]]); f = M == SCHUPPEN; U[f] = streif(U[f]); X = N.V[F]; ok = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1) > 1e-10; F, M, U = F[ok], M[ok], U[ok]
    o = len(q['V']); ganzes.update(V=np.vstack([q['V'], N.V]), F=np.vstack([q['F'], F + o]), UV=np.vstack([q['UV'], U]), M=np.r_[q['M'], M], W=vier(np.vstack([q['W'], W.astype(np.float32)])), leib=len(q['F']), ns=q['ns'], K=q['K']); return ganzes
def netz_blender(g, name='SKM_Drache'):
    N = Netz(g['V'], g['F'], None, g['M']); N.UV = np.concatenate([g['UV'], np.zeros((len(g['F']), 1, 2))], 1); return nach_blender(N, name, MATS)
def tangenten(g):
    if 'T' in g: return
    o = netz_blender(g); me = o.data; assert len(me.polygons) == len(g['F']), 'Blender hat Flaechen verworfen'; me.calc_tangents(uvmap='UV'); n = len(me.loops); a = np.zeros(n * 3, np.float32); me.loops.foreach_get('tangent', a); g['T'] = a.reshape(-1, 3, 3).copy(); me.loops.foreach_get('normal', a); g['N'] = a.reshape(-1, 3, 3).copy(); s = np.zeros(n, np.float32); me.loops.foreach_get('bitangent_sign', s); g['S'] = s.reshape(-1, 3); bpy.data.objects.remove(o); sage('Tangenten')
GOLD, BRONZE, CHAMP, RUECKEN, PATINA, AQUA, FLEISCH = A(.98, .60, .195), A(.60, .315, .105), A(.95, .72, .40), A(.66, .37, .115), A(.055, .024, .009), A(.30, .62, .52), A(.24, .045, .040)
def farbe(sch, P, h, nr, e, x, y, H, maul):
    """Grundfarbe, Rauheit, Metall aus der Schuppe unter dem Punkt"""
    d = sch.d; r = sch.R[nr]; mi = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]; phi = d['phi'][nr]; gl = np.maximum(d['bein'], d['arm'])[nr]; ko = d['kopf'][nr]; rum = (1 - gl) * (1 - ko); X = d['x'][nr]
    c = np.tile(GOLD, (len(P), 1)); c = mi(c, RUECKEN, glatt(35, 80, phi) * rum * .75); c = mi(c, CHAMP, glatt(-22, -55, phi) * rum * .85); c = mi(c, BRONZE, (.30 * gl + .22 * ko + (r[:, 1] < .16) * .65 * (d['ART'][nr] == 0)).clip(0, .8)); fu = d['fuss'][nr]; c = mi(c, BRONZE, fu * .55)
    c = c * (1.01 + (r[:, 2:3] - .5) * (.42 - .16 * ko[:, None])); c[:, 1] *= .94 + .12 * r[:, 3]; aq = glatt(.62, 1., r[:, 4]) * (.10 + .30 * glatt(3., 4.5, X) * rum * glatt(-20, 30, phi) + .16 * glatt(20, 70, phi) * rum); c = mi(c, AQUA * (.7 + .6 * r[:, 5:6]), aq * .55)   # einzelne Schuppen schillern
    g1 = rausch(P, 3.1, 5); g2 = rausch(P, 38., 6); fl = glatt(.15, .75, g1 + .35 * g2); c = mi(c, c * A(.70, .60, .50), fl * .45)   # Anlauf in Flecken
    tief = glatt(.55, .16, h / np.maximum(H, 1e-5)); wurz = glatt(-.15, -.85, x); rand = glatt(.16, .03, e); ab = glatt(.12, .30, e) * glatt(.25, .85, x); c = mi(c, c * 1.22 + .02, ab * .55); c = mi(c, PATINA, np.clip(tief * .62 + wurz * .28 + rand * .50, 0, .86))
    ru = .36 + .13 * (r[:, 5] - .5) + .05 * g2 + .10 * fl - .07 * ab + .34 * np.clip(tief + rand, 0, 1); me = .96 - .75 * np.clip(tief * .7 + rand * .7, 0, 1)
    if ko.any(): # Nuestern dunkel, Lidrand abgesetzt
        q = zu_kopf(P); q[:, 1] = np.abs(q[:, 1]); nu = glatt(.027, .017, _ds(q, A(1.680, .108, .110), A(1.605, .070, .122))); li = glatt(.105, .075, np.linalg.norm((q - AUGE_M) * A(.9, 1, 1.25), axis=1)); c = mi(c, A(.030, .010, .006), nu * .95); me = me * (1 - nu); ru = ru + (.6 - ru) * nu; c = mi(c, PATINA * 1.6, li * .55)
    c = mi(c, FLEISCH * (.75 + .5 * glatt(-1, 1, g2))[:, None], maul); return np.clip(c, 0, 1), np.clip(ru + (.30 - ru) * maul, .12, .95), np.clip(me * (1 - maul), 0, 1)
def bild_schuppen(m, px, name):
    g = alles(); tangenten(g); i = np.flatnonzero((g['M'] == m) & ((np.arange(len(g['F'])) < g['leib']) | (g['V'][g['F']].mean(1)[:, 1] > 0))); nr, ba = raster(g['UV'][i], px); gut = nr >= 0; sage(name, px, 'gerastert', round(gut.mean(), 2)); yx = np.argwhere(gut); n = len(yx); ti = nr[gut]; b2 = ba[gut]; del nr, ba; b3 = np.c_[1 - b2.sum(1), b2].astype(np.float32); fz = i[ti]; V = g['V'].astype(np.float32); F = g['F']; ns = np.vstack([g['ns'], np.zeros((len(V) - len(g['ns']), 3))]).astype(np.float32); kv = np.r_[g['K'], np.zeros(len(V) - len(g['K']), bool)]
    satz = np.where(fz >= g['leib'], 2, kv[F[fz, 0]].astype(int)); hb = np.zeros((px, px), np.float32); D = np.zeros((px, px, 3), np.float32); R_ = np.zeros((px, px), np.float32); Me = np.zeros((px, px), np.float32); NK = np.zeros((n, 3), np.float32); KIP = np.zeros((n, 3), np.float32)
    for s_ in np.unique(satz):
        sch = Schilde(finger_schilde() if s_ == 2 else bool(s_)); w = np.flatnonzero(satz == s_)
        for t in np.array_split(w, max(1, len(w) // 350000)):
            P = np.einsum('ij,ijk->ik', b3[t], V[F[fz[t]]]); k = (yx[t, 0] // 4) * (px // 4 + 1) + yx[t, 1] // 4; u, inv = np.unique(k, return_inverse=True); z = np.bincount(inv); M_ = np.stack([np.bincount(inv, P[:, a]) / z for a in range(3)], 1); idx = sch.nachbarn(M_)[inv]; h, w_, e, x, y = sch.hoehe(P, idx); H = sch.H[w_]
            if s_ < 2: mu = im_maul(P.astype(float), bool(s_)).astype(np.float32); nn = np.einsum('ij,ijk->ik', b3[t], ns[F[fz[t]]])
            else: mu = np.zeros(len(t), np.float32); nn = np.einsum('ij,ijk->ik', b3[t], g['N'][fz[t]])
            c, ru, me = farbe(sch, P, h, w_, e, x, y, H, mu); fein = rausch(P, 55., 9) * .00055 + rausch(P, 140., 10) * .00028; falte = rausch(P * A(60, 60, 18), 1., 12) * .0012 * mu; h = np.where(h > 0, h, 0) * (1 - mu) + fein * np.clip(H / .006, .25, 1.6) + falte; j = tuple(yx[t].T); hb[j] = h; D[j] = c; R_[j] = ru; Me[j] = me; NK[t] = nn; r = sch.R[w_]; KIP[t] = ((r[:, 0:1] - .5) * sch.t[w_] + (r[:, 3:4] - .5) * sch.b[w_]) * ((.20 - .07 * sch.d['kopf'][w_]) * (1 - mu) * np.where(sch.A[w_] > 0, .55, 1.))[:, None]
        sage(name, 'Satz', s_, len(w))
    # Gefaelle der Hoehe auf der Flaeche: aus Bildnachbarn und der Ableitung des Orts nach u, v je Dreieck
    def abl(ax): vor = np.roll(gut, -1, ax); rueck = np.roll(gut, 1, ax); a = np.where(vor, np.roll(hb, -1, ax), hb); b = np.where(rueck, np.roll(hb, 1, ax), hb); return ((a - b) / np.maximum(vor.astype(np.float32) + rueck, 1))[gut]
    hu = abl(1); hv = -abl(0); U = g['UV'][i]; e1, e2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; q1, q2 = V[F[i, 1]] - V[F[i, 0]], V[F[i, 2]] - V[F[i, 0]]; de = e1[:, 0] * e2[:, 1] - e2[:, 0] * e1[:, 1]; de = np.where(np.abs(de) < 1e-14, 1e-14, de); Pu = ((q1 * e2[:, 1:] - q2 * e1[:, 1:]) / de[:, None] / px).astype(np.float32)[ti]; Pv = ((q2 * e1[:, :1] - q1 * e2[:, :1]) / de[:, None] / px).astype(np.float32)[ti]
    a, b, c = (Pu * Pu).sum(1), (Pu * Pv).sum(1), (Pv * Pv).sum(1); dt = np.maximum(a * c - b * b, 1e-16); g_ = Pu * ((c * hu - b * hv) / dt)[:, None] + Pv * ((a * hv - b * hu) / dt)[:, None]; l = np.linalg.norm(g_, axis=1, keepdims=True); g_ = g_ * (np.minimum(l, 1.3) / np.maximum(l, 1e-9)); no = eins(NK - g_ * .85 - KIP).astype(np.float32); del Pu, Pv, g_, a, b, c, dt, l, NK, KIP
    NL = np.einsum('ij,ijk->ik', b3, g['N'][fz]); TL = np.einsum('ij,ijk->ik', b3, g['T'][fz]); BL = np.cross(NL, TL) * g['S'][fz, 0][:, None]; de = np.einsum('ij,ij->i', TL, np.cross(BL, NL)); loes = lambda p, q: np.einsum('ij,ij->i', no, np.cross(p, q)) / np.where(np.abs(de) < 1e-6, 1e-6, de); ts = eins(np.stack([loes(BL, NL), loes(NL, TL), loes(TL, BL)], 1)); ts[:, 2] = np.maximum(ts[:, 2], .15); ts = eins(ts)
    Nb = np.zeros((px, px, 3), np.float32); Nb[gut] = np.stack([ts[:, 0], -ts[:, 1], ts[:, 2]], 1) * .5 + .5   # Gruen wie in DirectX
    AO = np.ones((px, px), np.float32); sk = px / 4096
    for r, s_ in ((4, 1.), (12, .8), (30, .5)): b = weich(hb, gut, max(1, int(r * sk))); AO *= 1 - np.clip((b - hb) * 95 * s_, 0, .55)
    D *= (.42 + .58 * AO)[..., None]; hm = np.clip(hb / .024, 0, 1); sage(name, 'gerechnet'); polster([D, Nb, AO, R_, Me, hm], gut); l = np.linalg.norm(Nb - .5, axis=2, keepdims=True); Nb = (Nb - .5) / np.maximum(l, 1e-6) * .5 + .5
    png(TEX + f'T_D_{name}_D.png', srgb(D)); png(TEX + f'T_D_{name}_N.png', Nb); png(TEX + f'T_D_{name}_M.png', np.stack([AO, R_, Me], -1)); png(TEX + f'T_D_{name}_H.png', hm); sage(name, 'Farbe', D[gut].mean(0).round(3), 'Rauheit', R_[gut].mean().round(2), 'AO', AO[gut].mean().round(2))
def finger_schilde():
    """Ringe aus Platten auf den Fluegelfingern (nur links, rechts gespiegelt)"""
    C, G, N_, T_ = [], [], [], []; rg = np.random.default_rng(4)
    for j in range(5):
        t = .02; k = 0
        while t < .99:
            c = finger(j, np.array([t, t + .002])); f = eins(c[1] - c[0]); r = float(finger_r(j, t)); q = eins(np.cross(f, A(0, 0, 1))); o = np.cross(q, f); n = 6; l = max(.022, r * .95)
            for i in range(n): w = 2 * pi * (i + .5 * (k % 2)) / n; d = q * np.cos(w) * .86 + o * np.sin(w); C.append(c[0] + d * r); G.append((l * 1.15, 2 * pi * r / n * 1.02)); N_.append(eins(d)); T_.append(f)
            t += l * .80 / 6.9; k += 1
    C, G, N_, T_ = map(np.array, (C, G, N_, T_)); z = np.zeros(len(C)); return dict(C=C, G=G, ART=np.zeros(len(C), int), t=T_, b=np.cross(N_, T_), n=N_, rnd=rg.random((len(C), 6)), phi=z, x=z, bein=z, arm=z + .25, kopf=z, fuss=z > 1)
def bilder(): bild_schuppen(SCHUPPEN, PX, 'Schuppen'); bild_schuppen(BAUCH, PX // 2, 'Bauch'); bild_schuppen(KOPF, PX, 'Kopf')
def ausgang(name, D, h, st, AO, R_, B_):
    """Bild aus einer Hoehe in Bildpunkten"""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * st; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * st; L = np.sqrt(gx * gx + gy * gy + 1); png(TEX + f'T_D_{name}_D.png', srgb(np.clip(D, 0, 1))); png(TEX + f'T_D_{name}_N.png', np.stack([-gx / L, -gy / L, 1 / L], -1) * .5 + .5); png(TEX + f'T_D_{name}_M.png', np.stack([AO, np.clip(R_, .05, 1), np.clip(B_, 0, 1)], -1)); png(TEX + f'T_D_{name}_H.png', np.clip(.5 + h * .02, 0, 1)); sage(name, D.shape, 'Farbe', D.mean((0, 1)).round(3))
def ra2(x, y, s=0): return rausch(np.stack([x.ravel(), y.ravel(), np.full(x.size, s * 3.7 + .5)], 1), 1., s).reshape(x.shape).astype(np.float32)
def adern(px, bahnen):
    """Adern: Staemme verlassen die Knochen spitz, laufen fast gerade und gabeln sich abwechselnd, jeder Ast duenner und kuerzer. Erst alle Staemme, dann Ast um Ast; trifft einer auf eine Ader, muendet er dort, nichts kreuzt sich"""
    A_ = np.zeros((px, px), np.float32); rg = np.random.default_rng(21); st = {}; W_ = []
    def stempel(r):
        r = max(.55, round(r * 4) / 4)
        if r not in st: k = int(np.ceil(r * 2.2)); y, x = np.mgrid[-k:k + 1, -k:k + 1]; st[r] = (k, np.exp(-(x * x + y * y) / (r * r)).astype(np.float32))
        return st[r]
    def zieh(p, w, r, stark, laenge_, tiefe, heim):
        """p Ort in Bildpunkten, w Richtung, r Halbmesser, heim Richtung, in die der Ast zurueckbiegt"""
        s = max(1., r * .6); n = int(laenge_ / s); dr = 0.; vz = rg.choice((-1, 1)); weit = 0.; naechst = laenge_ * rg.uniform(.12, .22); frei = max(12 * px / 4096, r * 5)
        for i in range(n):
            f = i / max(n, 1); dr = dr * .96 + rg.normal(0, .0026); w += (dr + .9 / max(n, 1) * np.sin(heim - w)); p = p + s * A(np.cos(w), np.sin(w)); x, y = int(round(p[0])), int(round(p[1])); rr = r * (1 - .86 * f); k, b = stempel(rr)
            if not (k < x < px - k - 1 and k < y < px - k - 1): break
            vx, vy = (p + (k + 1.5) * A(np.cos(w), np.sin(w))).round().astype(int); trifft = weit > frei and 0 <= vx < px and 0 <= vy < px and A_[vy, vx] > .12; q = A_[y - k:y + k + 1, x - k:x + k + 1]; np.maximum(q, b * stark * min(1., rr / .55) * (1 - f) ** .45, out=q); weit += s
            if trifft: break
            if tiefe and weit > naechst and f < .92: W_.append((p.copy(), w + vz * rg.uniform(.38, .66), rr * .66, stark * .84, laenge_ * rg.uniform(.34, .52) * (1 - .45 * f), tiefe - 1, w + vz * .30)); vz = -vz; naechst = weit + laenge_ * rg.uniform(.10, .19)
    for kurve, seite, n, l in bahnen:
        n = int(n * 1.35)
        for i in range(n):
            f = (i + rg.uniform(.25, .75)) / n; k = f * (len(kurve) - 2); a = int(k); p = kurve[a] + (kurve[a + 1] - kurve[a]) * (k - a); d = eins(kurve[a + 1] - kurve[a]); q = A(-d[1], d[0]) * seite; w0 = d * np.cos(.62) + q * np.sin(.62); h = np.arctan2(*(d * np.cos(.95) + q * np.sin(.95))[::-1]); W_.append((p.copy(), np.arctan2(w0[1], w0[0]), px / 4096 * rg.uniform(3.4, 6.0), rg.uniform(.55, .85), l * px * rg.uniform(.6, 1.05), 4, h))
    while W_: L_, W_[:] = W_[:], []; [zieh(*L_[i]) for i in rg.permutation(len(L_))]
    return A_
def adernetz(px, zahl=150):
    """feinstes Geflecht zwischen den Aesten: Grenzen unregelmaessiger Zellen"""
    n = px // 2; rg = np.random.default_rng(4); G = rg.random((zahl + 3, zahl + 3, 2)).astype(np.float32); out = np.zeros((n, n), np.float32)
    for y0 in range(0, n, 256):
        y, x = np.mgrid[y0:min(n, y0 + 256), 0:n].astype(np.float32) * (zahl / n); iy, ix = y.astype(int), x.astype(int); a = np.full(x.shape, 9., np.float32); b = a.copy()
        for dy in (0, 1, 2):
            for dx in (0, 1, 2): g = G[iy + dy, ix + dx]; d = np.hypot(ix + dx - 1 + g[..., 0] - x, iy + dy - 1 + g[..., 1] - y); b = np.where(d < a, a, np.minimum(b, d)); a = np.minimum(a, d)
        out[y0:y0 + 256] = glatt(.10, .0, b - a)
    return np.repeat(np.repeat(out, 2, 0), 2, 1)
def fluegel():
    px = PX; N, X = [], []
    for j in range(4): a, _ = bahn(j, 60, 41); q, t = np.meshgrid(np.linspace(0, 1, 41), np.linspace(0, 1, 60)); N.append(a); X.append(np.stack([q.ravel(), t.ravel(), np.full(q.size, float(j))], 1))
    a, _ = innenbahn(60, 60); q, t = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 60)); N.append(a); X.append(np.stack([q.ravel(), t.ravel(), np.full(q.size, 4.)], 1))
    for k, (a, _) in enumerate(b for b in kamm_fransen() if b[0].M[0] == FLUG): # Kamm, Ohren, Fransen, Mundwinkel
        u = a.UV; v = np.zeros((len(a.V), 3)); lo, hi = u.reshape(-1, 2).min(0), u.reshape(-1, 2).max(0); w = (u - lo) / np.maximum(hi - lo, 1e-6); v[a.F, 0] = w[..., 0]; v[a.F, 1] = w[..., 1]; v[:, 2] = 5; N.append(a); X.append(v)
    G = summe(N); X = np.vstack(X); d = G.F; F = np.vstack([d[:, :3], d[:, [0, 2, 3]]]); U = np.vstack([G.UV[:, :3], G.UV[:, [0, 2, 3]]]); nr, ba = raster(U, px); gut = nr >= 0; b3 = np.stack([1 - ba.sum(-1), ba[..., 0], ba[..., 1]], -1); XX = np.zeros((px, px, 3), np.float32); XX[gut] = np.einsum('ij,ijk->ik', b3[gut], X[F[nr[gut]]]); m2 = gut.copy(); polster([XX], m2, 14); q, t, j = XX[..., 0], XX[..., 1], np.round(XX[..., 2]); del b3, ba, nr; sage('Haut gerastert', round(gut.mean(), 2))
    bi = lambda P: np.stack([uv_flug(P)[:, 0] * px - .5, (1 - uv_flug(P)[:, 1]) * px - .5], 1); ku = [bi(finger(i, np.linspace(.03, RAND, 60))) for i in range(5)]; arm = bi(np.vstack([HAG + (ELL - HAG) * np.linspace(0, 1, 30)[:, None], ELL + (SCH - ELL) * np.linspace(0, 1, 30)[:, None]])); fla = bi(np.stack([mitte(S_VON_X(np.linspace(1.75, -1.6, 40)))[:, 0], np.linspace(.95, .50, 40), np.zeros(40)], 1))
    seite = lambda k, z: 1 if np.cross(np.append(k[-1] - k[0], 0), np.append(z - k[0], 0))[2] > 0 else -1; L = []
    for i in range(4): L += [(ku[i], seite(ku[i], ku[i + 1][-1]), 13, .20), (ku[i + 1], seite(ku[i + 1], ku[i][-1]), 13, .20)]
    L += [(ku[4], seite(ku[4], fla[-1]), 14, .22), (arm, seite(arm, fla[-1]), 16, .26), (fla, seite(fla, ku[4][-1]), 9, .22)]; ad = adern(px, L); fein = adernetz(px); sage('Adern')
    rd = np.minimum(q, 1 - q); breite = np.where(j < 4, .35 + 1.9 * t, 3.2) * 1.; ab = np.where(j < 5, rd * breite, .25); kn = glatt(.16, .02, ab) * (j < 5); y, x = np.mgrid[0:px, 0:px].astype(np.float32) / px
    n1 = ra2(x * 9, y * 9, 1) * .6 + ra2(x * 22, y * 22, 2) * .4; n2 = ra2(x * 90, y * 90, 3); n3 = ra2(x * 420, y * 420, 4); streif_ = ra2(q * 34 + n1 * .5 + j * 9, t * 2.2 + n1 * .3, 5) * .6 + ra2(q * 95 + n1, t * 5, 6) * .4; faser = np.where(j < 5, streif_, ra2(q * 46 + j, t * 3, 7))
    mi = lambda a, b, t_: a + (b - a) * np.asarray(t_)[..., None]; HELL, ROSE, TIEF, VIO, AQ, GO = A(.80, .43, .36), A(.72, .27, .25), A(.40, .085, .085), A(.42, .20, .40), A(.36, .60, .55), A(.72, .43, .16)
    c = mi(np.broadcast_to(ROSE, x.shape + (3,)).astype(np.float32), HELL, glatt(-.5, .9, n1 + .5 * streif_)); c = mi(c, TIEF, glatt(.25, .95, faser) * .50); c = mi(c, VIO, glatt(.45, 1., t + .25 * n1) * .48 * (j < 5)); c = mi(c, AQ, glatt(.25, .8, ra2(x * 6 + 7, y * 6, 8) + .3 * streif_) * (.12 + .22 * glatt(.5, 1, t)) * (j < 5)); c = mi(c, GO, kn * .72); c = mi(c, TIEF, fein * .16 * (j < 5)); c = mi(c, TIEF * .8, ad * .60)
    ks = j == 5; c = np.where(ks[..., None], mi(mi(np.broadcast_to(A(.60, .16, .09), c.shape), GO, glatt(.55, .0, t)), TIEF, glatt(.1, .8, faser) * .6 + glatt(.8, 1., t) * .3), c); c *= (1 + .10 * n2 + .05 * n3)[..., None]; saum = glatt(.945, .985, t + .012 * n1) * (j < 5); c = mi(c, GO * A(1.15, 1.12, 1.05), saum * .88)
    sk = px / 4096; h = (ad * 4.5 + fein * .7 + saum * 5 + faser * 3.2 + streif_ * 1.6 + n2 * .7 + n3 * .35 + kn * 6 + n1 * 3) * sk ** .0; AO = np.clip(1 - .35 * ad - .25 * glatt(.2, -.8, faser), 0, 1); durch = np.clip(1. - .55 * ad - .10 * fein - .75 * kn - .45 * saum - .12 * glatt(0, 1, faser) + .08 * n1, .04, 1); ru = .44 + .10 * n2 + .12 * glatt(-.3, .8, faser) - .10 * ad - .14 * saum; m2 = gut.copy(); polster([c, h, AO, durch, ru], m2, 16); ausgang('Flug', c, h, .42 / sk ** 0, AO, ru, durch)
def horn():
    px = PX // 2; y, x = np.mgrid[0:px, 0:px].astype(np.float32); u = (x + .5) / px; v = 1 - (y + .5) / px; mi = lambda a, b, t_: a + (b - a) * np.asarray(t_)[..., None]; D = np.zeros((px, px, 3), np.float32); h = np.zeros((px, px), np.float32); R_ = np.zeros_like(h); Me = np.zeros_like(h); AO = np.ones_like(h)
    def feld(b, rep): m = (u >= b[0] - .003) & (u <= b[1] + .003); a = (u - b[0]) / (b[1] - b[0]) * 2 * pi; return m, np.cos(a) * rep, np.sin(a) * rep, (v - b[2]) / (b[3] - b[2])
    def r3(a, b, c, s): return rausch(np.stack([a.ravel(), b.ravel(), c.ravel()], 1), 1., s).reshape(a.shape).astype(np.float32)
    m, a, b, t = feld(SP_HORN, 1.); w = r3(a * 1.4, b * 1.4, t * 6, 1); ph = 30 * np.maximum(t, 0) ** .8 + w * 1.9 + .5 * r3(a * 3, b * 3, t * 14, 9); ring = np.abs((ph % 1) - .5) * 2; ring = ring ** .45; lang = r3(a * 9, b * 9, t * 5, 2) * .6 + r3(a * 22, b * 22, t * 9, 3) * .4; fl = glatt(-.3, .7, r3(a * 2, b * 2, t * 8, 4)); c = mi(np.broadcast_to(A(.40, .22, .080), D.shape), A(.20, .10, .042), fl); c = mi(c, A(.62, .40, .17), glatt(.25, .85, t) * .55); c = mi(c, A(.09, .05, .028), glatt(.80, 1., t) * .8); fade = glatt(.85, .15, t) * (.55 + .45 * glatt(-.6, .5, w)); c = c * (.55 + .45 * (1 - (1 - ring) * fade))[..., None] * (1 + .22 * lang)[..., None]; hh = ring * 5 * fade + lang * 4.6; k = m[..., None]; D = np.where(k, c, D); h = np.where(m, hh, h); R_ = np.where(m, .46 + .10 * fl + .06 * lang, R_); Me = np.where(m, .62 - .25 * fl, Me); AO = np.where(m, .55 + .45 * ring * fade + .45 * (1 - fade), AO)
    m, a, b, t = feld(SP_KRALLE, 1.); lang = r3(a * 7, b * 7, t * 2.5, 5) * .7 + r3(a * 20, b * 20, t * 6, 6) * .3; c = mi(np.broadcast_to(A(.34, .185, .070), D.shape), A(.075, .042, .024), glatt(.05, .75, t + .12 * lang)); c = c * (1 + .28 * lang)[..., None]; k = m[..., None]; D = np.where(k, c, D); h = np.where(m, lang * 3.2, h); R_ = np.where(m, .30 + .09 * lang, R_); Me = np.where(m, .55, Me)
    m, a, b, t = feld(SP_STACHEL, 1.); lang = r3(a * 6, b * 6, t * 4, 7); c = mi(np.broadcast_to(A(.50, .27, .090), D.shape), A(.17, .085, .036), glatt(.15, .8, t + .1 * lang)); c = mi(c, A(.60, .40, .19), glatt(.85, 1., t) * .6) * (1 + .25 * lang)[..., None]; k = m[..., None]; D = np.where(k, c, D); h = np.where(m, lang * 3, h); R_ = np.where(m, .40 + .10 * lang, R_); Me = np.where(m, .70, Me)
    m, a, b, t = feld(SP_ZAHN, 1.); lang = r3(a * 5, b * 5, t * 3, 8); c = mi(np.broadcast_to(A(.24, .13, .055), D.shape), A(.60, .50, .33), glatt(.12, .5, t + .08 * lang)); c = mi(c, A(.76, .69, .54), glatt(.6, 1., t)) * (1 + .12 * lang)[..., None]; k = m[..., None]; D = np.where(k, c, D); h = np.where(m, lang * 1.3, h); R_ = np.where(m, .26, R_); Me = np.where(m, 0, Me); ausgang('Horn', D, h, .5, AO, R_, Me)
def auge():
    px = 1024; y, x = np.mgrid[0:px, 0:px].astype(np.float32); u = (x + .5) / px - .5; v = .5 - (y + .5) / px; r = np.hypot(u, v) * 3.6; a = np.arctan2(v, u); mi = lambda a_, b, t_: a_ + (b - a_) * np.asarray(t_)[..., None]; ca, sa = np.cos(a), np.sin(a); f1 = ra2(ca * 14 + r * 2, sa * 14 + r * 2, 1); f2 = ra2(ca * 38 + r * 3, sa * 38, 2); f3 = ra2(u * 60, v * 60, 3); I = .74   # Halbmesser der Iris im Winkelmass
    w = .050 + .030 * f1 * .3; pu = glatt(1.08, .92, np.sqrt((u * 3.6 / (.105 + .015 * f1)) ** 2 + (v * 3.6 / .60) ** 2)); c = mi(np.broadcast_to(A(.78, .26, .016), (px, px, 3)), A(.50, .075, .003), glatt(.25, .72, r + .10 * f1)); c = mi(c, A(.95, .46, .05), glatt(.34, .12, np.abs(r - .30) + .12 * f1) * .75); c = c * (1 + .45 * f1 + .30 * f2)[..., None]; c = mi(c, A(.07, .022, .006), glatt(I - .14, I, r + .03 * f1)); sk = mi(np.broadcast_to(A(.17, .085, .030), c.shape), A(.05, .022, .010), glatt(I, 1.25, r)) * (1 + .3 * f3)[..., None]; c = mi(c, sk, glatt(I - .01, I + .03, r)); c = mi(c, A(.002, .0015, .001), pu); hell = glatt(I, I - .12, r) * (1 - pu) * (.7 + .5 * f1)
    ausgang('Auge', np.clip(c, 0, 1), f1 * 2.5 * glatt(I, I - .1, r) * (1 - pu), .35, np.ones((px, px)), np.full((px, px), .07) + .1 * glatt(I + .1, I + .4, r), hell)
# ---------------------------------------------------------------- Ausgabe
def ausduennen(g, ziel):
    """LOD: ganzes Netz zusammen ausgeduennt, Abwicklung bleibt, Gewichte vom naechsten Punkt desselben Materials und derselben Mundhaelfte (die Lippen beruehren sich in der Ruhe)"""
    ki = g['W'][:, NR['kiefer']] + g['W'][:, NR['zunge']] > .5; o = netz_blender(g); o.vertex_groups.clear(); o.vertex_groups.new(name='ki').add(np.flatnonzero(ki).tolist(), 1., 'REPLACE'); bpy.context.view_layer.objects.active = o; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ziel / len(g['F']); m.use_collapse_triangulate = True; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); n = len(me.polygons); kl = np.array([sum(x.weight for x in v.groups) > .5 for v in me.vertices]); V = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float); F = np.zeros(n * 3, np.int32); me.loops.foreach_get('vertex_index', F); F = F.reshape(-1, 3); M = np.zeros(n, np.int32); me.polygons.foreach_get('material_index', M); U = np.zeros(n * 6, np.float32); me.uv_layers[0].data.foreach_get('uv', U); bpy.data.meshes.remove(me)
    gr = lambda M_: np.where(M_ <= KOPF, 0, M_); W = np.zeros((len(V), len(K)), np.float32)
    for k in np.unique(gr(M)):
        for h in (False, True):
            a = np.unique(g['F'][gr(g['M']) == k]); a = a[ki[a] == h]; b = np.unique(F[gr(M) == k]); b = b[kl[b] == h]
            if len(b) and len(a): W[b] = g['W'][a[naechste(baum(g['V'][a]), V[b], 1)[:, 0]]]
    s = W.sum(1); W[s == 0, 0] = 1; return dict(V=V, F=F, UV=U.reshape(-1, 3, 2), M=M, W=W)
def aus():
    """Skelett, drei LODs, FBX in cm, .blend mit Material"""
    g = alles(); sc = bpy.context.scene; f = 100; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1 / f; Zf = 'D:/WeldenRing_Cache/bau/fbx/'; os.makedirs(Zf, exist_ok=True)
    L = [dict(V=g['V'], F=g['F'], UV=g['UV'], M=g['M'], W=g['W'])]; L += [ausduennen(L[0], LODN[1])]; L += [ausduennen(L[1], LODN[2])]; ar = bpy.data.objects.new('Armature', bpy.data.armatures.new('Armature')); sc.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
    for n, (e, p, q) in B.items(): b = ar.data.edit_bones.new(n); b.head = np.array(p) * f; b.tail = np.array(q) * f; b.parent = ar.data.edit_bones[e] if e else None
    bpy.ops.object.mode_set(mode='OBJECT'); O = []
    for i, l in enumerate(L):
        np.savez(ZW + f'lod{i}.npz', **l); o = netz_blender(dict(l, V=l['V'] * f), 'SKM_Drache' if i == 0 else f'SKM_Drache_LOD{i}'); W = np.round(vier(l['W']) * 200) / 200; o.data.attributes.remove(o.data.color_attributes[0]) if len(o.data.color_attributes) else None
        for j, n in enumerate(K):
            v = o.vertex_groups.new(name=n); w = W[:, j]
            for k in np.unique(w[w > 0]): v.add(np.flatnonzero(w == k).tolist(), float(k), 'REPLACE')
        o.parent = ar; m = o.modifiers.new('Armature', 'ARMATURE'); m.object = ar; O.append(o); sage('LOD', i, 'Dreiecke', len(o.data.polygons), 'Punkte', len(o.data.vertices), 'je Material', np.bincount(l['M'], minlength=6).tolist(), 'Mass', l['V'].min(0).round(2), l['V'].max(0).round(2))
    for i, o in enumerate(O):
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); ar.select_set(True); bpy.context.view_layer.objects.active = ar; p = Zf + ('SKM_Drache.fbx' if i == 0 else f'SKM_Drache_LOD{i}.fbx')
        bpy.ops.export_scene.fbx(filepath=p, use_selection=True, object_types={'MESH', 'ARMATURE'}, axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False, use_armature_deform_only=False); sage('geschrieben', p, os.path.getsize(p))
    import drache_schau as ds; [ds.stoff(n) for n in MATS]
    for o in O[1:]: o.hide_render = True; o.hide_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=Z + 'Sunfyre.blend', compress=True); sage('Knochen', len(K), 'fertig')
def klein():
    """halb so grosse Fassung aller Bilder nach tex/2k"""
    os.makedirs(TEX + '2k', exist_ok=True)
    for n in sorted(os.listdir(TEX)):
        if not n.endswith('.png'): continue
        b = bpy.data.images.load(TEX + n); b.colorspace_settings.name = 'Non-Color'; w, h = b.size; a = np.zeros(w * h * 4, np.float32); b.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1]; a = .25 * (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]); bpy.data.images.remove(b)
        if n.endswith('_N.png'): v = a[..., :3] * 2 - 1; a = v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6) * .5 + .5
        png(TEX + '2k/' + n, a[..., :3])
    sage('2k fertig')
if __name__ == '__main__':
    leise(); bpy.ops.wm.read_factory_settings(use_empty=True)
    for n in sys.argv[sys.argv.index('--') + 1:]: globals()[n]()
