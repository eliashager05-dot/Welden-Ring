"""Garten der stehenden Stunde: Steinweg, Faechertreppe, Haus auf der Terrasse, Zaun und Tor, Blumenwiese. blender -b -P traum.py -- [namen]
Meter. Lage: x vom Ankunftsort zum Haus, y nach links, z oben (in Unreal y und Drehung gespiegelt). Der Lageplan (PLAN) ist die einzige Quelle: plan() schreibt WRTraumplan.inc, traum_schau.py zeigt ihn als Bild.
Figuren stehen in traumvolk.py."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *; import architektur as A, turm as T
from architektur import STEIN, METALL, GOLD, GLUT, WACHS, KNOCHEN, STOFF, HOLZ, Bogen, wand, rueckwand, leiste, profil, brocken, gewoelbe, boden, kerze, spitz
from turm import balken, fiale, krabbe, lanzette, reif, band
MATS = A.MATS + ('Blume', 'Glas', 'Efeu', 'Buch'); BLUME, GLAS, EFEU, BUCH = range(len(A.MATS), len(A.MATS) + 4); Z = A.Z; TEILE = {}
def teil(f): TEILE[f.__name__] = f; return f
def oben(N): return N if N.normalen()[:, 2].sum() > 0 else N.dreh_um()
def farbe(N, r=None, g=None, b=None):
    for i, w in enumerate((r, g, b)):
        if w is not None: N.C[:, i] = w
    return N

# ---------- Masse ----------
C = 15.5; R0, R1 = 9.0, 3.2; WI = np.radians(42); HOCH = 2.72; STUFEN = 16
TX0, TX1, TY = 13.1, 35.0, 11.0            # Terrasse
HX0, HX1, HY = 17.5, 31.0, 4.5; WH = 5.2   # Haus, Wandhoehe ueber der Terrasse
GX0, GX1, GY = -10.0, 37.5, 20.0; TORY = 15.5; WX1 = 112.  # Garten, Tor, Wiese
def polar(r, a): return np.array([C - r * cos(a), r * sin(a)])

# ---------- Boden und Wege ----------
def grund(x, y):
    """Hoehe des Erdbodens: im Garten und auf der Wiese fast eben, aussen Abbruch in den Nebel"""
    P = np.c_[np.ravel(x), np.ravel(y), 0 * np.ravel(x)]; h = .035 * fbm(P, .35, 3, 4) - .05; x, y = P[:, 0], P[:, 1]
    d = np.maximum.reduce([GX0 - 2 - x, x - WX1, np.abs(y) - np.where(x < GX1, GY + 2, 40)]); h += np.where(d > 0, -.035 * np.maximum(d, 0) ** 2 + .9 * glatt(0, 6, d) * fbm(P, .12, 3, 9), 0)
    h += np.where(x > GX1 + 6, 1., 0) * glatt(GX1 + 6, GX1 + 30, x) * (.55 * fbm(P, .05, 2, 2) + .25); m = np.hypot(x - 78, y); h += 2.3 * glatt(13, 2, m); return h
@teil
def Traum_Boden():
    x = np.arange(-30, 131, .5); y = np.arange(-56, 56.1, .5); X, Y = np.meshgrid(x, y, indexing='ij'); Zz = grund(X, Y).reshape(X.shape); X = X + .12 * rausch(np.c_[X.ravel(), Y.ravel(), 0 * X.ravel()], 1.7, 3).reshape(X.shape); N = oben(flaeche(np.stack([X, Y, Zz], -1), M=HOLZ)); N.UV = kasten_uv(N, .5); N.C[:, 2] = .5 + .5 * fbm(N.V, .6, 3, 8); return N
def weg(P, breit, seed, rand=True):
    """Kopfsteinpflaster entlang einer Linie, mit niedriger rauer Einfassung"""
    P = np.array(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, s[-1], 200); Q = np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]
    for _ in range(14): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; r = np.random.default_rng(seed); L = []
    def an(a, q): i = np.array([np.interp(a, s, Q[:, 0]), np.interp(a, s, Q[:, 1])]); e = np.array([np.interp(min(a + .1, s[-1]), s, Q[:, 0]), np.interp(min(a + .1, s[-1]), s, Q[:, 1])]) - np.array([np.interp(max(a - .1, 0), s, Q[:, 0]), np.interp(max(a - .1, 0), s, Q[:, 1])]); e /= np.linalg.norm(e); return i + np.array([-e[1], e[0]]) * q, np.degrees(np.arctan2(e[1], e[0]))
    a = .15
    while a < s[-1]:
        d = r.uniform(.26, .38); q = -breit / 2 + r.uniform(0, .15)
        while q < breit / 2 - .1:
            b = min(r.uniform(.24, .48), breit / 2 - q)
            if b > .12 and r.random() > .015:
                p, w = an(a, q + b / 2); K = quader(d - .025, b - .025, .2, .045, zufall=r.random(), masch=.11, rauh=.02, seed=int(r.integers(1e6)), f=3); K.V[:, 2] += .018 * (1 - (K.V[:, 0] / d * 2) ** 2) * (1 - (K.V[:, 1] / b * 2) ** 2); K.C[:, 0] = np.clip(.55 + K.V[:, 2] * 6, 0, 1); L.append(K.rot('z', w + r.normal() * 3).rot('x', r.normal() * 1.5).schieb(*p, -.085 + r.uniform(-.012, .012)))
            q += b
        a += d
    if rand:
        for v in (-1, 1):
            a = .1
            while a < s[-1] - .2:
                l = r.uniform(.45, .95); h = r.uniform(.24, .42)
                if r.random() > .07: p, w = an(a + l / 2, v * (breit / 2 + .17)); L.append(quader(l - .02, r.uniform(.28, .36), h, .05, zufall=r.random(), masch=.12, rauh=.035, seed=int(r.integers(1e6)), f=2.5).rot('z', w + r.normal() * 3).schieb(*p, h / 2 - .12))
                a += l
    return summe(L)
WEG_VORN = [(-9.5, 0), (-4, .15), (2, 0), (6.9, 0)]; WEG_HINTEN = [(3.2, 1.2), (4.2, 5), (6.5, 10.5), (11, 14.6), (20, 15.6), (30, 15.5), (37.2, 15.5)]
@teil
def Traum_Weg(): return weg(WEG_VORN, 3.4, 5)
@teil
def Traum_Weg_Hinten(): return weg(WEG_HINTEN, 2.0, 8, rand=False)
@teil
def Traum_Weg_Wiese(): N = weg([(38, 15.5), (46, 14), (55, 7), (65, 2)], 2.2, 9, rand=False); N.V[:, 2] += grund(N.V[:, 0], N.V[:, 1]) + .09; return N

# ---------- Treppe ----------
@teil
def Traum_Treppe():
    """Faecher aus 16 Stufen um C, oben schmal, unten weit; geschwungene niedrige Wangen mit Endpfeilern"""
    r = np.random.default_rng(3); L = []; st = HOCH / STUFEN; dr = (R0 - R1) / STUFEN
    for i in range(STUFEN):
        ra = R0 - i * dr; ri = ra - dr - .10; z = (i + 1) * st; n = max(4, int(2 * WI * ra / 1.0)); g = np.linspace(-WI - .02, WI + .02, n + 1); g[1:-1] += r.uniform(-.25, .25, n - 1) * (g[1] - g[0])
        for a, b in zip(g[:-1], g[1:]):
            N = quader(ra - ri, 1, .34, .028, zufall=r.random(), masch=.11, rauh=.02, seed=int(r.integers(1e6))); rr = (ra + ri) / 2 - N.V[:, 0]; u = N.V[:, 1] + .5; aa = a + (b - a) * u; aa += np.where(u < .5, 1, -1) * .006 / rr
            k = np.clip((N.V[:, 0] * -1 + (ra - ri) / 2) / (ra - ri), 0, 1); N.V = np.c_[C - rr * np.cos(aa), rr * np.sin(aa), N.V[:, 2] + z - .17 - .012 * np.sin(u * pi) * 1 + r.uniform(-.007, .007)]; L.append(richte(N))
    def innen(ra, z): w = np.linspace(-WI, WI, 30); P = np.stack([np.stack([C - q * np.cos(w), q * np.sin(w), 0 * w + z], -1) for q in (ra, R1 - .9)]); return oben(flaeche(P))
    L.append(farbe(innen(R1 + .05, HOCH - .05), .3)); q = np.linspace(R0 - .2, R1, 24); w = np.linspace(-WI, WI, 24); U, W = np.meshgrid(q, w, indexing='ij'); L.append(farbe(oben(flaeche(np.stack([C - U * np.cos(W), U * np.sin(W), (R0 - U) / (R0 - R1) * HOCH - .32], -1))), .2))
    for v in (-1, 1):   # Wangen aus groben Bloecken
        ra = R1 - .1
        while ra < R0 + .35:
            l = r.uniform(.55, .95); m = ra + l / 2; z = np.clip((R0 - m) / (R0 - R1), 0, 1) * HOCH; sch = WI + .035 + .02 * sin(m * 1.7)
            for h0, h1, b in ((-.5, .12, .62), (.12, .50 + r.uniform(-.05, .05), .52)): N = quader(l - .02, b, h1 - h0 - .015, .05, zufall=r.random(), masch=.13, rauh=.045, seed=int(r.integers(1e6)), f=2.2); L.append(N.rot('y', np.degrees(np.arctan2(HOCH, R0 - R1)) * (-1 if z > 0 and z < HOCH else 0)).rot('z', np.degrees(-v * sch)).schieb(C - m * cos(sch) - .0, v * (m * sin(sch) + .28), z + (h0 + h1) / 2))
            ra += l
        p = polar(R0 + .55, WI + .06); L += [quader(.85, .85, .5, .05, rauh=.03, masch=.14, seed=5 + v, zufall=.3).schieb(p[0], v * (p[1] + .25), .1), quader(.66, .66, 1.0, .04, rauh=.03, masch=.14, seed=8 + v, zufall=.7).schieb(p[0], v * (p[1] + .25), .8), quader(.82, .82, .16, .04, rauh=.02, masch=.14, seed=9 + v).schieb(p[0], v * (p[1] + .25), 1.36)]
    return summe(L)

# ---------- Terrasse ----------
@teil
def Traum_Stuetz():
    """Stuetzmauer 4.4 m: x 0..4.4, Vorderseite y=0 nach +y, Krone mit niedriger Bruestung"""
    L = [wand(4.4, HOCH + .05, tiefe=.6, kurs=(.26, .46), lang=(.4, .95), seed=21, rauh=.035), rueckwand(4.4, HOCH + .05)]; r = np.random.default_rng(4); x = 0.
    while x < 4.38: l = min(r.uniform(.7, 1.2), 4.4 - x); l = 4.4 - x if 4.4 - x - l < .3 else l; L += [quader(l - .015, .72, .2, .04, zufall=r.random(), rauh=.02, seed=int(x * 9), masch=.13).schieb(x + l / 2, -.28, HOCH + .11)]; x += l
    L += [wand(4.4, .5, tiefe=.34, kurs=(.22, .28), lang=(.35, .7), seed=33, rauh=.035).schieb(0, -.14, HOCH + .2)]; x = 0.
    while x < 4.38: l = min(r.uniform(.6, 1.1), 4.4 - x); l = 4.4 - x if 4.4 - x - l < .3 else l; L.append(quader(l - .015, .46, .13, .035, zufall=r.random(), rauh=.02, seed=int(x * 7) + 3, masch=.13).schieb(x + l / 2, -.31, HOCH + .76)); x += l
    return summe(L)
@teil
def Traum_Platten(): return boden(4.4, 4.4, gross=(.7, 1.3), reihe=(.6, 1.), seed=6, schief=.5, loch=.015)

# ---------- Haus ----------
def urne(s=1.):
    return summe([drehteil([(.02, 0), (.20, 0), (.20, .05), (.10, .10), (.07, .18), (.12, .24), (.24, .40), (.27, .55), (.22, .68), (.16, .72), (.21, .76), (.21, .80), (.14, .84), (.10, .95), (.05, 1.0), (.06, 1.06), (.02, 1.12), (.001, 1.13)], 20).skal(s, s, s)])
@teil
def Traum_Strebe():
    """Strebepfeiler, steht vor der Wand nach +y, Mitte x=0, mit Schraege und Urne"""
    L = []; r = np.random.default_rng(6); z = 0.
    for h1, t in ((2.2, 1.25), (4.3, .95), (5.7, .7)):
        while z < h1 - .05: h = min(r.uniform(.3, .46), h1 - z); h = h1 - z if h1 - z - h < .15 else h; k = r.uniform(.35, .65); L += [quader(.72, t * k - .012, h - .012, .03, zufall=r.random(), rauh=.025, seed=int(r.integers(999)), masch=.13).schieb(0, t * k / 2, z + h / 2), quader(.72, t * (1 - k) - .012, h - .012, .03, zufall=r.random(), rauh=.025, seed=int(r.integers(999)), masch=.13).schieb(0, t * (1 + k) / 2, z + h / 2)]; z += h
        L.append(quader(.84, t + .1, .12, .03, rauh=.015, masch=.13, seed=int(z * 9)).schieb(0, t / 2, z + .0)); L.append(quader(.80, .55, .14, .03, rauh=.02, masch=.13).rot('x', -42).schieb(0, t - .22, z + .18))
    L += [quader(.6, .6, .5, .04, rauh=.02, masch=.13).schieb(0, .3, 6.0), quader(.74, .74, .1, .03, masch=.13).schieb(0, .3, 6.28), urne(1.05).schieb(0, .3, 6.32)]; return summe(L)
def fenster(x, w, z0, zk, h, y):
    """Spitzbogenfenster mit Bleiglas, beidseitig gerahmt"""
    N, B = lanzette(x, w, z0, zk, h, y, GLAS, .32); i = leiste(B.linie(-.03), 0, profil(.8), .6, 5, fein=.2).skal(1, -1, 1).schieb(0, y - .58, 0); return [N, i, quader(w + .4, .34, .14, .03, rauh=.01, masch=.14).schieb(x, y - .58, z0 - .07), quader(w + .5, .5, .16, .03, rauh=.01, masch=.14).schieb(x, y + .05, z0 - .08)], B
@teil
def Traum_Haus_Seite():
    """Joch der Laengswand 4.5 m, Fenster in der Mitte, aussen +y"""
    F, B = fenster(2.25, 1.15, 2.0, 3.35, 1.05, 0.); L = F + [wand(4.5, WH, [B], .6, kurs=(.28, .46), lang=(.4, .95), seed=41, rauh=.028), rueckwand(4.5, WH, [Bogen(2.25, 1.0, 2.0, 3.35, .95)])]
    L += [quader(4.5, .16, .28, .03, rauh=.015, masch=.16).schieb(2.25, .05, .5), quader(4.5, .34, .22, .04, rauh=.015, masch=.16).schieb(2.25, .09, WH - .1), quader(4.5, .22, .14, .03, rauh=.01, masch=.16).schieb(2.25, .06, WH - .3)]
    L += [quader(.14, .2, .2, .02, masch=.1, zufall=.3).schieb(.25 + .5 * i, .14, WH - .42) for i in range(9)]; return summe(L)
TUER = Bogen(4.5, 2.1, 0, 2.15, 1.35)
def zifferblatt(R_, zeit=0.):
    """stehengebliebene Uhr, Blatt zeigt nach +y, Mitte im Ursprung"""
    w = np.arange(48) / 48 * 2 * pi; S = flaeche(np.array([[[cos(a) * q, 0, sin(a) * q] for q in (.01, R_)] for a in w]), zu_u=True, M=GLAS); S = S if S.normalen()[1, 1] > 0 else S.dreh_um(); L = [S]; kr = lambda r_, d: rohr(np.c_[np.cos(w) * r_, 0 * w + .03, np.sin(w) * r_], d, 7, METALL, zu_pfad=True); L += [kr(R_, R_ * .055), kr(R_ * .68, R_ * .018)]
    for i in range(12): a = i * pi / 6; L.append(quader(R_ * (.07 if i % 3 == 0 else .035), .04, R_ * .22, .008, n=3).mat(METALL).schieb(0, .03, R_ * .82).rot('y', np.degrees(a)))
    for l, d, g in ((.62, .030, 52 + zeit), (.42, .042, -64 + zeit)): L.append(rohr([(0, .05, -R_ * .12), (0, .05, R_ * l)], R_ * d, 6, METALL, skal=[1, .5]).rot('y', g))
    L.append(kugel(R_ * .07, 12, METALL).schieb(0, .05, 0)); return summe(L)
def giebelwand(off, seed, tuer):
    """Giebelseite 9 m breit, x 0..9, aussen +y"""
    L = [wand(9, WH, off, .6, kurs=(.28, .46), lang=(.4, .95), seed=seed, rauh=.028), rueckwand(9, WH, off)]; z = WH; r = np.random.default_rng(seed); H = 5.6
    while z < WH + H - .2:
        c = r.uniform(.28, .44); b = 4.5 * (1 - (z - WH) / H); b1 = 4.5 * (1 - (z + c - WH) / H); x = 4.5 - b
        while x < 4.5 + b1 - .05:
            l = r.uniform(.4, .9); e = min(x + l, 4.5 + (b + b1) / 2); a = max(x, 4.5 - (b + b1) / 2)
            if e - a > .1 and not (np.hypot((a + e) / 2 - 4.5, z + c / 2 - WH - 1.55) < .85): L.append(quader(e - a - .012, .6, c - .012, .025, zufall=r.random(), rauh=.028, seed=int(r.integers(1e6)), masch=.13).schieb((a + e) / 2, -.3, z + c / 2))
            x += l
        z += c
    G = Netz(np.array([[0, -.3, WH], [9, -.3, WH], [4.5, -.3, WH + H]]), [[0, 1, 2]]); L += [farbe(G, .2), farbe(G.kopie().dreh_um(), .2)]
    for R_, d in ((.98, .13), (.84, .08)): L.append(reif(R_, d, 4.5, .06, WH + 1.55, STEIN, 40))
    L.append(zifferblatt(.86, 0. if tuer else 35.).schieb(4.5, -.10, WH + 1.55))
    for v in (-1, 1):
        t = np.linspace(0, 1, 16); a = np.c_[4.5 + v * (4.85 * (1 - t)), t * 0, WH - .25 + t * (H + .45)]; L.append(band(a, [(-.16, -.7), (.16, -.7), (.20, .10), (.06, .22), (-.06, .22), (-.16, .10)])); L += [krabbe((4.5 + v * 4.85 * (1 - q) + v * .2, .0, WH - .15 + q * (H + .45)), .15, int(q * 20)) for q in np.linspace(.08, .92, 9)]
        L += [fiale(.62, 3.4, 4).schieb(4.5 + v * 4.5, .1, WH - .5)]
    L += [quader(.34, .34, .6, .04, masch=.13).schieb(4.5, -.1, WH + H + .35), urne(.9).schieb(4.5, -.1, WH + H + .6)]; L.append(quader(9, .18, .28, .03, rauh=.015, masch=.16).schieb(4.5, .05, WH + .05)); return L
@teil
def Traum_Haus_Front():
    L = giebelwand([TUER], 51, True); P = TUER.linie(-.03); L += [leiste(P, .04, profil(1.5), .55, 3, fein=.14), T.wimperg(3.2, 2.1, .4, True).schieb(4.5, .12, 2.9)]
    for v in (-1, 1):
        L += [A.saeulenschaft(.11, .35, 2.1, seed=7, n=16).schieb(4.5 + v * 1.38, .28, 0), quader(.34, .34, .36, .03, masch=.1).schieb(4.5 + v * 1.38, .28, .17), A.wulst(.13, 2.1, [(a, z * .26) for a, z in A.KAPITELL], 20).schieb(4.5 + v * 1.38, .28, 0)]
        for z0 in (2.3,): F, B = fenster(4.5 + v * 3.05, .62, 1.3, 2.9, .6, .02); L += F
        # offener Tuerfluegel, nach innen geschlagen
        for i in range(4): L.append(quader(.245, .07, 3.0 - .22 * (3 - i), .012, zufall=.2 + .2 * i, masch=.14, rauh=.004).mat(HOLZ).schieb(.14 + .25 * i, 0, (3.0 - .22 * (3 - i)) / 2).rot('z', -90 + v * 12 if v > 0 else -90 - 12).schieb(4.5 + v * 1.02, -.45, .03))
        for z in (.55, 1.9): L.append(quader(.9, .1, .07, .01, masch=.2).mat(METALL).schieb(.5, 0, z).rot('z', -90 + v * 12).schieb(4.5 + v * 1.02, -.45, .03))
    return summe(L)
@teil
def Traum_Haus_Rueck():
    F, B = fenster(4.5, 1.7, 2.3, 3.5, 1.3, 0.); return summe(giebelwand([B], 52, False) + F)
@teil
def Traum_Haus_Dach():
    """Eine Dachseite je Joch 4.5 m: x 0..4.5, vom First (y=0, z=5.6) zur Traufe (y=4.85), Schieferreihen, auch von innen zu"""
    r = np.random.default_rng(2); L = []; f = np.array([0, 0, 5.62]); e = np.array([0, 4.95, -.55]); d = e - f; g = np.linalg.norm(d); d /= g; n = np.array([0, d[2] * -1, d[1]]); k = 0; s = .1
    while s < g:
        x = -r.uniform(0, .3)
        while x < 4.5:
            b = r.uniform(.24, .42); a0, a1 = max(x, 0), min(x + b, 4.5)
            if a1 - a0 > .05 and r.random() > .012: N = quader(a1 - a0 - .008, .46, .035, .01, zufall=r.random(), masch=.25, rauh=.006, seed=k); N.rot('x', np.degrees(np.arctan2(d[2], d[1])) + 5 + r.normal() * .7); L.append(N.schieb(*(f + d * s + n * (.05 + r.uniform(0, .008)) + np.array([(a0 + a1) / 2, 0, 0])))); k += 1
            x += b
        s += .29
    P = np.array([[f + [x, 0, 0], e + [x, 0, 0]] for x in (0, 4.5)]); N = oben(flaeche(P, M=HOLZ)); L += [farbe(N, .3), farbe(N.kopie().dreh_um().schieb(0, 0, -.06), .5)]; L.append(rohr([(0, 0, 5.72), (4.5, 0, 5.72)], .13, 10, STEIN)); L += [krabbe((.45 + .9 * i, 0, 5.9), .12, i) for i in range(5)]; return summe(L)
@teil
def Traum_Gewoelbe(): return gewoelbe(4.5, 7.8, 2.1, 3.9, seed=5, rippe=.34, dick=.2, block=(.6, .4), masch=.2)
@teil
def Traum_Dielen():
    """Dielenboden 4.5 x 7.8 m"""
    r = np.random.default_rng(5); L = []; y = -3.9
    while y < 3.88:
        b = min(r.uniform(.2, .3), 3.9 - y); x = -r.uniform(0, 1.5)
        while x < 4.5: l = r.uniform(1.4, 2.6); a, e = max(x, 0), min(x + l, 4.5); L.append(quader(e - a - .006, b - .008, .06, .008, zufall=r.random(), masch=.3, rauh=.005, seed=int(r.integers(999))).mat(HOLZ).schieb((a + e) / 2, y + b / 2, -.03 + r.uniform(-.003, .003))) if e - a > .05 else 0; x += l
        y += b
    return summe(L)
@teil
def Traum_Turm():
    """Hoher Turm hinter dem Haus: 4.4 m breit, Mitte bei 0"""
    L = []; b = 4.4; H = 13.5
    for i in range(4):
        F1, B1 = fenster(2.2, .8, 7.6, 9.2, .8, 0.); F2, B2 = fenster(2.2, 1.5, 10.4, 11.9, 1.0, 0.); q = F1 + F2 + [wand(b, H, [B1, B2], .5, kurs=(.3, .5), lang=(.45, 1.), seed=60 + i, masch=.15, rauh=.03), rueckwand(b, H, [B1, B2])]
        for z in (6.9, 10.0, H): q.append(quader(b + .2, .3, .24, .04, masch=.2, rauh=.015).schieb(b / 2, .06, z))
        q += [quader(.8, .3, H - .4, .05, masch=.25, rauh=.03, seed=i).schieb(.25, .1, H / 2)]; q += [T.wimperg(2.4, 2.2, .3, True).schieb(b / 2, .1, H + .1), fiale(.6, 3.6, i).schieb(0, 0, H - .1)]; L += [n.schieb(-b / 2, b / 2, 0).rot('z', 90 * i) for n in q]
    D_ = drehteil([(2.55, H), (2.62, H + .25), (2.50, H + .5), (2.62, H + 1.2), (2.50, H + 2.1), (2.05, H + 3.0), (1.30, H + 3.7), (.55, H + 4.05), (.30, H + 4.3), (.001, H + 4.35)], 48, m=GOLD); L.append(D_)
    for a in np.arange(12) * pi / 6: q = np.linspace(0, 1, 16); hz = np.interp(q, np.linspace(0, 1, 7), (H + .5, H + 1.2, H + 2.1, H + 3.0, H + 3.7, H + 4.05, H + 4.3)); hr = np.interp(q, np.linspace(0, 1, 7), (2.53, 2.65, 2.53, 2.08, 1.33, .58, .33)); L.append(rohr(np.c_[hr * cos(a), hr * sin(a), hz], .06, 6, METALL))
    for i in range(4): L.append(zifferblatt(1.25, 20 * i).schieb(0, b / 2 + .22, 12.0).rot('z', 90 * i))
    for x, y, r_ in ((0, 0, 1.15), (70, 20, 1.05), (35, 75, .95)): w = np.linspace(0, 2 * pi, 60)[:-1]; L.append(rohr(np.c_[np.cos(w) * r_, np.sin(w) * r_, 0 * w], .05, 7, METALL, zu_pfad=True).rot('x', x).rot('y', y).schieb(0, 0, H + 5.6))
    L += [kugel(.34, 20, METALL).schieb(0, 0, H + 5.6), rohr([(0, 0, H + 4.2), (0, 0, H + 7.3)], .05, 8, METALL)]; return summe(L)

# ---------- Einrichtung ----------
@teil
def Traum_Regal():
    """Buecherwand 1.9 m breit, 3.1 m hoch, steht mit dem Ruecken bei y=0, offen nach +y"""
    r = np.random.default_rng(7); L = [quader(1.9, .05, 3.1, .01, masch=.4).mat(HOLZ).schieb(0, .03, 1.55)]
    for x in (-.93, 0, .93): L.append(quader(.06, .38, 3.1, .01, zufall=r.random(), masch=.3, rauh=.003).mat(HOLZ).schieb(x, .2, 1.55))
    L += [quader(2.08, .5, .12, .03, masch=.2).mat(HOLZ).schieb(0, .23, 3.14), quader(2.0, .46, .14, .02, masch=.2).mat(HOLZ).schieb(0, .22, .07)]; zz = [.14, .62, 1.06, 1.46, 1.86, 2.26, 2.66]
    for i, z in enumerate(zz):
        L.append(quader(1.84, .36, .035, .006, zufall=r.random(), masch=.3).mat(HOLZ).schieb(0, .2, z))
        for x0 in (-.9, .03):
            x = x0 + .01; ende = x0 + .85
            while x < ende:
                b = r.uniform(.022, .06); h = r.uniform(.20, .31); t = r.uniform(.17, .25)
                if r.random() < .05: x += r.uniform(.06, .2); continue
                if r.random() < .05 and x < ende - .3:
                    for j in range(int(r.integers(2, 5))): L.append(quader(.26, .2, .04, .006, zufall=r.random(), masch=.3).mat(BUCH).rot('z', r.normal() * 9).schieb(x + .14, .2, z + .04 + .042 * j))
                    x += .3; continue
                B = quader(b - .002, t, h, .006, zufall=r.random(), masch=.4).mat(BUCH); B.C[:, 1] *= .5; B.rot('y', r.normal() * 1.5 + (9 if r.random() < .06 else 0)); L.append(B.schieb(x + b / 2, .06 + t / 2 + r.uniform(0, .05), z + .02 + h / 2)); x += b
    return summe(L)
@teil
def Traum_Altar():
    """Steinaltar mit Kerzen: Rueckwand mit drei Spitzbogennischen, Front nach +y, Mitte x=0"""
    L = [quader(2.6, .9, .16, .04, rauh=.012, masch=.14).schieb(0, .55, .08), quader(2.3, .7, .85, .04, rauh=.012, masch=.14, zufall=.3).schieb(0, .5, .55), quader(2.5, .85, .12, .035, rauh=.01, masch=.14).schieb(0, .52, 1.03)]
    for x in (-.75, 0, .75): N, B = lanzette(x, .5, .25, .55, .32, .87, None, .08, False); L.append(N)
    for x, h in ((-.8, 1.0), (0, 1.5), (.8, 1.0)): N, B = lanzette(x, .62, 1.12, 1.12 + h * .6, .5, .26, None, .18, False); L += [N, quader(.12, .3, h + .9, .03, masch=.14).schieb(x - .4, .16, 1.1 + (h + .9) / 2), quader(.12, .3, h + .9, .03, masch=.14).schieb(x + .4, .16, 1.1 + (h + .9) / 2), T.wimperg(.95, .8, .2, False).schieb(x, .3, 1.15 + h * .6 + .35)]
    L.append(quader(2.5, .12, 1.9, .03, masch=.2).schieb(0, .06, 2.0)); r = np.random.default_rng(8)
    for i in range(34): h = r.uniform(.06, .3); L.append(kerze(r.uniform(.018, .034), h, i).schieb(r.uniform(-1.15, 1.15), r.uniform(.42, .88), 1.09))
    for i in range(16): h = r.uniform(.08, .34); L.append(kerze(r.uniform(.02, .04), h, 50 + i).schieb(r.choice([-1, 1]) * r.uniform(1.25, 1.75), r.uniform(.3, 1.1), 0))
    return summe(L)
def altarkerzen():
    r = np.random.default_rng(8); K = []
    for i in range(34): h = r.uniform(.06, .3); r.uniform(.018, .034); K.append((r.uniform(-1.15, 1.15), r.uniform(.42, .88), 1.09 + h + .02))
    for i in range(16): h = r.uniform(.08, .34); r.uniform(.02, .04); K.append((r.choice([-1, 1]) * r.uniform(1.25, 1.75), r.uniform(.3, 1.1), h + .02))
    return K
@teil
def Traum_Tisch():
    """Arbeitstisch mit Buechern, Kanne und Kerzen, 1.9 x .9"""
    r = np.random.default_rng(3); L = [quader(1.9, .22, .06, .01, zufall=r.random(), rauh=.005, masch=.2).mat(HOLZ).schieb(0, -.34 + .225 * i, .78) for i in range(4)]
    for x in (-.82, .82):
        for y in (-.34, .34): L.append(drehteil([(.05, 0), (.06, .05), (.035, .12), (.055, .3), (.035, .5), (.06, .62), (.05, .75)], 14, m=HOLZ).schieb(x, y, 0))
    L += [balken((-.82, 0, .18), (.82, 0, .18), .07, .05), drehteil([(.001, 0), (.075, 0), (.10, .08), (.085, .2), (.045, .28), (.055, .34), (.001, .34)], 24, m=METALL).schieb(.62, .12, .81), rohr([(.70, .12, 1.10), (.80, .12, 1.06), (.80, .12, .95), (.71, .12, .90)], .010, 7, METALL)]
    for j in range(5): L.append(quader(.3, .22, .05, .008, zufall=r.random(), masch=.3).mat(BUCH).rot('z', r.normal() * 14).schieb(-.55, .05, .84 + .052 * j))
    for v in (-1, 1): q = quader(.19, .27, .018, .004, masch=.06).mat(WACHS); q.V[:, 2] += .035 * np.sin(np.clip((q.V[:, 0] * v + .095) / .19, 0, 1) * pi) ** .6; L.append(q.schieb(v * .097 + .02, -.1, .822))
    for i, (x, y) in enumerate(((.33, .28), (.25, .34), (-.2, .33), (.8, -.28))): L.append(kerze(.026, .10 + .05 * i, 30 + i).schieb(x, y, .81))
    return summe(L)
@teil
def Traum_Teppich():
    x = np.linspace(-2.0, 2.0, 60); y = np.linspace(-1.1, 1.1, 36); X, Y = np.meshgrid(x, y, indexing='ij'); H = .012 + .010 * fbm(np.c_[X.ravel(), Y.ravel(), 0 * X.ravel()], 2, 3, 2).reshape(X.shape); N = oben(flaeche(np.stack([X, Y, H], -1), M=STOFF)); N.UV = np.stack([(N.V[np.maximum(N.F, 0)][..., 0] + 2) / 4, (N.V[np.maximum(N.F, 0)][..., 1] + 1.1) / 2.2], -1); N.C[:, 1] = 0; return N

# ---------- Zaun, Tor, Mauer ----------
def stab(x, z0, z1, d=.016): return [rohr([(x, 0, z0), (x, 0, z1)], d, 6, METALL), drehteil([(.001, 0), (.022, .02), (.030, .05), (.012, .12), (.001, .20)], 8, m=METALL).schieb(x, 0, z1 - .01), kugel(.026, 8, METALL).schieb(x, 0, z1 - .18)]
def pfeiler(h, b=.75, seed=0):
    r = np.random.default_rng(seed); L = [quader(b + .2, b + .2, .35, .05, rauh=.025, masch=.14).schieb(0, 0, .12)]; z = .3
    while z < h: c = min(r.uniform(.3, .45), h - z + .01); L.append(quader(b, b, c - .012, .035, zufall=r.random(), rauh=.03, seed=int(r.integers(999)), masch=.14).schieb(0, 0, z + c / 2)); z += c
    return L + [quader(b + .22, b + .22, .16, .04, rauh=.015, masch=.14).schieb(0, 0, h + .08), quader(b * .7, b * .7, .2, .04, masch=.14).schieb(0, 0, h + .24)]
@teil
def Traum_Zaun():
    """4 m: Sockelmauer, Gitter mit Spitzen, Pfeiler am Anfang. Man sieht hindurch"""
    L = pfeiler(2.5, .62, 3) + [wand(4, .62, tiefe=.44, kurs=(.24, .36), lang=(.4, .8), seed=71, rauh=.035).schieb(0, .22, -.08), rueckwand(4, .5, y=0), quader(4, .56, .14, .04, rauh=.02, masch=.15).schieb(2, 0, .60)]
    for x in np.arange(.46, 3.7, .16): L += stab(x, .6, 2.35)
    for z in (.82, 2.05): L.append(quader(3.5, .05, .035, .008, masch=.3).mat(METALL).schieb(2, 0, z))
    for x in np.arange(.54, 3.6, .32): L.append(reif(.065, .009, x, 0, 1.96, METALL, 16, 5))
    return summe(L)
@teil
def Traum_Tor():
    """Verschlossenes Gittertor, Oeffnung 3.2 m, Mitte x=0, mit Kette und Schloss"""
    L = []
    for v in (-1, 1): L += [q.schieb(v * 2.05, 0, 0) for q in pfeiler(3.5, .85, 4 + v)] + [urne(1.15).schieb(v * 2.05, 0, 3.84)]
    oben_ = lambda x: 2.75 + .75 * np.sqrt(max(0, 1 - (x / 1.62) ** 2))
    for v in (-1, 1):
        for x in np.linspace(.07, 1.5, 10): L += stab(v * x, .12, oben_(x) + .18, .018)
        for x in (.05, 1.53): L.append(quader(.05, .05, oben_(x), .01, masch=.3).mat(METALL).schieb(v * x, 0, oben_(x) / 2 + .06))
        for z in (.18, 1.35, 1.55): L.append(quader(1.5, .045, .045, .008, masch=.3).mat(METALL).schieb(v * .79, 0, z))
        x = np.linspace(.05, 1.53, 20); L.append(rohr(np.c_[v * x, 0 * x, [oben_(q) for q in x]], .026, 7, METALL))
        for i, x in enumerate(np.linspace(.22, 1.36, 5)): a = np.linspace(0, 2.2 * 2 * pi, 40); q = .13 * (1 - a / 16); L += [rohr(np.c_[v * (x + q * np.cos(a)), 0 * a + .01, .72 + q * np.sin(a) * 1.9], .010, 5, METALL), reif(.07, .009, v * x, 0, 1.45, METALL, 18, 5)]
    a = np.linspace(0, 2 * pi, 15)[:-1]
    for i in range(3):   # Kette um beide Fluegel
        for j, w in enumerate(a): p = np.array([.20 * cos(w), .11 * sin(w), 1.18 + .07 * i + .03 * sin(w * 2 + i)]); K = T.reif(.030, .008, m=METALL, n=14, k=5).skal(1.35, 1, .8); K.rot('x', 90 * (j % 2)).rot('z', np.degrees(w) + 90); L.append(K.schieb(*p))
    L += [quader(.17, .06, .19, .02, masch=.05).mat(METALL).schieb(0, -.15, 1.06), reif(.05, .013, 0, -.15, 1.17, METALL, 16, 6)]; return summe(L)
@teil
def Traum_Mauer():
    """Gartenmauer 4 m, 1.3 m hoch, verwittert, aussen herum"""
    r = np.random.default_rng(9); L = [wand(4, 1.15, tiefe=.5, kurs=(.24, .42), lang=(.35, .9), seed=81, rauh=.045).schieb(0, .25, -.1), rueckwand(4, .95, y=0), *[n.skal(1, 1, .62) for n in pfeiler(1.9, .7, 9)]]; x = .3
    while x < 3.9: l = min(r.uniform(.5, 1.), 4 - x); L.append(quader(max(l - .02, .1), .6, .16, .05, zufall=r.random(), rauh=.03, seed=int(x * 11), masch=.13).rot('x', r.normal() * 2).schieb(x + l / 2, 0, 1.13)) if r.random() > .12 else 0; x += l
    return summe(L)

# ---------- Graeber, Truemmer ----------
@teil
def Traum_Grab_A():
    """Sonnenuhr auf schlankem Fuss, leicht geneigt"""
    L = [drehteil([(.001, 0), (.34, 0), (.34, .10), (.20, .16), (.13, .30), (.11, .70), (.17, .86), (.36, .92), (.38, .97), (.36, 1.01), (.001, 1.01)], 32).rauh(.008, 7, 3, 2)]; L.append(Netz(np.array([[0, -.18, 1.01], [0, .20, 1.01], [0, .20, 1.27], [.02, -.18, 1.01], [.02, .20, 1.01], [.02, .20, 1.27]]), [[0, 1, 2, -1], [3, 5, 4, -1], [0, 2, 5, 3], [1, 4, 5, 2], [0, 3, 4, 1]], None, METALL))
    for i in range(12): a = i * pi / 6; L.append(quader(.018, .07, .012, .002, n=3).mat(METALL).schieb(0, .30, 1.015).rot('z', np.degrees(a)))
    return summe(L).rot('x', -5)
@teil
def Traum_Grab_B():
    """Uhrstein: aufrechter Steinring mit zwoelf Marken und stehendem Zeiger"""
    w = np.linspace(0, 2 * pi, 40)[:-1]; L = [quader(.8, .42, .24, .04, rauh=.02, masch=.08).schieb(0, 0, .07), quader(.34, .26, .30, .03, rauh=.015, masch=.07).schieb(0, 0, .32), rohr(np.c_[np.cos(w) * .46, 0 * w, .94 + np.sin(w) * .46], .085, 10, STEIN, zu_pfad=True).rauh(.012, 6, 3, 3)]
    for i in range(12): a = i * pi / 6; L.append(rohr([(sin(a) * .30, 0, .94 + cos(a) * .30), (sin(a) * .40, 0, .94 + cos(a) * .40)], .020, 5, METALL))
    L.append(rohr([(-.05, 0, .86), (.17, 0, 1.20)], .022, 6, METALL, skal=[1, .4])); return summe(L).rot('y', 4)
@teil
def Traum_Grab_C():
    """Stundenglas aus Stein und Glas auf einem Sockel"""
    L = [quader(.56, .56, .2, .04, rauh=.02, masch=.1).schieb(0, 0, .06), quader(.38, .38, .50, .03, rauh=.02, masch=.08).schieb(0, 0, .40), drehteil([(.001, .65), (.27, .65), (.27, .72), (.001, .72)], 24), drehteil([(.001, 1.42), (.27, 1.42), (.24, 1.50), (.001, 1.54)], 24), drehteil([(.17, .72), (.18, .85), (.12, 1.0), (.03, 1.07), (.12, 1.14), (.18, 1.29), (.17, 1.42)], 24, m=GLAS)]
    for i in range(4): a = i * pi / 2 + pi / 4; L.append(rohr([(cos(a) * .23, sin(a) * .23, .70), (cos(a) * .23, sin(a) * .23, 1.44)], .024, 7, METALL))
    return summe(L)
@teil
def Traum_Saeule_A():
    """geborstene Saeule der Wiese, 5 m"""
    N = A.saeulenschaft(.48, .55, 4.6, .8, 3, 30); k = rausch(N.V * [1.6, 1.6, 0], 1, 4) * .5; m = N.V[:, 2] > 4.1 + k; N.V[m, 2] = (4.1 + k)[m]; return summe([N, farbe(kugel(.46, 16).skal(1, 1, .25).schieb(0, 0, 4.0), .6), quader(1.5, 1.5, .4, .06, rauh=.03, masch=.15).schieb(0, 0, .1), A.wulst(.52, .25, [(a, z * .42) for a, z in A.BASIS], 30)]).rot('x', 3).rauh(.03, 2.5, 4, 2)
@teil
def Traum_Saeule_B():
    """zwei Saeulen mit Rest eines Bogens, 6.5 m"""
    L = []
    for v in (-1, 1): L += [A.saeulenschaft(.42, .5, 4.4, .8, 5 + v, 28).schieb(v * 1.9, 0, 0), quader(1.25, 1.25, .5, .06, rauh=.03, masch=.15).schieb(v * 1.9, 0, .15), A.wulst(.44, 4.35, [(a, z * .55) for a, z in A.KAPITELL], 30).schieb(v * 1.9, 0, 0)]
    B = spitz(3.8, 2.6, 16, 4.95); k = int(len(B) * .72); L.append(leiste(B[:k], 0, [(-.05, -.4), (.5, -.4), (.5, .4), (-.05, .4)], .5, 3, rauh=.03, fein=.14)); return summe(L).rauh(.02, 2, 3, 6)
@teil
def Traum_Fernpfeiler():
    """Riesenpfeiler im Nebel: 70 m hoher Fels, wie Stuempfe aus dem Nichts"""
    z = np.linspace(-45, 26, 110); w = np.linspace(0, 2 * pi, 61)[:-1]; W, Zz = np.meshgrid(w, z, indexing='ij'); rr = 5.2 + 1.3 * np.sin(Zz * .07 + 1) + .9 * np.sin(W * 3 + Zz * .05); P = np.stack([np.cos(W) * rr, np.sin(W) * rr, Zz], -1); r = rr + 2.2 * fbm(P.reshape(-1, 3) * [1, 1, .35], .25, 5, 3).reshape(rr.shape); r *= np.where(Zz > 24, 1 - (Zz - 24) / 2 * .97, 1); N = flaeche(np.stack([np.cos(W) * r, np.sin(W) * r, Zz], -1), zu_u=True); return N if (N.normalen()[:, :2] * N.V[:, :2]).sum() > 0 else N.dreh_um()

# ---------- Pflanzen ----------
def lilie(r, h):
    """Sternblume: Stiel, schmale Blaetter, fuenf breite spitze Bluetenblaetter als offene Schale. R Hoehe fuer den Wind, G Bluete"""
    L = []; neig = r.normal(size=2) * .10 * h; t = np.linspace(0, 1, 5); st = np.c_[neig[0] * t ** 2, neig[1] * t ** 2, h * t]; L.append(rohr(st, .0055, 4, BLUME, kappen=False)); L[-1].C[:, :2] = np.c_[L[-1].V[:, 2] / .8, 0 * L[-1].V[:, 0]]
    for i in range(int(r.integers(3, 6))):
        a = r.uniform(0, 2 * pi); z = h * r.uniform(.08, .7); l = r.uniform(.14, .26); u = np.linspace(0, 1, 5); b = .014 * np.sin(np.clip(u * .9 + .1, 0, 1) * pi); c = np.c_[np.cos(a) * l * u * .8, np.sin(a) * l * u * .8, z + l * (.8 * u - .95 * u ** 2)]; q = np.array([-np.sin(a), np.cos(a), 0]); N = flaeche(np.stack([c - q * b[:, None], c + q * b[:, None]], 1), M=BLUME); N.C[:, 0] = np.clip(N.V[:, 2] / .8, 0, 1); N.C[:, 1] = 0; L.append(N)
    k = 1 if r.random() < .6 else 2
    for j in range(k):
        p = st[-1] + (r.normal(size=3) * .05 * j); d = np.r_[neig / h * 3 + r.normal(size=2) * .45, .75]; d /= np.linalg.norm(d); e1 = np.cross(d, [1, 0, .1]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); g = r.uniform(.060, .088)
        for i in range(5):
            a = i * 2 * pi / 5 + .2 * j; rad = e1 * cos(a) + e2 * sin(a); q = -e1 * sin(a) + e2 * cos(a); u = np.linspace(0, 1, 6); br = g * .50 * np.sin(np.clip(u * .88 + .12, 0, 1) * pi) ** .8; c = p + d * (g * (.10 + .55 * u ** 2))[:, None] + rad * (g * (.12 + 1.05 * u ** 1.7))[:, None]; N = flaeche(np.stack([c - q * br[:, None], c + d * .10 * br[:, None], c + q * br[:, None]], 1), M=BLUME); N.C[:, 0] = np.clip(h / .8, 0, 1); N.C[:, 1] = np.repeat(np.clip(.45 + u, 0, 1), 3); L.append(N)
        for i in range(3): a = i * 2.1; L.append(rohr([p, p + d * g * .95 + (e1 * cos(a) + e2 * sin(a)) * g * .18], .0022, 3, GOLD, kappen=False)); L[-1].C[:, 0] = np.clip(h / .8, 0, 1)
    z = r.random()
    for n in L: n.C[:, 2] = z
    return summe(L)
def halm(r, hoch):
    a = r.uniform(0, 2 * pi); l = hoch * r.uniform(.6, 1.15); u = np.linspace(0, 1, 5); k = r.uniform(.2, .6); b = .006 * (1 - u ** 2) + .0006; c = np.c_[np.cos(a) * k * l * u ** 2, np.sin(a) * k * l * u ** 2, l * (u - .25 * u ** 2)]; q = np.array([-np.sin(a), np.cos(a), 0]); N = flaeche(np.stack([c - q * b[:, None], c + q * b[:, None]], 1), M=BLUME); N.C = np.c_[np.clip(N.V[:, 2] / .8, 0, 1), 0 * N.V[:, 0], np.full(len(N.V), r.random())]; return N
def beet(n, g, lx, ly, seed, hoch=(.38, .66), rund=False):
    r = np.random.default_rng(seed); L = []
    def ort():
        while True:
            p = r.uniform(-.5, .5, 2)
            if not rund or np.hypot(*p) < .5 * (.75 + .25 * r.random()): return p * [lx, ly]
    for i in range(n): L.append(lilie(r, r.uniform(*hoch)).schieb(*ort(), -.03))
    for i in range(g): L.append(halm(r, .34).schieb(*ort(), -.03))
    return summe(L)
@teil
def Traum_Blumen_A(): return beet(165, 420, 4.4, 4.4, 1)
@teil
def Traum_Blumen_B(): return beet(140, 480, 4.4, 4.4, 2, (.34, .72))
@teil
def Traum_Blumen_C(): return beet(16, 90, 1.7, 1.2, 3, (.22, .5), True)
@teil
def Traum_Gras(): return beet(0, 560, 3.2, 3.2, 4, rund=True)
def baum(seed, l, rad, stufen, neig=.22, hoch=.05):
    r = np.random.default_rng(seed); L = []
    def ast(p, d, l, rad, t):
        k = 10; P = [np.array(p, float)]; d = np.array(d, float)
        for i in range(k): d = d + r.normal(size=3) * neig + [0, 0, hoch]; d /= np.linalg.norm(d); P.append(P[-1] + d * l / k)
        L.append(rohr(P, rad, (14, 10, 7, 5, 4, 3)[min(t, 5)], HOLZ, skal=np.linspace(1, .42, k + 1), kappen=t > 0).zufall(r.random()))
        if t < stufen:
            for i in range((4, 3, 3, 3, 2)[min(t, 4)]): j = int(r.integers(4, k + 1)); q = d + r.normal(size=3) * .8; q /= np.linalg.norm(q); ast(P[j], q, l * r.uniform(.5, .78), rad * (1 - .055 * j) * r.uniform(.42, .65), t + 1)
    ast((0, 0, -.3), (.08, 0, 1), l, rad, 0); return L
@teil
def Traum_Baum_A(): return summe(baum(5, 4.2, .26, 4)).rauh(.025, 4, 3, 1)
@teil
def Traum_Baum_B(): return summe(baum(23, 5.4, .30, 4, .26, .03)).rauh(.025, 4, 3, 2)
@teil
def Traum_Riesenbaum():
    """Die stehende Stunde: gewaltiges, halb versunkenes Zifferblatt aus Stein, zwoelf Strahlen, zwei Zeiger (behaelt den Netznamen)"""
    w = np.linspace(-.35, pi + .35, 90); L = []
    for R_, d in ((7.6, .62), (5.6, .30)): L.append(rohr(np.c_[np.cos(w) * 0, np.cos(w) * R_, 1.2 + np.sin(w) * R_], d, 12, STEIN).rauh(.06, 1.6, 4, 2))
    for i in range(-3, 4): a = i * pi / 6; l = 2.3 if i % 3 == 0 else 1.5; L.append(rohr([(0, sin(a) * 7.9, 1.2 + cos(a) * 7.9), (0, sin(a) * (8.1 + l), 1.2 + cos(a) * (8.1 + l))], .42, 8, STEIN, skal=[1, .15]).rauh(.04, 2, 3, i + 5)); L.append(rohr([(0, sin(a) * 5.8, 1.2 + cos(a) * 5.8), (0, sin(a) * 7.3, 1.2 + cos(a) * 7.3)], .20, 8, METALL))
    for l, g, d in ((6.6, 24, .30), (4.3, -48, .38)): L.append(rohr([(-.5, 0, -.8), (-.5, 0, l * .5), (-.5, 0, l)], d, 9, METALL, skal=[.8, 1, .12]).rot('x', g).schieb(0, 0, 1.2))
    L.append(kugel(.95, 24, METALL).skal(.8, 1, 1).schieb(-.3, 0, 1.2)); r = np.random.default_rng(9)
    for i in range(16): a = r.uniform(0, 2 * pi); q = r.uniform(2.5, 8.5); L.append(brocken(r.uniform(.5, 1.5), i).mat(STEIN).schieb(cos(a) * q * .6, sin(a) * q, .1))
    return summe(L)
def blatt(r, p, n, g, m=EFEU):
    n = np.array(n, float); n = n + r.normal(size=3) * .35; n /= np.linalg.norm(n); a = np.cross(n, [r.normal() * .5, r.normal() * .5, 1]); a /= np.linalg.norm(a); b = np.cross(a, n) * -1; F = np.array([(0, 0), (.45, -.05), (.62, .35), (.25, .5), (0, 1), (-.25, .5), (-.62, .35), (-.45, -.05)]) * g
    V = p + F[:, :1] * a + (F[:, 1:] * -1) * b + n * (.02 + .10 * g * (np.abs(F[:, :1]) / g)); V = np.vstack([V, p - b * g * .4 + n * .03]); N = Netz(V, [[i, (i + 1) % 8, 8] for i in range(8)], None, m); N.C = np.c_[np.full(9, .5), np.zeros(9), np.full(9, r.random())]; return N
def efeu(breit, hoch, n, seed):
    """Ranken an einer Wand (y=0, nach +y)"""
    r = np.random.default_rng(seed); L = []
    for i in range(n):
        x = r.uniform(-breit / 2, breit / 2); h = hoch * r.uniform(.4, 1) * (1 - .5 * (2 * x / breit) ** 2); k = int(h / .10); P = [np.array([x, .02, 0.])]; w = 0.
        for j in range(k): w = w * .8 + r.normal() * .35; P.append(P[-1] + np.array([.10 * sin(w), 0, .10 * cos(w)]))
        L.append(rohr(np.array(P) if len(P) > 2 else [(x, .02, 0), (x, .02, .1), (x, .02, .2)], .009, 4, HOLZ, skal=np.linspace(1, .3, max(3, len(P))), oben=(0, 1, 0)))
        for p in P[1:]:
            for _ in range(int(r.integers(2, 5))): L.append(blatt(r, p + [r.normal() * .09, r.uniform(0, .05), r.normal() * .07], (0, 1, .15), r.uniform(.045, .085)))
    return summe(L)
@teil
def Traum_Efeu_A(): return efeu(2.6, 3.4, 20, 3)
@teil
def Traum_Efeu_B(): return efeu(1.6, 2.0, 12, 4)
@teil
def Traum_Strauch():
    r = np.random.default_rng(12); L = [blatt(r, (d := (lambda q: q / np.linalg.norm(q))(r.normal(size=3) * [1, 1, .8] + [0, 0, .25])) * [.75, .6, .62] * r.uniform(.72, 1.06) + [0, 0, .42], d, r.uniform(.05, .10)) for _ in range(760)]; L += [rohr([(0, 0, 0), (x * .3, y * .3, .3), (x * .6, y * .5, .7)], .014, 5, HOLZ) for x, y in r.uniform(-1, 1, (9, 2))]; return summe(L)
@teil
def Traum_Lichter():
    """Grablichter am Boden: kleine Kerzen im Gras"""
    return A.kerzen('Traum_Lichter', 7, .28, 14)

# ---------- Lageplan ----------
def plan():
    """Liste (Netz, x, y, z, Drehung, (sx, sy, sz)) und Hindernisse, Boeden, Lichter"""
    P = []; r = np.random.default_rng(77); setz = lambda n, x, y, z=0., w=0., s=1., d=None: P.append((n, x, y, z, w, tuple(s) if hasattr(s, '__len__') else (s,) * 3)); K = []; Q = []; L = []; F = []
    for n in ('Boden', 'Weg', 'Weg_Hinten', 'Weg_Wiese', 'Treppe'): setz(n, 0, 0)
    # Terrasse. Stuetz: Vorderseite zeigt nach +y; Drehung 90 zeigt nach -x
    lf = (TY - 2.14) / 2
    for i in range(2): setz('Stuetz', TX0, 2.14 + i * lf, 0, 90, (lf / 4.4, 1, 1)); setz('Stuetz', TX0, -TY + i * lf, 0, 90, (lf / 4.4, 1, 1))
    ls = (TX1 - TX0) / 5
    for i in range(5): setz('Stuetz', TX0 + i * ls, TY, 0, 0, (ls / 4.4, 1, 1)); setz('Stuetz', TX0 + (i + 1) * ls, -TY, 0, 180, (ls / 4.4, 1, 1)); setz('Stuetz', TX1, TY - i * 4.4, 0, -90)
    for i in range(5):
        for j in range(5): setz('Platten', TX0 + i * ls + (ls if (i + j) % 2 else 0), -TY + 2.2 + 4.4 * j, HOCH, 180 if (i + j) % 2 else 0, (ls / 4.4, 1, 1)) if not (1 <= i <= 3 and j == 2) else 0
    # Haus
    for i in range(3):
        x = HX0 + 4.5 * i; setz('Haus_Seite', x, HY, HOCH); setz('Haus_Seite', x + 4.5, -HY, HOCH, 180); setz('Haus_Dach', x, 0, HOCH + WH); setz('Haus_Dach', x + 4.5, 0, HOCH + WH, 180); setz('Gewoelbe', HX0 + .55 + i * 4.13, 0, HOCH, 0, (4.13 / 4.5, 1, 1)); setz('Dielen', x, 0, HOCH + .03)
    for i in range(4):
        for v in (1, -1): setz('Strebe', HX0 + .36 + i * (13.5 - .72) / 3, v * HY, HOCH, 0 if v > 0 else 180); K.append((HX0 + .36 + i * 4.26, v * (HY + .6), .75, HOCH + 5))
    setz('Haus_Front', HX0, -HY, HOCH, 90); setz('Haus_Rueck', HX1, HY, HOCH, -90); setz('Turm', 33.0, 0, HOCH); Q.append((31.0, -2.4, 35.2, 2.4, 20))
    d = .75; Q += [(HX0 - .1, 1.12, HX0 + d, HY + .2, 9), (HX0 - .1, -HY - .2, HX0 + d, -1.12, 9), (HX0, HY - d, HX1, HY + .1, 9), (HX0, -HY - .1, HX1, -HY + d, 9), (HX1 - d, -HY, HX1 + .1, HY, 9)]
    for i, x in enumerate((19.6, 21.7, 24.0, 26.2, 28.4)): setz('Regal', x, 3.88, HOCH + .03, 180); Q.append((x - 1.0, 3.3, x + 1.0, 4.0, HOCH + 3.2))
    for x in (19.6, 21.7, 28.6): setz('Regal', x, -3.88, HOCH + .03, 0); Q.append((x - 1.0, -4, x + 1.0, -3.3, HOCH + 3.2))
    setz('Altar', 30.35, 0, HOCH + .03, 90); Q.append((29.0, -1.9, 31, 1.9, HOCH + 2.6)); setz('Tisch', 25.2, -3.05, HOCH + .03, 0); Q.append((24.1, -3.7, 26.3, -2.45, HOCH + 1)); setz('Teppich', 24.6, 0, HOCH + .035, 0); setz('Teppich', 20.3, 0, HOCH + .035, 0, .8)
    # Umfassung
    n = 10; lx = (GX1 - GX0) / 12
    for i in range(n): y = -GY + i * 4; (setz('Zaun', GX1, y, 0, 90) if not (TORY - 2.6 < y + 2 < TORY + 2.6) else 0) if y + 4 <= TORY - 1.5 or y >= TORY + 1.5 else 0; setz('Mauer', GX0, y, 0, 90)
    setz('Zaun', GX1, 12.0, 0, 90, (.37, 1, 1)); setz('Zaun', GX1, 17.95, 0, 90, (.51, 1, 1)); setz('Tor', GX1, TORY, 0, 90)
    for i in range(12): setz('Mauer', GX0 + i * lx, GY, 0, 0, (lx / 4, 1, 1)); setz('Mauer', GX0 + i * lx, -GY, 0, 0, (lx / 4, 1, 1))
    # Graeber, Baeume, Straeucher im Garten
    for x, y, t, w in ((3.6, 8.6, 'A', 80), (1.4, 10.2, 'B', 95), (-1.2, 8.4, 'A', 100), (-3.6, 11.0, 'C', 0), (9.9, 7.9, 'C', 20), (-4.8, 7.4, 'B', 90), (4.4, -7.4, 'A', -85), (1.8, -9.6, 'C', 10), (-1.4, -7.6, 'B', -90), (-4.4, -9.8, 'A', -100), (7.2, -9.6, 'A', -70), (9.9, -7.9, 'C', 0), (16, 13.0, 'A', 5), (25, 18.2, 'B', 0), (31, 13.0, 'A', 0), (20, -16.5, 'B', 180), (28, -14.5, 'A', 180)): setz('Grab_' + t, x, y, -.03, w, r.uniform(.9, 1.15)); K.append((x, y, .5, 1.3))
    for x, y, t, s in ((-7.4, 13.6, 'A', 1.25), (6.2, 17.6, 'B', 1.15), (-6.6, -14.2, 'B', 1.2), (9.5, -16.2, 'A', 1.3), (22, -17.6, 'B', 1.1), (34, -13.6, 'A', 1.2), (27.5, 18.9, 'A', .9), (14.6, 10.2, 'A', .0)): setz('Baum_' + t, x, y, -.05, r.uniform(0, 360), s) if s else 0; K.append((x, y, .55, 9)) if s else 0
    for i in range(15): a = r.uniform(0, 2 * pi); x, y = (14 + cos(a) * r.uniform(33, 40), sin(a) * r.uniform(24, 32)); setz('Baum_' + 'AB'[i % 2], x, y, -1.2, r.uniform(0, 360), r.uniform(1.2, 1.9)) if x < 30 or abs(y) > 42 else 0
    for x, y, s in ((12.2, 10.2, 1.3), (12.3, 7.4, 1.), (12.3, -5.2, 1.1), (12.2, -9.0, 1.4), (17, 12.1, 1.2), (24, 12.0, 1.1), (33, 12.1, 1.3), (17, -12.2, 1.1), (27, -12.1, 1.4), (-8.8, 4.2, 1.2), (-8.9, -4.6, 1.3), (36, 18.9, 1.), (14.3, 6.4, .9), (14.2, -6.2, .8)): h = HOCH if x > TX0 and abs(y) < TY else 0; setz('Strauch', x, y, h, r.uniform(0, 360), s); K.append((x, y, .55 * s, h + 1))
    for x, y, z, w, t in ((TX0, 4.2, 0, 90, 'B'), (TX0, 8.8, 0, 90, 'A'), (TX0, -6.5, 0, 90, 'A'), (TX0, -9.9, 0, 90, 'B'), (20, TY, 0, 0, 'B'), (28, TY, 0, 0, 'A'), (HX0, 3.9, HOCH, 90, 'A'), (HX0, -2.55, HOCH, 90, 'B'), (HX0 + 3.6, HY, HOCH, 0, 'A'), (HX0 + 7.3, -HY, HOCH, 180, 'A'), (HX0 + 9, HY, HOCH, 0, 'B')): setz('Efeu_' + t, x + .03 * -sin(np.radians(w)), y + .03 * cos(np.radians(w)), z, w)
    # Blumen und Gras im Garten, nie auf Weg, Treppe oder Terrasse
    wh = np.array(WEG_HINTEN); wv = np.array(WEG_VORN)
    def frei(x, y, a):
        if x > TX0 - .8 and abs(y) < TY + .5: return False
        if np.hypot(x - C, y) < R0 + 1.0 + a and abs(y) < 8.2: return False
        def ab(W): return min(np.linalg.norm(np.array([x, y]) - p - (q - p) * np.clip(((np.array([x, y]) - p) @ (q - p)) / ((q - p) @ (q - p)), 0, 1)) for p, q in zip(W[:-1], W[1:]))
        return ab(wv) > 1.95 + a and ab(wh) > 1.0 + a and np.hypot(x - 6.9, y - 5.4) > 1.3 + a
    for x in np.arange(-9.2, 9.5, .95):
        for v in (-1, 1):
            if x < 6.2 and r.random() < .9: setz('Blumen_C', x + r.normal() * .1, v * (2.75 + r.uniform(0, .25)), 0, r.uniform(-20, 20) + 180 * (r.random() < .5), r.uniform(.8, 1.1)) if frei(x, v * 2.8, -.3) else 0
    for i in range(1000):
        x, y = r.uniform(GX0 + 1, GX1 - 1), r.uniform(-GY + 1, GY - 1)
        if frei(x, y, .8): setz('Blumen_C' if r.random() < .2 else 'Gras', x, y, 0, r.uniform(0, 360), r.uniform(.8, 1.2))
    for x, y in ((3.0, 3.4), (-.5, -3.3), (-5.2, 3.2), (6.6, -5.2), (8.6, 8.4), (3.9, 7.9), (-4.2, 10.3), (1.5, -8.9)): setz('Lichter', x, y, .0, r.uniform(0, 360), 1.)
    # Wiese hinter dem Tor
    for i, x in enumerate(np.arange(40.2, 108, 3.9)):
        for j, y in enumerate(np.arange(-35.1, 35.2, 3.9)):
            m = np.hypot(x - 78, y); q = r.normal(size=2) * .25
            if m < 7.4 or (x > 70 and m > 37) or np.hypot(x - 58, y) > 46: continue
            px, py = x + q[0], y + q[1]; W = np.array([(38, 15.5), (46, 14), (55, 7), (65, 2)]); ab = min(np.linalg.norm(np.array([px, py]) - p - (s - p) * np.clip(((np.array([px, py]) - p) @ (s - p)) / ((s - p) @ (s - p)), 0, 1)) for p, s in zip(W[:-1], W[1:]))
            if ab < 2.3: continue
            setz('Blumen_' + 'AB'[(i + j) % 2], px, py, float(grund(px, py)[0]), 90 * int(r.integers(4)) + r.normal() * 6, (1, 1, r.uniform(.9, 1.15)))
    setz('Riesenbaum', 78, 0, float(grund(78., 0.)[0]) - .3, 0, 1.25)
    for x, y, t, w, s in ((56, -15, 'A', 20, 1.1), (62, 17, 'B', 80, 1.15), (70, -23, 'B', 120, 1.1), (88, 20, 'A', 0, 1.3), (94, -13, 'A', 60, 1.1), (50, 24, 'A', 200, .9), (100, 6, 'B', 90, 1.3), (47, -24, 'A', 150, 1.)): setz('Saeule_' + t, x, y, float(grund(x, y)[0]) - .15, w, s)
    for x, y, s in ((52, 32, 1.6), (70, 36, 1.9), (92, 33, 1.7), (52, -33, 1.7), (72, -37, 1.8), (95, -32, 1.9), (110, 15, 2.1), (110, -18, 1.8)): setz('Baum_' + ('A' if y > 0 else 'B'), x, y, -.6, r.uniform(0, 360), s)
    for x, y, s in ((-45, 45, 1.1), (-60, -30, 1.3), (-30, -75, 1.), (20, 85, 1.2), (30, -90, 1.4), (70, 95, 1.1), (110, -85, 1.3), (165, 50, 1.5), (175, -45, 1.2), (-85, 15, 1.6), (150, 100, 1.3)): setz('Fernpfeiler', x, y, r.uniform(-14, 4), r.uniform(0, 360), s)
    K.append((7.0, 5.4, .5, 2)); K.append((26.3, 1.5, .72, HOCH + 1.5))  # Puppe, Rollstuhl
    for v in (-1, 1):   # Wangen der Treppe
        for m in np.arange(R1 + .2, R0 + .9, .35): a = WI + .035; K.append((C - m * cos(a), v * (m * sin(a) + .28), .34, 3.3))
    # Lichter: x, y, z, Farbe, Staerke, Weite
    warm = (1, .58, .26); L += [(29.1, 0, HOCH + 1.9, warm, 30, 9), (25.2, -2.6, HOCH + 1.5, warm, 11, 6), (21.0, 0, HOCH + 2.7, warm, 9, 7), (16.6, 0, HOCH + 2.2, warm, 7, 6), (6.35, 6.15, .75, warm, 6, 5)]
    L += [(x, y, .35, warm, 2.2, 3.2) for x, y in ((3.0, 3.4), (-.5, -3.3), (-5.2, 3.2), (6.6, -5.2), (8.6, 8.4), (-4.2, 10.3))]
    kz = [(30.35 - y, x, HOCH + .03 + z) for x, y, z in altarkerzen()]; kz = [(30.35 - y, x, z) for (x, y, z0), (_, _, z) in zip(altarkerzen(), kz)]
    tz = [(25.2 + x, -3.05 + y, HOCH + .03 + .81 + h + .02) for x, y, h in ((.33, .28, .10), (.25, .34, .15), (-.2, .33, .20), (.8, -.28, .25))]
    return dict(P=P, K=K, Q=Q, L=L, F=kz + tz)
def schreibe(pfad):
    D = plan(); namen = sorted({p[0] for p in D['P']}); f = lambda v: f'{v:.3f}'.rstrip('0').rstrip('.') + ('f' if '.' in f'{v:.3f}'.rstrip('0').rstrip('.') else '')
    with open(pfad, 'w', newline='\n') as o:
        o.write('// Erzeugt von Werkzeuge/bau/traum.py (plan), nicht von Hand aendern. Meter, y und Drehung schon fuer Unreal gespiegelt\n')
        o.write('static const TCHAR* const TraumNetz[] = { ' + ', '.join(f'TEXT("Traum_{n}")' for n in namen) + ' };\n')
        o.write('struct FTraumTeil { uint8 N; float X, Y, Z, W, SX, SY, SZ; };\nstatic const FTraumTeil TraumTeile[] = {\n' + '\n'.join(f'\t{{ {namen.index(n)}, {f(x)}, {f(-y)}, {f(z)}, {f(-w)}, {", ".join(f(q) for q in s)} }},' for n, x, y, z, w, s in D['P']) + '\n};\n')
        o.write('static const float TraumKreise[][4] = {\n' + '\n'.join(f'\t{{ {f(x)}, {f(-y)}, {f(r)}, {f(h)} }},' for x, y, r, h in D['K']) + '\n};\n')
        o.write('static const float TraumKaesten[][5] = {\n' + '\n'.join(f'\t{{ {f(a)}, {f(-d)}, {f(c)}, {f(-b)}, {f(h)} }},' for a, b, c, d, h in D['Q']) + '\n};\n')
        o.write('static const float TraumLichter[][8] = {\n' + '\n'.join(f'\t{{ {f(x)}, {f(-y)}, {f(z)}, {f(c[0])}, {f(c[1])}, {f(c[2])}, {f(s)}, {f(w)} }},' for x, y, z, c, s, w in D['L']) + '\n};\n')
        o.write('static const float TraumFlammen[][3] = {\n' + '\n'.join(f'\t{{ {f(x)}, {f(-y)}, {f(z)} }},' for x, y, z in D['F']) + '\n};\n')
    print('WRI Plan', len(D['P']), 'Teile', len(D['K']), 'Kreise', len(D['F']), 'Flammen')
if __name__ == '__main__':
    import bpy, time; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not nur or 'plan' in nur: schreibe(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../Source/WeldenRing/WRTraumplan.inc'))
    for n, f in TEILE.items():
        if nur and n not in nur: continue
        try:
            t = time.time(); N = f()
            if N.UV is None: N.UV = kasten_uv(N, .28 if n in ('Traum_Haus_Seite', 'Traum_Haus_Front', 'Traum_Haus_Rueck', 'Traum_Turm', 'Traum_Stuetz') else .08 if n == 'Traum_Fernpfeiler' else .5)
            o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); np.savez(f'D:/WeldenRing_Cache/tmp/traum_{n[6:]}.npz', V=N.V.astype(np.float32), F=N.F.astype(np.int32), C=N.C.astype(np.float32), M=N.M.astype(np.int8)); print('WRI', n, len(N.V), len(N.F), N.V.min(0).round(2), N.V.max(0).round(2), round(time.time() - t, 1), flush=True); bpy.data.objects.remove(o)
        except Exception as e:
            import traceback; print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-6:], flush=True)
