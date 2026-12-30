"""Alle Bauteile der Gruft und der Kathedrale. blender -b -P architektur.py -- [namen]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *; import json
Z = 'D:/WeldenRing_Cache/bau/fbx/'; os.makedirs(Z, exist_ok=True); rng = np.random.default_rng(5); TEILE = {}
STEIN, METALL, GOLD, GLUT, WACHS, KNOCHEN, STOFF, HOLZ = range(8); MATS = ('Stein', 'Metall', 'Gold', 'Glut', 'Wachs', 'Knochen', 'Stoff', 'Holz')
def teil(f): TEILE[f.__name__] = f; return f

def spitz(w, h, n=24, z0=0.):
    """Spitzbogenlinie von links unten nach rechts unten: Breite w, Stich h. Punkte (x,z)"""
    a = w / 2; r = (a * a + h * h) / (2 * a) if h > a else None
    if r is None: t = np.linspace(pi, 0, 2 * n + 1); return np.c_[np.cos(t) * a, np.sin(t) * h + z0]
    c = r - a; e = np.arccos(min(1, c / r)); t = np.linspace(0, e, n + 1); L = np.c_[c - r * np.cos(t), r * np.sin(t)]; Q = L[::-1][1:] * [-1, 1]; return np.vstack([L, Q]) + [0, z0]
def bogenhoehe(u, w, h):
    """Hoehe des Spitzbogens an der Stelle u (Abstand zur Mitte)"""
    a = w / 2; r = (a * a + h * h) / (2 * a); c = r - a; return np.sqrt(np.maximum(r * r - (np.abs(u) + c) ** 2, 0)) if h > a else h * np.sqrt(np.maximum(1 - (np.abs(u) / a) ** 2, 0))
class Bogen:
    def __init__(s, x, w, z0, zk, h): s.x, s.w, s.z0, s.zk, s.h = x, w, z0, zk, h  # Mitte, Breite, Unterkante, Kaempfer, Stich
    def breite(s, z):
        if z < s.z0 or z > s.zk + s.h: return None
        if z <= s.zk: b = s.w / 2
        else:
            u = np.linspace(0, s.w / 2, 200); H = bogenhoehe(u, s.w, s.h); b = u[H >= z - s.zk].max() if (H >= z - s.zk).any() else 0
        return s.x - b, s.x + b
    def linie(s, d=0., n=20):
        """Umriss von unten links ueber die Spitze nach unten rechts, um d nach aussen versetzt"""
        L = spitz(s.w + 2 * d, s.h + d * 1.25, n, s.zk); m = 10; a = np.c_[np.full(m, L[0, 0]), np.linspace(s.z0, s.zk, m, endpoint=False)]; b = np.c_[np.full(m, L[-1, 0]), np.linspace(s.zk, s.z0, m + 1)[1:]]; Q = np.vstack([a, L, b]); return Q + [s.x, 0]
class Rund:
    def __init__(s, x, z, r): s.x, s.z, s.r = x, z, r
    def breite(s, z): q = s.r ** 2 - (z - s.z) ** 2; return None if q <= 0 else (s.x - q ** .5, s.x + q ** .5)

def stein(l, b, h, seed, masch=.11, rauh=.022, fase=None):
    """Ein Mauerstein: dunkle Fuge, eigener Farbton"""
    N = quader(l, b, h, fase or .022 + .02 * rng.random(), zufall=rng.random(), rauh=rauh, seed=seed, f=1.7, masch=masch); N.C[:, 0] = 1 - N.C[:, 1] * .55; N.C[:, 1] *= .5; return N
def wand(l, h, off=(), tiefe=.5, kurs=(.36, .52), lang=(.5, 1.05), masch=.11, seed=1, fehl=0., rauh=.022):
    """Mauer aus Einzelsteinen: x von 0..l, Vorderseite bei y=0 (Blick nach +y), Koerper nach -y"""
    r = np.random.default_rng(seed); L = []; z = 0.; k = 0
    while z < h - .05:
        c = min(r.uniform(*kurs), h - z); c = h - z if h - z - c < .15 else c; sperr = [q for q in (o.breite(z + c / 2) for o in off) if q]; frei = [(0., l)]
        for a, b in sperr: frei = [t for u, v in frei for t in ((u, min(v, a)), (max(u, b), v)) if t[1] - t[0] > .06]
        for u, v in frei:
            x = u - (r.uniform(.1, .5) if u == 0 and k % 2 else 0); 
            while x < v - .02:
                s = r.uniform(*lang); e = x + s; e = v if v - e < .25 else e; a = max(x, u); 
                if e - a > .05 and r.random() >= fehl: N = stein(e - a - .012, tiefe, c - .012, int(r.integers(1e6)), masch, rauh); N.rot('z', r.uniform(-.5, .5)).schieb((a + e) / 2, -tiefe / 2 + r.uniform(-.018, .018), z + c / 2); L.append(N)
                x = e
        z += c; k += 1
    return summe(L)
def rueckwand(l, h, off=(), y=-.3, sch=.12):
    """glatte, dunkle Flaeche hinter den Fugen, damit kein Licht durchfaellt"""
    zs = np.unique(np.r_[np.arange(0, h, sch), h]); L = []
    for a, b in zip(zs[:-1], zs[1:]):
        frei = [(0., l)]
        for o in off:
            q = o.breite((a + b) / 2)
            if q: frei = [t for u, v in frei for t in ((u, min(v, q[0] - .1)), (max(u, q[1] + .1), v)) if t[1] - t[0] > .01]
        for u, v in frei: V = np.array([[u, y, a], [v, y, a], [v, y, b], [u, y, b]]); L.append(Netz(V, [[3, 2, 1, 0]])); L.append(Netz(V - [0, .05, 0], [[0, 1, 2, 3]]))
    N = summe(L); N.C[:, 0] = .25; return N
def leiste(L2, y, profil, steine=.6, seed=0, m=STEIN, rauh=.008, fein=.09):
    """Zierprofil an einer Linie (x,z) in der Wandebene, in Bogensteine geteilt. Profil (aussen, vor)"""
    p = np.c_[L2[:, 0], np.full(len(L2), y), L2[:, 1]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; g = s[-1]; k = max(1, int(round(g / steine))); T = []; r = np.random.default_rng(seed)
    for i in range(k):
        a, b = g * i / k + .004, g * (i + 1) / k - .004; m2 = max(3, int((b - a) / fein) + 2); t = np.r_[a, a + .01, np.linspace(a + .02, b - .02, m2), b - .01, b]; q = np.stack([np.interp(t, s, p[:, j]) for j in range(3)], -1); sk = np.ones(len(t)); sk[[0, -1]] = .965
        N = zug(q, profil, oben=(0, 1, 0), skal=sk, m=m); N.C[:, 2] = r.random(); N.C[:, 0] = np.repeat(np.r_[.55, np.ones(len(t) - 2), .55], len(profil)).tolist() + [.4, .4]; N.V += (r.random(3) - .5) * .008; T.append(N)
    return summe(T).rauh(rauh, 3, 3, seed)
KEHLE = [(-.02, -.1), (.30, -.1), (.30, .06), (.25, .10), (.20, .10), (.17, .06), (.14, .055), (.11, .10), (.07, .14), (.03, .13), (.0, .08), (-.02, .04)]
def profil(sk=1., sk2=None): return [(a * sk, b * (sk2 or sk)) for a, b in KEHLE]

def saeulenschaft(r, z0, z1, trommel=.75, seed=0, n=28):
    r2 = np.random.default_rng(seed); L = []; z = z0
    while z < z1 - .01:
        e = min(z1, z + trommel * r2.uniform(.85, 1.2)); e = z1 if z1 - e < .25 else e; f = .012; zz = np.r_[z, z + f, np.linspace(z + f * 2, e - f * 2, max(3, int((e - z) / .1))), e - f, e]; rr = np.full(len(zz), r); rr[[0, -1]] -= f * 1.3; rr[[1, -2]] -= f * .4
        N = drehteil(np.c_[rr, zz], n); N.C[:, 2] = r2.random(); N.C[:, 0] = np.tile(np.r_[.5, .8, np.ones(len(zz) - 4), .8, .5], n); L.append(N); z = e
    return summe(L)
def wulst(r, z, prof, n=36): return drehteil([(r * a, z + b) for a, b in prof], n)
BASIS = [(0.02, 0), (1.75, 0), (1.75, .16), (1.66, .20), (1.62, .20), (1.62, .24), (1.70, .29), (1.62, .36), (1.40, .39), (1.34, .44), (1.34, .50), (1.44, .54), (1.44, .60), (1.30, .65), (1.05, .68), (1.0, .72)]
KAPITELL = [(1.0, 0), (1.14, .02), (1.18, .06), (1.12, .10), (1.02, .12), (1.06, .30), (1.22, .52), (1.52, .70), (1.58, .74), (1.74, .76), (1.78, .80), (1.78, .92), (1.70, .97), (.02, .97)]
def blaetter(r, z, h, n, seed=0):
    """Blattkranz am Kapitell"""
    L = []
    for i in range(n):
        t = np.linspace(0, 1, 12); s = np.linspace(-1, 1, 9); T, S = np.meshgrid(t, s, indexing='ij'); b = np.sin(np.clip(T * 1.08, 0, 1) * pi) ** .7 * .5 * (2 * pi * r / n) * (1 + .18 * np.sin(T * 22)); aus = .02 + .42 * h * T ** 2.6 - .10 * h * np.maximum(0, T - .85) * 6; ein = .05 * h * np.abs(S) ** 1.5 - .03 * h * np.exp(-(S * 5) ** 2)
        P = np.stack([r + aus + ein, S * b, z + T * h - h * .5 * np.maximum(0, T - .82)], -1); N = flaeche(P); U = N.kopie().dreh_um(); U.V -= [.03, 0, 0]; N = summe([N, U]); N.C[:, 1] = np.tile(T.ravel() ** 3 * .6, 2); N.rot('z', 360 * i / n); L.append(N)
    return summe(L)
def buendel(r, H, k, rk=.36, dienst=.30, seed=0, basis=None, kap=None):
    """Buendelpfeiler: Kern mit k Diensten, Sockel und Kapitell"""
    b = basis or r * .85; c = kap or r * .95; L = [wulst(r * .92, 0, [(a, z * b / .72) for a, z in BASIS], 40), saeulenschaft(r * .78, b, H - c, 1.0, seed, 40)]
    for i in range(k):
        w = 2 * pi * i / k; d = saeulenschaft(r * dienst, b * .98, H - c * .9, 1.3, seed + i + 1, 18); d.schieb(cos(w) * r * .78, sin(w) * r * .78, 0); L.append(d); L.append(wulst(r * dienst, b * .9, [(1.35, 0), (1.45, .05 * r), (1.3, .1 * r), (1, .14 * r)], 18).schieb(cos(w) * r * .78, sin(w) * r * .78, 0))
    L += [wulst(r * .98, H - c, [(a, z * c / .97) for a, z in KAPITELL], 48), blaetter(r * .98, H - c * .88, c * .55, k * 2, seed)]; N = summe(L); return N.rauh(.012, 2.2, 4, seed)

def gewoelbe(lx, ly, stich, z0, loch=None, seed=0, block=(.7, .42), dick=.3, rippe=.5, masch=.16):
    """Kreuzrippengewoelbe ueber einem Joch: x 0..lx, y -ly/2..ly/2, aus einzelnen Steinen auf der Schale"""
    r = np.random.default_rng(seed)
    def hoehe(x, y): u = np.minimum(np.abs(y) / (ly / 2), np.abs(x - lx / 2) / (lx / 2)); return z0 + bogenhoehe(u * ly / 2, ly, stich)
    L = []; ny = max(2, int(round(ly / block[1])))
    # Reihen gleichmaessig ueber die Bogenlaenge, nicht ueber die Grundflaeche
    yy = np.linspace(-ly / 2, ly / 2, 4000); s = np.r_[0, np.cumsum(np.hypot(np.diff(yy), np.diff(bogenhoehe(yy, ly, stich))))]; ny = int(round(s[-1] / block[1])); grenz = np.interp(np.linspace(0, s[-1], ny + 1), s, yy)
    for j in range(ny):
        a, b = grenz[j], grenz[j + 1]; x = -r.uniform(0, .5) if j % 2 else 0.
        while x < lx - .02:
            e = min(lx, x + block[0] * r.uniform(.8, 1.3)); e = lx if lx - e < .2 else e; u = max(0., x); m = ((u + e) / 2, (a + b) / 2)
            if e - u > .05 and not (loch and loch(*m)):
                hy = b - a; N = quader(e - u, hy, dick, min(.02, hy * .2), zufall=r.random(), masch=masch); N.C[:, 0] = 1 - N.C[:, 1] * .55; N.C[:, 1] = 0; W = N.V + [m[0], m[1], 0]
                W[:, 0] = np.clip(W[:, 0], 0, lx); q = np.clip(W[:, 1], -ly / 2 + 1e-3, ly / 2 - 1e-3); ho = hoehe(W[:, 0], q); d = .01; gx = (hoehe(np.clip(W[:, 0] + d, 0, lx), q) - hoehe(np.clip(W[:, 0] - d, 0, lx), q)) / (2 * d); gy = (hoehe(W[:, 0], np.clip(q + d, -ly / 2, ly / 2)) - hoehe(W[:, 0], np.clip(q - d, -ly / 2, ly / 2))) / (2 * d); gx = np.clip(gx, -4, 4); gy = np.clip(gy, -4, 4); nn = np.sqrt(1 + gx * gx + gy * gy); t = N.V[:, 2] + dick / 2 + r.uniform(-.012, .012)
                N.V = np.c_[W[:, 0] - gx / nn * t, W[:, 1] - gy / nn * t, ho + t / nn]; L.append(N)
            x = e
    pr = [(-.5, .1), (-.5, -.12), (-.34, -.26), (-.2, -.30), (-.14, -.52), (0, -.60), (.14, -.52), (.2, -.30), (.34, -.26), (.5, -.12), (.5, .1)]; pr = [(a * rippe, b * rippe) for a, b in pr][::-1]
    def linie(P, s0):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; g = s[-1]; k = int(g / .62)
        for i in range(k):
            a, b = g * i / k + .004, g * (i + 1) / k - .004; t = np.r_[a, a + .012, np.linspace(a + .03, b - .03, 4), b - .012, b]; q = np.stack([np.interp(t, s, P[:, c]) for c in range(3)], -1); mm = q.mean(0)
            if loch and loch(mm[0], mm[1], .5): continue
            sk = np.ones(len(t)); sk[[0, -1]] = .95; N = zug(q, pr, oben=(0, 0, 1), skal=sk); N.C[:, 2] = r.random(); N.C[:, 0] = np.r_[np.repeat(np.r_[.5, np.ones(len(t) - 2), .5], len(pr)), .4, .4]; L.append(N)
    t = np.linspace(-1, 1, 160); y = t * ly / 2; h = z0 + bogenhoehe(y, ly, stich)
    for v in (1, -1): linie(np.c_[lx / 2 + v * t * lx / 2, y, h], seed)
    linie(np.c_[np.zeros(160), y, h], seed + 3)
    if not (loch and loch(lx / 2, 0, .3)): S = wulst(rippe * .75, z0 + stich - rippe * .85, [(.02, 0), (.35, 0), (.55, .06), (.6, .12), (.9, .16), (1., .24), (1., .5)], 24); L += [S, blaetter(rippe * .3, 0, rippe * .5, 8).rot('x', 180).schieb(lx / 2, 0, z0 + stich - rippe * .7).schieb(-lx / 2, 0, 0)]; S.V[:, 0] += 0; L[-1].V[:, 0] += lx / 2; L[-2].V[:, 0] += lx / 2
    return summe(L).rauh(.012, 2, 4, seed)
def boden(lx, ly, gross=(.8, 1.4), reihe=(.7, 1.1), seed=0, dicke=.18, schief=.35, masch=.12, loch=.0, frei=None):
    """Bodenplatten x 0..lx, y -ly/2..ly/2, Oberkante um z=0"""
    r = np.random.default_rng(seed); L = []; y = -ly / 2; k = 0
    while y < ly / 2 - .02:
        b = r.uniform(*reihe); b = ly / 2 - y if ly / 2 - y - b < .4 else b; x = 0.
        while x < lx - .02:
            e = x + r.uniform(*gross); e = lx if lx - e < .45 else e; m = ((x + e) / 2, y + b / 2)
            if not (frei and frei(*m)) and r.random() >= loch:
                def platte(cx, cy, l, w, h0): N = quader(l - .022, w - .022, dicke, .016, zufall=r.random(), rauh=.012, seed=int(r.integers(1e6)), f=1.3, masch=masch); N.C[:, 0] = 1 - N.C[:, 1] * .5; N.C[:, 1] *= .35; N.V[:, 2] -= .02 * np.maximum(0, fbm(N.V + r.random() * 50, 1.1, 3, 7)); N.rot('x', r.normal() * schief).rot('y', r.normal() * schief).rot('z', r.normal() * .3).schieb(cx, cy, -dicke / 2 + h0); L.append(N)
                h0 = r.uniform(-.012, .006)
                if r.random() < .16 and e - x > .9: t = r.uniform(.35, .65); c = x + (e - x) * t; platte((x + c) / 2, m[1], c - x + .012, b, h0 - .006); platte((c + e) / 2, m[1], e - c + .012, b, h0 + .004)
                else: platte(m[0], m[1], e - x, b, h0)
            x = e
        y += b; k += 1
    g = flaeche(np.stack(list(np.meshgrid(np.linspace(0, lx, 40), np.linspace(-ly / 2, ly / 2, 40), indexing='ij')) + [np.full((40, 40), -.045)], -1)); g.V[:, 2] += fbm(g.V, 1.5, 3, seed) * .02; g.C[:, 0] = .35; L.append(g if g.normalen()[0, 2] > 0 else g.dreh_um()); return summe(L)

# ---------- Gruft ----------
FEN = Bogen(2.5, 1.0, 3.2, 5.6, 1.25); NIS = Bogen(2.5, 1.9, .55, 3.1, 1.45)
@teil
def Wand_A(): return wand(5, 10, seed=11, tiefe=.5) + rueckwand(5, 10)
@teil
def Wand_Fenster():
    L = [wand(5, 10, [FEN], .9, seed=12), rueckwand(5, 10, [FEN], -.5), leiste(FEN.linie(-.02), .02, profil(1.1), .55, 1), leiste(np.array([[1.75, 3.12], [3.25, 3.12]]), .03, [(-.12, -.8), (.1, -.8), (.1, .1), (.04, .16), (-.12, .12)], 1.5, 2)]
    # Stabwerk mit Mittelpfosten und Eisen
    L.append(zug([(2.5, -.5, z) for z in np.linspace(3.1, 5.9, 12)], [(-.06, -.1), (.06, -.1), (.06, .06), (.02, .12), (-.02, .12), (-.06, .06)], oben=(0, 1, 0)))
    for v in (-1, 1): b = spitz(.5, .55, 10, 5.35) + [2.5 + v * .25, 0]; L.append(zug(np.c_[b[:, 0], np.full(len(b), -.5), b[:, 1]], [(-.05, -.1), (.05, -.1), (.05, .06), (0, .1), (-.05, .06)], oben=(0, 1, 0)))
    for z in (3.6, 4.15, 4.7, 5.25): L.append(rohr([(1.95, -.52, z), (2.5, -.52, z), (3.05, -.52, z)], .013, 6, METALL))
    for v in (-1, 1): L.append(rohr([(2.5 + v * .25, -.52, 3.1), (2.5 + v * .25, -.52, 5.7)], .013, 6, METALL))
    return summe(L)
@teil
def Wand_Nische():
    L = [wand(5, 10, [NIS], .5, seed=13), rueckwand(5, 10, [NIS]), leiste(NIS.linie(-.02), .02, profil(1.0), .5, 3), wand(2.5, 4.4, tiefe=.4, seed=14).schieb(1.25, -1.1, .3)]
    for s in (0, 1): w = wand(1.2, 4.4, tiefe=.3, seed=15 + s); w.rot('z', -90 if s else 90).schieb(3.46 if s else 1.54, 0. if s else -1.2, .3); L.append(w)
    L.append(quader(2.2, 1.3, .55, .05, rauh=.02, seed=4).schieb(2.5, -.55, .28)); L.append(quader(2.4, .3, .12, .03, rauh=.01, seed=5).schieb(2.5, .0, .56)); L.append(wand(2.4, 1.3, tiefe=.4, seed=17).rot('x', 90).schieb(1.3, -1.2, 4.6)); return summe(L)
@teil
def Wand_Bruch():
    r = np.random.default_rng(3); a = wand(5, 10, [], .4, seed=16); m = a.F[:, 0]; c = a.V[a.F[:, 0]]; f = fbm(np.c_[c[:, 0], np.zeros(len(c)), c[:, 2]], .5, 3, 9) + .9 - np.abs(c[:, 0] - 2.6) * .42 - np.abs(c[:, 2] - 2.4) * .30
    # ganze Steine entfernen: nach Zufallswert (Steinnummer) mitteln
    z = np.round(a.C[a.F[:, 0], 2] * 1e6).astype(int); u, inv = np.unique(z, return_inverse=True); w = np.bincount(inv, f) / np.bincount(inv); weg = (w > .35)[inv]; a.F = a.F[~weg]; a.M = a.M[~weg]
    b = wand(5, 10, [], .5, (.25, .4), (.3, .7), seed=18, rauh=.05); b.V[:, 1] -= .42; return summe([a, b, rueckwand(5, 10, y=-.8)])
@teil
def Pfeiler():
    N = buendel(.42, 5.6, 8, seed=2, basis=.55, kap=.6); return N
@teil
def Gewoelbe(): return gewoelbe(5, 7, 4.2, 5.5, seed=1, rippe=.42)
@teil
def Gewoelbe_Bruch(): return gewoelbe(5, 7, 4.2, 5.5, lambda x, y, d=0: np.hypot((x - 3.2) * .9, y - 1.3) + float(rausch([[x, y, 0]], 1.3, 3)[0]) * .5 < 1.35 - d * .5, seed=4, rippe=.42)
@teil
def Boden_A(): return boden(5, 7, seed=1)
@teil
def Boden_B(): return boden(5, 7, seed=2, loch=.05, schief=.8)

# ---------- Kathedrale ----------
@teil
def Saeule(): return buendel(1.0, 13, 8, seed=5, basis=1.2, kap=1.3)
@teil
def Saeule_Bruch():
    N = buendel(1.0, 13, 8, seed=6, basis=1.2, kap=1.3); c = N.V[N.F[:, 0]]; h = 6.2 + 1.5 * fbm(np.c_[c[:, :2], c[:, 2] * 0], .9, 3, 4) + c[:, 0] * .7; w = c[:, 2] > h; N.F = N.F[~w]; N.M = N.M[~w]
    k = quader(1.5, 1.5, .8, .3, rauh=.22, seed=3, masch=.06, f=1.6).schieb(0, 0, 5.75); k2 = quader(1.1, 1.0, .9, .3, rauh=.25, seed=8, masch=.06, f=2).rot('z', 30).schieb(.35, .1, 6.3); return summe([N, k, k2])
ARK = Bogen(4, 6.3, 0, 0.0, 5.3)
@teil
def Arkade():
    """Bogen zwischen zwei Saeulen, Unterkante = Kaempfer (z 13), oben bis 25"""
    a = wand(8, 12, [ARK], 1.0, (.45, .65), (.6, 1.2), .14, 21); a.V[:, 1] += .5; L = [a, rueckwand(8, 12, [ARK], 0.)]
    for s in (0, 1): b = leiste(ARK.linie(-.03)[10:-10], .5, profil(1.6), .7, 5 + s); b = b.rot('z', 180, (4, 0, 0)) if s else b; L.append(b)
    for s in (0, 1): b = leiste(np.array([[0, 6.6], [8, 6.6]]), .5, profil(.8), 1.0, 7); b = b.rot('z', 180, (4, 0, 0)) if s else b; L.append(b)
    # Blendbogen darueber
    for i in range(4):
        q = Bogen(1 + i * 2, 1.1, 7.2, 8.6, .9)
        for s in (0, 1): b = leiste(q.linie(), .5, profil(.45), .5, i); b = b.rot('z', 180, (4, 0, 0)) if s else b; L.append(b)
    return summe(L)
SF = Bogen(4, 3.6, 3.2, 10.2, 3.6)
def masswerk(y=-.45):
    L = []; pr = [(-.09, -.16), (.09, -.16), (.09, .08), (.03, .16), (-.03, .16), (-.09, .08)]; q = lambda B: np.c_[B[:, 0], np.full(len(B), y), B[:, 1]]
    for x in (2.8, 4, 5.2): L.append(zug([(x, y, z) for z in np.linspace(3.2, 9.6 if x != 4 else 10.6, 20)], pr, oben=(0, 1, 0)))
    for x in (2.8, 5.2):
        pass
    for x in (3.1, 4.9): B = spitz(1.8, 1.7, 14, 9.6) + [x, 0]; L.append(zug(q(B), pr, oben=(0, 1, 0)))
    for x in (2.5, 3.4, 4.6, 5.5): B = spitz(.72, .8, 10, 9.0) + [x, 0]; L.append(zug(q(B), [(a * .6, b * .6) for a, b in pr], oben=(0, 1, 0)))
    w = np.linspace(0, 2 * pi, 49)[:-1]; L.append(zug(np.c_[4 + np.cos(w) * .78, np.full(48, y), 12.05 + np.sin(w) * .78], pr, zu_pfad=True, oben=(0, 1, 0)))
    for i in range(6): a = i * pi / 3; c = np.array([4 + cos(a) * .4, 12.05 + sin(a) * .4]); L.append(zug(np.c_[c[0] + np.cos(w[::3]) * .33, np.full(16, y), c[1] + np.sin(w[::3]) * .33], [(a * .45, b * .5) for a, b in pr], zu_pfad=True, oben=(0, 1, 0)))
    return summe(L).rauh(.008, 3, 3, 1)
@teil
def Saalwand(): return summe([wand(8, 25, [SF], 1.0, (.45, .65), (.6, 1.25), .15, 31), rueckwand(8, 25, [SF], -.55), leiste(SF.linie(-.03), .04, profil(1.7), .7, 6), masswerk(), leiste(np.array([[0, 2.6], [8, 2.6]]), .03, profil(.9), 1.1, 9), leiste(np.array([[0, 17.5], [8, 17.5]]), .03, profil(.9), 1.1, 10)])
@teil
def Saalwand_Bruch():
    """oben eingestuerzte Wand"""
    N = summe([wand(8, 25, [SF], 1.0, (.45, .65), (.6, 1.25), .15, 33), rueckwand(8, 13, [SF], -.55), leiste(SF.linie(-.03), .04, profil(1.7), .7, 6), leiste(np.array([[0, 2.6], [8, 2.6]]), .03, profil(.9), 1.1, 9)]); z = np.round(N.C[N.F[:, 0], 2] * 1e7).astype(int); u, inv = np.unique(z, return_inverse=True); c = N.V[N.F[:, 0]]; mx = np.bincount(inv, c[:, 0]) / np.bincount(inv); mz = np.bincount(inv, c[:, 2]) / np.bincount(inv)
    gr = 14.5 + 6 * np.abs(mx / 8 - .45) ** 1.2 * 2 + 1.6 * fbm(np.c_[mx, mx * 0, mz * 0], .6, 3, 5); w = (mz > gr)[inv]; N.F = N.F[~w]; N.M = N.M[~w]; return N
def glas(B, y, n=60):
    """Scheibe mit UV 0..1 ueber dem Rechteck des Bogens"""
    z = np.linspace(B.z0, B.zk + B.h - .02, n); P = np.zeros((n, 2, 3))
    for i, h in enumerate(z): b = B.breite(h) or (B.x, B.x); P[i, 0] = (b[0], y, h); P[i, 1] = (b[1], y, h)
    N = flaeche(P); q = N.V[N.F]; N.UV = np.stack([(q[..., 0] - B.x + B.w / 2) / B.w, 1 - (q[..., 2] - B.z0) / (B.zk + B.h - B.z0)], -1); return N if N.normalen()[5, 1] > 0 else N.dreh_um()
@teil
def Glas_Saal(): return glas(SF, -.5)
@teil
def Glas_Gruft(): return glas(FEN, -.55)
def hf(x, y, d=0.):  # Loch im Hauptgewoelbe
    n = float(rausch([[x * .5, y * .5, 1.]], 1, 5)[0]) * 1.6 + float(rausch([[x, y, 1.]], 1.2, 6)[0]) * .6; return np.hypot(x - 4, (y - 1.5) * .62) + n < 4.0 - d
@teil
def Gewoelbe_Saal(): return gewoelbe(8, 22, 11.4, 13, None, 7, (1.0, .62), .4, .8, .25)
@teil
def Gewoelbe_Saal_Bruch(): return gewoelbe(8, 22, 11.4, 13, hf, 8, (1.0, .62), .4, .8, .25)
@teil
def Gewoelbe_Seite(): return gewoelbe(8, 5, 4.2, 13, None, 9, (.8, .5), .35, .5, .22)
@teil
def Boden_Saal(): return boden(8, 8, (1.0, 1.9), (.9, 1.3), 5, .2, .22, .15)
@teil
def Boden_Saal_B(): return boden(8, 8, (1.0, 1.9), (.9, 1.3), 6, .2, .5, .15, .03)
TOR = Bogen(16, 5.2, 0, 5.0, 3.2); ROSE = Rund(16, 17.2, 3.9); TORT = Bogen(16, 5.2, 0, 5.0, 3.2)
@teil
def Stirn_Ein(): return summe([wand(32, 25, [TOR], 1.0, (.5, .75), (.7, 1.5), .17, 41), rueckwand(32, 25, [TOR], -.55), leiste(np.array([[0, 12.2], [32, 12.2]]), .03, profil(1.2), 1.2, 9)])
def rosette(y=-.4):
    L = []; pr = [(-.13, -.2), (.13, -.2), (.13, .1), (.04, .2), (-.04, .2), (-.13, .1)]; w = np.linspace(0, 2 * pi, 97)[:-1]; k = lambda cx, cz, r, s: zug(np.c_[cx + np.cos(w) * r, np.full(96, y), cz + np.sin(w) * r], [(a * s, b * s) for a, b in pr], zu_pfad=True, oben=(0, 1, 0)); L += [k(16, 17.2, 3.9, 2.0), k(16, 17.2, 1.15, 1.1), k(16, 17.2, .55, .7)]
    for i in range(12):
        a = i * pi / 6; c, s = cos(a), sin(a); L.append(zug([(16 + c * r, y, 17.2 + s * r) for r in np.linspace(1.15, 2.9, 8)], [(p * .8, q * .8) for p, q in pr], oben=(0, 1, 0))); a += pi / 12; L.append(k(16 + cos(a) * 3.05, 17.2 + sin(a) * 3.05, .72, .7)); L.append(k(16 + cos(a) * 3.05, 17.2 + sin(a) * 3.05, .34, .45))
    return summe(L).rauh(.01, 2, 3, 2)
@teil
def Stirn_Thron(): return summe([wand(32, 25, [TORT, ROSE], 1.0, (.5, .75), (.7, 1.5), .17, 42), rueckwand(32, 25, [TORT, ROSE], -.55), rosette(), leiste(np.array([[0, 12.2], [32, 12.2]]), .03, profil(1.2), 1.2, 9)])
@teil
def Glas_Rose():
    w = np.linspace(0, 2 * pi, 65); r = np.linspace(.01, 3.9, 8); Rr, W = np.meshgrid(r, w, indexing='ij'); N = flaeche(np.stack([16 + Rr * np.cos(W), np.full(W.shape, -.45), 17.2 + Rr * np.sin(W)], -1)); q = N.V[N.F]; N.UV = np.stack([(q[..., 0] - 16) / 7.8 + .5, .5 - (q[..., 2] - 17.2) / 7.8], -1); return N if N.normalen()[20, 1] > 0 else N.dreh_um()
ZEICHEN = [[(0, 0, 0, 1), (0, 1, .6, .7), (.6, .7, 0, .45)], [(0, 0, 0, 1), (.6, 0, .6, 1), (0, .6, .6, .35)], [(.3, 0, .3, 1), (0, .75, .3, 1), (.3, 1, .6, .75)], [(0, 0, .6, 1), (.6, 0, 0, 1)], [(0, 0, 0, 1), (0, .5, .6, 1), (0, .5, .6, 0)], [(.3, 0, .3, 1), (0, .3, .6, .7)], [(0, 0, .3, 1), (.3, 1, .6, 0), (.15, .45, .45, .45)], [(0, 1, .6, 1), (.3, 1, .3, 0), (0, .5, .6, .5)]]
def zeichen(i, h, d=.03, t=.02, m=STEIN):
    """erhabenes Schriftzeichen in der x-z-Ebene"""
    L = []
    for a, b, c, e in ZEICHEN[i % 8]: p = np.array([(a * h - .3 * h, 0, b * h), (c * h - .3 * h, 0, e * h)]); L.append(zug(p, [(-d, -.01), (d, -.01), (d * .5, t), (-d * .5, t)], oben=(0, 1, 0), m=m))
    return summe(L)
@teil
def Torrahmen():
    """Prunkrahmen um das 5 m breite, 8 m hohe Tor. Mitte x=0, Vorderseite +y"""
    B = Bogen(0, 5.0, 0, 5.0, 3.1); L = [leiste(B.linie(0, 26), .10, profil(1.5, 2.2), .6, 1), leiste(B.linie(.42, 26), .28, profil(1.5, 2.2), .65, 2), leiste(B.linie(.86, 26), .48, [(0, -.6), (.75, -.6), (.75, .0), (.68, .08), (.6, .08), (.55, .02), (.2, .02), (.15, .08), (.07, .08), (0, .0)], .8, 3), leiste(B.linie(1.55, 26), .55, profil(1.2, 2.), .7, 4)]
    K = B.linie(1.22, 60); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]
    for i, t in enumerate(np.arange(1.4, s[-1] - 1.3, .62)):
        p = [np.interp(t, s, K[:, j]) for j in (0, 1)]; q = [np.interp(t + .05, s, K[:, j]) for j in (0, 1)]; w = np.degrees(np.arctan2(q[1] - p[1], q[0] - p[0])); L.append(zeichen(i * 5 + i // 3, .36, .028, .035, GLUT if i % 1 == 0 else STEIN).schieb(0, 0, -.18).rot('y', -w).schieb(p[0], .49, p[1]))
    for v in (-1, 1):
        L.append(quader(1.9, 1.3, .9, .05, rauh=.02, seed=3).schieb(v * 3.75, .75, .45)); L.append(quader(1.7, 1.15, .2, .05, rauh=.015, seed=4).schieb(v * 3.75, .75, .98))
    # Schlussstein: gesprungener Ring
    w = np.linspace(.35, 2 * pi - .35, 40) + pi / 2; L.append(zug(np.c_[np.cos(w) * .55, np.full(40, .85), 8.75 + np.sin(w) * .55], [(-.1, -.12), (.1, -.12), (.12, .04), (.05, .12), (-.05, .12), (-.12, .04)], oben=(0, 1, 0), m=METALL)); L.append(quader(1.7, .5, 1.7, .08, rauh=.02, seed=6).schieb(0, .5, 8.75)); return summe(L)
@teil
def Torfluegel():
    """Eisenfluegel, Angel bei x=0, reicht bis x=2.5; Bogenkante"""
    B = Bogen(2.5, 5.0, 0, 5.0, 3.1); L = []
    for i in range(6):
        a, b = i * 2.5 / 6 + .008, (i + 1) * 2.5 / 6 - .008; za = max(.3, 5 + bogenhoehe(2.5 - a, 5, 3.1)); zb = 5 + bogenhoehe(2.5 - b, 5, 3.1); n = 60; z = np.linspace(.03, 1, n); 
        q = quader(b - a, .13, 1, .02, zufall=rng.random(), masch=.05).mat(METALL); t = q.V[:, 2] + .5; h = za + (zb - za) * (q.V[:, 0] / (b - a) + .5); q.V[:, 2] = .03 + t * (h - .06); q.V[:, 0] += (a + b) / 2; L.append(q)
    for z in (.5, 1.7, 2.9, 4.1, 5.2):
        r = quader(2.5, .06, .26, .015, masch=.08).mat(METALL).schieb(1.25, .09, z); r2 = r.kopie().schieb(0, -.18, 0); L += [r, r2]
        for x in np.linspace(.15, 2.35, 9):
            for v in (1, -1): k = kugel(.045, 10, METALL).skal(1, .8, 1).schieb(x, v * .12, z); k.C[:, 1] = 1; L.append(k)
    for v in (1, -1):
        w = np.linspace(pi / 2 + .25, 3 * pi / 2 - .25, 30); L.append(zug(np.c_[2.5 + np.cos(w) * 1.1, np.full(30, v * .13), 3.5 + np.sin(w) * 1.1], [(-.1, -.03), (.1, -.03), (.07, .05), (-.07, .05)], oben=(0, 1, 0), m=GOLD)); 
        for j in range(5): L.append(zeichen(j + 2, .3, .025, .03, GOLD).schieb(2.05 - .33 * j, v * .08, 2.2 + .0 * j) if v > 0 else zeichen(j + 2, .3, .025, .03, GOLD).rot('z', 180).schieb(2.05 - .33 * j, -.08, 2.2))
    return summe(L).rauh(.006, 3, 3, 1)
def kante_flach(P0, P1, y): pass
@teil
def Nebelwand():
    B = Bogen(0, 5.0, 0, 5.0, 3.1); z = np.linspace(0, 8.08, 60); P = np.zeros((60, 24, 3))
    for i, h in enumerate(z): b = B.breite(h) or (0, 0); P[i, :, 0] = np.linspace(b[0], b[1], 24); P[i, :, 2] = h
    N = flaeche(P); q = N.V[N.F]; N.UV = np.stack([q[..., 0] / 5 + .5, 1 - q[..., 2] / 8.1], -1); return N if N.normalen()[100, 1] > 0 else N.dreh_um()
@teil
def Ornament():
    """Grosses Bodenrund, Radius 6.4, mit Bronzeringen und Zeichen; der Ring ist an einer Stelle gebrochen und verschweisst"""
    r = np.random.default_rng(4); L = []; H = .05
    def sektor(r0, r1, w0, w1, h, m=STEIN):
        k = max(3, int((w1 - w0) * r1 / .12)); q = quader(1, 1, .16, .012, n=None, zufall=r.random(), masch=.1); t = np.interp(q.V[:, 0], [-.5, .5], [w0 + .008 / r1, w1 - .008 / r1]); rr = np.interp(q.V[:, 1], [-.5, .5], [r0 + .008, r1 - .008]); N = Netz(np.c_[rr * np.cos(t), rr * np.sin(t), q.V[:, 2] - .08 + h], q.F, q.C.copy(), m); N.C[:, 0] = 1 - q.C[:, 1] * .5; N.C[:, 1] = 0; return N.dreh_um().rauh(.008, 1.5, 3, int(r.integers(999)))
    for r0, r1, k in ((0.02, 1.3, 6), (1.5, 2.7, 12), (2.7, 3.9, 18), (4.25, 5.3, 24), (5.3, 6.3, 30)):
        for i in range(k): L.append(sektor(r0, r1, 2 * pi * i / k, 2 * pi * (i + 1) / k, r.uniform(.022, .034)))
    for a, b in ((1.3, 1.5), (3.9, 4.25), (6.3, 6.45)): p = [(a + .01, -.05), (a + .01, .03), (a + .03, .04), (b - .03, .04), (b - .01, .03), (b - .01, -.05)]; L.append(drehteil(p, 160, m=METALL))
    for i in range(36):
        if i in (8, 9): continue
        z = zeichen(i * 3 + i // 4, .5, .035, .012, GOLD).rot('x', -90); z.V[:, 2] = np.abs(z.V[:, 2]); z.V -= z.V.mean(0) * [1, 1, 0]; L.append(z.schieb(0, 4.8, .034).rot('z', i * 10))
    # Schweissnaht quer durch den Ring
    t = np.linspace(0, 1, 60); w = pi / 2 + 1.5 + .05 * np.sin(t * 19) + .03 * np.sin(t * 47); rr = 1.2 + t * 5.2; L.append(rohr(np.c_[rr * np.cos(w), rr * np.sin(w), np.full(60, .035)], .055, 8, GLUT, skal=1 + .35 * np.sin(t * 120))); return summe(L)
@teil
def Thron():
    L = [quader(5.6, 3.6, .3, .05, rauh=.03, seed=1).schieb(0, 0, .15), quader(4.6, 2.9, .3, .05, rauh=.03, seed=2).schieb(0, -.2, .45), quader(3.6, 2.2, .3, .05, rauh=.03, seed=3).schieb(0, -.4, .75)]
    L += [quader(1.9, 1.3, .75, .06, rauh=.03, seed=4).schieb(0, -.5, 1.25), quader(2.3, .45, 2.2, .06, rauh=.04, seed=5).schieb(0, -1.05, 2.6)]
    for v in (-1, 1): L += [quader(.36, 1.4, .55, .05, rauh=.03, seed=6).schieb(v * 1.05, -.45, 1.85), quader(.42, .42, 3.4 if v < 0 else 1.9, .06, rauh=.04, seed=7).schieb(v * 1.2, -1.05, 3.2 if v < 0 else 2.4), kugel(.3, 16).schieb(v * 1.05, .2, 2.2).rauh(.04, 4, 3, 1)]
    B = Bogen(0, 2.0, 3.6, 3.7, 1.7); q = leiste(B.linie()[8:32], -.9, profil(1.0, 1.6), .5, 1); L.append(q); L.append(quader(1.3, .4, 1.1, .08, rauh=.08, seed=9, f=3).rot('y', 22).schieb(-.35, -1.05, 4.0))
    for i, (x, y, w, s) in enumerate(((1.9, .9, 30, .9), (2.4, .1, 75, .7), (1.5, 1.4, -20, .5), (-2.1, 1.1, 12, .55))): L.append(quader(s, s * .6, s * .5, .06, rauh=.05, seed=20 + i, f=3).rot('x', 14 * i).rot('z', w).schieb(x, y, .3 + s * .25))
    w = np.linspace(.4, 2 * pi - .3, 30); L.append(zug(np.c_[np.cos(w) * .55, np.full(30, -.8), 2.9 + np.sin(w) * .55], [(-.07, -.05), (.07, -.05), (.05, .06), (-.05, .06)], oben=(0, 1, 0), m=GOLD)); return summe(L)
@teil
def Altar():
    a = quader(1.5, 1.1, 1.0, .05, rauh=.03, seed=1).rot('y', 4).schieb(-.9, 0, .5); b = quader(1.3, 1.1, 1.0, .06, rauh=.05, seed=2).rot('y', -17).schieb(.85, .1, .42); p = quader(1.7, 1.4, .18, .04, rauh=.02, seed=3).rot('y', 5).schieb(-.95, 0, 1.1); q = quader(1.5, 1.4, .18, .04, rauh=.03, seed=4).rot('y', -30).rot('z', 8).schieb(1.0, .1, .95); L = [a, b, p, q]
    for i in range(3): L.append(zeichen(i + 1, .5, .035, .03).schieb(-1.35 + i * .45, .56, .25))
    for i in range(9): s = rng.uniform(.12, .35); L.append(quader(s, s * .8, s * .6, .03, rauh=.04, seed=i + 9, f=4).rot('z', rng.uniform(0, 180)).schieb(rng.uniform(-.3, 1.9), rng.uniform(.6, 1.2) * (1 if i % 2 else -1), s * .3))
    return summe(L)
@teil
def Grabplatte():
    L = [quader(1.1, 2.3, .26, .05, rauh=.015, seed=3).schieb(0, 0, .11), quader(.86, 2.05, .06, .02, rauh=.008, seed=4).schieb(0, 0, .25)]; f = lambda P: vereine(vereine(ellipsoid(P, (0, .72, .27), (.12, .15, .10)), ellipsoid(P, (0, .28, .25), (.24, .34, .10)), .08), vereine(ellipsoid(P, (0, -.35, .24), (.20, .55, .08)), vereine(kapsel(P, (-.2, .4, .3), (0, .1, .35), .05), kapsel(P, (.2, .4, .3), (0, .1, .35), .05), .03), .06), .05); L.append(huelle(f, (-.4, -1, .15), (.4, .95, .45), 90).rauh(.006, 6, 3, 2)); L.append(zug([(0, y, .37) for y in np.linspace(.35, -.75, 12)], [(-.03, -.02), (.03, -.02), (0, .02)], oben=(0, 0, 1))); return summe(L)
@teil
def Sarkophag():
    L = [quader(1.2, 2.5, .22, .04, rauh=.015, seed=1).schieb(0, 0, .11), quader(1.0, 2.25, .75, .05, rauh=.015, seed=2).schieb(0, 0, .58), quader(1.18, 2.45, .2, .05, rauh=.02, seed=3).rot('z', 9).schieb(.12, .1, 1.05)]
    for i in range(4):
        for v in (-1, 1): B = Bogen(0, .38, .32, .62, .2); L.append(leiste(B.linie(0, 8), 0, profil(.16), .3, i).rot('z', -90 * v).schieb(v * .5, -.8 + i * .53, 0))
    return summe(L)
def brocken(s, seed, k=5):
    N = quader(s, s * .8, s * .7, s * .06, masch=max(.03, s / 16), seed=seed); r = np.random.default_rng(seed)
    for i in range(k):
        n = r.normal(size=3); n /= np.linalg.norm(n); d = s * r.uniform(.24, .4); t = N.V @ n - d + fbm(N.V, 5 / s, 3, seed + i) * s * .035; m = t > 0; N.V[m] -= n * t[m][:, None]; N.C[m, 1] = 0; N.C[m, 2] = min(1, N.C[0, 2] + .25)
    return N.rauh(s * .025, 3 / s, 4, seed)
def _tr(i, s): TEILE[f'Truemmer_{i}'] = lambda: brocken(s, 60 + i)
for _i, _s in enumerate((1.4, .9, .6, .4, .25)): _tr(_i + 1, _s)
@teil
def Schutt():
    r = np.random.default_rng(8); L = []
    for i in range(85):
        a = r.uniform(0, 2 * pi); d = abs(r.normal()) * .8; s = .09 + .55 * r.random() ** 2.6 * max(.35, 1.2 - d * .5); h = max(0, .62 - d * .42); b = brocken(s, 100 + i, 4); b.rot('x', r.uniform(0, 360)).rot('z', r.uniform(0, 360)); L.append(b.schieb(cos(a) * d * 1.2, sin(a) * d, h * r.uniform(.3, 1) + s * .2))
    g = kugel(1, 60).skal(1.5, 1.2, .26).rauh(.16, 3.5, 5, 3); return summe(L + [g])
KERZEN = {}
def kerze(r, h, seed):
    p = [(.001, h * .97), (r * .5, h * .955), (r * .82, h * .985), (r * .95, h), (r * 1.0, h * .985), (r * .98, h * .9)] + [(r * (1 + .05 * k), h * (.9 - .85 * k)) for k in np.linspace(.1, 1, 9)] + [(r * 1.35, 0.0)]; N = drehteil(p[::-1], 20, m=WACHS); w = np.arctan2(N.V[:, 1], N.V[:, 0]); t = N.V[:, 2] / h; tropf = np.maximum(0, rausch(np.c_[np.cos(w) * 2.2, np.sin(w) * 2.2, t * .8], 1.3, seed)) ** 1.5 * r * .7 * glatt(1, .9, t); N.V[:, 0] += np.cos(w) * tropf; N.V[:, 1] += np.sin(w) * tropf; N.C[:, 0] = .6 + .4 * t; N.C[:, 1] = glatt(.6, 1, t); return summe([N, rohr([(0, 0, h * .95), (.002, 0, h + .012), (.006, 0, h + .022)], .0022, 5, HOLZ)])
def kerzen(name, k, streu, seed):
    r = np.random.default_rng(seed); L = []; pos = []
    while len(pos) < k:
        a = r.uniform(0, 2 * pi); d = streu * r.random() ** .6; p = (cos(a) * d, sin(a) * d); rr = r.uniform(.018, .045)
        if all(np.hypot(p[0] - q[0], p[1] - q[1]) > rr + q[3] + .004 for q in pos): h = r.uniform(.05, .3) * (1.15 - d / streu * .5); pos.append((p[0], p[1], h, rr)); L.append(kerze(rr, h, int(r.integers(999))).rot('x', r.normal() * 1.5).schieb(p[0], p[1], 0))
    P = kugel(1, 30, WACHS).skal(streu * 1.15, streu * 1.1, .022); P.V *= 1; P.rauh(.02, 9, 3, seed); L.append(P); KERZEN[name] = [[round(x, 4) for x in (q[0], q[1], q[2] + .02)] for q in pos]; json.dump(KERZEN[name], open(Z + name + '.json', 'w')); return summe(L)
@teil
def Kerzen_A(): return kerzen('Kerzen_A', 14, .26, 3)
@teil
def Kerzen_B(): return kerzen('Kerzen_B', 6, .15, 4)
def schale(r, h, m=METALL):
    p = [(.02, 0), (r * .3, .0), (r * .55, h * .12), (r * .85, h * .5), (r, h), (r * 1.06, h * 1.02), (r * 1.06, h * 1.1), (r * .97, h * 1.1), (r * .8, h * .62), (r * .5, h * .32), (.02, h * .28)]; return drehteil(p, 40, m=m)
def kohle(r, z, n=40, seed=1):
    q = np.random.default_rng(seed); L = []
    for i in range(n): a = q.uniform(0, 2 * pi); d = r * q.random() ** .5; s = q.uniform(.05, .11) * r / .4; L.append(brocken(s, i, 3).rot('x', q.uniform(0, 360)).schieb(cos(a) * d, sin(a) * d, z + (1 - d / r) * r * .25).mat(GLUT))
    return summe(L)
@teil
def Feuerschale():
    """Steinpfeiler mit Eisenschale, Feuer bei z=1.75"""
    L = [quader(.9, .9, .2, .04, rauh=.012, seed=1).schieb(0, 0, .1), quader(.72, .72, .14, .04, rauh=.01, seed=2).schieb(0, 0, .26), quader(.5, .5, .85, .04, rauh=.012, seed=3).schieb(0, 0, .74), quader(.72, .72, .13, .04, rauh=.01, seed=4).schieb(0, 0, 1.2), schale(.5, .34).schieb(0, 0, 1.26), kohle(.4, 1.5)]
    for i in range(4): L.append(zeichen(i + 1, .42, .03, .02).schieb(0, .25, .52).rot('z', i * 90))
    for i in range(8): a = i * pi / 4; L.append(rohr([(cos(a) * .5, sin(a) * .5, 1.58), (cos(a) * .58, sin(a) * .58, 1.68), (cos(a) * .55, sin(a) * .55, 1.8), (cos(a) * .5, sin(a) * .5, 1.88)], .022, 8, METALL, skal=[1, 1, .8, .1]))
    return summe(L)
@teil
def Wandfackel():
    """an der Wand (y=0), Korb bei y=.42 z=0"""
    L = [quader(.16, .04, .5, .015, masch=.04).mat(METALL).schieb(0, .02, -.25)]; t = np.linspace(0, 1, 14); L.append(rohr(np.c_[t * 0, .03 + .39 * t, -.42 + .32 * t - .16 * np.sin(t * pi)], .02, 8, METALL)); L.append(rohr([(0, .04, -.1), (0, .2, -.14), (0, .42, -.12)], .012, 8, METALL)); L.append(schale(.13, .1).schieb(0, .42, -.12))
    for i in range(8): a = i * pi / 4; L.append(rohr([(cos(a) * .12, .42 + sin(a) * .12, -.03), (cos(a) * .15, .42 + sin(a) * .15, .06), (cos(a) * .14, .42 + sin(a) * .14, .16), (cos(a) * .17, .42 + sin(a) * .17, .22)], .008, 6, METALL, skal=[1, 1, 1, .2]))
    w = np.linspace(0, 2 * pi, 33)[:-1]; L.append(zug(np.c_[np.cos(w) * .148, .42 + np.sin(w) * .148, np.full(32, .1)], [(-.006, -.014), (.006, -.014), (.006, .014), (-.006, .014)], zu_pfad=True).mat(METALL)); L.append(kohle(.1, -.03, 16).schieb(0, .42, 0)); 
    for x, z in ((0, -.06), (0, -.44)): L.append(kugel(.018, 8, METALL).schieb(0, .045, z))
    return summe(L)
@teil
def Kette():
    L = []; w = np.linspace(0, 2 * pi, 21)[:-1]
    for i in range(30): N = zug(np.c_[np.cos(w) * .032, np.zeros(20), np.sin(w) * .06], kreis(.0115, 7), zu_pfad=True, oben=(0, 1, 0), m=METALL); L.append(N.rot('z', 90 * (i % 2) + rng.uniform(-14, 14)).schieb(0, 0, -.05 - i * .097))
    return summe(L)
@teil
def Banner():
    """haengt von z=0 bis -4.2, 1.5 breit, unten zerrissen. UV 0..1"""
    r = np.random.default_rng(6); nu, nv = 60, 150; u = np.linspace(-.75, .75, nu); v = np.linspace(0, 1, nv); U, V = np.meshgrid(u, v, indexing='ij'); unt = 4.2 - 1.1 * np.abs(rausch(np.c_[u * 3, u * 0, u * 0], 1, 2)) - .7 * np.abs(rausch(np.c_[u * 11, u * 0, u * 0], 1, 3)) - .4 * np.abs(u) ; X = U * (1 - .06 * np.sin(V * 3)); Yy = .05 * np.sin(U * 9 + V * 2) * (.3 + V) + .06 * np.sin(U * 4 + 1) * V; P = np.stack([X, Yy, -V * unt[:, None]], -1); N = flaeche(P, M=STOFF); q = np.stack([U / 1.5 + .5, V * unt[:, None] / 4.2], -1).reshape(-1, 2); N.UV = q[N.F]
    c = P.reshape(-1, 3)[N.F].mean(1); l = rausch(np.c_[c[:, 0], c[:, 0] * 0, c[:, 2] * .55], 2.6, 9) + .5 * rausch(np.c_[c[:, 0], c[:, 0] * 0, c[:, 2]], 9, 4) > .72 + (1 + c[:, 2] / 4.2) * .5; N.F = N.F[~l]; N.M = N.M[~l]; N.UV = N.UV[~l]; N.C[:, 0] = 1; N.C[:, 1] = V.ravel(); S = rohr([(-.9, 0, .03), (0, 0, .03), (.9, 0, .03)], .028, 10, METALL); K = [kugel(.05, 12, METALL).schieb(x, 0, .03) for x in (-.92, .92)]; return summe([N, S] + K)
@teil
def Schaedel():
    def f(P):
        a = ellipsoid(P, (0, -.015, .105), (.072, .092, .075)); b = ellipsoid(P, (0, .055, .055), (.05, .045, .055)); d = vereine(a, b, .03); k = vereine(kapsel(P, (-.045, .04, .012), (0, .085, .005), .014), kapsel(P, (.045, .04, .012), (0, .085, .005), .014), .01); k = vereine(k, vereine(kapsel(P, (-.046, .035, .01), (-.058, -.005, .05), .011), kapsel(P, (.046, .035, .01), (.058, -.005, .05), .011)), .01); d = vereine(d, k, .008); d = vereine(d, vereine(kapsel(P, (-.052, .05, .068), (-.066, -.01, .065), .008), kapsel(P, (.052, .05, .068), (.066, -.01, .065), .008)), .01)
        for v in (-1, 1): d = np.maximum(d, -ellipsoid(P, (v * .028, .098, .082), (.021, .035, .019)) )
        d = np.maximum(d, -ellipsoid(P, (0, .102, .052), (.011, .022, .018))); return np.maximum(d, -ellipsoid(P, (0, .055, .022), (.034, .05, .009)))
    N = huelle(f, (-.09, -.12, -.02), (.09, .12, .19), 90); N.rauh(.0018, 40, 3, 2); L = [N.mat(KNOCHEN)]
    for i in range(10): a = -.9 + i * .2; L.append(quader(.009, .008, .014, .003, n=3).mat(KNOCHEN).schieb(sin(a) * .034, .045 + cos(a) * .052, .033)); 
    return summe(L)
def knochen(l, r=.011): t = np.linspace(0, 1, 16); return rohr(np.c_[t * l, .012 * np.sin(t * pi), t * 0], r, 10, KNOCHEN, skal=1 + 1.1 * np.exp(-(t / .08) ** 2) + 1.1 * np.exp(-((1 - t) / .08) ** 2))
@teil
def Gerippe():
    """an die Wand gelehntes Skelett: Ruecken bei y=0, sitzt, Beine nach +y"""
    L = [TEILE['Schaedel']().rot('x', -28).rot('z', 18).schieb(.03, .16, .60)]
    for i in range(14): L.append(quader(.032, .03, .022, .008, n=3).mat(KNOCHEN).schieb(.002 * i, .10 + .05 * sin(i * .28), .10 + i * .036))
    for i in range(8):
        for v in (-1, 1): t = np.linspace(0, 1, 16); w = t * pi * .86; rr = .075 + .05 * sin((i + 1) / 9 * pi); L.append(rohr(np.c_[v * np.sin(w) * rr * 1.25, .12 + (1 - np.cos(w)) * rr * .95, .27 + i * .036 - t * .05], .0065, 7, KNOCHEN))
    L.append(huelle(lambda P: np.maximum(vereine(ellipsoid(P, (-.07, .1, .09), (.07, .045, .08)), ellipsoid(P, (.07, .1, .09), (.07, .045, .08)), .04), -ellipsoid(P, (0, .13, .09), (.06, .06, .05))), (-.17, 0, -.02), (.17, .2, .2), 50).mat(KNOCHEN))
    for v in (-1, 1): L += [knochen(.42, .015).rot('y', -24 if v > 0 else -8).rot('z', 90 - v * 16).schieb(v * .09, .14, .06), knochen(.36, .012).rot('y', 25 if v > 0 else 2).rot('z', 90 - v * 22).schieb(v * (.09 + .11), .53, .22 if v > 0 else .11), knochen(.29, .010).rot('y', 62).rot('z', 90 - v * 60).schieb(v * .15, .13, .53), knochen(.24, .009).rot('y', 16).rot('z', 90 + v * 30).schieb(v * .27, .22, .26)]
    for i in range(14): L.append(knochen(.045, .005).rot('z', rng.uniform(0, 360)).schieb(rng.uniform(-.35, .35), rng.uniform(.4, .95), .012))
    return summe(L)
@teil
def Knochenhaufen():
    L = []; r = np.random.default_rng(9)
    for i in range(38): L.append(knochen(r.uniform(.18, .42), r.uniform(.008, .015)).rot('y', r.normal() * 14).rot('z', r.uniform(0, 360)).schieb(r.normal() * .28, r.normal() * .22, .02 + r.random() * .12))
    for i in range(5): L.append(TEILE['Schaedel']().rot('x', r.uniform(-40, 40)).rot('z', r.uniform(0, 360)).schieb(r.normal() * .25, r.normal() * .2, .06 + .06 * (i % 3)))
    return summe(L)
@teil
def Spinnweb():
    """in einer Ecke: Raster aus Faeden"""
    L = []; w = np.linspace(0, pi / 2, 9); e = [(cos(a) * (1 + .15 * rng.random()), sin(a) * (1 + .15 * rng.random())) for a in w]
    for x, z in e: L.append(rohr([(0, 0, 0), (x * .5, .012, z * .5 - .02), (x, 0, z)], .0011, 3, STOFF, kappen=False))
    for k in np.linspace(.12, .95, 13):
        for (a, b), (c, d) in zip(e[:-1], e[1:]):
            if rng.random() < .12: continue
            L.append(rohr([(a * k, .005, b * k), ((a + c) * k * .47, .012, (b + d) * k * .47 - .008), (c * k, .005, d * k)], .0008, 3, STOFF, kappen=False))
    return summe(L)
def kutte(P, arm=True):
    """Verhuellte Trauernde mit gesenktem Schwert"""
    x, y, z = P.T; w = np.arctan2(y, x); falt = np.sin(w * 13 + 2.2 * np.sin(z * 2.1) + rausch(P, 1.2, 3) * 2) * .5 + .5; t = np.clip(z / 2.35, 0, 1); rad = .46 - .20 * glatt(0, .45, t) + .08 * np.exp(-((t - .74) / .10) ** 2) - .15 * glatt(.78, .92, t); ry = rad * (.82 - .1 * t); k = np.sqrt((x / rad) ** 2 + ((y - .05 * t) / ry) ** 2); d = (k - 1) * ry + falt * .035 * (1 - glatt(.6, .85, t)) * (1.2 - t); d = np.maximum(d, np.maximum(-z, z - 2.02))
    kopf = vereine(ellipsoid(P, (0, .10, 2.16), (.155, .18, .23)), kapsel(P, (0, .0, 1.95), (0, .09, 2.2), .15), .1); kopf = np.maximum(kopf, -ellipsoid(P, (0, .27, 2.12), (.092, .12, .15))); d = vereine(d, kopf, .09)
    for v in (-1, 1): a = vereine(kapsel(P, (v * .30, .03, 1.78), (v * .33, .20, 1.38), .12, .125), kapsel(P, (v * .33, .20, 1.38), (v * .06, .42, 1.32), .125, .10), .06); d = vereine(d, a + falt * .012, .07)
    return d
@teil
def Statue_Trauernde():
    N = huelle(kutte, (-.62, -.55, -.03), (.62, .66, 2.5), 170); N.rauh(.008, 9, 4, 3); h = huelle(lambda P: vereine(ellipsoid(P, (-.045, .47, 1.33), (.05, .07, .09)), ellipsoid(P, (.045, .48, 1.30), (.05, .07, .09)), .02), (-.13, .36, 1.15), (.13, .6, 1.48), 40); L = [N, h, quader(1.15, 1.15, .28, .05, rauh=.015, seed=1).schieb(0, 0, -.14), quader(1.4, 1.4, .22, .05, rauh=.015, seed=2).schieb(0, 0, -.38)]
    L.append(zug([(0, .52, z) for z in np.linspace(.03, 1.25, 14)], [(-.045, 0), (0, -.012), (.045, 0), (0, .012)], oben=(0, 1, 0), skal=np.r_[.15, np.linspace(.75, 1, 13)])); L.append(rohr([(0, .52, 1.25), (0, .52, 1.55)], .02, 10)); L.append(zug([(x, .52, 1.25) for x in np.linspace(-.18, .18, 8)], kreis(.022, 8), oben=(0, 0, 1))); L.append(kugel(.04, 12).schieb(0, .52, 1.58)); N = summe(L); N.V[:, 2] += .49; return N
@teil
def Statue_Bruch():
    N = TEILE['Statue_Trauernde'](); c = N.V[N.F[:, 0]]; w = c[:, 2] > 1.55 + c[:, 0] * .5 + .12 * rausch(c, 3, 2); N.F = N.F[~w]; N.M = N.M[~w]; return summe([N, quader(.5, .42, .25, .1, rauh=.07, seed=2, f=5, masch=.03).schieb(0, .04, 1.42)])
@teil
def Aschealtar():
    """Rastpunkt: niedriger Steinkranz mit gluehender Naht, darin Asche und Glut"""
    L = []; 
    for i in range(9): a = i * 2 * pi / 9; q = quader(.46, .3, .3, .04, zufall=rng.random(), rauh=.018, seed=i, f=3, masch=.04); L.append(q.schieb(0, -.72, .13).rot('z', 40 * i)); L.append(zeichen(i, .17, .012, .012, GLUT).rot('z', 180).schieb(0, -.87, .06).rot('z', 40 * i))
    A = kugel(1, 40).skal(.62, .62, .13).rauh(.03, 5, 4, 1).schieb(0, 0, .06); A.C[:, 2] = 0; L += [A, kohle(.33, .16, 46, 3)]
    # verschweisster, halb versunkener Ring als Zeichen
    w = np.linspace(-.35, pi + .35, 40); L.append(zug(np.c_[np.cos(w) * .42, np.zeros(40), .18 + np.sin(w) * .42], [(-.035, -.045), (.035, -.045), (.05, 0), (.035, .045), (-.035, .045), (-.05, 0)], oben=(0, 1, 0), m=METALL)); 
    for a in (.8, 1.9, 2.6): L.append(rohr([(cos(a) * r, y, .18 + sin(a) * r) for r, y in ((.37, .03), (.42, .055), (.475, .03))], .014, 7, GLUT)); L.append(rohr([(cos(a) * r, y, .18 + sin(a) * r) for r, y in ((.37, -.03), (.42, -.055), (.475, -.03))], .014, 7, GLUT))
    return summe(L)

# ---------- Draussen ----------
@teil
def Fels():
    N = quader(14, 9, 16, 1.5, masch=.28, seed=4); w = rausch(N.V, .16, 1) * 2.4; N.V += N.normalen() * (w + .8 * np.abs(rausch(N.V * [1, 1, .25], .7, 2)) * 2 + fbm(N.V, 1.1, 4, 3) * .5)[:, None]; s = np.floor(N.V[:, 2] / 1.7 + rausch(N.V, .2, 4)); N.V += N.normalen() * ((s % 2) * .35)[:, None]; N.V[:, :2] *= (1.15 - .035 * (N.V[:, 2:3] + 8) / 2); N.V[:, 2] += 7; return N
@teil
def Ruinenbogen():
    B = Bogen(4, 5.2, 0, 7, 4); N = wand(8, 14, [B], 1.4, (.5, .8), (.7, 1.5), .2, 77); N.V[:, 1] += .7; N = summe([N, rueckwand(8, 12.5, [B], 0)]); z = np.round(N.C[N.F[:, 0], 2] * 1e7).astype(int); u, inv = np.unique(z, return_inverse=True); c = N.V[N.F[:, 0]]; mx = np.bincount(inv, c[:, 0]) / np.bincount(inv); mz = np.bincount(inv, c[:, 2]) / np.bincount(inv); w = (mz > 12.7 + 1.2 * fbm(np.c_[mx, mx * 0, mx * 0], .5, 2, 3))[inv]; N.F = N.F[~w]; N.M = N.M[~w]; L = [N]
    for s in (0, 1): b = leiste(B.linie(-.03), .7, profil(1.5), .7, 5); L.append(b.rot('z', 180, (4, 0, 0)) if s else b)
    return summe(L)
@teil
def Flasche():
    """Glasflasche mit gluehendem Inhalt, 24 cm hoch, Griffmitte im Ursprung"""
    g = drehteil([(.001, -.10), (.040, -.10), (.052, -.085), (.056, -.05), (.052, -.01), (.034, .03), (.019, .05), (.017, .085), (.022, .09), (.022, .10), (.001, .10)], 28, m=GLUT); k = drehteil([(.001, .10), (.015, .10), (.017, .125), (.001, .128)], 16, m=HOLZ); r = [drehteil([(a, z - .005), (a + .006, z - .004), (a + .006, z + .004), (a, z + .005)], 28, m=GOLD) for a, z in ((.053, -.05), (.018, .06), (.039, -.10))]; s = [rohr([(np.cos(w) * .040, np.sin(w) * .040, -.10), (np.cos(w) * .058, np.sin(w) * .058, -.05), (np.cos(w) * .036, np.sin(w) * .036, .03), (np.cos(w) * .021, np.sin(w) * .021, .06)], .0028, 6, GOLD) for w in np.arange(4) * pi / 2]; return summe([g, k] + r + s)
@teil
def Riesenring():
    """Der zerbrochene, verschweisste Ring am Horizont. Radius 60"""
    L = []; naht = [.55, 1.5, 2.35, 3.6, 4.5]; luecke = (5.15, 5.75); 
    kan = [luecke[1] - 2 * pi] + naht + [luecke[0]]
    for a, b in zip(kan[:-1], kan[1:]): w = np.linspace(a + .012, b - .012, int((b - a) * 60)); N = zug(np.c_[np.cos(w) * 60, np.zeros(len(w)), np.sin(w) * 60], [(-3, -2.6), (3, -2.6), (3.8, -1), (3.8, 1), (3, 2.6), (-3, 2.6), (-3.8, 1), (-3.8, -1)], oben=(0, 1, 0), m=METALL); N.V += np.random.default_rng(int(a * 9 + 99)).normal(size=3) * [.8, .5, .8]; L.append(N.rauh(.9, .12, 4, 3))
    for a in naht: p = [(cos(a) * r, y, sin(a) * r) for r, y in ((55.9, 0), (57, 2.9), (60, 3.3), (63, 2.9), (64.1, 0), (63, -2.9), (60, -3.3), (57, -2.9))]; t = np.linspace(0, 8, 65)[:-1]; q = np.array([[np.interp(k, range(9), [*[x[j] for x in p], p[0][j]]) for j in range(3)] for k in t]); L.append(zug(q, kreis(1.0, 8), zu_pfad=True, oben=(sin(a), 0, -cos(a)), skal=1 + .3 * np.sin(t * 9)).mat(GLUT))
    return summe(L)
@teil
def Gelaende():
    n = 160; g = np.linspace(-90, 90, n); X, Y = np.meshgrid(np.linspace(0, 180, n), g, indexing='ij'); q = np.c_[X.ravel(), Y.ravel(), 0 * X.ravel()]; h = fbm(q, .035, 5, 2) * 7 * glatt(4, 40, q[:, 0]) - glatt(6, 60, q[:, 0]) * 6 + np.abs(q[:, 1]) ** 1.5 * .012 * glatt(6, 40, q[:, 0]) + fbm(q, .3, 3, 5) * .35 * glatt(2, 10, q[:, 0]); N = flaeche(np.stack([X, Y, h.reshape(n, n)], -1)); return N if N.normalen()[5, 2] > 0 else N.dreh_um()
@teil
def Grasbueschel():
    r = np.random.default_rng(3); L = []
    for i in range(26): h = r.uniform(.12, .42); a = r.uniform(0, 2 * pi); b = r.uniform(.05, .45); t = np.linspace(0, 1, 5); k = np.c_[b * h * t ** 2, t * 0, h * (t - .25 * b * t ** 2)]; w = .007 * (1 - t ** 1.6) + .0008; P = np.stack([k - np.c_[t * 0, w, t * 0], k + np.c_[t * 0, w, t * 0]], 1); N = flaeche(P, M=STOFF); N.C[:, 0] = np.repeat(t, 2); N.C[:, 2] = r.random(); U = N.kopie().dreh_um(); L.append(summe([N, U]).rot('z', np.degrees(a)).schieb(r.normal() * .1, r.normal() * .1, 0))
    return summe(L)
@teil
def Baum():
    """kahler, verdrehter Baum"""
    r = np.random.default_rng(12); L = []
    def ast(p, d, l, rad, t):
        k = 9; P = [np.array(p, float)]; d = np.array(d, float)
        for i in range(k): d = d + r.normal(size=3) * .22 + [0, 0, .05]; d /= np.linalg.norm(d); P.append(P[-1] + d * l / k)
        L.append(rohr(P, rad, 9 if t < 2 else 5, HOLZ, skal=np.linspace(1, .45, k + 1), kappen=t > 0))
        if t < 4:
            for i in range(3 if t < 3 else 2): j = r.integers(4, k + 1); q = d + r.normal(size=3) * .75; q /= np.linalg.norm(q); ast(P[j], q, l * r.uniform(.5, .75), rad * (1 - .055 * j) * r.uniform(.45, .65), t + 1)
    ast((0, 0, -.2), (.1, 0, 1), 3.4, .24, 0); return summe(L).rauh(.02, 5, 3, 1)
if __name__ == '__main__':
    import bpy, time; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in TEILE.items():
        if nur and n not in nur: continue
        try:
            t = time.time(); N = f(); 
            if n == 'Riesenring' or n == 'Fels' or n == 'Gelaende': N.UV = kasten_uv(N, .08 if n != 'Gelaende' else .25)
            o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), len(N.F), N.V.min(0).round(2), N.V.max(0).round(2), round(time.time() - t, 1), flush=True)
            bpy.data.objects.remove(o)
        except Exception as e:
            import traceback; print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-3:], flush=True)
