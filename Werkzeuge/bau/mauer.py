"""Bauteile fuer die Hohe Mauer (erste Karte): Wehrgang, Tuerme, Raum mit Aschebecken, Burg am Horizont. blender -b -P mauer.py -- [namen]
Meter, Blender-Achsen. Wandteile laufen in x von 0 bis zur Laenge, ihre Vorderseite schaut nach +y (in Unreal nach -y). Die Lage aller Teile steht in WRMauer.cpp."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *; import architektur as A, ringhort as H
from architektur import STEIN, METALL, GOLD, GLUT, WACHS, KNOCHEN, STOFF, HOLZ, MATS, Bogen, wand, rueckwand, leiste, profil, brocken, zeichen, boden
from ringhort import sektor
Z = A.Z; TEILE = {}; UVD = {}
def teil(f): TEILE[f.__name__] = f; return f
def faerb(N, r=None, g=None, b=None):
    for i, w in enumerate((r, g, b)):
        if w is not None: N.C[:, i] = w
    return N

# ---------- Wehrgang ----------
@teil
def Mauer_Boden_A(): return boden(4, 4, (.55, 1.15), (.45, .85), 21, .2, .9, .13, .02)
@teil
def Mauer_Boden_B(): return boden(4, 4, (.5, 1.0), (.4, .8), 22, .2, 1.6, .13, .09)
def _zinne(seed, hoch, scharten):
    L = [wand(4, 1.0, [], .72, (.3, .38), (.55, 1.15), .15, seed, 0, .03)]
    for x, b, h in scharten: L.append(wand(b, h, [], .72, (.3, .4), (.45, .8), .14, seed + int(x * 10) + 1, 0, .035).schieb(x, 0, 1.0))
    L += [quader(1.3, .9, .12, .03, zufall=.3 + .1 * i, rauh=.018, seed=seed + i, masch=.13).schieb(.66 + 1.335 * i, -.36, .06) for i in range(3)]
    return summe(L)
@teil
def Mauer_Zinne(): return _zinne(31, 1, [(.3, 1.35, 1.0), (2.35, 1.35, 1.0)])
@teil
def Mauer_Zinne_Bruch(): return summe([_zinne(35, 1, [(.3, 1.2, .35), (2.6, .9, .68)])] + [brocken(.36, 300 + i).schieb(1.7 + .4 * i, .35 + .1 * (i % 2), .12) for i in range(3)])
@teil
def Mauer_Bruestung():
    """niedrige, halb eingestuerzte Mauer"""
    N = wand(4, 1.05, [], .6, (.28, .36), (.5, 1.0), .14, 41, 0, .035); z = np.round(N.C[N.F[:, 0], 2] * 1e7).astype(int); _, inv = np.unique(z, return_inverse=True); c = N.V[N.F[:, 0]]; n = np.bincount(inv); mx = np.bincount(inv, c[:, 0]) / n; mz = np.bincount(inv, c[:, 2]) / n
    w = (mz > .55 + .5 * np.sin(mx * 1.9 + .6))[inv]; N.F = N.F[~w]; N.M = N.M[~w]; return summe([N] + [brocken(.3 + .06 * i, 320 + i).schieb(.9 + 1.1 * i, .5, .1) for i in range(3)])
@teil
def Mauer_Wand():
    """Kurtine 4 x 8 m, Oberkante bei z=0, oben ein Konsolfries, dazu ein Strebepfeiler"""
    L = [wand(4, 8, [], .6, (.42, .66), (.7, 1.5), .2, 51, 0, .035).schieb(0, 0, -8), rueckwand(4, 8, [], -.35, .5).schieb(0, 0, -8), quader(4, .5, .32, .04, rauh=.02, seed=3, masch=.16).schieb(2, .16, -.2)]
    for i in range(5): L.append(quader(.34, .55, .5, .06, zufall=.2 * i, rauh=.02, seed=i, masch=.11).schieb(.4 + .8 * i, .12, -.6))
    return summe(L)
@teil
def Mauer_Strebe():
    """Strebepfeiler an der Aussenseite, 8 m tief"""
    return summe([wand(1.3, 7.2, [], .9, (.45, .65), (.6, 1.3), .2, 55, 0, .035).schieb(-.65, .85, -8), quader(1.5, 1.1, .3, .06, rauh=.03, seed=2, masch=.14).rot('x', -24).schieb(0, .45, -.68)] + [wand(.9, 7.2, [], .3, (.45, .65), (.5, .9), .2, 56 + s, 0, .03).rot('z', 90 if s else -90).schieb(-.65 if s else .65, 0 if s else .85, -8) for s in (0, 1)])
@teil
def Mauer_Innen():
    """hohe Wand 4 x 6 m auf z=0, fuer Haeuser und Hallen"""
    L = [wand(4, 6, [], .5, (.34, .52), (.55, 1.2), .16, 61, 0, .028), rueckwand(4, 6, [], -.28, .4), leiste(np.array([[0, 5.6], [4, 5.6]]), .02, profil(.7), 1.0, 3), quader(4, .3, .5, .05, rauh=.02, seed=4, masch=.16).schieb(2, .06, .25)]
    B = wand(4, 6, [], .3, (.4, .6), (.6, 1.3), .2, 62, 0, .03).rot('z', 180, (2, -.3, 0)); return summe(L + [B])
FE = Bogen(2, .8, 1.9, 3.6, .8)
@teil
def Mauer_Innen_Fenster():
    L = [wand(4, 6, [FE], .7, (.34, .52), (.55, 1.2), .16, 63, 0, .028), rueckwand(4, 6, [FE], -.35, .2), leiste(FE.linie(-.02), .02, profil(.8), .5, 1), leiste(np.array([[0, 5.6], [4, 5.6]]), .02, profil(.7), 1.0, 3), quader(4, .3, .5, .05, rauh=.02, seed=4, masch=.16).schieb(2, .06, .25)]
    for z in (2.3, 2.8, 3.3, 3.8): L.append(rohr([(1.55, -.4, z), (2, -.4, z), (2.45, -.4, z)], .013, 6, METALL))
    for x in (1.8, 2.2): L.append(rohr([(x, -.4, 1.85), (x, -.4, 4.3)], .013, 6, METALL))
    return summe(L)
TB = Bogen(4, 3.4, 0, 2.7, 1.5)
@teil
def Mauer_Tor():
    """8 m breite Torwand, Durchgang 3.4 m in der Mitte, beidseitig gleich"""
    L = [wand(8, 6, [TB], .9, (.36, .55), (.6, 1.3), .16, 71, 0, .03).schieb(0, .45, 0), rueckwand(8, 6, [TB], 0., .2)]
    for s in (0, 1):
        for d, v, k in ((0, .47, 1.1), (.34, .52, 1.0)): b = leiste(TB.linie(d), v, profil(k), .55, 5 + s); L.append(b.rot('z', 180, (4, 0, 0)) if s else b)
        b = leiste(np.array([[0, 5.6], [8, 5.6]]), .47, profil(.7), 1.0, 3); L.append(b.rot('z', 180, (4, 0, 0)) if s else b)
    return summe(L)
@teil
def Mauer_Tuer():
    """Tuerfluegel: Angel bei x=0, reicht bis 1.7, Bogenkante; Holzbohlen mit Eisenbaendern"""
    L = []; g = np.linspace(0, 1.7, 6)
    for i, (a, b) in enumerate(zip(g[:-1], g[1:])):
        za, zb = (2.7 + A.bogenhoehe(1.7 - x, 3.4, 1.5) for x in (a + .006, b - .006)); q = quader(b - a - .008, .14, 1, .015, zufall=.15 + .17 * i, masch=.045).mat(HOLZ); t = q.V[:, 2] + .5; h = za + (zb - za) * (q.V[:, 0] / (b - a) + .5); q.V[:, 2] = .03 + t * (h - .06); q.V[:, 0] += (a + b) / 2; q.V[:, 1] += .006 * rausch(q.V * [22, 1, 1.2], 1, i); L.append(q)
    for z in (.45, 1.5, 2.55):
        for v in (1, -1):
            L.append(quader(1.66, .03, .17, .008, masch=.07).mat(METALL).schieb(.84, v * .083, z))
            for x in np.linspace(.12, 1.56, 7): k = kugel(.026, 8, METALL).skal(1, .8, 1).schieb(x, v * .1, z); k.C[:, 1] = 1; L.append(k)
    w = np.linspace(0, 2 * pi, 33)[:-1]
    for v in (1, -1): L.append(zug(np.c_[1.42 + np.cos(w) * .1, np.full(32, v * .125), 1.2 + np.sin(w) * .1], kreis(.014, 8), zu_pfad=True, oben=(0, 1, 0), m=METALL)); L.append(quader(.16, .05, .16, .02, masch=.05).mat(METALL).schieb(1.42, v * .09, 1.31))
    return summe(L).rauh(.003, 6, 3, 1)
@teil
def Mauer_Gitter():
    """Fallgitter fuer das Tor, Mitte x=0"""
    L = []
    for x in np.linspace(-1.6, 1.6, 9): L.append(quader(.07, .07, 4.2, .012, masch=.3).mat(METALL).schieb(x, 0, 2.15)); L.append(rohr([(x, 0, .1), (x, 0, -.02)], .045, 6, METALL, skal=[1, .1]))
    for z in np.linspace(.4, 3.9, 8): L.append(quader(3.4, .05, .09, .012, masch=.2).mat(METALL).schieb(0, .045, z))
    return summe(L)
@teil
def Mauer_Treppe():
    """4 m lang, 4 m breit, steigt nach +x um 2 m"""
    r = np.random.default_rng(4); L = []; k = 12
    for i in range(k):
        g = np.r_[-2.0, np.sort(r.uniform(-1.1, 1.1, 2)), 2.0]
        for a, b in zip(g[:-1], g[1:]):
            if b - a > .08: L.append(quader(4 / k + .06, b - a - .012, .5, .03, zufall=r.random(), rauh=.018, seed=int(r.integers(999)), masch=.12).schieb((i + .5) * 4 / k, (a + b) / 2, (i + 1) * 2 / k - .25 + r.uniform(-.006, .006)))
    return summe(L)
@teil
def Mauer_Planken():
    """lose Bohlen, 4 x 3 m, Oberkante um z=0.1"""
    r = np.random.default_rng(5); L = []; y = -1.5
    while y < 1.4: b = r.uniform(.2, .3); q = quader(4 + r.uniform(-.5, .4), b - .02, .06, .008, zufall=r.random(), masch=.09).mat(HOLZ); q.V[:, 2] += .008 * rausch(q.V * [1.5, 26, 1], 1, 3); L.append(q.rot('z', r.normal() * 1.4).rot('y', r.normal() * .5).schieb(2 + r.uniform(-.15, .15), y + b / 2, .06 + r.uniform(0, .015))); y += b
    for x in (.6, 3.3): L.append(quader(.16, 3.2, .08, .01, masch=.1).mat(HOLZ).schieb(x, 0, .012))
    L.append(quader(3.4, .24, .06, .01, masch=.1).mat(HOLZ).rot('z', 24).schieb(2, .1, .13)); return summe(L)
@teil
def Mauer_Dach():
    """4 m Dachstueck fuer 12 m breite Haeuser: Mitte y=0, Traufe z=0, First z=5.2. Unten Balken und Bretter, oben Ziegel"""
    L = []; r = np.random.default_rng(8); n = np.hypot(6.6, 5.7); st = np.degrees(np.arctan2(5.7, 6.6))
    for s in (-1, 1):
        for i in range(17):
            for j in range(9):
                q = quader(4 / 9 - .012, .62, .05, .012, n=3, zufall=r.random()).mat(HOLZ if False else GOLD); q.rot('x', -4 + r.normal() * .8).schieb((j + .5 + .5 * (i % 2)) * 4 / 9 % 4, -n + .3 + i * n / 17, .10); q.rot('x', st).schieb(0, 0, 5.2); L.append(q.spiegel(1) if s > 0 else q)
        for x0 in (0, 1, 2, 3):
            for j in range(9): q = quader(.98, n / 9 - .02, .04, .006, n=3, zufall=r.random()).mat(HOLZ).schieb(x0 + .5, -n + (j + .5) * n / 9, .02).rot('x', st).schieb(0, 0, 5.2); L.append(q.spiegel(1) if s > 0 else q)
        q = quader(.26, n, .3, .03, masch=.2).mat(HOLZ).schieb(2, -n / 2, -.16).rot('x', st).schieb(0, 0, 5.2); L.append(q.spiegel(1) if s > 0 else q)
    L += [quader(.28, 12.4, .34, .03, masch=.2).mat(HOLZ).schieb(2, 0, .1), quader(.22, .22, 4.7, .03, masch=.2).mat(HOLZ).schieb(2, 0, 2.5), quader(4.1, .24, .26, .03, masch=.2).mat(HOLZ).schieb(2, 0, 4.9), rohr([(0, 0, 5.32), (2, 0, 5.30), (4, 0, 5.32)], .16, 10, GOLD)]; return summe(L)
@teil
def Mauer_Giebel():
    """Giebeldreieck zum Dach, 12 m breit, Mitte x=0, Unterkante z=0, von beiden Seiten"""
    N = wand(12.6, 5.6, [], .6, (.4, .6), (.6, 1.3), .2, 95, 0, .03).schieb(-6.3, .3, 0); z = np.round(N.C[N.F[:, 0], 2] * 1e7).astype(int); _, inv = np.unique(z, return_inverse=True); c = N.V[N.F[:, 0]]; n = np.bincount(inv); mx = np.bincount(inv, np.abs(c[:, 0])) / n; mz = np.bincount(inv, c[:, 2]) / n; w = (mz > 5.0 - mx * .86)[inv]; N.F = N.F[~w]; N.M = N.M[~w]
    D = np.array([[-6.1, .0, 0], [6.1, 0, 0], [0, 0, 5.2]]); K = Netz(D, [[0, 1, 2]]); return summe([N, faerb(K, .3), faerb(K.kopie().dreh_um(), .3)])

# ---------- Tuerme ----------
def rundwand(r, d, z0, z1, kurs=(.42, .6), lang=1.1, seed=0, loch=None, masch=.17, innen=False, rauh=.025):
    """runde Mauer aus Bloecken; loch(w,z) in Grad laesst Bloecke weg"""
    q = np.random.default_rng(seed); L = []; z = z0; k = 0
    while z < z1 - .02:
        h = min(q.uniform(*kurs), z1 - z); h = z1 - z if z1 - z - h < .2 else h; n = max(6, int(round(2 * pi * r / lang))); g = np.arange(n + 1) * 360 / n + (k % 2) * 180 / n + q.uniform(-1, 1)
        for a, b in zip(g[:-1], g[1:]):
            if loch:
                R_ = loch((a + b) / 2, z + h / 2, (b - a) / 2)
                if R_ is True: continue
                if R_: a, b = R_
            L.append(sektor(r - d, r + q.uniform(-.015, .02), a + .25 / r, b - .25 / r, z + .006, z + h - .006, zuf=q.random(), seed=int(q.integers(9999)), masch=masch, rauh=rauh, fase=.035))
        z += h; k += 1
    return summe(L)
def ringprofil(r, z, pr, n=96, m=STEIN): return drehteil([(r + a, z + b) for a, b in pr], n, m=m).rauh(.015, 2, 3, int(z * 10) % 50)
WULST = [(-.3, 0), (.02, 0), (.10, .05), (.16, .13), (.16, .22), (.10, .30), (.04, .34), (-.3, .36)]
def krone(r, z, n, seed, d=.6, h=.95):
    """Konsolkranz mit Zinnen"""
    q = np.random.default_rng(seed); L = [ringprofil(r, z, [(-.4, 0), (.05, 0), (.2, .25), (.26, .3), (.42, .55), (.48, .6), (.48, .95), (-.4, .95)])]; R1 = r + .48; k = int(round(2 * pi * r / .8))
    for i in range(k): a = 360 / k; L.append(sektor(r - .1, r + .44, i * a, i * a + a * .5, z - .12, z + .5, zuf=q.random(), seed=i, masch=.14))
    a = 360 / n
    for i in range(n): L.append(sektor(R1 - d, R1, i * a, i * a + a, z + .95, z + 1.55, zuf=q.random(), seed=i, masch=.15)); L.append(sektor(R1 - d, R1 + .02, i * a, i * a + a * .56, z + 1.55, z + 1.55 + h * q.choice([1, 1, .9, .5]), zuf=q.random(), seed=i + 50, masch=.15, rauh=.03))
    return summe(L)
def kegel(r, h, z, seed=0, reihen=None, steil=1.25):
    """Kegeldach aus Ziegelreihen (Slot Gold = Dachziegel), unten leicht ausgestellt"""
    q = np.random.default_rng(seed); k = reihen or int(h / .55); t = np.linspace(0, 1, k + 1); R_ = lambda x: r * (1 - x) ** steil * (1 - .0) + .06; L = [drehteil([(R_(x) - .05, z + x * h) for x in np.linspace(0, 1, 24)], 40, m=GOLD)]; faerb(L[0], .35)
    for i in range(k):
        a, b = t[i], min(1, t[i + 1] + .03); n = max(7, int(2 * pi * R_(a) / .5)); g = 2 * pi / n; o = (i % 2) * g / 2
        for j in range(n):
            w = np.array([o + j * g + .03 * g, o + (j + .5) * g, o + (j + .97) * g]); d = q.uniform(.0, .035); u = np.stack([np.stack([(R_(x) + e) * np.cos(w), (R_(x) + e) * np.sin(w), np.full(3, z + x * h + f)], -1) for x, e, f in ((a, -.03, -.03), (a, .07 + d, -.02), (a, .09 + d, .02), (b, .02, 0))]); u[:3, 1, 2] -= .07; N = flaeche(u, M=GOLD); N = N if (N.normalen()[7] * [cos(w[1]), sin(w[1]), 0]).sum() > 0 else N.dreh_um(); L.append(faerb(N, .8, .0, q.random()))
    L += [rohr([(0, 0, z + h - .4), (0, 0, z + h + 1.0)], .07, 8, METALL, skal=[1, .2]), kugel(.17, 14, METALL).schieb(0, 0, z + h + .1)]; return summe(L)
def schlitz(ws, z0, z1, b=3.):
    def f(w, z, h):
        if not z0 < z < z1: return False
        for s in ws:
            d = (w - s + 180) % 360 - 180
            if abs(d) < b: return True
        return False
    return f
@teil
def Mauer_Turm():
    """Wehrturm r=4.2, von z=-14 bis 7, Zinnenkranz"""
    return summe([rundwand(4.2, .7, -14, 5.2, (.5, .7), 1.3, 1, schlitz((20, 140, 260), 1.0, 2.6), .22), drehteil([(3.7, -14), (3.7, 5.6)], 48).mat(METALL), ringprofil(4.2, -1.2, WULST), ringprofil(4.2, 3.2, WULST), drehteil([(4.4, 6.1), (.01, 6.15)], 40)] + [krone(4.2, 5.2, 14, 2)])
@teil
def Mauer_Spitzturm():
    """Turm r=4.6 mit hohem Kegeldach, z=-14 bis rund 22"""
    return summe([rundwand(4.6, .7, -14, 6, (.5, .7), 1.3, 3, schlitz((0, 90, 180, 270), 2.4, 4.2), .22), drehteil([(4.1, -14), (4.1, 6)], 48).mat(METALL), ringprofil(4.6, .4, WULST), ringprofil(4.6, 5.0, WULST)] + [sektor(4.5, 5.2, i * 10, i * 10 + 5, 5.4, 6.1, zuf=.1 * (i % 9), seed=i, masch=.16) for i in range(36)] + [ringprofil(5.2, 6.1, [(-.6, 0), (.05, 0), (.1, .1), (.1, .25), (-.6, .3)]), kegel(5.5, 15.5, 6.3, 4)])
@teil
def Mauer_Tuermchen():
    """gedrungenes Zinnentuermchen r=1.35 mit Wuelsten wie am Wehrgang, 6.2 m hoch"""
    r = 1.35; L = [rundwand(r, .5, 0, 4.1, (.42, .55), .8, 5, None, .13), drehteil([(r - .4, 0), (r - .4, 4.6)], 24)]; k = lambda z, f: ringprofil(r, z, [(a * f, b * f) for a, b in WULST], 64)
    L += [ringprofil(r, 0, [(-.4, 0), (.34, 0), (.34, .25), (.24, .32), (.24, .5), (.12, .6), (.12, .72), (.0, .8), (-.4, .8)], 64), k(2.6, .7), k(3.75, 1), k(4.05, 1.4), ringprofil(r, 4.5, [(-.4, 0), (.2, 0), (.36, .15), (.36, .45), (-.6, .45)], 64), drehteil([(r + .2, 4.94), (.01, 4.95)], 32)]
    q = np.random.default_rng(2)
    for i in range(8): L.append(sektor(r - .12, r + .36, i * 45, i * 45 + 44.5, 4.95, 5.3, zuf=q.random(), seed=i, masch=.12)); L.append(sektor(r - .12, r + .36, i * 45, i * 45 + 26, 5.3, 5.3 + q.uniform(.35, .6), zuf=q.random(), seed=i + 9, masch=.12, rauh=.03))
    return summe(L)
@teil
def Mauer_Plattform():
    """runde Turmplattform r=7.6, Oberkante z=0, darunter der Turm bis -14"""
    q = np.random.default_rng(6); L = []; rr = [.02, 1.1, 2.0, 2.9, 3.8, 4.8, 5.8, 6.8, 7.7]
    for j, (a, b) in enumerate(zip(rr[:-1], rr[1:])):
        n = max(5, int(2 * pi * (a + b) / 2 / 1.0)); o = q.uniform(0, 40)
        for i in range(n): L.append(sektor(a + .012, b - .012, o + 360 * i / n + .15 / b, o + 360 * (i + 1) / n - .15 / b, -.3, q.uniform(-.03, .012), zuf=q.random(), seed=int(q.integers(999)), masch=.17, rauh=.018))
    L += [rundwand(7.6, .7, -14, -.9, (.55, .75), 1.4, 7, None, .24), drehteil([(7.1, -14), (7.1, -.2), (.01, -.2)], 48), ringprofil(7.6, -5, WULST), ringprofil(7.6, -1.0, [(-.6, 0), (.05, 0), (.3, .3), (.42, .4), (.42, .85), (-.6, .85)])]; k = 58
    for i in range(k): L.append(sektor(7.5, 8.0, i * 360 / k, (i + .5) * 360 / k, -1.3, -.6, zuf=q.random(), seed=i, masch=.17))
    return summe(L)
@teil
def Mauer_Raum():
    """Runder Raum r=5.5, Tuer nach +x (3.4 m breit), Kuppel mit Rippen, aussen Kegeldach"""
    bg = lambda z: 1.72 if z < 2.7 else (A.bogenhoehe(np.array([0.]), 3.4, 1.5)[0] + 2.7 > z and max([u for u in np.linspace(0, 1.7, 60) if 2.7 + A.bogenhoehe(np.array([u]), 3.4, 1.5)[0] > z] or [0]) or 0)
    def loch(w, z, h):
        w = (w + 180) % 360 - 180
        if 0 <= z < 4.35:
            g = np.degrees(np.arcsin(min(1, bg(z) / 5.9)))
            if g > 0:
                a, b = w - h, w + h
                if abs(w) < g and a > -g - 1 and b < g + 1: return True
                if a < g < b: return (g, b) if b - g > 2 else True
                if a < -g < b: return (a, -g) if -g - a > 2 else True
        for s in (60, 120, 180, 240, 300):
            if abs((w - s + 180) % 360 - 180) < 3.2 and 2.6 < z < 4.3: return True
        return False
    L = [rundwand(5.95, .45, 0, 5.4, (.36, .5), .95, 11, loch, .14), rundwand(6.45, .5, -14, 6.2, (.45, .65), 1.2, 12, loch, .2)]; q = np.random.default_rng(3)
    # Pfeiler, Gesims, Rippen, Kuppel
    for i in range(8):
        w = i * 45 + 22.5; L.append(H.sektor(5.12, 5.55, w - 3.2, w + 3.2, 0, 4.5, zuf=q.random(), seed=i, masch=.15)); L.append(H.sektor(5.0, 5.6, w - 4.4, w + 4.4, 0, .5, zuf=q.random(), seed=i, masch=.14)); L.append(H.sektor(4.95, 5.6, w - 4.6, w + 4.6, 4.4, 4.75, zuf=q.random(), seed=i + 9, masch=.14))
        t = np.linspace(0, pi / 2 * .93, 24); a = np.radians(w); p = np.c_[np.cos(t) * 5.25 * cos(a), np.cos(t) * 5.25 * sin(a), 4.7 + np.sin(t) * 3.6]; L.append(zug(p, [(-.18, -.2), (-.18, .1), (-.08, .22), (.08, .22), (.18, .1), (.18, -.2)], oben=np.c_[-np.cos(t) * cos(a), -np.cos(t) * sin(a), -np.sin(t)]))
    t = np.linspace(0, pi / 2, 26); K = drehteil(np.c_[np.maximum(np.cos(t) * 5.55, .01), 4.6 + np.sin(t) * 3.7], 72); K = K if K.normalen()[500] @ [0, 0, -1.] > 0 else K.dreh_um(); K.C[:, 2] = np.floor(np.arctan2(K.V[:, 1], K.V[:, 0]) * 6) % 7 / 7; L.append(K.rauh(.05, 1.6, 4, 2))
    k = drehteil([(5.56, 4.55), (5.2, 4.55), (5.05, 4.65), (5.05, 4.85), (5.2, 4.95), (5.56, 4.95)], 72); L += [k if k.normalen()[72 // 2 * 6 + 2] @ np.r_[k.V[72 // 2 * 6 + 2][:2], 0] < 0 else k.dreh_um()]
    rr = [.02, 1.0, 1.9, 2.8, 3.7, 4.6, 5.7]
    for j, (a, b) in enumerate(zip(rr[:-1], rr[1:])):
        n = max(5, int(2 * pi * (a + b) / 2 / .95))
        for i in range(n): L.append(sektor(a + .01, b - .01, 360 * i / n + .1, 360 * (i + 1) / n - .1, -.3, q.uniform(-.012, .008), zuf=q.random(), seed=int(q.integers(999)), masch=.15))
    L.append(boden(1.6, 3.4, seed=4, masch=.14).schieb(5.4, 0, 0))
    # Torgewaende aussen und innen
    B = Bogen(0, 3.4, 0, 2.7, 1.5); g = summe([leiste(B.linie(0), 0, profil(1.1, 1.5), .5, 3), leiste(B.linie(.36), .0, profil(1.0, 1.9), .55, 4)]).rot('z', -90); L.append(g.kopie().schieb(6.42, 0, 0)); L.append(leiste(B.linie(0), 0, profil(.9), .5, 5).rot('z', 90).schieb(5.55, 0, 0)); c = B.linie(0, 24); P = np.stack([np.c_[np.full(len(c), x), c[:, 0], c[:, 1]] for x in np.linspace(5.4, 6.5, 8)]); N = flaeche(P); m = N.V[N.F[:, :3]].mean(1); v = N.V[N.F[:, :3]]; no = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); N = N.dreh_um() if ((m - [0, 0, 2.])[:, 1:] * no[:, 1:]).sum() > 0 else N; L.append(N.rauh(.02, 1.6, 4, 2))
    L += [ringprofil(6.45, 5.2, WULST), ringprofil(6.45, -.6, WULST)] + [sektor(6.3, 7.1, i * 8, i * 8 + 4, 5.7, 6.4, zuf=q.random(), seed=i, masch=.17) for i in range(45)] + [ringprofil(7.1, 6.4, [(-.8, 0), (.05, 0), (.1, .1), (.1, .25), (-.8, .3)]), kegel(7.4, 16, 6.6, 9)]
    return summe(L)

# ---------- Ausstattung ----------
@teil
def Mauer_Aschebecken():
    """grosser, flacher Steinbehaelter voller Asche: Rand r=1.95 h=.62, Stufe rundum r=2.55 h=.3"""
    q = np.random.default_rng(1); L = []
    for i in range(16): L.append(sektor(1.7, 2.55, i * 22.5 + .2, i * 22.5 + 22.3, 0, .3, zuf=q.random(), seed=i, masch=.09))
    for i in range(12): L.append(sektor(1.55, 1.98, i * 30 + .3, i * 30 + 29.7, .28, .64 + q.uniform(-.012, .012), zuf=q.random(), seed=i + 20, masch=.07, fase=.045, rauh=.014)); L.append(zeichen(i * 3 + 1, .2, .013, .014, GLUT).rot('z', 180).schieb(0, -1.985, .37).rot('z', i * 30 + 15))
    n = 90; g = np.linspace(-1.7, 1.7, n); X, Y = np.meshgrid(g, g, indexing='ij'); r = np.hypot(X, Y); p = np.c_[X.ravel(), Y.ravel(), 0 * X.ravel()]; h = .52 + .07 * np.cos(np.clip(r / 1.7, 0, 1) * pi / 2) + .10 * fbm(p, 1.9, 5, 2).reshape(n, n) + .018 * fbm(p, 12, 4, 5).reshape(n, n); N = flaeche(np.stack([X, Y, h], -1), M=WACHS); N = N if N.normalen()[n * n // 2, 2] > 0 else N.dreh_um(); c = N.V[N.F[:, 0]]; ok = np.hypot(c[:, 0], c[:, 1]) < 1.68; N.F = N.F[ok]; N.M = N.M[ok]; L.append(faerb(N, 1, 0, .5))
    for i in range(16): a = q.uniform(0, 2 * pi); d = q.uniform(.5, 1.45); L.append(A.knochen(q.uniform(.12, .3), .010).rot('y', q.normal() * 12).rot('z', q.uniform(0, 360)).schieb(cos(a) * d, sin(a) * d, .60))
    for i in range(26): a = q.uniform(0, 2 * pi); d = q.uniform(1.0, 1.5); L.append(brocken(q.uniform(.03, .08), i, 3).schieb(cos(a) * d, sin(a) * d, .58).mat(GLUT if i % 5 == 0 else STEIN))
    return summe(L)
@teil
def Mauer_Teleportstein():
    """Reisestein im Ringhort: gespaltener Menhir mit gebrochenem Ring, davor die Platte zum Knien. Vorderseite +y"""
    r = np.random.default_rng(7); N = quader(1.25, .7, 3.0, .16, masch=.07, rauh=.07, seed=3, f=1.3).schieb(0, 0, 1.45); t = np.clip(N.V[:, 2] / 3, 0, 1); N.V[:, 0] *= 1.08 - .42 * t ** 1.6; N.V[:, 1] *= 1.05 - .25 * t; N.V[:, 0] += .10 * t ** 2; spalt = np.exp(-((N.V[:, 0] - .16 * np.sin(N.V[:, 2] * 2.6) - .05) / .035) ** 2) * (N.V[:, 1] > 0) * glatt(.7, 1.6, N.V[:, 2]); N.V[:, 1] -= spalt * .12; L = [N]
    z = np.linspace(.85, 2.85, 40); L.append(rohr(np.c_[.16 * np.sin(z * 2.6) + .05, .27 - .02 * z, z], .022, 7, GLUT, oben=(0, 1, 0), skal=np.sin(np.linspace(.2, pi - .2, 40)) ** .6 * (1 + .3 * np.sin(z * 31))))
    w = np.linspace(.5, 2 * pi - .3, 60) + pi / 2; L.append(zug(np.c_[np.cos(w) * .42, .34 + .03 * np.sin(w * 3), 1.75 + np.sin(w) * .42], [(-.05, -.05), (.05, -.05), (.06, .02), (0, .06), (-.06, .02)], oben=(0, 1, 0), m=GOLD))
    for i in range(5): L.append(zeichen(i * 3 + 2, .2, .013, .02, GLUT).schieb(-.4 + .2 * i, .385, .55))
    for i in range(3): L.append(quader(2.3 - .35 * i, 1.6 - .3 * i, .13, .035, rauh=.02, seed=i, masch=.08, zufall=.3 * i).rot('z', 2 * i - 2).schieb(0, .0, .05 + .11 * i))
    L += [quader(1.3, 1.05, .12, .04, rauh=.02, seed=9, masch=.07).schieb(0, 1.35, .045)] + [brocken(r.uniform(.12, .3), 400 + i).schieb(r.choice([-1, 1]) * r.uniform(.8, 1.3), r.uniform(-.7, .6), .1) for i in range(8)]; return summe(L)
def _beter(P, neig=.0):
    x, y, z = P.T; y = y - neig * z; Q = np.c_[x, y, z]; w = np.arctan2(y, x); falt = np.sin(w * 12 + 2 * np.sin(z * 3.2) + rausch(P, 1.6, 4) * 2) * .5 + .5; t = np.clip(z / 1.15, 0, 1); rad = (.42 - .16 * t + .07 * np.exp(-((t - .72) / .12) ** 2)) * np.sqrt(np.maximum(.06, 1 - np.clip((t - .74) / .26, 0, 1) ** 2.2)); lang = np.where(y < 0, 1.35, 1.12) - .28 * t; k = np.hypot(x / rad, (y + .06) / (rad * lang)); d = (k - 1) * rad * .8 + falt * .026 * (1.15 - t); d = np.maximum(d, np.maximum(-z, z - 1.12))
    kopf = vereine(ellipsoid(Q, (0, .17, 1.20), (.135, .16, .18)), kapsel(Q, (0, 0, 1.0), (0, .13, 1.2), .14), .08); kopf = np.maximum(kopf, -ellipsoid(Q, (0, .33, 1.13), (.08, .11, .12))); d = vereine(d, kopf, .07)
    for v in (-1, 1): d = vereine(d, vereine(kapsel(Q, (v * .25, .02, .92), (v * .28, .20, .62), .095, .09), kapsel(Q, (v * .28, .20, .62), (v * .04, .40, .84), .085, .06), .05) + falt * .008, .05)
    return vereine(d, vereine(ellipsoid(Q, (-.022, .43, .93), (.025, .045, .10)), ellipsoid(Q, (.022, .43, .93), (.025, .045, .10)), .01), .015)
@teil
def Mauer_Beter_A(): N = huelle(lambda P: _beter(P), (-.6, -.75, -.02), (.6, .65, 1.45), 130).mat(KNOCHEN); return summe([N.rauh(.006, 9, 4, 2), quader(1.0, 1.15, .14, .03, rauh=.015, seed=1).schieb(0, -.05, -.05)])
@teil
def Mauer_Beter_B(): N = huelle(lambda P: _beter(P, .32), (-.6, -.75, -.02), (.6, 1.15, 1.45), 130).mat(KNOCHEN); return summe([N.rauh(.006, 9, 4, 5), quader(1.05, 1.1, .12, .03, rauh=.015, seed=2).schieb(0, -.02, -.05)])
def _leib(P, a):
    """ausgemergelter Leib: Becken im Ursprung, waechst nach oben, beugt sich nach +y, ein Arm reckt sich"""
    d = vereine(kapsel(P, (0, 0, -.1), (0, .02, .22), .075, .062), ellipsoid(P, (0, .06, .47), (.135, .095, .19)), .09); d = vereine(d, ellipsoid(P, (0, -.0, -.02), (.12, .085, .1)), .06); rip = .008 * np.sin(P[:, 2] * 118 + P[:, 1] * 30) * (np.abs(P[:, 2] - .45) < .17); d = d + rip; d = np.maximum(d, -ellipsoid(P, (0, .16, .25), (.10, .07, .10)))
    d = vereine(d, kapsel(P, (0, .08, .62), (0, .16, .77), .038, .034), .04); d = vereine(d, vereine(ellipsoid(P, (0, .20, .88), (.072, .095, .095)), ellipsoid(P, (0, .27, .83), (.045, .05, .055)), .03), .02)
    for v in (-1, 1): d = np.maximum(d, -ellipsoid(P, (v * .03, .30, .885), (.018, .03, .016)))
    d = np.maximum(d, -ellipsoid(P, (0, .325, .805), (.02, .035, .028)))
    d = vereine(d, vereine(kapsel(P, (-.13, .05, .60), (-.30, .16, .82), .038, .028), kapsel(P, (-.30, .16, .82), (-.30, .32, 1.16), .027, .018), .02), .04); return vereine(d, vereine(kapsel(P, (.13, .05, .60), (.25, .10, .34), .037, .027), kapsel(P, (.25, .10, .34), (.16, .30, .16), .026, .018), .02), .04)
@teil
def Mauer_Leichenbaum():
    """Leiber, die zu Baeumen werden: verdrehte Staemme, oben ausgemergelte Koerper, aus den Haenden wachsen Aeste"""
    q = np.random.default_rng(11); L = []
    def ast(p, d, l, rad, t):
        k = 8; P = [np.array(p, float)]; d = np.array(d, float); d /= np.linalg.norm(d)
        for i in range(k): d = d + q.normal(size=3) * .24 + [0, 0, .06]; d /= np.linalg.norm(d); P.append(P[-1] + d * l / k)
        L.append(rohr(P, rad, 6, HOLZ, skal=np.linspace(1, .25, k + 1)))
        if t < 3:
            for i in range(3): j = q.integers(2, k + 1); e = d + q.normal(size=3) * .8; ast(P[j], e, l * q.uniform(.45, .75), rad * .5, t + 1)
    for (x, y), h, dr, s in (((0, 0), 3.5, 20, 1.5), ((.5, .35), 2.5, -35, 1.4), ((-.75, .1), 2.0, 70, 1.25), ((.15, -.6), 1.6, -100, 1.2)):
        t = np.linspace(0, 1, 22); a = q.uniform(0, 6); st = np.c_[x + (1 - t) * .3 * np.sin(a) + .16 * np.sin(t * 5 + a), y + (1 - t) * .3 * np.cos(a) + .16 * np.sin(t * 4.1 + a * 2), -.15 + t * (h + .1)]
        for m in range(3): f = np.c_[np.sin(t * 7 + m * 2.1), np.cos(t * 7 + m * 2.1), 0 * t] * .075; L.append(rohr(st + f * (1.35 - .7 * t)[:, None], .095, 9, HOLZ, skal=(1.5 - .7 * t) * (1 + .12 * np.sin(t * 40 + m))).rauh(.02, 7, 3, m))
        for m in range(4): w = m * 1.6 + a; L.append(rohr([st[0] + [0, 0, .5], st[0] + [cos(w) * .25, sin(w) * .25, .16], st[0] + [cos(w) * .75, sin(w) * .75, -.06]], .075, 7, HOLZ, skal=[1.2, .9, .2]))
        N = huelle(lambda P: _leib(P, 0), (-.42, -.2, -.25), (.4, .45, 1.25), 110).mat(KNOCHEN); N.C[:, 0] = .75; M = R('z', dr) @ R('x', q.uniform(-22, -5)); N.V = N.V @ M.T * s + st[-1]; L.append(N)
        for ha in ((-.30, .32, 1.16), (.16, .30, .16)): p = M @ np.array(ha) * s + st[-1]; ast(p, M @ np.array([-.2, .5, .8]) if ha[2] > 1 else M @ np.array([.2, .8, -.1]), 1.5 if ha[2] > 1 else .6, .034, 0 if ha[2] > 1 else 2)
    return summe(L)
@teil
def Mauer_Strauch():
    """duerre, helle Disteln"""
    q = np.random.default_rng(13); L = []
    for i in range(24):
        a = q.uniform(0, 2 * pi); h = q.uniform(.45, 1.15); s = q.uniform(.1, .5); t = np.linspace(0, 1, 6); p = np.c_[np.cos(a) * s * h * t ** 1.4 + q.normal() * .12, np.sin(a) * s * h * t ** 1.4 + q.normal() * .12, h * t]; L.append(rohr(p, .007, 4, WACHS, skal=np.linspace(1, .4, 6), kappen=False))
        for j in range(7): k = q.integers(2, 6); b = q.uniform(0, 2 * pi); l = q.uniform(.06, .2); e = p[k] + [np.cos(b) * l, np.sin(b) * l, l * .7]; L.append(rohr([p[k], e], .004, 3, WACHS, kappen=False)); L += [rohr([e, e + q.normal(size=3) * .035], .003, 3, WACHS, kappen=False) for _ in range(3)]
    return summe(L)
@teil
def Mauer_Fahne():
    """Stange 6 m mit zerrissener Fahne; UV 0..1 auf dem Tuch"""
    nu, nv = 110, 190; U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); l = 2.7 * (1 - .35 * np.abs(rausch(np.c_[U[:, 0] * 5, U[:, 0] * 0, U[:, 0] * 0], 1, 3)))[:, None] * (1 - .45 * U); P = np.stack([.06 + U * 1.9 * (1 - .12 * V), .16 * np.sin(U * 6 + V * 2) * U, 5.6 - U * .75 - V * l], -1); N = flaeche(P, M=STOFF); c = np.stack([V, U], -1).reshape(-1, 2); N.UV = np.stack([U * .9 + .05, V], -1).reshape(-1, 2)[N.F]; m = np.c_[U.ravel(), V.ravel(), 0 * U.ravel()][N.F].mean(1); w = rausch(m * [7, 3, 1], 1, 5) + .6 * rausch(m * [17, 9, 1], 1, 6) > .95 - .55 * np.maximum(m[:, 0], m[:, 1]) ** 2; N.F = N.F[~w]; N.M = N.M[~w]; N.UV = N.UV[~w]; N.C[:, 0] = 1; N.C[:, 1] = U.ravel()
    return summe([N, rohr([(0, 0, -.2), (.01, 0, 3), (0, 0, 6)], .045, 10, HOLZ), rohr([(0, 0, 5.95), (0, 0, 6.5)], .06, 8, METALL, skal=[1, .1]), rohr([(0, 0, 5.62), (.7, 0, 5.4)], .02, 6, HOLZ)])
@teil
def Mauer_Kiste():
    L = []; q = np.random.default_rng(2)
    for s in range(4):
        for i in range(4): L.append(quader(.9, .035, .2, .006, zufall=q.random(), masch=.09).mat(HOLZ).schieb(0, .45, .13 + i * .215).rot('z', s * 90))
        L.append(quader(.09, .09, .9, .01, masch=.1).mat(HOLZ).schieb(.44, .44, .46).rot('z', s * 90))
    for i in range(4): L.append(quader(.96, .23, .035, .006, zufall=q.random(), masch=.09).mat(HOLZ).schieb(0, -.36 + i * .24, .92))
    return summe(L)
@teil
def Mauer_Fass():
    L = [];
    for i in range(18): w = np.linspace(0, 1, 12); r = .30 + .075 * np.sin(w * pi); a = i * 20; N = zug(np.c_[r, 0 * r, w * .95], [(-.056, -.012), (.056, -.012), (.054, .014), (-.054, .014)], oben=(1, 0, 0), skal=r / .345, m=HOLZ); N.C[:, 2] = (i * .37) % 1; L.append(N.rot('z', a))
    for z in (.1, .3, .65, .85): r = .315 + .075 * sin(z / .95 * pi); L.append(drehteil([(r - .01, z - .025), (r + .006, z - .025), (r + .006, z + .025), (r - .01, z + .025)], 30, m=METALL))
    L.append(drehteil([(.31, .9), (.01, .9)], 24, m=HOLZ)); return summe(L)
@teil
def Mauer_Tisch(): return summe([quader(2.4, .24, .07, .01, zufall=.2 * i, masch=.1).mat(HOLZ).schieb(0, -.38 + .25 * i, .84) for i in range(4)] + [quader(.12, .12, .8, .015, masch=.1).mat(HOLZ).schieb(x, y, .4) for x in (-1.05, 1.05) for y in (-.36, .36)] + [quader(2.0, .08, .1, .01, masch=.1).mat(HOLZ).schieb(0, 0, .3)])
@teil
def Mauer_Scherbe():
    """grosse Scherbe: gebrochenes Ringstueck aus Stahl mit gluehender Bruchkante"""
    q = np.random.default_rng(3); N = quader(.12, .07, .3, .02, masch=.02, rauh=.01, seed=2, f=8).mat(METALL); t = (N.V[:, 2] + .15) / .3; N.V[:, 0] *= 1.1 - .85 * np.clip(t, 0, 1) ** 1.3; N.V[:, 0] += .05 * np.sin(t * 2.4); L = [N.schieb(0, 0, .16)]
    for i in range(3): b = quader(.05, .04, .12 + .03 * i, .012, masch=.02, rauh=.006, seed=i, f=10).mat(METALL); b.V[:, 0] *= 1.1 - (b.V[:, 2] + .07) * 5; L.append(b.rot('y', 28 - 30 * i).schieb(-.06 + .06 * i, .03 * (i - 1), .07))
    L.append(rohr([(-.02, .037, .05), (.0, .040, .14), (.03, .034, .24), (.045, .02, .3)], .006, 6, GLUT)); return summe(L)

# ---------- Ferne: Burg, Dom, Daecher. Slots: Stein, Gold = Dach, Metall = dunkle Fenster ----------
rf = np.random.default_rng(77)
def f_fenster(b, h): w = b / 2; return Netz([[-w, 0, 0], [w, 0, 0], [w, 0, h - b * .9], [0, 0, h], [-w, 0, h - b * .9]], [[0, 1, 2, 4], [4, 2, 3, -1]], None, METALL).dreh_um()
def f_reihe(x0, x1, z, b, h, y, abst):
    n = max(1, int((x1 - x0) / abst)); return [f_fenster(b, h).schieb(x0 + (i + .5) * (x1 - x0) / n, y, z) for i in range(n)]
def f_turm(r, h, dach=2.6, n=14, zinnen=False, fen=True, kl=True, seed=None):
    z = h; p = [(r * 1.12, 0), (r * 1.12, h * .06), (r, h * .08)]
    for k in np.arange(.25, .95, max(.14, 7 / max(h, 8))): p += [(r, h * k), (r * 1.07, h * k + .15), (r * 1.07, h * k + .55), (r, h * k + .7)]
    p += [(r, h - r * .7), (r * 1.22, h - r * .25), (r * 1.22, h + r * .08), (r * .9, h + r * .08), (.01, h + r * .08)]; L = [faerb(drehteil(p, n), 1, .3, rf.random())]
    if fen:
        for k in np.arange(.2, .96, max(.10, 6 / max(h, 8))):
            for j in range(max(3, int(r * 1.3))): L.append(f_fenster(min(.9, r * .3), min(2.6, r * .9)).schieb(0, r * 1.012, h * k).rot('z', j * 360 / max(3, int(r * 1.3)) + 37 * k))
    if dach: k = np.linspace(0, 1, 7); D = drehteil(np.c_[r * 1.3 * (1 - k) ** 1.12 + .02, h + r * dach * k], n, m=GOLD); L += [faerb(D, .8, 0, rf.random()), rohr([(0, 0, h + r * dach * .97), (0, 0, h + r * dach + r * .6)], r * .035 + .03, 5, METALL, skal=[1, .2])]
    if zinnen or not dach: L += [quader(r * .34, r * .2, r * .4, .02, n=2).schieb(0, r * 1.12, h + r * .25).rot('z', i * 360 / 10) for i in range(10)]
    if kl and r > 3:
        for i in range(4): L.append(f_turm(r * .22, r * 1.5, 3.2, 8, False, False, False).schieb(cos(i * pi / 2 + .6) * r * 1.12, sin(i * pi / 2 + .6) * r * 1.12, h - r * 1.0))
    return summe(L)
def f_block(l, t, h, dach=0., fen=True, streben=True, kl=True):
    """Baukoerper l x t x h um x/y-Mitte; dach > 0: Satteldach laengs x"""
    L = [faerb(quader(l, t, h, .15, n=2), 1, .3, rf.random()).schieb(0, 0, h / 2)]
    for s in (0, 1):
        T = []
        for z in np.arange(h * .12, h - 4, 6.5 + rf.random() * 2): T += f_reihe(-l / 2 + 1, l / 2 - 1, z, 1.0, 3.6, t / 2 + .06, 3.0) if fen else []; T.append(quader(l + .5, .5, .5, .08, n=2).schieb(0, t / 2 + .1, z - .8))
        if streben:
            n = max(2, int(l / 5.5))
            for i in range(n + 1): x = -l / 2 + i * l / n; T.append(quader(.9, 1.7, h * .93, .1, n=2, zufall=rf.random()).schieb(x, t / 2 + .5, h * .465)); T.append(f_turm(.5, 1.6, 4.4, 6, False, False, False).schieb(x, t / 2 + .6, h * .93))
        T += [quader(1.1, .5, 1.2, .05, n=2).schieb(x, t / 2 + .05, h + .4) for x in np.arange(-l / 2 + 1, l / 2, 2.2)]; T = summe(T); L.append(T.rot('z', 180) if s else T)
    for s in (0, 1): T = f_reihe(-t / 2 + 1, t / 2 - 1, h * .3, 1.0, 3.6, l / 2 + .06, 3.) + f_reihe(-t / 2 + 1, t / 2 - 1, h * .65, 1., 3.6, l / 2 + .06, 3.); L.append(summe(T).rot('z', 90 if s else -90))
    if dach: D = Netz([[-l / 2 - .5, -t / 2 - .6, h], [l / 2 + .5, -t / 2 - .6, h], [l / 2 + .5, 0, h + dach], [-l / 2 - .5, 0, h + dach], [-l / 2 - .5, t / 2 + .6, h], [l / 2 + .5, t / 2 + .6, h]], [[0, 1, 2, 3], [3, 2, 5, 4]], None, GOLD); G = Netz([[-l / 2, -t / 2, h], [-l / 2, t / 2, h], [-l / 2, 0, h + dach], [l / 2, -t / 2, h], [l / 2, t / 2, h], [l / 2, 0, h + dach]], [[0, 2, 1, -1], [3, 4, 5, -1]]); L += [faerb(D, .85, 0, rf.random()), G] + [f_turm(.35, .8, 4, 5, False, False, False).schieb(x, 0, h + dach - .5) for x in np.arange(-l / 2, l / 2 + .1, 4)]
    if kl: L += [f_turm(min(l, t) * .11, h * 1.08, 3.6, 9, False, True, False).schieb(sx * l / 2, sy * t / 2, 0) for sx in (-1, 1) for sy in (-1, 1)]
    return summe(L)
def f_bogen(p, q, dick, hoehe):
    """Strebebogen oder Bruecke von p nach q"""
    p, q = np.array(p, float), np.array(q, float); t = np.linspace(0, 1, 13); c = p + (q - p) * t[:, None]; o = c + 0; u = c - np.array([0, 0, 1]) * (hoehe * (1 - np.sin(t * pi) ** .8) + dick)[:, None]; d = q - p; n = np.array([-d[1], d[0], 0]); n = n / np.linalg.norm(n) * dick * .45; P = np.stack([o + n, u + n, u - n, o - n], 1); return richte(flaeche(P, zu_v=True))
@teil
def Mauer_Burg():
    """Die Burg: zwei Spitzen mit Bruecke, darunter Terrassen, Tuerme, Kapellen. Blickseite -x, Hoehe rund 190 m"""
    global rf; rf = np.random.default_rng(77); L = []
    def setz(N, x, y, z, w=0): L.append(N.rot('z', w).schieb(x, y, z))
    # Felsensockel
    S = drehteil([(158, -90), (142, -50), (128, -18), (104, -2), (84, 12), (.01, 30)], 90); S.V *= [.8, 1.15, 1]; w = rausch(S.V, .03, 2) * 14; S.V[:, :2] *= (1 + w / 130)[:, None]; L.append(S)
    # Terrassen: Ringe aus Baukoerpern und Tuermen, nach innen hoeher
    for ring, (r, z, hm, n) in enumerate(((116, -14, 30, 40), (98, 2, 40, 34), (80, 14, 50, 28), (62, 26, 62, 22), (45, 40, 76, 14))):
        for i in range(n):
            a = 2 * pi * (i + rf.uniform(-.2, .2)) / n; x, y = cos(a) * r * .8, sin(a) * r * 1.15; h = hm * rf.uniform(.7, 1.25)
            if x > 45: continue                                       # Rueckseite sieht niemand
            g = np.degrees(a) + 90
            if (i + ring) % 3 == 0: setz(f_turm(rf.uniform(3.2, 5.6), h * 1.35, rf.uniform(2.4, 3.6), 14, rf.random() < .2), x, y, z - 6)
            else: setz(f_block(rf.uniform(15, 24), rf.uniform(9, 14), h, rf.choice([0, 7, 10, 12]) if ring < 4 else 9, kl=rf.random() < .6), x, y, z - 6, g)
            if ring < 4 and rf.random() < .6: b = r - 17; setz(f_turm(rf.uniform(1.3, 2.4), h * 1.6, 4.2, 10, False), x * .94, y * .94, z - 6); L.append(f_bogen((x, y, z + h * .75), (cos(a) * b * .8, sin(a) * b * 1.15, z + h * 1.15), 1.4, 9))
    # die beiden Spitzen
    for y, h, r, f in ((-26, 118, 13, 1), (22, 150, 16, 1.1)):
        setz(f_block(r * 1.9, r * 1.7, h * .62, 0), 0, y, 34); setz(f_block(r * 1.4, r * 1.25, h * .84, 16), 2, y, 34); setz(f_turm(r * .48, h, 3.4, 18), 0, y, 34)
        for i in range(9): a = i * 2 * pi / 9; q = h * rf.uniform(.5, .82); setz(f_turm(rf.uniform(1.8, 3.4), q, rf.uniform(3.4, 5), 11), cos(a) * r * 1.15, y + sin(a) * r * 1.15, 32); L.append(f_bogen((cos(a) * r * 1.2, y + sin(a) * r * 1.2, 32 + q * .9), (cos(a) * r * .5, y + sin(a) * r * .5, 32 + q * 1.05), 1.2, 6))
    L.append(f_bogen((-2, -16, 112), (-2, 10, 116), 3.4, 14)); L.append(f_bogen((-2, -16, 86), (-2, 10, 88), 3.4, 16)); return summe(L)
@teil
def Mauer_Dom():
    """Dom links der Burg: langes Schiff mit Strebewerk, Doppelturm und Kuppeln. Blickseite -x"""
    global rf; rf = np.random.default_rng(31); L = [f_block(30, 130, 44, 0, kl=False).schieb(8, 0, -20)]
    for y in np.arange(-62, 63, 9.5): L += [f_turm(1.7, 46 + rf.uniform(-4, 6), 4.6, 9).schieb(-16, y, -20), f_turm(1.2, 34, 4, 8, False, False).schieb(-24, y, -22), f_bogen((-24, y, 12), (-8, y, 32), 1.2, 9), f_bogen((-24, y, 2), (-8, y, 22), 1.2, 9)]
    N = f_block(120, 18, 26, 17).rot('z', 90).schieb(10, 0, 22); L.append(N)
    for y in (-30, 36): L += [f_turm(8, 62, 0, 20, False).schieb(6, y, -8), faerb(drehteil([(8.8 * cos(t), 54 + 9.5 * sin(t)) for t in np.linspace(0, pi / 2 * .97, 12)], 24, m=GOLD), .8).schieb(6, y, 0), f_turm(1.4, 5, 3.5, 8, False, False).schieb(6, y, 62)]
    for y in (-4, 9): L.append(f_turm(5, 92, 3.8, 14).schieb(4, y, -14))
    for i in range(24): L.append(f_turm(rf.uniform(1.6, 3.4), rf.uniform(16, 34), rf.uniform(2.8, 4), 10).schieb(rf.uniform(-46, -28), rf.uniform(-75, 75), -26)); L.append(f_block(rf.uniform(9, 16), rf.uniform(8, 11), rf.uniform(10, 20), 7).rot('z', rf.uniform(0, 180)).schieb(rf.uniform(-52, -30), rf.uniform(-75, 75), -26))
    return summe(L)
def _haus(seed, l, t, h, d, turm):
    global rf; rf = np.random.default_rng(seed); L = [f_block(l, t, h, d, True, False, False)]; q = np.random.default_rng(seed)
    # Ziegelreihen auf dem Dach
    n = np.hypot(t / 2 + .6, d); st = np.degrees(np.arctan2(d, t / 2 + .6))
    for s in (0, 1):
        for i in range(int(n / .6)): k = quader(l + 1.0, .66, .07, .02, masch=.5, zufall=q.random()).mat(GOLD); k.V[:, 2] += .02 * rausch(k.V * [3, 1, 1], 1, i); k = k.schieb(0, -n + .3 + i * .6, .05).rot('x', st).schieb(0, 0, h + d); L.append(k.rot('z', 180) if s else k)
    L.append(quader(1.2, 1.2, d + 1.6, .08, rauh=.03, seed=seed).schieb(l * .3, t * .2, h + d * .5)); 
    if turm: L.append(f_turm(2.2, h + d + 3, 3.4, 16).schieb(-l / 2, t / 2, 0))
    return summe(L)
@teil
def Mauer_Haus_A(): return _haus(5, 14, 9, 9, 7, True)
@teil
def Mauer_Haus_B(): return _haus(6, 11, 8, 11, 8, False)
@teil
def Mauer_Fernturm():
    global rf; rf = np.random.default_rng(9); return summe([f_turm(5, 46, 3.4, 20)] + [f_turm(1.4, 40, 5, 9).schieb(cos(a) * 5.4, sin(a) * 5.4, 0) for a in (0, 2.1, 4.2)])
@teil
def Mauer_Ringmauer():
    """entfernte Stadtmauer, 60 m lang, mit drei Tuermen"""
    global rf; rf = np.random.default_rng(10); return summe([faerb(quader(60, 4, 22, .1, n=6), 1, .3, .4).schieb(0, 0, 11)] + [quader(1.6, .8, 1.6, .05, n=2, zufall=rf.random()).schieb(-29 + i * 3, s * 1.8, 22.6) for i in range(20) for s in (-1, 1)] + [f_turm(4.4, 28 + 4 * i, 2.8 if i != 1 else 0, 16, i == 1).schieb(-24 + 24 * i, 0, 0) for i in range(3)])
FERN = ('Mauer_Burg', 'Mauer_Dom', 'Mauer_Haus_A', 'Mauer_Haus_B', 'Mauer_Fernturm', 'Mauer_Ringmauer')

if __name__ == '__main__':
    import bpy, time; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in TEILE.items():
        if nur and n not in nur: continue
        try:
            t = time.time(); N = f()
            if n in FERN: N.UV = kasten_uv(N, .10 if n in ('Mauer_Burg', 'Mauer_Dom') else .25)
            o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), len(N.F), N.V.min(0).round(2), N.V.max(0).round(2), round(time.time() - t, 1), flush=True); bpy.data.objects.remove(o)
        except Exception as e:
            import traceback; print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-4:], flush=True)
