"""Ruestungen, Waffen und Schilde. Teile werden im Raum des Knochens gespeichert, an dem sie haengen."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *; import skelett as S
Z = 'D:/WeldenRing_Cache/bau/fbx/'; TEILE = {}; ORT = {}
UMHANG = False; METALL, GOLD, GLUT, LEDER, KETTE, STOFF, STEIN = range(7); MATS = ('Metall', 'Gold', 'Glut', 'Leder', 'Kette', 'Stoff', 'Stein')
_m = np.load('D:/WeldenRing_Cache/bau/manny.npz'); MV, MW, MG = _m['V'], _m['W'], [str(g) for g in _m['G']]
def B(p): return np.array(p, float) * [1, -1, 1] / 100       # Unreal cm -> Blender m
def P(n): return B(S.pos(n))
def punkte(*n): k = [i for i, g in enumerate(MG) if any(g == x or g.startswith(x + '_twist') for x in n)]; return MV[MW[:, k].sum(1) > .5]
def teil(knochen):
    def d(f): TEILE[f.__name__] = f; ORT[f.__name__] = knochen; return f
    return d
class Achse:
    """Rohrkoordinaten um eine Knochenachse mit der Koerperoberflaeche als Grundradius. w=0 vorne, w=90 Grad: seite"""
    def __init__(s, a, b, pkt, vorn=(0, -1, 0), nt=26, nw=36, weich=1.6):
        s.a, s.b = np.array(a, float), np.array(b, float); d = s.b - s.a; s.l = np.linalg.norm(d); s.d = d / s.l; v = np.array(vorn, float); s.u = v - (v @ s.d) * s.d; s.u /= np.linalg.norm(s.u); s.v = np.cross(s.d, s.u); q = pkt - s.a; t = q @ s.d / s.l; x, y = q @ s.u, q @ s.v; r = np.hypot(x, y); w = np.arctan2(y, x) % (2 * pi); R0 = np.zeros((nt, nw)); s.t0, s.t1 = -.35, 1.35; it = ((t - s.t0) / (s.t1 - s.t0) * (nt - 1)).round().astype(int); iw = (w / (2 * pi) * nw).round().astype(int) % nw; g = (it >= 0) & (it < nt); np.maximum.at(R0, (it[g], iw[g]), r[g])
        for k in range(60):
            leer = R0 == 0
            if not leer.any(): break
            M = np.stack([np.roll(R0, 1, 1), np.roll(R0, -1, 1), np.vstack([R0[:1], R0[:-1]]), np.vstack([R0[1:], R0[-1:]])]); c = (M > 0).sum(0); R0 = np.where(leer & (c > 0), M.sum(0) / np.maximum(c, 1), R0)
        for k in range(int(weich * 4)): R0 = np.maximum(R0 * .985, (R0 * 2 + np.roll(R0, 1, 1) + np.roll(R0, -1, 1) + np.vstack([R0[:1], R0[:-1]]) + np.vstack([R0[1:], R0[-1:]])) / 6)
        s.R0, s.nt, s.nw = R0, nt, nw
    def radius(s, t, w):
        a = np.clip((t - s.t0) / (s.t1 - s.t0) * (s.nt - 1), 0, s.nt - 1.001); b = (w % (2 * pi)) / (2 * pi) * s.nw; i, j = np.floor(a).astype(int), np.floor(b).astype(int) % s.nw; fa, fb = a - i, b - np.floor(b); j2 = (j + 1) % s.nw; return (s.R0[i, j] * (1 - fb) + s.R0[i, j2] * fb) * (1 - fa) + (s.R0[i + 1, j] * (1 - fb) + s.R0[i + 1, j2] * fb) * fa
    def punkt(s, t, w, r): t, w, r = np.broadcast_arrays(t, w, r); return s.a + s.d * (t * s.l)[..., None] + s.u * (np.cos(w) * r)[..., None] + s.v * (np.sin(w) * r)[..., None]
def dicht(a, b, n, e=.03): x = np.linspace(0, 1, n); k = np.r_[0, e * .3, e * .7, e + (1 - 2 * e) * x, 1 - e * .7, 1 - e * .3, 1]; return a + (b - a) * k
def platte(A, t0, t1, w0=0, w1=360, ab=.012, form=None, dick=.004, rand=.006, randmat=None, n=34, m=METALL, wulst=True, seed=0, kontur=None):
    """Plattenstueck: t entlang, w in Grad, ab Abstand zum Koerper, form(t,w)->Zusatzradius, kontur(w)->(t0,t1)"""
    zu = w1 - w0 >= 359.9; T = dicht(0, 1, n); W = np.radians(np.linspace(w0, w1, 72)[:-1] if zu else dicht(w0, w1, n)); TT, WW = np.meshgrid(T, W, indexing='ij'); a0, a1 = kontur(WW) if kontur else (np.full(WW.shape, t0), np.full(WW.shape, t1)); tt = a0 + (a1 - a0) * TT; r = A.radius(tt, WW) + ab
    if form: r = r + form(TT, WW)
    # Blechrand leicht aufgestellt
    k = np.exp(-(TT / .05) ** 2) + np.exp(-((1 - TT) / .05) ** 2); r = r + k * .0035; Q = A.punkt(tt, WW, r); N = flaeche(Q, zu_v=zu, M=m); n0 = N.normalen(); aus = np.einsum('ij,ij->i', n0, Q.reshape(-1, 3) - A.punkt(tt, WW, r * 0).reshape(-1, 3)).mean()
    if aus < 0: N.dreh_um(); n0 = -n0
    N.rauh(.0016, 18, 3, seed); I = N.kopie().dreh_um(); I.V = N.V - n0 * dick; I.C[:, 0] = .3; kant = np.clip(k, 0, 1).ravel() * .8
    if not zu: q = np.abs(np.linspace(-1, 1, len(W))); kant = np.maximum(kant, np.tile(np.r_[[1, 1, .8], np.zeros(len(W) - 6), [.8, 1, 1]], len(T)) * .8)
    N.C[:, 1] = kant; L = [N, I]; G = N.V.reshape(len(T), len(W), 3); rm = m if randmat is None else randmat
    if rand:
        for z in (0, -1): L.append(zug(G[z][::2] if zu else G[z], kreis(rand, 8), zu_pfad=zu, oben=A.d, m=rm) if zu else rohr(G[z], rand, 8, rm, oben=A.d))
        if not zu:
            for z in (0, -1): L.append(rohr(G[:, z], rand, 8, rm, oben=A.u))
        for x in L[2:]: x.C[:, 1] = .9
    N2 = summe(L); N2.gitter = (G, n0.reshape(G.shape)); return N2
def nieten(P0, k, r=.004, m=METALL):
    G, n0 = P0.gitter; L = []
    for i, j in k: i = int(i * (G.shape[0] - 1)); j = int(j * (G.shape[1] - 1)); q = kugel(r, 8, m).schieb(G[i, j]); q.C[:, 1] = 1; L.append(q)
    return summe(L)
def riss(P0, start, richtung, n=26, seed=0, d=.0034):
    """gluehender Riss auf einer Platte"""
    G, n0 = P0.gitter; r = np.random.default_rng(seed); p = np.array(start, float); v = np.array(richtung, float); X = []
    for i in range(n):
        q = np.clip(p, 0, .999) * [G.shape[0] - 1, G.shape[1] - 1]; a, b = int(q[0]), int(q[1]); X.append(G[a, b] + n0[a, b] * .0008); p = p + v / n + r.normal(size=2) * .018
        if (p < 0).any() or (p > 1).any(): break
    X = np.array(X); 
    if len(X) < 4: return None
    X = np.array([np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(X)), X[:, k]) for k in range(3)]).T; X[1:-1] = (X[:-2] + X[1:-1] * 2 + X[2:]) / 4; return rohr(X, d, 6, GLUT, skal=np.sin(np.linspace(.12, pi - .05, 40)) ** .6 * (1 + .3 * np.sin(np.arange(40) * 2.1)))
def spie(N): return N.kopie().spiegel(0)

# ---------- Koerperachsen (linke Seite, rechts wird gespiegelt) ----------
kopf = punkte('head', 'neck_02'); KM = (kopf[kopf[:, 2] > 1.64].min(0) + kopf[kopf[:, 2] > 1.64].max(0)) / 2
rumpfp = MV[(np.abs(MV[:, 0]) < .19) & (MV[:, 2] > .86) & (MV[:, 2] < 1.52)]; arm = punkte('upperarm_l', 'lowerarm_l', 'hand_l', 'upperarm_r', 'lowerarm_r', 'hand_r'); 
RUMPF = Achse((0, -.015, 1.0), (0, .005, 1.46), rumpfp)
def nahe(a, b, r, t0=.0, t1=1.):
    a, b = np.array(a), np.array(b); d = b - a; l = np.linalg.norm(d); d = d / l; t = (MV - a) @ d / l; return MV[(t > t0) & (t < t1) & (np.linalg.norm(MV - a - np.outer(t * l, d), axis=1) < r)]
OARM = Achse(P('upperarm_l'), P('lowerarm_l'), nahe(P('upperarm_l'), P('lowerarm_l'), .085, .28, 1.05)); UARM = Achse(P('lowerarm_l'), P('hand_l'), punkte('lowerarm_l'))
OSCH = Achse(P('thigh_l'), P('calf_l'), nahe(P('thigh_l'), P('calf_l'), .115, .12, 1.05)); USCH = Achse(P('calf_l'), P('foot_l'), punkte('calf_l', 'calf_twistCor_02_l')); 
def stil(k): return dict(rm=GOLD if k else METALL, dx=.014 if k else 0., rand=.0075 if k else .005)

def helm(k):
    c = KM + [0, .004, .012]
    def f(Q):
        x, y, z = (Q - c).T; a = ellipsoid(Q, c + [0, .012, .0], (.112, .138, .150)); hals = kapsel(Q, c + [0, .02, -.10], c + [0, .035, -.155], .108, .118); d = vereine(a, hals, .05)
        nase = .035 * np.exp(-(x / .05) ** 2) if not k else .05 * np.exp(-(x / .038) ** 2); vis = ellipsoid(Q, c + [0, -.052, -.045], (.094, .10 + (.012 if k else 0), .105)) - nase * glatt(.02, -.06, z + 0) * glatt(0, -.05, y); d = vereine(d, vis, .02)
        # Kamm
        d = vereine(d, np.maximum(np.abs(x) - .006, np.abs(np.hypot(y - .01, z * .95) - .140) - (.016 if k else .012)) + 10 * np.maximum(0, -z - .02), .012); return d
    def schnitt(Q):
        x, y, z = (Q - c).T; d = f(Q); vor = y < -.03; s = np.abs(z - (.012 - np.abs(x) * (.28 if k else .1))) - (.0085 if k else .0065); s = np.maximum(s, np.abs(x) - .084); s = np.maximum(s, y + .05); s = np.where(np.abs(x) < .005, .01, s) if not k else s; d = np.maximum(d, -np.maximum(s, -d - .03))
        for i in range(4):
            for j in range(3 + i % 2):
                for v in (-1, 1): px = v * (.026 + i * .014); pz = -.055 - j * .016 + (i % 2) * .008; q = np.hypot(x - px, z - pz) - .0042; d = np.maximum(d, -np.maximum(np.maximum(q, y + .04), -d - .03))
        return d
    lo, hi = c - [.17, .24, .2], c + [.17, .2, .2]; N = huelle(schnitt, lo, hi, 190); w = N.V[N.F[:, 0]]; weg = w[:, 2] < c[2] - .185; N.F = N.F[~weg]; N.M = N.M[~weg]; rs = N.normalen(); innen = huelle(lambda Q: f(Q) + .022, lo, hi, 60); innen.C[:, 0] = .05; innen.mat(LEDER); L = [N.rauh(.0012, 22, 3, 1), innen]; y0 = c
    # Visierrand und Nieten
    for v in (-1, 1): q = kugel(.017, 16, GOLD if k else METALL).skal(.5, 1, 1).schieb(c + [v * .112, .01, .012]); q.C[:, 1] = .8; L.append(q)
    w = np.linspace(0, 2 * pi, 65)[:-1]; ring = [c + [np.sin(a) * .121, .036 - np.cos(a) * .127, -.165 + .012 * np.cos(a)] for a in w]; L.append(zug(ring, kreis(.0075, 8), zu_pfad=True, m=GOLD if k else METALL))
    if k:
        for v in (-1, 1): e = huelle(lambda Q: ellipsoid(Q, c + [v * .042, -.128, .001], (.028, .012, .0085)), c + [v * .042 - .04, -.15, -.02], c + [v * .042 + .04, -.10, .02], 40); L.append(e.mat(GLUT))
        # zerbrochene Eisenkrone
        rr = [c + [np.sin(a) * .121, .012 - np.cos(a) * .146, .062] for a in w]; L.append(zug(rr, [(-.004, -.017), (.004, -.017), (.006, 0), (.004, .017), (-.004, .017)], zu_pfad=True, m=GOLD)); r = np.random.default_rng(3)
        for i in range(11):
            a = 2 * pi * (i + .5) / 11; h = [.13, .06, .15, .10, .02, .14, .09, .15, .035, .12, .14][i]; b0 = c + [np.sin(a) * .121, .012 - np.cos(a) * .146, .07]; aus = np.array([np.sin(a), -np.cos(a), 0]); t = np.linspace(0, 1, 8); L.append(zug(b0 + aus * (.035 * t ** 1.5 * (h / .15))[:, None] + np.array([0, 0, 1]) * (t * h)[:, None], [(-.017, -.003), (0, -.006), (.017, -.003), (.017, .003), (0, .006), (-.017, .003)], oben=aus, skal=np.r_[np.linspace(1, .42, 7), .08 if h > .08 else .3], m=GOLD))
    else:
        r = np.random.default_rng(2)
        for i in range(26): t = np.linspace(0, 1, 9); a = r.normal() * .16; l = r.uniform(.20, .34); q = c + np.c_[a * t ** 1.5 * l + r.normal() * .006, .03 + .11 * np.sin(t * 1.5) + l * .55 * t ** 2, .150 + .05 * np.sin(t * pi * .8) - l * .55 * t ** 2.2]; L.append(zug(q, [(-.006, 0), (0, .0012), (.006, 0), (0, -.0012)], skal=np.sin(np.linspace(.35, pi - .06, 9)) ** .6, m=STOFF))
    return summe(L)
def brust(k):
    s = stil(k); kiel = lambda T, W: (.030 if k else .022) * np.exp(-(((W + pi) % (2 * pi) - pi) / .16) ** 2) * np.sin(np.clip(T * 1.1, 0, 1) * pi) + .018 * np.sin(np.clip(T, 0, 1) * pi) + .008 * np.exp(-((T - .06) / .05) ** 2)
    def kont(W): seit = np.abs(np.sin(W)) ** 3; return .02 + 0 * W, .93 - .33 * seit + .05 * np.maximum(0, -np.cos(W))
    a = platte(RUMPF, 0, 0, ab=.016 + s['dx'], form=kiel, kontur=kont, rand=s['rand'], randmat=s['rm'], n=46, seed=1); L = [a]; G, n0 = a.gitter
    # Grate auf der Brust
    for v in (-1, 1):
        for i, x in enumerate((.09, .15, .21) if not k else (.10, .20)): t = np.linspace(.25 + i * .06, .92 - i * .05, 24); j = (v * x * (1 + .5 * t)) % 1; q = np.array([G[int(a_ * (G.shape[0] - 1)), int(b_ * G.shape[1]) % G.shape[1]] for a_, b_ in zip(t, j)]); q[1:-1] = (q[:-2] + q[1:-1] + q[2:]) / 3; L.append(rohr(q, .0042 if not k else .006, 8, s['rm'], oben=(0, 0, 1), skal=np.sin(np.linspace(.2, pi - .2, 24)) ** .5))
    # Halsberge
    H = Achse((0, .0, 1.44), (0, -.005, 1.60), np.concatenate([punkte('neck_01', 'neck_02'), punkte('neck_01') * [1.05, 1.05, 1]])); 
    for i in range(3): L.append(platte(H, -.05 + i * .22, .30 + i * .22, ab=.052 - i * .013 + s['dx'] * .8, rand=.0045, randmat=s['rm'], n=12, seed=i))
    if k:
        for i, (st, ri) in enumerate((((.75, .04), (-.55, .10)), ((.55, .10), (.1, .13)), ((.45, .93), (.35, -.10)), ((.3, .02), (-.25, .16)), ((.72, .55), (-.5, -.07)), ((.5, .48), (.2, .2)))): L.append(riss(a, st, ri, seed=i, d=.0042))
        w = np.linspace(.5, 2 * pi - .5, 30); L.append(zug(np.c_[np.sin(w) * .05, np.full(30, G[24, 0, 1] - .012), 1.30 - np.cos(w) * .05], [(-.007, -.004), (.007, -.004), (.005, .005), (-.005, .005)], oben=(0, -1, 0), m=GOLD))
    else:
        g = np.linspace(0, 1, 50); L.append(rohr([G[int(6 + t * 32), int((.90 + .24 * t) * G.shape[1]) % G.shape[1]] + n0[int(6 + t * 32), int((.90 + .24 * t) * G.shape[1]) % G.shape[1]] * .004 for t in g], .0085, 6, LEDER, oben=(0, -1, 0)))
    # Umhangrolle im Nacken, zurzeit ohne: der Ritter traegt keinen Umhang mehr
    if UMHANG: w = np.radians(np.linspace(62, 298, 40)); L.append(rohr([RUMPF.a + [np.sin(a_) * .155, -np.cos(a_) * .135 + .012, .452 + .02 * np.cos(a_) + .004 * np.sin(a_ * 11)] for a_ in w], .026, 12, STOFF, skal=np.sin(np.linspace(.35, pi - .35, 40)) * .6 + .55 + .06 * np.sin(np.arange(40) * 1.7)))
    for v in (-1, 1): q = kugel(.026, 16, GOLD if k else METALL).skal(1, .5, 1).schieb(RUMPF.a + [v * .128, -.075 - (.012 if k else 0), .447]); q.C[:, 1] = .7; L.append(q)
    return summe(L)
def schoss(k):
    """Bauchreifen und Schurz am Becken"""
    s = stil(k); H = Achse((0, -.012, 1.08), (0, -.012, .80), MV[(np.abs(MV[:, 0]) < .185) & (MV[:, 2] > .80) & (MV[:, 2] < 1.12) & (MV[:, 2] > .8)]); L = []
    for i in range(4): L.append(platte(H, -.02 + i * .19, .27 + i * .19, ab=.016 + i * .007 + s['dx'], rand=.0045, randmat=s['rm'], n=12, seed=i))
    g = platte(H, .10, .26, ab=.036 + s['dx'], rand=.003, n=10, m=LEDER); L.append(g); q = quader(.075, .016, .058, .006, n=5).mat(GOLD if k else METALL).schieb(0, g.gitter[0][8, 0, 1] - .006, g.gitter[0][8, 0, 2]); L.append(q)
    if not k:
        for i, x in enumerate((118, 132, 146)):
            j = int(x / 360 * g.gitter[0].shape[1]); p = g.gitter[0][8, j]; n1 = g.gitter[1][8, j]; f = drehteil([(.001, -.052), (.019, -.05), (.023, -.035), (.023, .0), (.018, .016), (.009, .024), (.009, .04), (.012, .043), (.001, .046)], 18, m=GLUT); f2 = drehteil([(.0245, -.012), (.026, -.006), (.0245, .0)], 18, m=LEDER); kork = drehteil([(.001, .04), (.011, .042), (.011, .056), (.001, .058)], 12, m=LEDER); L.append(summe([f, f2, kork]).rot('y', 6 - i * 5).schieb(p + n1 * .024 + [0, 0, -.02]))
    else:
        for x in (55, 90, 125, 235, 270, 305):
            j = int(x / 360 * g.gitter[0].shape[1]); p = g.gitter[0][8, j]; w = np.linspace(0, 2 * pi, 15)[:-1]
            for i in range(9): L.append(zug(np.c_[np.cos(w) * .012, np.zeros(14), np.sin(w) * .021], kreis(.0045, 6), zu_pfad=True, oben=(0, 1, 0), m=METALL).rot('z', 90 * (i % 2) + 20).schieb(p + [0, 0, -.02 - i * .034] + (p - H.a) * [.06, .06, 0]))
    return summe(L)
def schulter(k):
    s = stil(k); a, b = P('upperarm_l'), P('lowerarm_l'); d = (b - a) / np.linalg.norm(b - a); c = a + np.array([-.004, .0, .012]); L = []
    A = Achse(c, c + d * .20, nahe(a, b, .1), vorn=(1, 0, .55)); g = 1.35 if k else 1.0
    def kuppel(t0, t1, r0, r1, w, seed, kant=.0): # Schale aus Kugelstuecken
        def form(T, W): return 0 * T
        n = 30; T = dicht(0, 1, n); Ww = np.radians(dicht(-w, w, n)); TT, WW = np.meshgrid(T, Ww, indexing='ij'); t = t0 + (t1 - t0) * TT; r = (r0 + (r1 - r0) * np.sin(TT * pi / 2)) ; r = r + kant * np.exp(-(WW / .12) ** 2); q = A.punkt(t, WW, r); N = flaeche(q); n0 = N.normalen()
        if np.einsum('ij,ij->i', n0, q.reshape(-1, 3) - c).mean() < 0: N.dreh_um(); n0 = -n0
        N.rauh(.0015, 18, 3, seed); I = N.kopie().dreh_um(); I.V = N.V - n0 * .004; I.C[:, 0] = .3; G = N.V.reshape(q.shape); X = [N, I] + [rohr(e, s['rand'], 8, s['rm'], oben=o) for e, o in ((G[0], A.d), (G[-1], A.d), (G[:, 0], A.u), (G[:, -1], A.u))]; X = summe(X); X.gitter = (G, n0.reshape(q.shape)); return X
    o = .075 * g
    x1 = kuppel(-.36 * g, .30, .028 * g, o + .012 * g, 118, 1, .010); x2 = kuppel(.18, .62, o, o + .006, 102, 2, .008); x3 = kuppel(.50, .95, o - .008, o - .004, 92, 3, .006); L += [x1, x2, x3]
    if k:
        x0 = kuppel(-.62, -.22, .035, .078, 100, 4, .014); L.append(x0); L += [riss(x1, (.5, .4), (.4, .25), seed=3), riss(x1, (.7, .7), (-.4, -.2), seed=4), riss(x2, (.2, .3), (.5, .2), seed=5)]
        G, n0 = x1.gitter
        for i, (u, v, h) in enumerate(((.45, .5, .10), (.62, .34, .075), (.62, .66, .06), (.85, .5, .07))): p = G[int(u * 35), int(v * 35)]; n1 = n0[int(u * 35), int(v * 35)]; t = np.linspace(0, 1, 7); L.append(rohr(p + n1 * (t * h)[:, None] + np.array([0, 0, .02]) * (t ** 2)[:, None], .014, 10, METALL, skal=np.linspace(1, .06, 7), oben=(0, 1, 0)))
    else: L.append(nieten(x1, [(.9, j) for j in np.linspace(.1, .9, 7)]))
    return summe(L)
def oberarm(k): s = stil(k); a = platte(OARM, .30, .84, ab=.010 + s['dx'], rand=s['rand'] * .8, randmat=s['rm'], n=22, form=lambda T, W: .006 * np.sin(T * pi)); return summe([a] + ([riss(a, (.2, .1), (.5, .1), seed=8)] if k else []))
def unterarm(k):
    s = stil(k); a = platte(UARM, .10, .93, ab=.009 + s['dx'], rand=s['rand'] * .8, randmat=s['rm'], n=30, form=lambda T, W: .010 * np.exp(-((T - .22) / .2) ** 2) + .012 * glatt(.8, 1, T) + .004 * np.exp(-(np.sin(W * .5) / .08) ** 2)); L = [a]; e = P('lowerarm_l'); ri = P('upperarm_l') + P('hand_l') - 2 * e; ri = -ri / np.linalg.norm(ri)
    for r, h in ((.056 + s['dx'], 0), (.03, .024)):
        q = kugel(1, 30, METALL).skal(r, r, .032 + h * .3); M = np.linalg.qr(np.c_[ri, [0, 0, 1.], [1., 0, 0]])[0]; M[:, 0] *= np.sign(M[:, 0] @ ri); M = np.c_[M[:, 1], M[:, 2], M[:, 0]]; M[:, 0] *= np.sign(np.linalg.det(M)); q.matr(M, e + ri * (.030 + h)); q.C[:, 1] = .3; L.append(q)
    if k: t = np.linspace(0, 1, 8); L.append(rohr(e + ri * (.05 + t * .11)[:, None], .018, 10, METALL, skal=np.linspace(1, .05, 8), oben=(0, 1, 0))); L.append(riss(a, (.3, .2), (.5, .15), seed=2))
    for i in range(2 if not k else 0): L.append(platte(UARM, .30 + i * .32, .36 + i * .32, ab=.0135, rand=0, n=8, m=LEDER))
    return summe(L)
def handplatte(k):
    s = stil(k); h, m = P('hand_l'), P('middle_01_l'); f = (m - h) / np.linalg.norm(m - h); i, p = P('index_01_l'), P('pinky_01_l'); q = (i - p) / np.linalg.norm(i - p); n = np.cross(f, q); n /= np.linalg.norm(n); pal = P('middle_03_l') - m; n = -n if n @ pal > 0 else n; L = []
    def bl(a, b, br, ho, dick=.004, seed=0):
        T, W = np.meshgrid(dicht(0, 1, 14, .08), dicht(-1, 1, 16, .06), indexing='ij'); q0 = h + f * (a + (b - a) * T)[..., None] + q * (W * br * (1 + .1 * T))[..., None] + n * (ho - .020 * W ** 2 + .004 * np.sin(T * pi))[..., None]; N = flaeche(q0, M=METALL); 
        if (N.normalen() @ n).mean() < 0: N.dreh_um()
        I = N.kopie().dreh_um(); I.V -= n * dick; G = N.V.reshape(q0.shape); return summe([N, I] + [rohr(e, .003, 6, s['rm'], oben=n) for e in (G[0], G[-1], G[:, 0], G[:, -1])])
    d = s['dx'] * .5; L += [bl(-.012, .055, .046 + d, .030 + d), bl(.045, .085, .047 + d, .027 + d), bl(.075, .108, .046 + d, .023 + d)]
    for a, b in (('index', .0), ('middle', 0), ('ring', 0), ('pinky', 0)): c = P(a + '_01_l'); L.append(kugel(.0135 + d * .4, 12, METALL).skal(1, 1, .8).schieb(c + n * .010))
    return summe(L)
def handgelenk(k): s = stil(k); H = Achse(P('hand_l') - (P('hand_l') - P('lowerarm_l')) * .30, P('hand_l') + (P('middle_01_l') - P('hand_l')) * .1, punkte('lowerarm_l')); return platte(H, -.05, .85, ab=.013 + s['dx'], rand=.004, randmat=s['rm'], n=14, form=lambda T, W: .014 * (1 - T) ** 2)
def oberschenkel(k):
    s = stil(k); a = platte(OSCH, .20, .88, -118, 118, ab=.012 + s['dx'], rand=s['rand'], randmat=s['rm'], n=34, form=lambda T, W: .010 * np.sin(T * pi) + .008 * np.exp(-((W - .1) / .12) ** 2)); L = [a]
    for i in range(2): L.append(platte(OSCH, .35 + i * .3, .40 + i * .3, ab=.008 + s['dx'] * .5, rand=0, n=8, m=LEDER))
    # Beintasche aussen
    t = platte(OSCH, -.02, .42, -150, 12, ab=.034 + s['dx'], rand=s['rand'], randmat=s['rm'], n=28, form=lambda T, W: .012 * T); L.append(t)
    if k: L += [riss(a, (.3, .5), (.5, .1), seed=5), riss(t, (.2, .5), (.6, -.1), seed=6)]
    return summe(L)
def unterschenkel(k):
    s = stil(k); a = platte(USCH, .16, .97, ab=.010 + s['dx'], rand=s['rand'] * .8, randmat=s['rm'], n=34, form=lambda T, W: .010 * np.exp(-(np.arctan2(np.sin(W), np.cos(W)) / .14) ** 2) + .010 * glatt(.85, 1, T)); L = [a]; c = P('calf_l') + [0, -.052 - s['dx'], .008]
    for (r, y, h, z) in ((.066 + s['dx'], 0, .034, 0), (.036, -.022, .022, 0)): q = kugel(1, 34, METALL).skal(r, h, r * 1.08).schieb(c + [0, y, z]); q.V[:, 1] -= .012 * np.exp(-((q.V[:, 0] - c[0]) / .008) ** 2); q.C[:, 1] = .25; L.append(q)
    L.append(platte(USCH, .02, .20, -100, 100, ab=.020 + s['dx'], rand=.004, randmat=s['rm'], n=16)); L.append(platte(USCH, -.14, .02, -95, 95, ab=.020 + s['dx'], rand=.004, randmat=s['rm'], n=16))
    if k: t = np.linspace(0, 1, 8); L.append(rohr(c + np.c_[t * 0, -.04 - t * .085, t * .035], .017, 10, METALL, skal=np.linspace(1, .05, 8), oben=(1, 0, 0))); L.append(riss(a, (.2, .03), (.6, .08), seed=9))
    else:
        for i in range(2): L.append(platte(USCH, .38 + i * .34, .42 + i * .34, ab=.014, rand=0, n=8, m=LEDER))
    return summe(L)
fuss = punkte('foot_l', 'ball_l'); fuss = fuss[fuss[:, 2] < .14]
def schuh(k, vorn):
    """Eisenschuh; hinten am Fuss, vorn am Ballen"""
    s = stil(k); f = P('foot_l'); b = P('ball_l'); ax = b - f; ax[2] = 0; ax /= np.linalg.norm(ax); q = np.cross(ax, [0, 0, 1]); y = (fuss - f) @ ax; x = (fuss - f) @ q; z = fuss[:, 2]; L = []; lang = y.max(); 
    def spant(t):
        m = np.abs(y - t) < .02; m = m if m.any() else np.abs(y - np.clip(t, y.min() + .01, lang - .01)) < .03; return x[m].min(), x[m].max(), z[m].max()
    st = [(-.075, -.005), (-.02, .045), (.03, .085), (.07, .125), (.11, .16)] if not vorn else [(.145, .19), (.175, .215), (.20, lang + .012 + (.03 if k else .012))]
    for i, (a, e) in enumerate(st):
        T = dicht(a, e, 8, .1); W = np.linspace(0, pi, 26); Q = np.zeros((len(T), 26, 3)); ep = .010 + s['dx'] * .6 + (i % 2) * .003
        for j, t in enumerate(T):
            x0, x1, h = spant(t); spit = 1 - .85 * glatt(lang - .05, lang + (.042 if k else .024), t) if vorn else 1; h = min(h, .125) + ep; m = (x0 + x1) / 2; r = ((x1 - x0) / 2 + ep) * spit; h = h * (1 - .7 * glatt(lang - .03, lang + (.042 if k else .024), t) * vorn); Q[j] = f * [1, 1, 0] + ax * t + q * (m - np.cos(W) * r)[:, None] + np.array([0, 0, 1]) * (np.sin(W) ** .62 * h)[:, None]
        N = flaeche(Q, M=METALL); 
        if (N.normalen()[:, 2]).mean() < 0: N.dreh_um()
        I = N.kopie().dreh_um(); I.V -= N.normalen() * .004; L += [N, I, rohr(Q[-1], .0035, 6, s['rm'], oben=ax), rohr(Q[0], .003, 6, METALL, oben=ax)]
        if vorn and i == len(st) - 1: c = Q[-1].mean(0); o = len(Q[-1]); L.append(Netz(np.vstack([Q[-1], c]), np.c_[np.arange(o - 1), np.arange(1, o), np.full(o - 1, o)], None, METALL)); L.append(L[-1].kopie().dreh_um())
    x0, x1, _ = spant(.05); so = quader(.30 if not vorn else .11, .092, .014, .005, masch=.03).mat(LEDER); M = np.c_[ax, -q, [0, 0, 1]]; L.append(so.matr(M, f * [1, 1, 0] + ax * (.06 if not vorn else .185) + [0, 0, .006])) if vorn else L.append(quader(.22, .085, .014, .005, masch=.03).mat(LEDER).matr(M, f * [1, 1, 0] + ax * .04 + [0, 0, .006])); return summe(L)
SEIT = dict(Schulter=(schulter, 'upperarm'), Oberarm=(oberarm, 'upperarm'), Unterarm=(unterarm, 'lowerarm'), Handplatte=(handplatte, 'hand'), Handgelenk=(handgelenk, 'lowerarm'), Oberschenkel=(oberschenkel, 'thigh'), Unterschenkel=(unterschenkel, 'calf'), Schuh=(lambda k: schuh(k, 0), 'foot'), Schuhspitze=(lambda k: schuh(k, 1), 'ball'))
for kn, k in (('R', 0), ('K', 1)):
    for n, f, b in (('Helm', helm, 'head'), ('Brust', brust, 'spine_05'), ('Schoss', schoss, 'pelvis')): TEILE[f'{kn}_{n}'] = (lambda f=f, k=k: f(k)); ORT[f'{kn}_{n}'] = b
    for n, (f, b) in SEIT.items():
        TEILE[f'{kn}_{n}_l'] = (lambda f=f, k=k: f(k)); ORT[f'{kn}_{n}_l'] = b + '_l'; TEILE[f'{kn}_{n}_r'] = (lambda f=f, k=k: spie(f(k))); ORT[f'{kn}_{n}_r'] = b + '_r'

# ---------- Waffen: X Klinge, Y Schneide, Ursprung Griffmitte ----------
def klinge(l, x0, br, di, spitze=.14, hohl=True, scharte=0., seed=0, welle=0.):
    n = 120; t = np.linspace(0, 1, n); b = br * (1 - .28 * t) * np.where(t > 1 - spitze, np.sqrt(np.maximum(0, (1 - t) / spitze)) * .97 + .03, 1); r = np.random.default_rng(seed); prof = []
    for u in np.linspace(0, 1, 11): prof.append((u, (1 - u) ** .8 * (1 if not hohl else (.62 + .38 * glatt(.12, .3, u)))))
    Q = [(u, h) for u, h in prof] + [(u, -h) for u, h in prof[::-1][1:]] + [(-u, -h) for u, h in prof[1:]] + [(-u, h) for u, h in prof[::-1][1:-1]]; Q = np.array(Q); X = np.zeros((n, len(Q), 3)); ker = scharte * np.maximum(0, rausch(np.c_[t * l * 14, t * 0, t * 0], 1, seed) - .35) * 2; ker2 = scharte * np.maximum(0, rausch(np.c_[t * l * 11, t * 0 + 5, t * 0], 1, seed) - .4) * 2
    for i in range(n): sk = np.where(Q[:, 0] > 0, 1 - ker[i] * np.abs(Q[:, 0]) ** 6, 1 - ker2[i] * np.abs(Q[:, 0]) ** 6); X[i, :, 0] = x0 + t[i] * l; X[i, :, 1] = Q[:, 0] * b[i] / 2 * sk; X[i, :, 2] = Q[:, 1] * di / 2 * (1 - .45 * t[i]) * min(1, b[i] / br * 2.5)
    N = richte(flaeche(X, zu_v=True, M=METALL)); N.C[:, 1] = np.tile(np.abs(Q[:, 0]) ** 5, n); return N
def griffwickel(l, r, m=LEDER):
    t = np.linspace(-l / 2, l / 2, 90); N = rohr(np.c_[t, t * 0, t * 0], r, 18, m, oben=(0, 0, 1), skal=1 + .10 * np.cos(t / l * pi) + .055 * np.abs(np.sin(t * 190))); N.V[:, 1] *= 1.15; return N
def schwert_frei(k):
    if not k:
        g = np.linspace(-1, 1, 21); q = zug(np.c_[.115 + .018 * g ** 2, g * .105, g * 0], [(-.010, -.008), (.010, -.008), (.012, 0), (.010, .008), (-.010, .008), (-.012, 0)], oben=(0, 0, 1), skal=.85 + .4 * np.abs(g) ** 3, m=METALL); kn = drehteil([(.001, -.022), (.018, -.02), (.027, -.008), (.027, .008), (.018, .02), (.001, .022)], 24, m=METALL).skal(1, 1, .7).rot('x', 90).rot('z', 0).schieb(-.132, 0, 0); return summe([klinge(.90, .11, .056, .0105, scharte=.10, seed=3), q, griffwickel(.215, .0145), kn])
    g = np.linspace(-1, 1, 31); q = zug(np.c_[.17 + .055 * np.abs(g) ** 1.7 * 1.2, g * .185, g * 0], [(-.016, -.014), (.016, -.014), (.020, 0), (.016, .014), (-.016, .014), (-.020, 0)], oben=(0, 0, 1), skal=1.1 - .75 * np.abs(g) ** 2.5, m=GOLD); a = klinge(1.16, .165, .125, .022, .11, scharte=.14, seed=9); r = np.random.default_rng(4); L = [a, q, griffwickel(.33, .0175)]
    for s in (-1, 1):
        L.append(zug([(x, 0, s * .0105 * (1 - .4 * (x - .2) / 1.1)) for x in np.linspace(.2, .5, 8)], [(-.036, -.003), (.036, -.003), (.030, .003), (-.030, .003)], oben=(0, 0, s), skal=np.linspace(1, .1, 8), m=GOLD))
        x = np.linspace(.42, 1.22, 40); L.append(rohr(np.c_[x, .012 * np.sin(x * 23) + .010 * np.sin(x * 61), s * .0098 * (1 - .42 * (x - .165) / 1.16)], .0036, 6, GLUT, oben=(0, 0, 1), skal=np.sin(np.linspace(.2, pi - .1, 40)) ** .5 * (1 + .4 * np.sin(np.arange(40) * 1.9))))
        for i in range(5): y = s * .001; x0 = .55 + i * .13; t = np.linspace(0, 1, 8); L.append(rohr(np.c_[x0 + t * .05, (1 if i % 2 else -1) * (.008 + t * .036), s * (.0088 - t * .0035) * (1 - .4 * (x0 - .165) / 1.16)], .0026, 5, GLUT, oben=(0, 0, 1), skal=np.linspace(1, .15, 8)))
    w = np.linspace(.5, 2 * pi - .5, 24) + pi; L.append(zug(np.c_[-.205 + np.cos(w) * .036, np.sin(w) * .036, 0 * w], kreis(.011, 8), oben=(0, 0, 1), m=GOLD)); L.append(kugel(.017, 14, GLUT).schieb(-.205, 0, 0)); return summe(L)
def schild_frei():
    """Wappenschild: Z nach oben, Vorderseite +Y, Ursprung am Haltegriff"""
    n, m = 60, 48; U, Vv = np.meshgrid(np.linspace(-1, 1, m), np.linspace(0, 1, n), indexing='ij'); br = .275 * np.where(Vv < .45, 1, np.sqrt(np.maximum(0, 1 - ((Vv - .45) / .55) ** 1.9))) + .002; x = U * br; z = .34 - Vv * .74 + .02 * (1 - U ** 2) * (Vv < .02); y = .105 - .30 * x ** 2 * 3.2 - .05 * (Vv - .4) ** 2; Q = np.stack([x, y, z], -1); N = flaeche(Q, M=METALL); N = N if N.normalen()[m * n // 2 + n // 2, 1] > 0 else N.dreh_um(); beule = -.012 * np.maximum(0, rausch(N.V, 9, 3)) - .006 * np.maximum(0, rausch(N.V, 17, 5)); N.V[:, 1] += beule; I = N.kopie().dreh_um().mat(LEDER); I.V[:, 1] -= .012; I.C[:, 0] = .6; G = N.V.reshape(m, n, 3); r = np.vstack([G[:, 0], G[-1, 1:], G[::-1, -1], G[0, ::-1][1:-1]]); d = np.r_[True, np.linalg.norm(np.diff(r, axis=0), axis=1) > .004]; r = r[d]; r[:, 1] -= .005; L = [N, I, zug(r, kreis(.0115, 8), zu_pfad=True, oben=(0, 1, 0), m=METALL)]; L[-1].C[:, 1] = .7
    def auf(x, z): i = np.argmin((G[..., 0] - x) ** 2 + (G[..., 2] - z) ** 2); return G.reshape(-1, 3)[i, 1]
    w = np.linspace(-.9, pi + 1.6, 46); L.append(zug([(np.cos(a) * .125, auf(np.cos(a) * .125, .06 + np.sin(a) * .125) + .001, .06 + np.sin(a) * .125) for a in w], [(-.014, -.004), (.014, -.004), (.010, .007), (-.010, .007)], oben=(0, 1, 0), m=GOLD))
    for a in (.4, 1.6, 2.8): L.append(rohr([(np.cos(a) * q, auf(np.cos(a) * q, .06 + np.sin(a) * q) + .009, .06 + np.sin(a) * q) for q in (.105, .125, .145)], .0055, 6, METALL, oben=(0, 1, 0)))
    for x, z in ((-.2, .29), (0, .30), (.2, .29), (-.235, .1), (.235, .1), (-.19, -.12), (.19, -.12), (0, -.33)): q = kugel(.0125, 12, METALL).schieb(x, auf(x, z), z); q.C[:, 1] = 1; L.append(q)
    r = np.random.default_rng(5)
    for i in range(3): p = np.array([r.uniform(-.15, .1), r.uniform(-.2, .25)]); d = np.array([.7, .6]) * r.uniform(.1, .2) * [r.choice([-1, 1]), 1]; t = np.linspace(0, 1, 12); L.append(rohr([(p[0] + d[0] * a, auf(p[0] + d[0] * a, p[1] + d[1] * a) - .0008, p[1] + d[1] * a) for a in t], .0022, 4, LEDER, oben=(0, 1, 0)))
    L.append(rohr([(0, .06, -.07), (0, .0, -.055), (0, 0, 0), (0, 0, .05), (0, .06, .07)], .012, 10, LEDER)); return summe(L)
FREI = dict(Schwert_frei=lambda: schwert_frei(0), Grossschwert_frei=lambda: schwert_frei(1), Schild_frei=schild_frei)
def bruchschwert(): N = schwert_frei(0); c = N.V[N.F[:, 0]]; w = c[:, 0] > .46 + c[:, 1] * 2; N.F = N.F[~w]; N.M = N.M[~w]; return N
def krone():
    N = helm(1); c = KM + [0, .004, .012]; w = N.V[N.F[:, 0]] - c; g = (N.M == GOLD) & (w[:, 2] > .035); N.F = N.F[g]; N.M = N.M[g]; u = np.unique(N.F[N.F >= 0]); f = np.where(N.F >= 0, np.searchsorted(u, np.maximum(N.F, 0)), -1); return Netz(N.V[u] - c - [0, 0, .05], f, N.C[u], N.M)
FREI.update(Bruchschwert=bruchschwert, Krone=krone); TEILE.update(FREI)
def handlage(N, seite):
    """Waffenraum (Unreal: x,y,z in m, Blender-y gespiegelt) -> Hand"""
    p, q, _ = S.GR if seite == 'r' else S.GL; V = N.V * [1, -1, 1] * 100; V = p + S.qv(q, V); N.V = V * [1, -1, 1] / 100; return N
SCHILDMAT = None
def schild_hand():
    """Schild auf den linken Unterarm: Flaeche nach aussen (Handruecken), oben Richtung Daumen"""
    p, q, n = S.GL; N = schild_frei(); X = S.qv(q, [1, 0, 0]); aus = -n / np.linalg.norm(n); X = X - (X @ aus) * aus; X /= np.linalg.norm(X); V = N.V * [1, -1, 1] * 100; ob = X; rechts = np.cross(aus, ob); M = np.c_[rechts, -aus, ob]
    if np.linalg.det(M) < 0: M[:, 0] *= -1
    N.V = (p + V @ M.T) * [1, -1, 1] / 100; return N
TEILE.update(R_Schwert=lambda: handlage(schwert_frei(0), 'r'), K_Schwert=lambda: handlage(schwert_frei(1), 'r'), R_Schild=schild_hand); ORT.update(R_Schwert='hand_r', K_Schwert='hand_r', R_Schild='hand_l'); HANDRAUM = {'R_Schwert', 'K_Schwert', 'R_Schild'}
def in_knochen(N, b): w = S.RW[S.NR[b]]; V = N.V * [1, -1, 1] * 100; N.V = S.qv(S.qk(w[3:]), V - w[:3]) * [1, -1, 1] / 100; return N
def aus_knochen(N, b, W=None): w = (S.RW if W is None else W)[S.NR[b]]; V = N.V * [1, -1, 1] * 100; N.V = (S.qv(w[3:], V) + w[:3]) * [1, -1, 1] / 100; return N
def koerper(m=KETTE): f = np.load('D:/WeldenRing_Cache/bau/manny.npz')['F']; return Netz(MV.copy(), f, None, m)
def figur(kn):
    L = [koerper()]
    for n, b in ORT.items():
        if n.startswith(kn + '_'): N = TEILE[n](); L.append(aus_knochen(N, b) if n in HANDRAUM else N)
    return summe(L)
TEILE['Figur_R'] = lambda: figur('R'); TEILE['Figur_K'] = lambda: figur('K')
if __name__ == '__main__':
    import bpy, json, traceback; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; json.dump(ORT, open(Z + 'ort.json', 'w'))
    for n, f in TEILE.items():
        if n.startswith('Figur') or (nur and not any(n.startswith(x) for x in nur)): continue
        try:
            N = f(); N.UV = kasten_uv(N, 1.2)
            if n in ORT and n not in HANDRAUM: N = in_knochen(N, ORT[n])
            o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), N.V.min(0).round(2), N.V.max(0).round(2), flush=True); bpy.data.objects.remove(o)
        except Exception as e: print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-5:], flush=True)
