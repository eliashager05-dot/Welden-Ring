"""Bauteile fuer den Ringhort (Hub), den Vorderhof und die verlorene Hand. blender -b -P ringhort.py -- [namen]
Alle Hub_-Teile stehen schon an ihrem Platz: Ursprung = Hallenmitte, Meter, +x = Richtung Nische. WRWelt dreht sie nur noch."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *; import architektur as A
from architektur import STEIN, METALL, GOLD, GLUT, WACHS, KNOCHEN, STOFF, HOLZ, MATS, quader, profil
Z = A.Z; TEILE = {}
def teil(f): TEILE[f.__name__] = f; return f
# ---------- Masse, gleich in WRWelt.cpp ----------
RB, RS, RT, RW_ = 7., 13., 19., 24.   # Becken, Ende der Stufen, Treppenwange, Aussenwand
TIEF, HOCH = 1.5, 6.                  # Beckentiefe, Hoehe der Empore
W0, W1 = 25., 100.                    # Treppe: oben bei 25 Grad, unten bei 100 Grad
BX, BH, BB = 9.9, 3., 1.25            # Bruecke: Lage in x, Hoehe, halbe Breite
NB, NZ, NS = 8.4, 2.3, 2.9            # Nische: Breite, Kaempfer, Stich

def bogenab(u, z, w, zk, h):
    """Abstand zum Spitzbogen: negativ innen"""
    a = w / 2; r = (a * a + h * h) / (2 * a); c = r - a; return np.where(z <= zk, np.abs(u) - a, np.hypot(np.abs(u) + c, np.maximum(z - zk, 0)) - r)
def rahmen(d, k=1.):
    """Profil eines Bogenrahmens ueber dem Abstand d zur Oeffnung"""
    return np.interp(d / k, [-.10, -.04, 0, .05, .09, .13, .16, .20, .24, .30, .33, .38, .42, .46], [-.22, -.20, -.02, .02, .10, .10, .03, .03, .12, .15, .12, .04, .02, 0]) * k
def ringmuster(u, z, k=1.):
    """Flachrelief: ineinandergreifende, gebrochene Ringe mit Rauten"""
    r = 0
    for vu, vz in ((0, 0), (.5, .5)):
        a = (u / k + vu) % 1 - .5; b = (z / (k * 1.25) + vz) % 1 - .5; d = np.hypot(a, b * 1.25); w = np.arctan2(b, a); br = np.abs(np.abs(w) - 1.1) > .16
        r = np.maximum(r, (glatt(.05, .02, np.abs(d - .44)) + .8 * glatt(.035, .012, np.abs(d - .30))) * br); r = np.maximum(r, glatt(.13, .09, np.abs(a) + np.abs(b)) * .9)
        r = np.maximum(r, glatt(.03, .01, np.minimum(np.abs(a), np.abs(b))) * (d < .27) * (d > .12) * .7)
    return r
def feld(us, zs, zu, f, m):
    """Hoehenfeld ueber (u,z). zu(U,Z,D) -> Punkte, f -> Tiefe zum Betrachter, m -> Material der Flaechen (oder -1 = Loch)"""
    U, V = np.meshgrid(us, zs, indexing='ij'); D = f(U, V); N = flaeche(zu(U, V, D)); q = N.F; c = lambda X: X.ravel()[q].mean(1); mm = m(c(U), c(V)); N.M = mm.astype(int); ok = mm >= 0; N.F = N.F[ok]; N.M = N.M[ok]
    g = np.abs(np.gradient(D, axis=0)) + np.abs(np.gradient(D, axis=1)); N.C[:, 0] = np.clip(1 + (D.ravel() - 0) * 2.2, .25, 1); N.C[:, 1] = np.clip(g.ravel() * 12, 0, 1) * (D.ravel() > -.05); N.C[:, 2] = .5 + .5 * rausch(np.c_[U.ravel(), V.ravel(), U.ravel() * 0], .5, 3); return N
def innen(N, mitte=True):
    """dreht die Flaechen zur Achse der Halle"""
    q = N.V[N.F[:, :3]]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); s = (n[:, :2] * q.mean(1)[:, :2]).sum(1).sum(); return N.dreh_um() if (s > 0) == mitte else N
def pol(r, w, z): return np.stack([r * np.cos(w), r * np.sin(w), z], -1)
def sektor(r0, r1, w0, w1, z0, z1, m=STEIN, masch=.16, zuf=.5, rauh=.012, seed=0, fase=.03):
    """Steinblock in Polarkoordinaten (Grad)"""
    b = np.radians(w1 - w0) * (r0 + r1) / 2; q = quader(b, r1 - r0, z1 - z0, fase, zufall=zuf, masch=masch); w = np.radians((w0 + w1) / 2) - q.V[:, 0] / ((r0 + r1) / 2); r = (r0 + r1) / 2 + q.V[:, 1]
    N = Netz(np.c_[r * np.cos(w), r * np.sin(w), q.V[:, 2] + (z0 + z1) / 2], q.F, q.C, m); return N.rauh(rauh, 1.6, 3, seed)

# ---------- Halle ----------
@teil
def Hub_Wand():
    """Ein Feld von 15 Grad: Blendbogen, Gesims, Fensterreihe, Kuppelrippe. 24 davon ergeben die Halle"""
    t = np.tan(np.radians(7.5)); us = np.unique(np.r_[np.linspace(-1, 1, 150), np.linspace(-1, -.8, 24), np.linspace(.8, 1, 24)])
    def tiefe(X, z):
        u = X * RW_ * t; d = np.zeros_like(u); a = bogenab(u, z, 4.0, 7.6, 3.0); d += np.where(a < .46, rahmen(a), 0); inn = a < -.10; d = np.where(inn, -.24 + .05 * ringmuster(u, z, 1.05) + .02 * rausch(np.c_[u.ravel(), z.ravel(), u.ravel() * 0], 6, 2).reshape(u.shape), d)
        b = bogenab(u, z, 2.9, 7.2, 2.2); d += np.where(np.abs(b + .06) < .10, .07 * np.cos((b + .06) / .10 * pi / 2), 0) * inn
        k = 3.16 - np.abs(u); d += np.where(k < .5, .34 * np.sqrt(np.clip(1 - ((k - .0) / .5) ** 2, 0, 1)), 0)              # halber Dienst an jeder Kante
        d += .30 * glatt(1.15, .95, z) + .12 * glatt(.45, .38, z)                                                          # Sockel
        g = lambda z0, h, au: np.interp((z - z0) / h, [0, .12, .2, .34, .42, .6, .68, .9, 1, 1.02], [0, .25, .25, .45, .7, .75, 1, 1, .85, 0]) * au
        d += g(11.6, 1.5, .75) + g(22.6, 1.4, .6); zahn = (np.abs((u / .42) % 1 - .5) < .3); d += .16 * zahn * (np.abs(z - 11.3) < .22)
        for v in (-1.35, 1.35):                                                                                            # Fenster mit Gitter
            c = bogenab(u - v, z - 14.0, 1.7, 5.0, 1.7); f = np.where(z > 14.0, c, 9); d += np.where(f < .3, rahmen(f, .65) * 1.6, 0); s = (np.abs(((u - v) + z) / .52 % 1 - .5) > .40) | (np.abs(((u - v) - z) / .52 % 1 - .5) > .40); d = np.where(f < -.07, np.where(s, -.28, -.50), d)
        return d
    # Verlauf: senkrecht bis 27 m, dann Kuppel bis zum Auge bei r=6.5, z=43
    kurve = np.linspace(0, pi / 2 * .80, 60); kr = [RW_] ; zs1 = np.linspace(0, 27, 480); cx = 6.0; Rk = np.cos(kurve); pk = np.c_[cx + (RW_ - cx) * Rk, 27 + 17 * np.sin(kurve)]; s2 = 27 + np.r_[0, np.cumsum(np.hypot(*np.diff(pk, axis=0).T))][1:]; zs = np.r_[zs1, s2]; ra = np.r_[np.full(480, RW_), pk[1:, 0]]; ze = np.r_[zs1, pk[1:, 1]]; nx = np.r_[np.ones(480), np.cos(kurve[1:])]; nz_ = np.r_[np.zeros(480), np.sin(kurve[1:])]
    def zu(X, S, D):
        rr = np.interp(S, zs, ra); zz = np.interp(S, zs, ze); a = np.interp(S, zs, nx); b = np.interp(S, zs, nz_); D = D + np.where(S > 24, .5 * glatt(.86, .94, np.abs(X)), 0); return np.stack([rr - D * a, X * rr * t, zz - D * b], -1)
    def mat(X, z):
        u = X * RW_ * t; m = np.where(bogenab(u, z, 4.0, 7.6, 3.0) < -.11, GOLD, STEIN)
        for v in (-1.35, 1.35): m = np.where((z > 14) & (bogenab(u - v, z - 14, 1.7, 5, 1.7) < -.08), METALL, m)
        return m
    N = innen(feld(us, zs, zu, tiefe, mat)); return N.rauh(.02, 1.1, 4, 5)
@teil
def Hub_Boden():
    """30 Grad Boden: sechs Stufenringe zum Becken, dann Platten bis zur Wand"""
    r = np.random.default_rng(3); L = []; k = 6; b = (RS - RB) / k; h = TIEF / k
    for i in range(k):
        z = -TIEF + (i + 1) * h; n = 4 + i // 2; g = np.linspace(0, 30, n + 1)
        for a, e in zip(g[:-1], g[1:]): L.append(sektor(RB + i * b - .06, RB + (i + 1) * b + .05, a + .03, e - .03, z - .5, z + r.uniform(-.006, .006), zuf=r.random(), seed=int(r.integers(999)), masch=.14, fase=.045))
    rr = [RS + .05, 14.4, 16.0, 17.4, 19.0, 20.6, 22.3, 24.3]
    for j, (a0, a1) in enumerate(zip(rr[:-1], rr[1:])):
        n = 6 + j // 2; o = r.uniform(0, 30 / n); 
        for i in range(n): L.append(sektor(a0 + .012, a1 - .012, 30 * i / n + .03, 30 * (i + 1) / n - .03, -.3, r.uniform(-.012, .012), zuf=r.random(), seed=int(r.integers(999)), masch=.2))
    L.append(drehteil([(RS - .02, -.1), (RS - .02, .012), (RS + .05, .014), (RS + .05, -.1)][::-1], 40, np.radians(30), GOLD)); return summe(L)
@teil
def Hub_Becken():
    """Grund des Beckens"""
    r = np.random.default_rng(9); L = []
    for a, b, n in ((.02, 1.6, 6), (1.6, 3.4, 12), (3.4, 5.2, 18), (5.2, 7.1, 24)): L += [sektor(a + .01, b - .01, 360 * i / n, 360 * (i + 1) / n - .1, -TIEF - .4, -TIEF - .05 + r.uniform(-.01, .01), zuf=r.random(), seed=i) for i in range(n)]
    return summe(L)
@teil
def Hub_Wasser(): N = flaeche(np.array([[(r * np.cos(w), r * np.sin(w), -TIEF + .015) for w in np.linspace(0, 2 * pi, 97)] for r in np.linspace(.01, RB + .02, 14)])); return N if N.normalen()[300, 2] > 0 else N.dreh_um()
def _hoehe(w): return HOCH * np.clip((W1 - np.asarray(w, float)) / (W1 - W0), 0, 1)
def _wange(w0, w1, loch=False):
    """Wange von Treppe und Empore bei r=RT mit Blendboegen; Oberkante folgt der Treppe"""
    n = int(np.radians(w1 - w0) * RT / .05); ws = np.linspace(w0, w1, n); zs = np.linspace(0, 1, 130); fb = np.degrees(2.0 / RT)
    def f(W, T):
        z = T * (_hoehe(W) + .35); H = _hoehe(W) + .35; u = ((W - 25) / fb % 1 - .5) * 2.0; mitte = 25 + (np.floor((W - 25) / fb) + .5) * fb; top = _hoehe(mitte) - .75; d = np.zeros_like(z)
        gross = (np.abs(W) > 25) & (top > 1.2); a = bogenab(u, z, 1.36, np.maximum(top - .85, .3), .85); d = np.where(gross, np.where(a < .3, rahmen(a, .62) * 1.3, 0), 0); d = np.where(gross & (a < -.07), -.16 + .035 * ringmuster(u, z, .55), d); d += .13 * np.sqrt(np.clip(1 - ((1 - np.abs(u)) / .17) ** 2, 0, 1)) * gross
        o = H - z; d += np.interp(o, [0, .03, .16, .2, .28, .36, .42, .5], [.16, .22, .22, .14, .14, .06, .05, 0]) + .12 * glatt(.42, .34, z)
        if loch: a = bogenab(np.radians(W) * RT, z, NB, NZ, NS); d += np.where(a < .9, rahmen(a, 1.6) * 1.1, 0); s = np.arctan2(z - NZ, np.radians(W) * RT) * 5.5; d += np.where((a > .75) & (a < 1.15), .16 * np.abs(np.cos(s * 1.4)), 0); d += np.where(a > 1.2, .03 * ringmuster(np.radians(W) * RT, z, .7), 0)
        return d
    def mat(W, T):
        z = T * (_hoehe(W) + .35); u = ((W - 25) / fb % 1 - .5) * 2.0; mitte = 25 + (np.floor((W - 25) / fb) + .5) * fb; top = _hoehe(mitte) - .75; m = np.where((np.abs(W) > 25) & (top > 1.2) & (bogenab(u, z, 1.36, np.maximum(top - .85, .3), .85) < -.075), GOLD, STEIN)
        if loch: a = bogenab(np.radians(W) * RT, z, NB, NZ, NS); m = np.where(a < -.04, -1, np.where(a > 1.2, GOLD, m))
        return m
    N = innen(feld(ws, zs, lambda W, T, D: pol(RT - D, np.radians(W), T * (_hoehe(W) + .35)), f, mat)).rauh(.012, 1.5, 4, 2)
    # Deckplatte der Bruestung samt Rueckseite
    w = np.linspace(w0, w1, max(8, n // 6)); frei = np.abs(_hoehe(w) - BH) > .42 if not loch else np.ones(len(w), bool); K = np.stack([pol(np.full(len(w), rr), np.radians(w), _hoehe(w) + zz) for rr, zz in ((RT - .2, .35), (RT + .12, .37), (RT + .15, .30), (RT + .15, -.1))], 1); q = flaeche(K); fr = np.repeat(frei[:-1] & frei[1:], 3); q.F = q.F[fr]; q.M = q.M[fr]; q = q if q.normalen()[1, 2] > 0 else q.dreh_um(); return summe([N, q])
def _treppe():
    k = 30; r = np.random.default_rng(1); L = [_wange(W0, W1)]; g = np.linspace(W1, W0, k + 1)
    for i in range(k): z = HOCH * (i + 1) / k; L.append(sektor(RT + .1, RW_ + .2, g[i + 1] - .25, g[i], z - .45, z, zuf=r.random(), seed=i, masch=.2, fase=.035))
    return summe(L)
@teil
def Hub_Treppe_a(): return _treppe()
@teil
def Hub_Treppe_b(): return _treppe().spiegel(1)
@teil
def Hub_Empore():
    """Mitte ueber der Nische: Wange mit grossem Bogen, Laibung in drei Stufen, Boden der Empore"""
    L = [_wange(-W0, W0, True)]; r = np.random.default_rng(6)
    for a in range(-25, 25, 5):
        for j, (x, y) in enumerate(((RT + .1, 20.8), (20.8, 22.5), (22.5, RW_ + .2))): L.append(sektor(x, y, a + .05, a + 4.95, HOCH - .4, HOCH + r.uniform(-.01, .01), zuf=r.random(), seed=a + 50 + j))
    k = 40
    for i, (x0, x1, e) in enumerate(((18.95, 20.2, .0), (20.2, 21.6, .30), (21.6, 23.9, .62))):   # Laibung, nach hinten enger
        c = A.spitz(NB - 2 * e, NS - e * .8, k, NZ); c = np.vstack([[c[0, 0], 0], c, [c[-1, 0], 0]]); xs = np.linspace(x0, x1, 14); P = np.stack([np.stack([np.sqrt(np.maximum(x * x - c[:, 0] ** 2, 0)) if i == 0 and x < 19.05 else np.full(len(c), x), c[:, 0], c[:, 1]], -1) for x in xs]); N = flaeche(P); m = N.V[N.F[:, :3]].mean(1); q = N.V[N.F[:, :3]]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); N = N.dreh_um() if ((m - [0, 0, 2.])[:, 1:] * n[:, 1:]).sum() > 0 else N; L.append(N.rauh(.02, 1.2, 4, i))
        b = np.c_[c[:, 0], c[:, 1]]; p = np.c_[np.full(len(b), x1), b]; L.append(zug(p, [(-.32, -.09), (.05, -.09), (.05, .06), (-.03, .14), (-.12, .14), (-.17, .07), (-.24, .07), (-.32, .12)], oben=(-1, 0, 0), m=STEIN if i else GOLD))
    return summe(L).zufall(.5)
@teil
def Hub_Bruecke():
    """Flacher Bogen quer durch die Halle, von Treppe zu Treppe"""
    L = []; e = 18.6; ys = np.linspace(-e, e, 420); top = lambda y: BH + .22 * (1 - (y / e) ** 2)
    unten = lambda y: np.where(np.abs(y) < 15.5, -.2 + 2.75 * np.sqrt(np.maximum(1 - (y / 15.5) ** 2, 0)) ** .85, -.2)
    for s in (-1, 1):
        def f(Y, T): o = (top(Y) - unten(Y)) * (1 - T); u = (top(Y) - unten(Y)) * T; z = unten(Y) + u; return np.interp(o, [0, .04, .2, .24, .34, .42, .5], [.12, .16, .16, .08, .08, .03, 0]) + np.interp(u, [0, .05, .2, .26, .36, .42], [.10, .14, .14, .05, .05, 0]) + .045 * ringmuster(Y, z, .85) * (o > .5) * (u > .42)
        N = feld(ys, np.linspace(0, 1, 70), lambda Y, T, D: np.stack([BX + s * (BB + D), Y, unten(Y) + (top(Y) - unten(Y)) * T], -1), f, lambda Y, T: np.where(((top(Y) - unten(Y)) * (1 - T) > .5) & ((top(Y) - unten(Y)) * T > .42), GOLD, STEIN)); n = N.normalen()[:, 0].mean(); L.append(N if n * s > 0 else N.dreh_um())
    g = np.linspace(-e, e, 41); r = np.random.default_rng(2)
    for a, b in zip(g[:-1], g[1:]): q = quader(BB * 2 + .1, b - a - .012, .3, .025, zufall=r.random(), rauh=.012, seed=int(r.integers(99)), masch=.16); q.V[:, 1] += (a + b) / 2; q.V[:, 2] += top(q.V[:, 1]) - .15; q.V[:, 0] += BX; L.append(q)
    for s in (-1, 1): L.append(zug(np.c_[np.full(120, BX + s * (BB + .06)), np.linspace(-e + .3, e - .3, 120), top(np.linspace(-e + .3, e - .3, 120)) + .1], [(-.14, -.14), (.14, -.14), (.14, .09), (.08, .14), (-.08, .14), (-.14, .09)]))
    U = flaeche(np.stack([np.stack([np.full(len(ys), BX + s * BB), ys, unten(ys)], -1) for s in np.linspace(-1, 1, 6)])); L.append(U if U.normalen()[200, 2] < 0 else U.dreh_um()); return summe(L)

# ---------- Einrichtung ----------
def klinge(l, b=.13, d=.03): return zug([(0, 0, z) for z in np.linspace(0, l, 14)], [(-b, 0), (0, -d), (b, 0), (0, d)], oben=(0, 1, 0), skal=np.r_[np.linspace(.55, 1, 5), np.linspace(1, .9, 6), [.7, .4, .03]], m=METALL)
@teil
def Hub_Pfeiler():
    """Schwarzer, geneigter Ringstein: Bloecke mit gluehenden Schweissfugen, unten ein Schrein mit gebrochenem Ring und Schwingen aus Klingen. Vorderseite +x"""
    r = np.random.default_rng(12); L = [quader(4.6, 4.6, .3, .05, rauh=.02, seed=1).schieb(0, 0, .15), quader(3.9, 3.9, .3, .05, rauh=.02, seed=2).schieb(0, 0, .42)]; T = []; z = .5; i = 0
    while z < 19:
        h = r.uniform(.9, 2.6) if z > 4 else 3.6; k = 1 - z * .012; T.append(quader(1.9 * k, 2.2 * k, h, .07, rauh=.035, seed=i, f=1.4, masch=.13, zufall=r.random()).schieb(r.uniform(-.04, .04), r.uniform(-.04, .04), z + h / 2).rot('z', r.uniform(-2, 2))); z += h; T.append(quader(1.78 * k, 2.08 * k, .09, .02, masch=.3).mat(GLUT).schieb(0, 0, z + .02)); z += .05; i += 1
    v = 1.0
    T += [quader(.5, 1.7, .55, .05, rauh=.01, seed=5).mat(GOLD).schieb(v + .1, 0, .8), quader(.34, 1.35, 2.3, .06, rauh=.015, seed=6).mat(METALL).schieb(v, 0, 2.2)]
    for s in (-1, 1):
        T += [quader(.3, .2, 2.7, .05, rauh=.01, seed=7).mat(GOLD).schieb(v + .16, s * .68, 2.3), klinge(1.0, .13, .1).mat(GOLD).schieb(v + .16, s * .68, 3.6)]
        for j in range(3): T.append(klinge(1.3 - .25 * j, .15, .11).mat(GOLD).schieb(v + .05 - .55 * j, s * (1.15 + .05 * j), .55))
        for j in range(13): w = 18 + j * 9.5; T.append(klinge(2.5 - .09 * abs(j - 4), .12, .025).rot('x', -s * w).schieb(v + .22 - .012 * j, s * .55, 3.1 + .02 * j).mat(KNOCHEN if j % 1 == 0 else METALL))
    w = np.linspace(.5, 2 * pi - .25, 60); T.append(zug(np.c_[np.full(60, v + .3), np.cos(w) * .42, 2.55 + np.sin(w) * .42], [(-.06, -.05), (.06, -.05), (.07, .03), (0, .07), (-.07, .03)], oben=(1, 0, 0), m=GOLD)); T.append(kugel(.11, 16, GLUT).schieb(v + .28, 0, 2.55))
    for j in range(3): T.append(A.zeichen(j * 3 + 1, .3, .022, .03, GLUT).rot('z', -90).schieb(v + .19, .4 - .4 * j, 1.35))
    for s in (-1, 1): q = quader(.05, .34, .5, .012, masch=.05).mat(WACHS); q.V[:, 0] += .05 * np.cos(q.V[:, 1] * 9); T.append(q.rot('z', s * 13).schieb(v * .93 + .05, s * .175, 5.0))   # aufgeschlagenes Buch
    T = summe(T).rot('y', -6.5, (0, 0, .5)); return summe(L + [T])
def _haenger(P):
    x, y, z = P.T; w = np.arctan2(y, x); falt = np.sin(w * 11 + 1.8 * np.sin(z * 1.9) + rausch(P, 1.1, 3) * 2) * .5 + .5; t = np.clip(z / 2.6, 0, 1); rad = .30 + .16 * glatt(.1, .75, t); k = np.hypot(x / rad, y / (rad * .8)); d = (k - 1) * rad * .8 + falt * .03; d = np.maximum(d, np.maximum(.75 - z + .14 * np.sin(x * 9 + 1) + .1 * np.abs(x) * 3, z - 3.4))
    kopf = vereine(ellipsoid(P, (0, .30, 2.02), (.19, .22, .27)), kapsel(P, (0, .02, 2.5), (0, .24, 2.15), .22), .1); kopf = np.maximum(kopf, -ellipsoid(P, (0, .52, 1.95), (.135, .20, .21))); d = vereine(d, kopf, .08)
    for v in (-1, 1):
        a = vereine(kapsel(P, (v * .36, .02, 2.45), (v * .46, .24, 1.75), .15, .15), kapsel(P, (v * .46, .24, 1.75), (v * .30, .50, 1.18), .14, .12), .07); s = kapsel(P, (v * .43, .32, 1.62), (v * .37, .34, .62), .15, .05); s = np.maximum(s, .52 + .1 * np.sin(x * 17) - z); d = vereine(d, vereine(a, s, .1) + falt * .02, .06)
    return d
@teil
def Hub_Schmied():
    """Der grosse Verhuellte ueber dem Becken, haelt den verschweissten Ring. Unterkante z=0, rund 16 m hoch, blickt nach +y"""
    N = huelle(_haenger, (-.85, -.6, .4), (.85, .85, 3.42), 230); N.rauh(.006, 8, 4, 3); L = [N]
    for v in (-1, 1): L.append(huelle(lambda P: vereine(ellipsoid(P, (v * .29, .55, 1.10), (.07, .09, .12)), kapsel(P, (v * .27, .62, 1.03), (v * .23, .60, .96), .035), .03), (v * .29 - .2, .36, .85), (v * .29 + .2, .75, 1.3), 40))
    kan = [.35, 1.35, 2.5, 3.7, 4.9, 5.95]
    for a, b in zip(kan[:-1], kan[1:]): w = np.linspace(a + .02, b - .02, 40) + pi / 2; L.append(zug(np.c_[np.cos(w) * .62, np.full(40, .60), .55 + np.sin(w) * .62], [(-.05, -.045), (.05, -.045), (.065, 0), (.05, .045), (-.05, .045), (-.065, 0)], oben=(0, 1, 0), m=METALL))
    for a in kan[1:-1]: a += pi / 2; w = np.linspace(0, 2 * pi, 17)[:-1]; L.append(zug([(cos(a) * (.62 + .075 * cos(b)), .60 + .062 * sin(b), .55 + sin(a) * (.62 + .075 * cos(b))) for b in w], kreis(.018, 7), zu_pfad=True, oben=(-sin(a), 0, cos(a)), m=GLUT))
    N = summe(L); N.V = (N.V - [0, 0, -.1]) * 5.2; return N
@teil
def Hub_Ampel():
    """haengende Laterne, Aufhaengung bei z=0"""
    L = [rohr([(0, 0, 0), (0, 0, -1.6), (0, 0, -3.2)], .018, 6, METALL), A.schale(.34, .24).schieb(0, 0, -4.05), kugel(.17, 14, GLUT).schieb(0, 0, -3.8)]
    for i in range(6): a = i * pi / 3; L.append(rohr([(cos(a) * q, sin(a) * q, z) for q, z in ((.33, -3.85), (.40, -3.65), (.30, -3.42), (.05, -3.2))], .016, 6, GOLD))
    return summe(L)
@teil
def Hub_Kerzenbank():
    """gestufte Bank voller Kerzen, Wachs laeuft herunter; Flammen setzt WRWelt ueber Kerzen_A"""
    L = [quader(2.4, .9, .35, .04, rauh=.015, seed=1).schieb(0, 0, .17), quader(2.0, .5, .3, .04, rauh=.015, seed=2).schieb(0, .15, .48)]; r = np.random.default_rng(4)
    for i in range(16): x = r.uniform(-1.05, 1.05); L.append(rohr([(x, -.44, .36), (x + .01, -.475, .3), (x, -.47, r.uniform(.03, .2))], r.uniform(.02, .05), 7, WACHS, skal=[1, 1.1, .4]))
    return summe(L)

# ---------- Vorderhof ----------
@teil
def Hof_Mauer():
    """8 m Bruchsteinmauer mit Zinnen, 4 bis 5 m hoch"""
    N = summe([A.wand(8, 5.2, [], .9, (.4, .6), (.6, 1.3), .16, 91), A.rueckwand(8, 3.1, [], -.45)]); B = A.wand(8, 5.2, [], .5, (.4, .6), (.6, 1.3), .2, 92).rot('z', 180, (4, -.45, 0)); N = summe([N, B]); z = np.round(N.C[N.F[:, 0], 2] * 1e7).astype(int); _, inv = np.unique(z, return_inverse=True); c = N.V[N.F[:, 0]]; n = np.bincount(inv); mx = np.bincount(inv, c[:, 0]) / n; mz = np.bincount(inv, c[:, 2]) / n; w = (mz > 4.2 + .9 * np.sign(np.sin(mx * 2.4)) + .5 * rausch(np.c_[mx, mx * 0, mx * 0], .6, 4))[inv]; N.F = N.F[~w]; N.M = N.M[~w]; return N

# ---------- Hand ----------
@teil
def Stumpf():
    """Verbundener Armstumpf mit gluehender Naht. x zeigt vom Ellbogen weg, Ursprung am Handgelenk"""
    x = np.linspace(-.115, .03, 40); r = np.interp(x, [-.115, -.10, -.02, .01, .024, .03], [.044, .048, .045, .040, .024, .001]) + .0022 * np.sin(x * 420); N = drehteil(np.c_[r, x], 28, m=STOFF).rot('y', 90); N = N if N.V[N.F].size and (N.normalen() * N.V)[:, 1:].sum() > 0 else N.dreh_um(); L = [N.rauh(.002, 60, 3, 1)]
    w = np.linspace(-1, 1, 14); L.append(rohr(np.c_[.027 - .010 * np.abs(w) ** 2, w * .026, .004 * np.sin(w * 9)], .0045, 6, GLUT)); return summe(L)
@teil
def Handschuh():
    """Die abgeschlagene Hand im Panzerhandschuh, liegt flach, Finger nach +x"""
    def f(P):
        d = ellipsoid(P, (.0, 0, .035), (.062, .05, .026))
        for i, (y, l) in enumerate(((-.036, .070), (-.012, .082), (.012, .078), (.034, .062))): d = vereine(d, vereine(kapsel(P, (.045, y, .038), (.045 + l * .6, y * 1.1, .050), .0125), kapsel(P, (.045 + l * .6, y * 1.1, .050), (.05 + l, y * 1.1, .022), .0115, .009), .004), .008)
        return vereine(vereine(d, kapsel(P, (-.02, -.045, .03), (.035, -.078, .022), .014, .011), .01), kapsel(P, (-.06, 0, .035), (-.10, 0, .035), .036, .043), .012)
    N = huelle(f, (-.16, -.11, -.01), (.16, .08, .09), 90).mat(METALL); N.C[:, 1] = glatt(.045, .06, N.V[:, 2]) * .5; return N

if __name__ == '__main__':
    import bpy, time; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in TEILE.items():
        if nur and n not in nur: continue
        try:
            t = time.time(); N = f(); o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), len(N.F), N.V.min(0).round(2), N.V.max(0).round(2), round(time.time() - t, 1), flush=True); bpy.data.objects.remove(o)
        except Exception as e:
            import traceback; print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-4:], flush=True)
