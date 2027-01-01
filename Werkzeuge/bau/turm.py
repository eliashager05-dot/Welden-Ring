"""Astraler Glockenturm: Freitreppe, Fassade, Turm, Halle von Lady Gwen mit Uhr, Glocken, Dachstuhl, Sessel. blender -b -P turm.py -- [namen]
Meter. Turmteile stehen im Raum des Turms: x rechts, y zum Betrachter (in Unreal nach -y), z ab Hallenboden; Ursprung Mitte der Schwelle. Die Lage steht in WRTurm.cpp."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *; import architektur as A
from architektur import STEIN, METALL, GOLD, GLUT, WACHS, KNOCHEN, STOFF, HOLZ, MATS, Bogen, Rund, wand, rueckwand, leiste, profil, brocken, zeichen, spitz
Z = A.Z; TEILE = {}
def teil(f): TEILE[f.__name__] = f; return f
def faerb(N, r=None, g=None, b=None):
    for i, w in enumerate((r, g, b)):
        if w is not None: N.C[:, i] = w
    return N
W = np.linspace(0, 2 * pi, 97)[:-1]
def reif(r, d, x=0, y=0, z=0, m=GOLD, n=96, k=8): w = np.arange(n) / n * 2 * pi; return zug(np.c_[x + np.cos(w) * r, np.full(n, y), z + np.sin(w) * r], kreis(d, k), zu_pfad=True, oben=(0, 1, 0), m=m)
def band(P, pr, m=STEIN, zu=False): return zug(P, pr, zu_pfad=zu, oben=(0, 1, 0), m=m)
def balken(a, b, br, h, z=.5, m=HOLZ, oben=(0, 1, 0)):
    """Kantholz von a nach b, h in Richtung oben"""
    a, b = np.array(a, float), np.array(b, float); n = max(4, int(np.linalg.norm(b - a) / .4)); f = .03; p = [(-br / 2 + f, -h / 2), (br / 2 - f, -h / 2), (br / 2, -h / 2 + f), (br / 2, h / 2 - f), (br / 2 - f, h / 2), (-br / 2 + f, h / 2), (-br / 2, h / 2 - f), (-br / 2, -h / 2 + f)]
    N = zug(a + (b - a) * np.linspace(0, 1, n)[:, None], p, oben=oben, m=m); N.C[:, 2] = z; N.C[:, 1] = .35; return N
def bug(P, br, h, m=HOLZ, z=.5): f = .04; N = zug(P, [(-h / 2, -br / 2 + f), (-h / 2 + f, -br / 2), (h / 2 - f, -br / 2), (h / 2, -br / 2 + f), (h / 2, br / 2 - f), (h / 2 - f, br / 2), (-h / 2 + f, br / 2), (-h / 2, br / 2 - f)], oben=(0, 1, 0), m=m); N.C[:, 2] = z; N.C[:, 1] = .3; return N
def krabbe(p, s, seed=0): return kugel(1, 8, STEIN).skal(s, s * .8, s * .75).rauh(s * .3, 1.5 / s, 2, seed).schieb(*p)
def fiale(b, h, seed=0, helm=.5):
    """Zierturm: Schaft mit Blenden, vier Giebelchen, Pyramide mit Krabben und Kreuzblume. Fuss bei z=0, Mitte"""
    hs = h * (1 - helm); L = [quader(b, b, hs, .04, zufall=.4, rauh=.015, seed=seed, masch=.3).schieb(0, 0, hs / 2), quader(b * 1.22, b * 1.22, b * .22, .04, masch=.3, zufall=.6).schieb(0, 0, hs * .06), quader(b * 1.2, b * 1.2, b * .16, .03, masch=.3, zufall=.3).schieb(0, 0, hs)]
    for i in range(4):
        g = [band(np.c_[q[:, 0], np.full(len(q), b / 2 + .01), q[:, 1]], [(-.05 * b, -.02), (.05 * b, -.02), (.05 * b, .06 * b), (-.05 * b, .06 * b)]) for q in (np.vstack([[-b * .32, hs * .14], spitz(b * .64, b * .6, 6, hs * .78), [b * .32, hs * .14]]), np.array([[-b * .6, hs], [0, hs + b * 1.05], [b * .6, hs]]))]; g.append(krabbe((0, b / 2, hs + b * 1.15), b * .14, i)); L += [q.rot('z', 90 * i) for q in g]
    t = np.linspace(0, 1, 8); r = b * .56 * (1 - t) + .04; q = np.stack([np.stack([r * cos(a), r * sin(a), hs + t * h * helm], -1) for a in np.arange(8) * pi / 4 + pi / 8]); N = flaeche(q, zu_u=True, M=STEIN); L.append(N if N.normalen()[3, :2] @ N.V[3, :2] > 0 else N.dreh_um())
    for i in range(4):
        for j in np.linspace(.12, .86, 6): a = i * pi / 2 + pi / 4; rr = b * .56 * (1 - j) + .06; L.append(krabbe((rr * cos(a), rr * sin(a), hs + j * h * helm), b * .11 * (1.2 - j * .6), i))
    L += [krabbe((s * b * .16 * cos(a), s * b * .16 * sin(a), hs + h * helm + .02), b * .13, 3) for a in (0, pi / 2) for s in (-1, 1)] + [kugel(b * .12, 10, STEIN).schieb(0, 0, hs + h * helm + b * .2)]; return summe(L)
def wimperg(w, h, tief=.5, rose=True):
    """Ziergiebel ueber einem Bogen, Fuss z=0, Mitte x=0"""
    L = []; P = np.array([[-w / 2, 0], [0, h], [w / 2, 0]], float); t = np.linspace(0, 1, 14); s = w / 12
    for v in (-1, 1): a = np.c_[v * w / 2 * (1 - t), t * h]; L.append(band(np.c_[a[:, 0], t * 0, a[:, 1]], [(-.24 * s - .06, -tief), (.24 * s + .06, -tief), (.24 * s + .1, .12), (.1 * s, .3), (-.1 * s, .3), (-.24 * s - .06, .12)])); L += [krabbe((v * w / 2 * (1 - q) + v * .38 * s, .1, q * h + .30 * s), .17 * s + .08, int(q * 20)) for q in np.linspace(.08, .94, 9)]
    F = Netz(np.array([[-w / 2, -tief * .7, 0], [w / 2, -tief * .7, 0], [0, -tief * .7, h]]), [[0, 1, 2]]); F = F if F.normalen()[0, 1] > 0 else F.dreh_um(); L.append(faerb(F, .45))
    if rose:
        c = h * .40; r = min(w * .16, h * .2); L += [reif(r, .11 * s + .05, 0, -.1, c, STEIN, 48), reif(r * .3, .06 * s + .03, 0, -.12, c, STEIN, 24)] + [reif(r * .3, .05 * s + .03, cos(a) * r * .62, -.12, c + sin(a) * r * .62, STEIN, 24) for a in np.arange(6) * pi / 3]
    L += [krabbe((x, 0, h + .3 * s + z), .2 * s + .08, 5) for x, z in ((-.35 * s, .2 * s), (.35 * s, .2 * s), (0, .55 * s))]; return summe(L)
def lanzette(x, w, z0, zk, h, y=0, m=None, tief=.4, st=True):
    """Fensterumrahmung mit Pfosten und Fischblase, dahinter eine Flaeche aus m"""
    B = Bogen(x, w, z0, zk, h); L = [leiste(B.linie(-.03), y + .03, profil(min(1.6, w * .5)), .7, int(z0 * 7 + x * 3) % 97, fein=.2)]
    if st: L.append(band(np.c_[[x, x], [y - tief * .6] * 2, [z0, zk + h * .35]], [(-.07, -.1), (.07, -.1), (.07, .08), (-.07, .08)]));
    if st:
        for s in (-1, 1): q = spitz(w / 2, h * .5, 8, zk - .1) + [x + s * w / 4, 0]; L.append(band(np.c_[q[:, 0], np.full(len(q), y - tief * .6), q[:, 1]], [(-.05, -.08), (.05, -.08), (.05, .07), (-.05, .07)]))
        L.append(reif(w * .17, .06, x, y - tief * .6, zk + h * .48, STEIN, 24))
    z = np.linspace(z0, zk + h - .03, 30); P = np.array([[[ (B.breite(q) or (x, x))[i], y - tief, q] for i in (0, 1)] for q in z]); N = flaeche(P, M=STEIN if m is None else m); N = N if N.normalen()[3, 1] > 0 else N.dreh_um(); L.append(faerb(N, .2 if m is None else 1)); return summe(L), B

# ---------- Freitreppe ----------
@teil
def Turm_Treppe():
    """4 m lang, 8 m breit, steigt nach +x um 2 m, abgetretene Kanten"""
    r = np.random.default_rng(4); L = []; k = 12
    for i in range(k):
        g = np.r_[-4.0, np.sort(r.uniform(-3, 3, 4)), 4.0]
        for a, b in zip(g[:-1], g[1:]):
            if b - a > .1: L.append(quader(4 / k + .06, b - a - .012, .6, .03, zufall=r.random(), rauh=.018, seed=int(r.integers(999)), masch=.16).schieb((i + .5) * 4 / k, (a + b) / 2, (i + 1) * 2 / k - .30 + r.uniform(-.006, .006)))
    return summe(L)
def _gel(schraeg):
    D = [(.085, 0), (.085, .06), (.05, .09), (.045, .13), (.075, .24), (.082, .33), (.06, .46), (.038, .58), (.05, .63), (.07, .66), (.07, .70)]; L = []; st = np.degrees(np.arctan(schraeg)); ln = 4 * np.hypot(1, schraeg); z = lambda x: x * schraeg
    for h, b, d in ((.12, .44, .24), (1.02, .40, .16), (1.13, .30, .08)): q = quader(ln + .02, b, d, .03, rauh=.012, seed=int(h * 50), masch=.18); L.append(q.rot('y', -st).schieb(2, 0, h + z(2)))
    for i in range(9): x = .72 + i * .32; L.append(drehteil(D, 14).schieb(x, 0, .24 + z(x)).zufall(.3 + .05 * i))
    for x in (.22, 3.78): L.append(quader(.44, .5, 1.42, .04, rauh=.015, seed=int(x * 9), masch=.18).schieb(x, 0, .55 + z(x))); L.append(quader(.56, .62, .14, .04, masch=.15).schieb(x, 0, 1.31 + z(x)))
    return summe(L)
@teil
def Turm_Gelaender(): return _gel(0)
@teil
def Turm_GelaenderS(): return _gel(.5)
@teil
def Turm_Laterne():
    """Pfosten mit Kerzenlaterne, 2.4 m"""
    L = [quader(.62, .62, .3, .05, rauh=.02, masch=.15).schieb(0, 0, .15), quader(.42, .42, 1.1, .04, rauh=.02, masch=.15).schieb(0, 0, .85), quader(.58, .58, .16, .04, masch=.15).schieb(0, 0, 1.47)]; e = .2
    for x in (-e, e):
        for y in (-e, e): L.append(rohr([(x, y, 1.55), (x, y, 2.1)], .018, 6, METALL))
    L += [quader(.5, .5, .05, .01, masch=.2).mat(METALL).schieb(0, 0, 1.57), drehteil([(.40, 2.08), (.36, 2.12), (.12, 2.34), (.04, 2.40), (.05, 2.46), (.005, 2.56)], 4).mat(METALL).rot('z', 45)] + [A.kerze(.035 + .01 * i, .20 + .06 * i, i + 2).schieb(-.08 + .08 * i, .05 * (-1) ** i, 1.6) for i in range(3)]; return summe(L)

# ---------- Turm aussen ----------
PORTAL = Bogen(15, 5.2, 0, 5.0, 3.6)
def quaderung(l, h, off, seed, tiefe=.9, gross=1.): return wand(l, h, off, tiefe, (.6 * gross, .9 * gross), (.9 * gross, 1.9 * gross), .42, seed, 0, .035)
@teil
def Turm_Fassade():
    """30 m breit, z -8 bis 34: Portal mit gestaffeltem Gewaende und Wimperg, Blendarkaden, Strebepfeiler"""
    R3 = Rund(15, 20.5, 3.4); L = [quaderung(30, 34, [PORTAL, R3], 101).schieb(-15, 0, 0), rueckwand(30, 34, [PORTAL, R3], -.5, .4).schieb(-15, 0, 0), quaderung(30, 28, [], 102, gross=1.3).schieb(-15, 0, -28)]
    for i, d in enumerate((0, .42, .86, 1.32)): L.append(leiste(PORTAL.linie(d), .02 + .16 * i, profil(1.5, 2.2), .6, 11 + i, fein=.12).schieb(-15, 0, 0))
    for v in (-1, 1):  # Gewaendesaeulen und Figuren
        for i, x in enumerate((2.95, 3.4, 3.9)): L.append(A.saeulenschaft(.13, .5, 4.7, .9, i, 12).schieb(v * x, .28 + .17 * i, 0)); L.append(drehteil([(.26, 0), (.26, .3), (.2, .38), (.15, .5)], 12).schieb(v * x, .28 + .17 * i, 0)); L.append(drehteil([(.14, 4.65), (.25, 4.9), (.27, 5.05), (.1, 5.08)], 12).schieb(v * x, .28 + .17 * i, 0))
        F = A.TEILE['Statue_Trauernde']().skal(.95); F.F, F.M = F.F, F.M; L += [F.kopie().mat(KNOCHEN).schieb(v * 6.4, .75, 2.4), quader(1.5, 1.6, 1.0, .08, rauh=.02, masch=.25).schieb(v * 6.4, .6, 1.75), fiale(1.1, 3.6, 5).schieb(v * 6.4, .55, 5.6)]
        for x, b, t_ in ((8.6, 1.6, 2.2), (14.2, 2.2, 3.0)):  # Strebepfeiler mit Ruecksprung
            for z0, z1, k in ((-28, 9, 1.), (9, 20, .78), (20, 29, .56)): L.append(wand(b, z1 - z0, [], t_ * k + .4, (.6, .9), (.7, 1.3), .4, int(x * 7 + z0 + 60), 0, .03).schieb(v * x - b / 2, t_ * k, z0)); L.append(quader(b + .3, t_ * k + .5, .35, .08, rauh=.03, masch=.3).schieb(v * x, t_ * k / 2 - .1, z1))
            L.append(fiale(b * .8, 9.5 if x > 10 else 7, int(x)).schieb(v * x, t_ * .2, 29.2))
        N, _ = lanzette(v * 11.4, 2.4, 11.5, 17, 2.6); L.append(N.schieb(0, .05, 0)); N, _ = lanzette(v * 11.4, 2.0, 2.2, 6.6, 1.8); L.append(N.schieb(0, .05, 0)); N, _ = lanzette(v * 11.4, 2.2, 22.5, 27, 2.0); L.append(N.schieb(0, .05, 0))
    L.append(wimperg(10.6, 9.4, .7).schieb(0, .75, 6.6)); L += [reif(3.4, .32, 0, .06, 20.5, STEIN), reif(2.9, .16, 0, .0, 20.5, STEIN), reif(1.0, .14, 0, -.2, 20.5, STEIN)] + [reif(.62, .11, cos(a) * 2.0, -.2, 20.5 + sin(a) * 2.0, STEIN, 30) for a in np.arange(9) * 2 * pi / 9] + [scheibe(3.4, -.55, 20.5, GLUT)]
    for z in (10.2, 15.7 + 9.6, 31.5): L.append(leiste(np.array([[-15, z], [15, z]]), .05, profil(1.5, 1.9), 1.6, int(z), fein=.4))
    for i in range(24): x = -14.4 + i * 1.252; q = spitz(1.0, .9, 6, 29.3) + [x, 0]; q = np.vstack([[q[0, 0], 28.0], q, [q[-1, 0], 28.0]]); L.append(band(np.c_[q[:, 0], np.full(len(q), .08), q[:, 1]], [(-.1, -.1), (.1, -.1), (.1, .14), (-.1, .14)]))
    for i in range(15): x = -14 + i * 2; L.append(quader(1.2, .8, 1.5, .06, rauh=.03, seed=i, zufall=.1 * (i % 9), masch=.35).schieb(x, -.3, 34.7))
    B = Bogen(0, 5.2, 0, 5.0, 3.6); c = B.linie(0, 24); P = np.stack([np.c_[c[:, 0], np.full(len(c), y), c[:, 1]] for y in np.linspace(.0, -2.1, 10)]); N = flaeche(P); N = N if N.normalen()[3, 0] > 0 else N.dreh_um(); L.append(N.rauh(.02, 1.5, 3, 4)); return summe(L)
def scheibe(r, y, z, m, x=0, r0=.01):
    N = flaeche(np.stack([np.stack([x + q * np.cos(W), np.full(96, y), z + q * np.sin(W)], -1) for q in np.linspace(r0, r, 6)]), zu_v=True, M=m); return N if N.normalen()[200, 1] > 0 else N.dreh_um()
@teil
def Turm_Seite():
    """Laengswand 46 m, Vorderseite +y, x 0 bis 46"""
    L = [quaderung(46, 28, [], 111, gross=1.35), quaderung(46, 28, [], 112, gross=1.35).schieb(0, 0, -28), rueckwand(46, 56, [], -.5, .8).schieb(0, 0, -28), leiste(np.array([[0, 10.2], [46, 10.2]]), .05, profil(1.5, 1.9), 2., 3, fein=.5), leiste(np.array([[0, 27.2], [46, 27.2]]), .05, profil(1.5, 1.9), 2., 4, fein=.5)]
    for i in range(6):
        x = 3 + i * 8
        for z0, z1, t_ in ((-28, 9, 2.6), (9, 20, 1.9), (20, 25, 1.2)): L.append(wand(1.7, z1 - z0, [], t_ + .4, (.7, 1.0), (.8, 1.6), .45, i * 9 + z0 + 90, 0, .03).schieb(x - .85, t_, z0)); L.append(quader(2., t_ + .5, .35, .08, rauh=.03, masch=.35).schieb(x, t_ / 2 - .1, z1))
        L.append(fiale(1.3, 7.5, i).schieb(x, .5, 25.2))
        if i < 5: N, _ = lanzette(x + 4, 2.8, 12.5, 19.5, 3.0); L.append(N.schieb(0, .06, 0))
    for i in range(23): L.append(quader(1.2, .8, 1.4, .06, rauh=.03, seed=i, zufall=.1 * (i % 9), masch=.4).schieb(1 + i * 2, -.3, 28.6))
    return summe(L)
SW = 9.5; SY = -2.5 - SW; SZ0, SZ1 = 28, 70  # Schaft: halbe Breite, Mitte y
def uhrblatt(r, y, z, k=1.):
    """Zifferblatt aussen: Kranz aus runden Fenstern, Speichen, Zeichen, Zeiger"""
    L = [scheibe(r * .97, y, z, METALL), reif(r, .34 * k, 0, y + .1, z, STEIN), reif(r * .93, .12 * k, 0, y + .12, z), reif(r * .66, .12 * k, 0, y + .12, z), reif(r * .34, .10 * k, 0, y + .12, z), scheibe(r * .33, y + .03, z, GLUT)]
    for i in range(12):
        a = i * pi / 6; c, s = cos(a), sin(a); L += [scheibe(r * .125, y + .05, z + s * r * .795, GLUT, c * r * .795), reif(r * .13, .07 * k, c * r * .795, y + .1, z + s * r * .795, GOLD, 32), band([(c * q, y + .08, z + s * q) for q in (r * .1, r * .66)], [(-.05 * k, -.05), (.05 * k, -.05), (.03 * k, .06), (-.03 * k, .06)], GOLD), zeichen(i % 8, r * .13, .02 * k, .05 * k, GOLD).schieb(-r * .04, 0, -r * .065).rot('y', 90 - np.degrees(a)).schieb(cos(a + .26) * r * .5, y + .05, z + sin(a + .26) * r * .5)]
    return summe(L)
def zeiger(l, b, y=0.):
    """Zeiger nach +z, Mitte im Ursprung"""
    t = np.linspace(0, 1, 30); N = zug(np.c_[0 * t, 0 * t + y, -l * .22 + l * 1.22 * t], [(-1, -.04), (0, -.07), (1, -.04), (1, .04), (0, .09), (-1, .04)], oben=(0, 1, 0), skal=None, m=GOLD); q = N.V[:, 0].copy(); s = np.clip((N.V[:, 2] + l * .22) / (l * 1.22), 0, 1); N.V[:, 0] = q * b * (.35 + .5 * np.exp(-((s - .55) / .05) ** 2) + .9 * np.exp(-((s - .80) / .06) ** 2) + .8 * np.exp(-(s / .06) ** 2)) * np.where(s > .86, np.clip((1 - s) / .14, .02, 1), 1); return summe([N, reif(l * .10, b * .22, 0, y, l * .62, GOLD, 24), reif(l * .06, b * .2, 0, y, -l * .26, GOLD, 20), drehteil([(.001, .14), (b * .7, .12), (b * 1.1, .03), (b * 1.1, -.06)], 24, m=GOLD).rot('x', -90).schieb(0, y, 0)])
@teil
def Turm_Schaft():
    """Glockenturm ueber der Fassade: Schaft mit Uhr, Schallfenstern, Ecktuermen und Steinhelm"""
    L = []
    for i in range(4):
        q = [quaderung(2 * SW, SZ1 - SZ0, [], 120 + i, gross=1.4).schieb(-SW, 0, 0), rueckwand(2 * SW, SZ1 - SZ0, [], -.5, .8).schieb(-SW, 0, 0)]
        for z in (6.2, 26, 40.5): q.append(leiste(np.array([[-SW, z], [SW, z]]), .05, profil(1.7, 2.2), 1.8, int(z), fein=.45))
        if i % 2 == 0: q.append(uhrblatt(6.0, .25, 16.2)); q.append(zeiger(5.0, .42, .55).rot('y', 52).schieb(0, 0, 16.2)); q.append(zeiger(3.5, .5, .48).rot('y', -64).schieb(0, 0, 16.2))
        else: q += [lanzette(x, 2.6, 9, 20, 3)[0].schieb(0, .06, 0) for x in (-4.2, 0, 4.2)]
        q += [lanzette(x, 2.8, 28.0, 35.5, 3.2)[0].schieb(0, .06, 0) for x in (-5.2, 0, 5.2)]; q += [wimperg(4.6, 4.6, .4, False).schieb(x, .45, 37) for x in (-5.2, 0, 5.2)]; q.append(wimperg(12, 9, .8).schieb(0, .4, 42)); q += [quader(1.1, .7, 1.4, .06, rauh=.03, seed=j, masch=.4).schieb(-8.5 + j * 1.9, -.2, 42.6) for j in range(10)]
        L.append(summe(q).schieb(0, SW, 0).rot('z', 90 * i))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z0, z1, b in ((0, 26, 3.2), (26, 43, 2.7)): L.append(quader(b, b, z1 - z0, .1, rauh=.05, masch=.5, zufall=.4, seed=z0).schieb(sx * SW, sy * SW, (z0 + z1) / 2)); L.append(quader(b + .6, b + .6, .5, .1, rauh=.03, masch=.4).schieb(sx * SW, sy * SW, z1)); 
            for j in range(4): L += [band([(sx * SW + u * b_, sy * SW + v * b_, z) for z in np.linspace(1, 42, 30)], [(-.18, -.2), (.18, -.2), (.18, .2), (-.18, .2)]) for u, v, b_ in (((-1, 1, 1.45), (1, 1, 1.45), (-1, -1, 1.45), (1, -1, 1.45))[j],)]
            L.append(fiale(2.4, 15, sx + 3 * sy + 5, .62).schieb(sx * SW, sy * SW, 43))
    t = np.linspace(0, 1, 40); r = lambda x: 8.8 * (1 - x) ** 1.06 + .12  # Helm, achteckig mit Schuppen und Rippen
    H = flaeche(np.stack([np.stack([r(t) / cos(pi / 8) * cos(a), r(t) / cos(pi / 8) * sin(a), 42.5 + t * 34], -1) for a in np.arange(8) * pi / 4 + pi / 8]), zu_u=True, M=KNOCHEN); H = H if H.normalen()[2, :2] @ H.V[2, :2] > 0 else H.dreh_um(); L.append(faerb(H, .7))
    for i in range(8):
        a = i * pi / 4 + pi / 8; P = np.stack([r(t) / cos(pi / 8) * cos(a), r(t) / cos(pi / 8) * sin(a), 42.5 + t * 34], -1); L.append(zug(P, kreis(.24, 6), oben=(cos(a), sin(a), 0), skal=1.15 - .8 * t)); L += [krabbe(P[j] * [1.04, 1.04, 1], .42 - .007 * j, j) for j in range(3, 38, 4)]; b = i * pi / 4
        for z, s in ((.10, 1.), (.38, .62)):
            if i % 2 == 0 or z > .2: L.append(summe([wimperg(3.4 * s, 4.2 * s, .5, False).schieb(0, 0, 1.6 * s), lanzette(0, 1.7 * s, 0, 1.6 * s, 1.5 * s, .1, None, .3, False)[0]]).schieb(0, r(z) + .35, 42.5 + z * 34).rot('z', np.degrees(b)))
    L += [rohr([(0, 0, 76), (0, 0, 80.5)], .16, 8, METALL, skal=[1, .2]), kugel(.6, 16, GOLD).schieb(0, 0, 77.2), reif(1.1, .09, 0, 0, 79, GOLD, 40)] + [band([(cos(a) * .3, 0, 79 + sin(a) * .3), (cos(a) * 1.6, 0, 79 + sin(a) * 1.6)], kreis(.06, 6), GOLD) for a in np.arange(8) * pi / 4]
    return summe(L).schieb(0, SY, SZ0)
@teil
def Turm_Dachaussen():
    """Satteldach hinter dem Turm, 30 m breit, y -22 bis -46, Traufe z 28"""
    t = np.linspace(0, 1, 26); L = []
    for v in (-1, 1): P = np.stack([np.c_[v * 14.6 * (1 - t), np.full(26, y), 28 + t * 17 + .06 * (np.arange(26) % 2)] for y in np.linspace(-20, -46, 30)]); N = flaeche(P, M=KNOCHEN); L.append(N if N.normalen()[40, 2] > 0 else N.dreh_um())
    L += [quader(.5, 26, .5, .08, masch=.4).mat(METALL).schieb(0, -33, 45.1)] + [krabbe((0, -22 - i * 2, 45.6), .3, i) for i in range(12)]; G = Netz(np.array([[-15, -46, 28.], [15, -46, 28], [0, -46, 45.2]]), [[0, 1, 2]]); L += [G, G.kopie().dreh_um()]; return summe(L)
@teil
def Turm_Bogen():
    """Strebebogen: von (0,0,0) an der Turmwand nach aussen (+y 13) hinab z -9, mit Pfeiler und Fiale"""
    t = np.linspace(0, 1, 26); P = np.c_[0 * t, 13 * t, -9 * t ** 1.9]; L = [zug(P, [(-.55, -.6), (.55, -.6), (.55, .4), (.35, .62), (-.35, .62), (-.55, .4)], oben=(0, 0, 1), m=STEIN)]; L += [krabbe(p + [0, 0, .8], .28, i) for i, p in enumerate(P[2:-2:3])]
    L += [quader(2.2, 2.6, 34, .1, rauh=.05, masch=.5).schieb(0, 13.6, -24), quader(2.8, 3.2, .5, .1, masch=.4).schieb(0, 13.6, -7), fiale(1.8, 9.5, 4).schieb(0, 13.6, -6.9)]; return summe(L)

# ---------- Prachttuer ----------
@teil
def Turm_Fluegel():
    """Fluegel des Portals: Angel x=0 bis 2.6, z 0 bis 8.6; dunkles Holz, Bronzefelder mit Mondphasen, Sternen und halber Uhr"""
    B = Bogen(2.6, 5.2, 0, 5.0, 3.6); L = []; oben = lambda x: 5.0 + A.bogenhoehe(2.6 - x, 5.2, 3.6) - .03
    for i in range(7):
        a, b = i * 2.6 / 7 + .005, (i + 1) * 2.6 / 7 - .005; za, zb = float(oben(np.float64(a))), float(oben(np.float64(b))); q = quader(b - a, .16, 1, .012, zufall=.2 + .1 * i, masch=.045).mat(HOLZ); t = q.V[:, 2] + .5; h = za + (zb - za) * (q.V[:, 0] / (b - a) + .5); q.V[:, 2] = .02 + t * (h - .02); q.V[:, 0] += (a + b) / 2; L.append(q)
    for v in (1, -1):
        y = v * .085; S_ = []
        for z0, z1 in ((.25, 1.75), (1.95, 3.25)):  # Kassetten
            for x0, x1 in ((.18, 1.28), (1.40, 2.46)):
                S_.append(quader(x1 - x0, .02, z1 - z0, .008, masch=.1, zufall=.3).mat(METALL).schieb((x0 + x1) / 2, .005, (z0 + z1) / 2)); c = np.array([[x0, z0], [x1, z0], [x1, z1], [x0, z1]]); p = np.vstack([np.linspace(c[i], c[(i + 1) % 4], 10, endpoint=False) for i in range(4)]); S_.append(band(np.c_[p[:, 0], np.full(40, .02), p[:, 1]], [(-.04, -.02), (.04, -.02), (.03, .03), (0, .045), (-.03, .03)], GOLD, True))
                m = np.array([(x0 + x1) / 2, (z0 + z1) / 2]); r = min(x1 - x0, z1 - z0) * .36; S_.append(reif(r, .018, m[0], .03, m[1], GOLD, 40)); ph = (x0 > 1) + 2 * (z0 > 1); w = np.linspace(-pi / 2, pi / 2, 24); k = (.75, .25, -.3, -.75)[ph]; S_.append(faerb(flaeche(np.stack([np.c_[m[0] + np.cos(w) * r * .8 * q, np.full(24, .035 + .02 * (1 - abs(2 * j - 1))), m[1] + np.sin(w) * r * .8] for j, q in ((0, k), (.5, (1 + k) / 2), (1, 1.))]), M=GOLD), 1, .6)); N = S_[-1]; N if N.normalen()[10, 1] > 0 else N.dreh_um()
                for i in range(8): a = i * pi / 4 + .39; S_.append(stern(m + np.array([cos(a) * r * 1.28, sin(a) * r * 1.28]) * [1, min(1.35, (z1 - z0) / (x1 - x0))], .045, .025))
        c = np.array([2.6, 5.0]);   # halbe Uhr ueber beide Fluegel
        for r, d in ((1.75, .045), (1.28, .03), (.55, .035)): w = np.linspace(pi / 2, 3 * pi / 2, 50); p = c + np.c_[np.cos(w), np.sin(w)] * r; S_.append(band(np.c_[np.minimum(p[:, 0], 2.57), np.full(50, .03), p[:, 1]], kreis(d, 8), GOLD))
        for i in range(6): a = pi / 2 + pi / 12 + i * pi / 6; p = c + np.array([cos(a), sin(a)]) * 1.515; S_ += [reif(.17, .02, p[0], .03, p[1], GOLD, 24), scheibe(.15, .01, p[1], METALL, p[0]), band([(c[0] + cos(a) * q, .03, c[1] + sin(a) * q) for q in (.58, 1.26)], [(-.02, -.02), (.02, -.02), (.0, .03)], GOLD), stern(p, .11, .03)]
        for z in np.linspace(3.45, 7.2, 1): pass
        r_ = np.random.default_rng(3); k = 0
        while k < 26:
            x, z = r_.uniform(.15, 2.45), r_.uniform(3.5, 8.0)
            if z < oben(np.float64(x)) - .25 and np.hypot(x - 2.6, z - 5) > 1.95: S_.append(stern((x, z), r_.uniform(.03, .08), .02)); k += 1
        q = B.linie(-.09, 24); q = q[q[:, 0] < 2.56]; S_.append(band(np.c_[q[:, 0], np.full(len(q), .02), q[:, 1]], [(-.07, -.03), (.07, -.03), (.05, .035), (-.05, .035)], GOLD)); S_.append(band([(2.53, .02, z) for z in np.linspace(.05, 8.2, 40)], [(-.05, -.03), (.05, -.03), (.04, .04), (-.04, .04)], GOLD)); S_.append(band([(x, .02, .11) for x in np.linspace(.05, 2.55, 12)], [(-.08, -.03), (.08, -.03), (.06, .035), (-.06, .035)], GOLD))
        S_.append(reif(.15, .022, 2.2, .10, 1.86, GOLD, 28)); S_.append(kugel(.07, 14, GOLD).schieb(2.2, .06, 2.02)); g = summe(S_); L.append(g.schieb(0, .085, 0) if v > 0 else g.skal(1, -1, 1).schieb(0, -.085, 0))
    return summe(L)
def stern(p, r, d, z=8):
    w = np.arange(2 * z) * pi / z + pi / 2; q = np.where(np.arange(2 * z) % 2 == 0, np.where(np.arange(2 * z) % 4 == 0, r, r * .66), r * .28); V = np.vstack([np.c_[p[0] + np.cos(w) * q, np.full(2 * z, .0), p[1] + np.sin(w) * q], [[p[0], d, p[1]]]]); i = np.arange(2 * z); N = Netz(V, np.c_[i, np.full(2 * z, 2 * z), (i + 1) % (2 * z)], None, GOLD); N = N if N.normalen()[2 * z, 1] > 0 else N.dreh_um(); N.C[:, 1] = .7; return N

# ---------- Halle ----------  26 m breit (x -13..13), y -2 bis -44, Traufe z 14, First 25
@teil
def Turm_Wand():
    """Joch 6 m der Laengswand, Vorderseite +y: Stein, hohes Fenster mit blassem Licht, Holzpfosten, Taefelung unten"""
    N, B = lanzette(3, 2.4, 6.2, 11.0, 2.4, 0, GLUT, .55); L = [wand(6, 15, [B], .6, (.45, .7), (.7, 1.5), .2, 131, 0, .028), rueckwand(6, 15, [B], -.35, .25), N]
    for z in np.arange(6.8, 12.6, .62): b = B.breite(z); b and L.append(rohr([(b[0], -.45, z), (b[1], -.45, z)], .018, 5, METALL))
    for i in range(12): L.append(quader(.485, .08, 2.6, .012, zufall=.2 + .06 * (i * 5 % 11), masch=.3).mat(HOLZ).schieb(.25 + i * .5, .05, 1.4))
    for z, h in ((.14, .28), (2.72, .18)): L.append(balken((0, .1, z), (6, .1, z), .2, h, .4, oben=(0, 0, 1)))
    for i in range(6): q = spitz(.7, .55, 6, 1.75) + [.5 + i, 0]; q = np.vstack([[q[0, 0], .45], q, [q[-1, 0], .45]]); L.append(band(np.c_[q[:, 0], np.full(len(q), .1), q[:, 1]], [(-.035, -.03), (.035, -.03), (.02, .04), (-.02, .04)], HOLZ))
    L.append(leiste(np.array([[0, 14.2], [6, 14.2]]), .03, profil(1.1), 1.2, 3)); return summe(L)
@teil
def Turm_Pfosten():
    """Buendelpfeiler aus dunklem Holz auf Steinsockel, bis zum Bogenansatz z 8, Mitte Ursprung"""
    L = [quader(1.1, 1.1, .9, .06, rauh=.02, masch=.2).schieb(0, 0, .45), quader(1.3, 1.3, .25, .05, rauh=.02, masch=.2).schieb(0, 0, .12), balken((0, 0, .9), (0, 0, 14.2), .62, .62)]
    for x in (-.3, .3):
        for y in (-.3, .3): L.append(rohr([(x, y, z) for z in np.linspace(.9, 7.8, 12)], .11, 10, HOLZ, oben=(1, 0, 0)))
    for z, k in ((1.0, 1.), (3.6, .95), (7.7, 1.1), (7.95, 1.25)): L.append(quader(.92 * k, .92 * k, .16, .03, masch=.2, zufall=.3).mat(HOLZ).schieb(0, 0, z))
    return summe(L)
@teil
def Turm_Binder():
    """Dachbinder quer durch die Halle: Spitzbogen, Sparren, Kehlbalken, haengende Knaeufe"""
    L = []; q = spitz(24.6, 13.6, 34, 8.0); L.append(bug(np.c_[q[:, 0], 0 * q[:, 0], q[:, 1]], .46, .52)); L += [bug(np.c_[q[:, 0] * .965, 0 * q[:, 0], q[:, 1] - .32], .20, .16, z=.7)]
    for v in (-1, 1):
        L += [balken((v * 13.2, 0, 14), (0, 0, 25), .42, .55), balken((v * 12.6, 0, 8), (v * 12.6, 0, 14.4), .4, .5), balken((v * 12.8, 0, 14.0), (v * 7.0, 0, 14.0), .4, .45), balken((v * 7.0, 0, 13.6), (v * 7.0, 0, 19.0), .36, .36)]; w = np.linspace(0, pi / 2, 14); L.append(bug(np.c_[v * (12.6 - 5.4 * (1 - np.cos(w))), 0 * w, 8.4 + 5.4 * np.sin(w)], .3, .34, z=.3)); L.append(drehteil([(.01, 12.3), (.12, 12.4), (.20, 12.7), (.12, 12.95), (.24, 13.15), (.24, 13.6)], 12, m=HOLZ).schieb(v * 7, 0, 0))
        for i in range(4): x = 8.2 + i * 1.15; L.append(balken((v * x, 0, 14.1), (v * x, 0, 14 + (13.2 - x) * 11 / 13.2 - .2), .14, .14, .2 + .1 * i))
    L += [balken((-7.2, 0, 19), (7.2, 0, 19), .4, .5), balken((0, 0, 21.2), (0, 0, 24.8), .4, .4), drehteil([(.01, 20.2), (.16, 20.35), (.30, 20.8), (.16, 21.1), (.34, 21.4), (.34, 21.8)], 14, m=HOLZ)]
    for v in (-1, 1): L.append(balken((v * 5, 0, 19.2), (v * .3, 0, 22.8), .24, .26))
    return summe(L)
@teil
def Turm_Decke():
    """Dachschalung 6 m, Unterseite sichtbar, mit Pfetten"""
    r = np.random.default_rng(5); L = []; n = np.hypot(13.4, 11.2); st = np.degrees(np.arctan2(11.2, 13.4))
    for v in (-1, 1):
        q = [quader(.42, 5.99, .06, .008, zufall=r.random(), masch=.9).mat(HOLZ).schieb(-n + (i + .5) * n / 40, 0, 0) for i in range(40)] + [balken((-n * f, -3, -.2), (-n * f, 3, -.2), .3, .34, .3 + f / 2, oben=(0, 0, 1)) for f in (.25, .5, .75)] + [quader(.16, .22, .01, .004, masch=1).schieb(0, 0, 0)]; N = summe(q).rot('y', -st).schieb(0, 0, 25.5); L.append(N if v < 0 else N.spiegel(0))
    L.append(balken((0, -3, 25.2), (0, 3, 25.2), .4, .5, oben=(0, 0, 1))); return summe(L)
@teil
def Turm_Boden():
    """Dielenboden 6.5 x 6 m, Laenge in y, abgetreten"""
    r = np.random.default_rng(7); L = []; x = 0.
    while x < 6.49:
        b = min(r.uniform(.26, .40), 6.5 - x); b = 6.5 - x if 6.5 - x - b < .15 else b; c = r.uniform(1.5, 4.5)
        for y0, y1 in ((0, c), (c, 6)): q = quader(b - .012, y1 - y0 - .012, .08, .010, zufall=r.random(), masch=.16).mat(HOLZ); m = q.V[:, 2] > 0; q.V[m, 2] += .007 * rausch(q.V[m] * [26, 1.3, 1], 1, int(x * 9)) - .006 * np.exp(-(q.V[m, 0] / (b * .3)) ** 2); L.append(q.schieb(x + b / 2, (y0 + y1) / 2, -.04 + r.uniform(-.004, .003)))
        x += b
    return summe(L)
@teil
def Turm_Schwelle():
    """Schwelle unter der Prachttuer: Steinplatten x -2.8..2.8, y 0 (Dielen) bis 2 (Vorplatz), zu den Dielen eine Messingleiste"""
    P = A.boden(2.02, 5.6, gross=(.8, 1.3), reihe=(.8, 1.3), seed=23, schief=.12, loch=0.).rot('z', 90); P.V[:, 0] -= P.V[:, 0].mean(); P.V[:, 1] -= P.V[:, 1].min(); g = quader(5.6, 2.1, .1, .004).schieb(0, 1.02, -.13); g.C[:, 0] = .2
    return summe([P, g, quader(5.6, .11, .05, .010, masch=.14, rauh=.002).mat(GOLD).schieb(0, .0, -.012)])
@teil
def Turm_Stirn():
    """Innenseite der Eingangswand, 26 m, Portalbogen, darueber Mauer bis in den Giebel; Vorderseite +y (wird gedreht)"""
    B = Bogen(13, 5.2, 0, 5.0, 3.6); N = wand(26, 25, [B], .6, (.5, .75), (.8, 1.7), .28, 141, 0, .03); L = [N, rueckwand(26, 25, [B], -.35, .3)] + [leiste(B.linie(d), .02 + .08 * i, profil(1.2, 1.5), .6, i, fein=.14) for i, d in enumerate((0, .36))]; return summe(L).schieb(-13, 0, 0)
UZ, UR = 4.9, 6.2
@teil
def Turm_Rueck():
    """Rueckwand mit runder Oeffnung fuer die Uhr, Zahnkranz aus Stein, Podest mit drei Stufen"""
    O = Rund(13, UZ, UR - .15); L = [wand(26, 25, [O], .7, (.5, .75), (.8, 1.7), .28, 151, 0, .03).schieb(-13, 0, 0), rueckwand(26, 25, [O], -.4, .3).schieb(-13, 0, 0)]; w = np.linspace(-.92, pi + .92, 120)
    for r, b, h in ((UR + .32, .5, .34), (UR + .9, .16, .22)): P = np.c_[np.cos(w) * r, 0 * w, UZ + np.sin(w) * r]; L.append(band(P, [(-b, -.2), (b, -.2), (b, h * .6), (b * .5, h), (-b * .5, h), (-b, h * .6)]))
    for i in range(24): a = -.85 + i * (pi + 1.7) / 23; L.append(quader(.7, .5, .55, .05, rauh=.02, seed=i, masch=.2).rot('y', -np.degrees(a)).schieb(cos(a) * (UR + 1.25), .05, UZ + sin(a) * (UR + 1.25)))
    for i in range(3): L.append(quader(10.4 - .9 * i, 1.5 - .45 * i + .5, .3, .03, rauh=.015, seed=i, masch=.3).schieb(0, (1.5 - .45 * i) / 2 - .25, .15 + .3 * i))
    return summe(L)
@teil
def Turm_Uhr_Ring():
    """drehbarer Kranz, Mitte Ursprung, r 4.0 bis 6.2: zwoelf runde Fenster"""
    L = []; w = np.arange(720) / 720 * 2 * pi; r = np.linspace(4.02, 6.15, 30); Rr, Wg = np.meshgrid(r, w, indexing='ij'); d = np.full(Rr.shape, 9.)
    for i in range(12): a = i * pi / 6; d = np.minimum(d, np.hypot(Rr * np.cos(Wg) - cos(a) * 5.1, Rr * np.sin(Wg) - sin(a) * 5.1))
    y = -.16 * glatt(.80, .76, d) + .015 * np.cos(Wg * 72) * (d > .95); N = flaeche(np.stack([Rr * np.cos(Wg), y, Rr * np.sin(Wg)], -1), zu_v=True, M=METALL); N = N if N.normalen()[400, 1] > 0 else N.dreh_um(); c = N.V[N.F].mean(1); dd = np.min([np.hypot(c[:, 0] - cos(i * pi / 6) * 5.1, c[:, 2] - sin(i * pi / 6) * 5.1) for i in range(12)], 0); N.M[dd < .765] = GLUT; L.append(N); I = N.kopie().dreh_um().mat(METALL).schieb(0, -.22, 0); L.append(I)
    for q, d_ in ((6.12, .13), (5.98, .05), (4.06, .11), (4.2, .04)): L.append(reif(q, d_, 0, .03, 0, GOLD, 180))
    for i in range(12):
        a = i * pi / 6; x, z = cos(a) * 5.1, sin(a) * 5.1; L += [reif(.80, .075, x, .03, z, GOLD, 48), reif(.66, .028, x, -.09, z, GOLD, 40), reif(.24, .028, x, -.09, z, GOLD, 24)] + [band([(x + cos(b) * q, -.09, z + sin(b) * q) for q in (.24, .78)], [(-.02, -.02), (.02, -.02), (.02, .03), (-.02, .03)], GOLD) for b in np.arange(8) * pi / 4]
        a += pi / 12; L.append(stern((cos(a) * 5.1, sin(a) * 5.1), .30, .07).schieb(0, .02, 0)); L += [stern((cos(a) * q, sin(a) * q), .10, .04).schieb(0, .02, 0) for q in (4.5, 5.72)]
    return summe(L)
@teil
def Turm_Uhr_Blatt():
    """eine von zwoelf Zungen des Zifferblatts, Spitze in der Mitte, Achse +x, r 0 bis 4.0. Zieht sich nach aussen hinter den Kranz zurueck"""
    h = pi / 12; r = np.linspace(.02, 4.05, 60); u = np.linspace(-1, 1, 31); Rr, U = np.meshgrid(r, u, indexing='ij'); X, Z_ = Rr * np.cos(U * h), Rr * np.sin(U * h); d = np.hypot(X - 2.95, Z_); y = -.12 * glatt(.60, .56, d) - .02 * (np.abs(Rr - 1.55) < .3); N = flaeche(np.stack([X, y, Z_], -1), M=METALL); N = N if N.normalen()[900, 1] > 0 else N.dreh_um(); c = N.V[N.F].mean(1); N.M[np.hypot(c[:, 0] - 2.95, c[:, 2]) < .565] = GLUT; L = [N, N.kopie().dreh_um().mat(METALL).schieb(0, -.14, 0)]
    L += [reif(.60, .055, 2.95, .02, 0, GOLD, 40), reif(.30, .02, 2.95, -.07, 0, GOLD, 24)] + [band([(2.95 + cos(b) * q, -.07, sin(b) * q) for q in (.30, .59)], [(-.015, -.02), (.015, -.02), (.015, .03), (-.015, .03)], GOLD) for b in np.arange(6) * pi / 3 + pi / 6]
    for v in (-1, 1): L.append(band([(q * cos(v * h * .985), .01, q * sin(v * h * .985)) for q in np.linspace(.3, 4.0, 20)], [(-.03, -.04), (.03, -.04), (.02, .035), (-.02, .035)], GOLD))
    for q in (1.2, 1.9, 3.85): w = np.linspace(-h, h, 14); L.append(band(np.c_[q * np.cos(w), np.full(14, .01), q * np.sin(w)], [(-.03, -.03), (.03, -.03), (.02, .035), (-.02, .035)], GOLD))
    L.append(stern((1.55, 0), .20, .05)); L.append(stern((.8, 0), .09, .03)); return summe(L)
@teil
def Turm_Zeiger_A(): return zeiger(5.4, .42)
@teil
def Turm_Zeiger_B(): return zeiger(3.5, .5)
@teil
def Turm_Tunnel():
    """runder Gang hinter der Uhr, Mitte Uhr im Ursprung, r 4.0 vorn, y 0 bis -9, flacher Boden bei z -4.0+..., Ringe aus Messing"""
    y = np.linspace(-.3, -9, 40); w = np.arange(72) / 72 * 2 * pi; N = flaeche(np.stack([np.c_[np.cos(w) * 4.15, np.full(72, q), np.sin(w) * 4.15] for q in y]), zu_v=True); N = N if (N.normalen()[100] * N.V[100] * [1, 0, 1]).sum() < 0 else N.dreh_um(); L = [N.rauh(.03, 1.2, 3, 2)]
    for q in (-1, -3, -5, -7, -8.8): L += [reif(4.08, .16, 0, q, 0, GOLD, 96), reif(3.95, .05, 0, q + .25, 0, GOLD, 96)]
    for i in range(9): L.append(quader(5.6, .93, .3, .03, rauh=.015, seed=i, zufall=.1 * i, masch=.2).schieb(0, -.6 - i * .95, -3.95))
    return summe(L)
@teil
def Turm_Glocke():
    """grosse Glocke, Aufhaengung bei z=0, haengt nach unten, r 1.7"""
    p = [(.01, -.9), (.55, -.92), (.78, -1.1), (.86, -1.4), (.92, -2.0), (1.06, -2.6), (1.34, -3.1), (1.70, -3.5), (1.74, -3.62), (1.66, -3.68), (1.55, -3.6), (1.22, -3.05), (.92, -2.5), (.78, -1.9), (.70, -1.4), (.01, -1.2)]; L = [drehteil(p, 72, m=GOLD), quader(3.4, .5, .55, .05, masch=.15).mat(HOLZ).schieb(0, 0, -.25), kugel(.28, 16, METALL).schieb(0, 0, -3.5), rohr([(0, 0, -1.2), (0, 0, -3.5)], .07, 8, METALL)]
    for r, z in ((.93, -1.45), (.90, -1.58), (1.12, -2.62), (1.17, -2.74), (1.62, -3.36)): L.append(drehteil([(r - .06, z - .04), (r + .03, z - .02), (r + .03, z + .02), (r - .06, z + .04)], 72, m=GOLD))
    for i in range(6): a = i * pi / 3; L.append(rohr([(cos(a) * .2, sin(a) * .2, -.9), (cos(a) * .42, sin(a) * .3, -.7), (cos(a) * .3, sin(a) * .22, -.45), (0, 0, -.45)], .07, 8, METALL))
    for x in (-1.2, 1.2): L.append(quader(.12, .56, .62, .02, masch=.2).mat(METALL).schieb(x, 0, -.25))
    L.append(rohr([(0, .1 * sin(z), z) for z in np.linspace(-3.6, -6.4, 14)], .035, 7, HOLZ)); return summe(L)
@teil
def Turm_Empore():
    """Holzempore hoch ueber dem Portal: 9 m breit, 3.4 m tief (y 0 bis 3.4), Oberkante z=0, geschnitzte Konsolen, niedrige Schwelle vorn"""
    r = np.random.default_rng(9); L = [quader(.36, 3.4, .07, .01, zufall=r.random(), masch=.2).mat(HOLZ).schieb(-4.5 + .19 + i * .375, 1.7, -.035) for i in range(24)] + [balken((-4.5, y, -.25), (4.5, y, -.25), .3, .36, .4, oben=(0, 0, 1)) for y in (.3, 1.7, 3.2)]
    for x in (-4.1, -1.4, 1.4, 4.1): w = np.linspace(0, pi / 2, 14); P = np.c_[np.full(14, x), .15 + 2.9 * np.sin(w), -3.5 + 3.0 * (1 - np.cos(w))]; L.append(zug(P, [(-.14, -.18), (.14, -.18), (.14, .18), (-.14, .18)], oben=(0, 1, .01), m=HOLZ)); L += [balken((x, .15, -3.8), (x, .15, -.2), .28, .3), balken((x, 0, -.5), (x, 3.3, -.5), .26, .26, oben=(0, 0, 1)), drehteil([(.01, -4.3), (.12, -4.15), (.2, -3.9), (.2, -3.75)], 10, m=HOLZ).schieb(x, .15, 0)]
    for x0, y0, x1, y1 in ((-4.4, .1, -4.4, 3.3), (4.4, .1, 4.4, 3.3), (-4.4, 3.3, -2.2, 3.3), (2.2, 3.3, 4.4, 3.3)):
        n = int(np.hypot(x1 - x0, y1 - y0) / .3); L += [balken((x0, y0, 1.0), (x1, y1, 1.0), .12, .14, oben=(0, 0, 1)), balken((x0, y0, .12), (x1, y1, .12), .1, .1, oben=(0, 0, 1))] + [drehteil([(.05, .12), (.03, .3), (.055, .5), (.03, .75), (.05, .95)], 8, m=HOLZ).schieb(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, 0) for i in range(1, n)]
        for x, y in ((x0, y0), (x1, y1)): L += [quader(.18, .18, 1.2, .02, masch=.2).mat(HOLZ).schieb(x, y, .6), kugel(.11, 10, HOLZ).schieb(x, y, 1.28)]
    return summe(L)
@teil
def Turm_Haken():
    """eiserner Haken mit Ring an einem Auslegerbalken; Ring haengt im Ursprung, der Balken reicht nach -y 4"""
    w = np.linspace(-.6 * pi, 1.1 * pi, 30); L = [balken((0, .5, .95), (0, -4.2, .95), .3, .34, oben=(0, 0, 1)), rohr([(0, 0, .8), (0, 0, .33)], .05, 8, METALL), kugel(.09, 12, METALL).schieb(0, 0, .33), reif(.30, .05, 0, 0, 0, METALL, 40, 10), reif(.38, .012, 0, 0, 0, GLUT, 40, 6)] + [quader(.36, .09, .42, .02, masch=.1).mat(METALL).schieb(0, y, .95) for y in (-.25, .25, -2)]; L.append(balken((0, -4.0, -.9), (0, -1.6, .8), .22, .24, oben=(1, 0, 0))); return summe(L)
@teil
def Turm_Holzgelaender():
    """Reling entlang der Halle, 6 m in x, 1.05 m hoch"""
    L = [balken((0, 0, 1.0), (6, 0, 1.0), .16, .14, oben=(0, 0, 1)), balken((0, 0, .14), (6, 0, .14), .12, .12, oben=(0, 0, 1))]
    for i in range(1, 20): L.append(drehteil([(.05, .14), (.03, .3), (.06, .52), (.03, .76), (.05, .94)], 8, m=HOLZ).schieb(i * .3, 0, 0).zufall(.05 * i))
    for x in (0, 3): L += [quader(.2, .2, 1.2, .02, masch=.2).mat(HOLZ).schieb(x, 0, .6), kugel(.12, 10, HOLZ).schieb(x, 0, 1.28)]
    return summe(L)
KERZ = [(x, .10 * (1 - (x / 1.05) ** 2) * 0, 1.34 + .26 * (1 - (x / 1.05) ** 2)) for x in np.linspace(-1.05, 1.05, 9)]
@teil
def Turm_Leuchter():
    """Standleuchter mit neun duennen weissen Kerzen auf geschwungenem Arm"""
    x = np.linspace(-1.1, 1.1, 26); L = [rohr(np.c_[x, 0 * x, 1.28 + .26 * (1 - (x / 1.05) ** 2)], .022, 7, METALL), drehteil([(.05, 0), (.045, .4), (.03, .45), (.055, .5), (.03, .56), (.026, 1.0), (.055, 1.05), (.025, 1.1), (.02, 1.52)], 10, m=METALL)] + [rohr([(0, 0, .28), (cos(a) * .22, sin(a) * .22, .20), (cos(a) * .40, sin(a) * .40, .03), (cos(a) * .50, sin(a) * .50, .05)], .024, 7, METALL) for a in (pi / 2, pi / 2 + 2.094, pi / 2 + 4.189)]
    for v in (-1, 1): a = np.linspace(0, 5.2, 24); L.append(rohr(np.c_[v * (.34 + .24 * np.cos(a) * (1 - a / 8)), 0 * a, 1.18 + .20 * np.sin(a) * (1 - a / 8)], .013, 6, METALL))
    for i, (kx, ky, kz) in enumerate(KERZ): h = .30 + .10 * ((i * 5) % 4) / 3; L += [drehteil([(.01, 0), (.05, .01), (.06, .035), (.05, .035), (.01, .02)], 12, m=METALL).schieb(kx, ky, kz - .05), A.kerze(.016, h, i).schieb(kx, ky, kz - .02)]
    return summe(L)
@teil
def Turm_Sessel():
    """hoher geschnitzter Lehnstuhl, Blick +y, Sitz z .52, blauschwarzes geknoepftes Polster"""
    L = []; bw = .40; hoch = 1.72
    for v in (-1, 1):
        L += [rohr([(v * .36, -.30, 0), (v * .37, -.27, .25), (v * .36, -.24, .5), (v * .38, -.27, 1.0), (v * .39, -.33, 1.55), (v * .36, -.35, 1.72)], .042, 10, HOLZ, skal=[.8, 1, 1.1, 1, 1, .9], oben=(1, 0, 0)), rohr([(v * .37, .34, 0), (v * .40, .40, .06), (v * .38, .34, .20), (v * .36, .33, .34), (v * .37, .33, .50)], .045, 10, HOLZ, skal=[1.1, 1.2, .75, 1, 1.15], oben=(1, 0, 0))]
        L += [rohr([(v * .38, -.26, .84), (v * .42, -.05, .85), (v * .43, .18, .82), (v * .42, .34, .80)], .036, 10, HOLZ, oben=(1, 0, 0), skal=[.9, 1.1, 1.1, 1.2]), kugel(.062, 16, HOLZ).skal(1, 1.1, 1).schieb(v * .42, .39, .80), rohr([(v * .37, .32, .5), (v * .42, .26, .62), (v * .42, .30, .78)], .03, 8, HOLZ, oben=(1, 0, 0))]; a = np.linspace(0, 8.5, 40); s = 1 - a / 10
        L.append(rohr(np.c_[v * (.27 + .11 * np.cos(a) * s), np.full(40, -.35), 1.80 + .11 * np.sin(a) * s], .022, 7, HOLZ, skal=1.1 - .06 * a)); L.append(rohr([(v * .37, .30, .16), (v * .37, -.26, .16)], .022, 8, HOLZ)); L.append(rohr(np.c_[v * (.16 + .05 * np.cos(a) * s), np.full(40, .37), .44 + .035 * np.sin(a) * s], .010, 5, GOLD))
    t = np.linspace(0, 1, 30); L += [rohr(np.c_[-.36 + .72 * t, np.full(30, -.35), 1.76 + .20 * np.sin(t * pi) ** 2], .035, 9, HOLZ), krabbe((0, -.34, 2.02), .07, 2).mat(HOLZ), krabbe((-.07, -.34, 1.97), .05, 3).mat(HOLZ), krabbe((.07, -.34, 1.97), .05, 4).mat(HOLZ), quader(.80, .74, .09, .02, masch=.06).mat(HOLZ).schieb(0, .03, .43), rohr([(-.37, .02, .16), (.37, .02, .16)], .022, 8, HOLZ), quader(.76, .04, 1.22, .01, masch=.1).mat(HOLZ).schieb(0, -.33, 1.16)]
    def polster(nx, nz, w, h, d, rd=.06):
        x, z = np.meshgrid(np.linspace(-1, 1, 61), np.linspace(-1, 1, 81), indexing='ij'); X, Z_ = x * w / 2, z * h / 2; e = np.minimum(1 - np.abs(x), (1 - np.abs(z)) * h / w); D = d * np.sqrt(np.clip(1 - (1 - np.clip(e / .25, 0, 1)) ** 2, 0, 1)); K = []
        for i in range(nz):
            for j in range(nx - (i % 2)): kx, kz = (j - (nx - 1 - (i % 2)) / 2) * w / nx, (i - (nz - 1) / 2) * h / nz; q = np.hypot(X - kx, Z_ - kz); D = D - d * .55 * np.exp(-(q / .030) ** 2) - d * .10 * np.exp(-(q / .08) ** 2); K.append(kugel(.011, 8, GOLD).schieb(kx, d * .52, kz))
        p, q = X / (w / nx), Z_ / (h / nz); D = D - d * .13 * (np.exp(-((((p + q / 2 * 1.0) + .5) % 1 - .5) / .09) ** 2) + np.exp(-((((p - q / 2 * 1.0) + .5) % 1 - .5) / .09) ** 2)); N = flaeche(np.stack([X, D, Z_], -1), M=STOFF); return summe([N if N.normalen()[2000, 1] > 0 else N.dreh_um()] + K)
    L.append(polster(5, 9, .66, 1.12, .09).rot('x', 3).schieb(0, -.31, 1.16)); L.append(polster(4, 4, .74, .66, .10).rot('x', 90).schieb(0, .03, .46)); return summe(L)
if __name__ == '__main__':
    import bpy, time; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in TEILE.items():
        if nur and n not in nur: continue
        try:
            t = time.time(); N = f(); g = n in ('Turm_Fassade', 'Turm_Seite', 'Turm_Schaft', 'Turm_Bogen', 'Turm_Dachaussen')
            if g: N.UV = kasten_uv(N, .28)
            o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), len(N.F), N.V.min(0).round(2), N.V.max(0).round(2), round(time.time() - t, 1), flush=True); bpy.data.objects.remove(o)
        except Exception as e:
            import traceback; print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-6:], flush=True)
def _halle():
    """Vorschau der ganzen Halle ohne vordere Wand"""
    L = [TEILE['Turm_Rueck']().schieb(0, -44, 0), TEILE['Turm_Uhr_Ring']().schieb(0, -44.2, UZ), TEILE['Turm_Sessel']().schieb(0, -38, 0), TEILE['Turm_Glocke']().schieb(0, -26, 19)]; b, wa, bo, ps = (TEILE['Turm_' + n]() for n in ('Binder', 'Wand', 'Boden', 'Pfosten')); bl = TEILE['Turm_Uhr_Blatt']()
    for i in range(12): L.append(bl.kopie().rot('y', 30 * i).schieb(0, -44.2, UZ))
    for i in range(5): y = -44 + i * 6; L += [b.kopie().schieb(0, y + 6, 0), wa.kopie().rot('z', -90).schieb(-13, y + 6, 0), wa.kopie().rot('z', 90).schieb(13, y, 0)] + [bo.kopie().schieb(-13 + 6.5 * j, y, 0) for j in range(4)] + [ps.kopie().schieb(s * 12.4, y + 6, 0) for s in (-1, 1)]
    return summe(L)
TEILE['Halle'] = _halle; TEILE['Aussen'] = lambda: summe([TEILE['Turm_Fassade'](), TEILE['Turm_Schaft'](), TEILE['Turm_Seite']().rot('z', -90).schieb(15, 0, 0) if False else TEILE['Turm_Seite']().rot('z', 90).schieb(15, -46, 0), TEILE['Turm_Dachaussen']()])
