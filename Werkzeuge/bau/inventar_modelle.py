"""Gegenstaende fuer das Inventar: Scherben, Kraeuter, Talismane, Prothese und ihre Module. Reine Netze, Bilder macht inventar_bilder.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *
# Die ersten sieben wie in ruestung.py, damit deren Teile unveraendert passen
MATS = ('Metall', 'Gold', 'Glut', 'Leder', 'Kette', 'Stoff', 'Stein', 'Holz', 'Knochen', 'Kraut', 'Seele', 'Eisen', 'Glas', 'Rubin', 'Pergament', 'Bluete', 'FlascheGlut', 'FlascheGold', 'FlascheHals', 'FlascheKork')
METALL, GOLD, GLUT, LEDER, KETTE, STOFF, STEIN, HOLZ, KNOCHEN, KRAUT, SEELE, EISEN, GLAS, RUBIN, PERGAMENT, BLUETE, FL = range(len(MATS) - 3); DINGE = {}
def ding(f): DINGE[f.__name__] = f; return f
def scheibe(r, h, n=48, m=METALL, fase=.12): f = min(h, r) * fase * 2; return drehteil([(1e-4, -h / 2), (r - f, -h / 2), (r, -h / 2 + f), (r, h / 2 - f), (r - f, h / 2), (1e-4, h / 2)], n, m=m)
def reif(R_, r, m=METALL, n=72, r2=None, eben='z'):
    w = np.linspace(0, 2 * pi, n + 1)[:-1]; p = np.c_[np.cos(w) * R_, np.sin(w) * R_, 0 * w]; N = zug(p, kreis(r, 14, r2), zu_pfad=True, m=m); N.C[:, 1] = .5
    return N if eben == 'z' else N.rot('x', 90)
def zahnrad(R_, h, z=12, m=METALL, loch=.35):
    n = z * 8; w = np.arange(n) / n * 2 * pi; k = (np.arange(n) % 8) < 4; r = np.where(k, R_, R_ * .84); a = np.c_[np.cos(w) * r, np.sin(w) * r]; i = np.c_[np.cos(w), np.sin(w)] * R_ * loch
    P = np.stack([np.c_[i, np.full(n, -h / 2)], np.c_[a, np.full(n, -h / 2)], np.c_[a, np.full(n, h / 2)], np.c_[i, np.full(n, h / 2)]], 1); return richte(flaeche(P, zu_u=True, zu_v=True, M=m))
def kette(p0, p1, g=.02, m=EISEN, durchhang=0.):
    p0, p1 = np.array(p0, float), np.array(p1, float); l = np.linalg.norm(p1 - p0); n = max(2, int(l / (g * 1.5))); L = []; d = (p1 - p0) / l; w = np.linspace(0, 2 * pi, 17)[:-1]
    x = np.array([0, 1., 0]) if abs(d[1]) < .9 else np.array([1., 0, 0]); u = np.cross(d, x); u /= np.linalg.norm(u); v = np.cross(d, u)
    for i in range(n):
        q = p0 + (p1 - p0) * (i + .5) / n + np.array([0, 0, -durchhang * 4 * ((i + .5) / n) * (1 - (i + .5) / n)]); s = u if i % 2 else v; L.append(zug(q + np.outer(np.cos(w) * g * .52, s) + np.outer(np.sin(w) * g, d), kreis(g * .19, 8), zu_pfad=True, oben=v if i % 2 else u, m=m))
    return summe(L)
def niet(p, r=.006, m=METALL): N = kugel(r, 12, m).schieb(*p); N.C[:, 1] = 1; return N
def kristall(l, r, n=6, seed=0, m=STEIN):
    z = np.random.default_rng(seed); w = np.sort((np.arange(n) + z.uniform(-.28, .28, n)) / n * 2 * pi); k = z.uniform(.7, 1.1, n); P = []
    for t, s in ((0, .55), (.18, .95), (.62, 1.), (.80, .72)): P.append(np.c_[np.cos(w) * r * k * s, np.sin(w) * r * k * s * .62, np.full(n, t * l) + z.uniform(-.03, .03, n) * l])
    P.append(np.c_[np.full(n, .18 * r), np.zeros(n), np.full(n, l)] + z.normal(size=(n, 3)) * 1e-4); P = np.array(P); V = []; F = []
    for i in range(len(P) - 1): # eigene Ecken je Flaeche, damit die Bruchkanten scharf bleiben
        for j in range(n): a = len(V); V += [P[i, j], P[i, (j + 1) % n], P[i + 1, (j + 1) % n], P[i + 1, j]]; F.append([a, a + 1, a + 2, a + 3])
    a = len(V); V += list(P[0]); V.append(P[0].mean(0)); F += [[a + (j + 1) % n, a + j, a + n, -1] for j in range(n)]; return Netz(V, F, None, m)

@ding
def GrosseScherbe():
    L = [kristall(.30, .082, 7, 3).schieb(0, 0, -.13), kristall(.17, .05, 6, 8).rot('y', 38).schieb(.03, .01, -.10), kristall(.13, .042, 6, 12).rot('y', -44).schieb(-.03, -.01, -.10), kristall(.08, .03, 5, 21).rot('y', 74).schieb(.04, -.02, -.11)]
    return summe(L).rot('y', 14)
@ding
def KleineScherbe():
    """zwei Splitter, matter und schmaler als die grosse Scherbe"""
    return summe([kristall(.17, .040, 6, 4).rot('y', 24).schieb(-.02, 0, -.05), kristall(.10, .028, 5, 9).rot('y', -52).schieb(.045, -.02, -.07), kristall(.05, .017, 5, 13).rot('y', 80).schieb(-.07, -.03, -.075)])
@ding
def Vogelkoeder():
    import ringvolk as V; N = V.koeder(); U = {V.LEDER: LEDER, V.KNOCHEN: KNOCHEN, V.STOFF: STOFF, V.GLUT: RUBIN, V.GOLD: GOLD, V.SILBER: METALL, V.HAAR: EISEN}; N.M = np.array([U.get(int(m), LEDER) for m in N.M]); return N
@ding
def HomewardMedaillon():
    """Schwere Muenze an der Kette: ein Schwert steckt im Feuer, darum der Ring des Horts"""
    L = [scheibe(.100, .014, 72, GOLD), reif(.094, .0075, GOLD, 96), reif(.072, .0028, GOLD, 80)]; z0 = .0085
    for i in range(24): a = i * pi / 12; L.append(rohr([(cos(a) * .0775, sin(a) * .0775, z0), (cos(a) * .0865, sin(a) * .0865, z0)], .0022, 6, METALL if i % 6 else GLUT))
    L += [rohr([(0, -.036, z0), (0, .012, z0 + .002), (0, .052, z0)], .0050, 8, METALL, skal=[.3, 1, .8]), rohr([(-.021, .026, z0 + .002), (.021, .026, z0 + .002)], .0036, 8, METALL), kugel(.0060, 12, METALL).schieb(0, .056, z0)]
    for v, h, b in ((-1, .046, .036), (1, .046, .036), (-1, .028, .054), (1, .028, .054), (-1, .060, .017), (1, .060, .017)): t = np.linspace(0, 1, 14); L.append(rohr(np.c_[v * (b * np.sin(t * 2.2) * (1 - .35 * t)), -.050 + h * t, np.full(14, z0)], .0050, 8, GLUT, skal=np.sin(np.linspace(.5, pi - .05, 14))))
    L.append(reif(.015, .0042, GOLD, 32).schieb(0, .115, 0)); N = summe(L).rot('x', 90 - 14).rot('z', 16); K = [kette((-.004, .02, .118), (-.135, .05, .205), .017, METALL, .02), kette((.004, .02, .118), (.135, .06, .205), .017, METALL, .02)]
    return summe([N] + [k if isinstance(k, Netz) else summe(k) for k in K])
@ding
def Aschenkraut():
    z = np.random.default_rng(5); L = []
    for i in range(9):
        a = (i - 4) * 9 + z.normal() * 3; l = z.uniform(.22, .31); t = np.linspace(0, 1, 14); b = np.radians(a); st = np.c_[np.sin(b * (1 + t * .5)) * t * l, z.normal() * .02 * t + (i % 3 - 1) * .008, np.cos(b * (1 + t * .5)) * t * l]; L.append(rohr(st, .0032, 6, KRAUT, skal=np.linspace(1, .35, 14)))
        for j in range(4, 14):
            for v in (-1, 1):
                g = .058 * sin(pi * min(1, .25 + (14 - j) / 12)) ; u = np.linspace(0, 1, 7); q = np.linspace(-1, 1, 5); br = np.sin(u * pi) ** .7 * g * .20; P = np.stack([np.outer(u * g, np.ones(5)), np.outer(br, q), np.outer(-.25 * u * u * g, np.ones(5)) + np.outer(br, np.abs(q)) * .35], -1)
                L.append(flaeche(P, M=BLUETE if j > 11 and i % 2 == 0 else KRAUT).rot('x', 60 * v + z.normal() * 25).rot('y', -(90 - a) + v * 48 + 0).schieb(*st[j]))
        if i % 2 == 0: L.append(kugel(.010, 12, BLUETE).skal(1, 1, 1.5).schieb(*st[-1]))
    for k in range(4): L.append(reif(.017 + .001 * k, .004, LEDER, 24).skal(1.5, 1, 1).schieb(0, 0, .036 + k * .0075))
    return summe(L)
def rund(p, n=3):
    p = np.array(p, float) # Ecken eines Profils abrunden
    for _ in range(n): p = np.vstack([p[:1], np.stack([p[:-1] * .75 + p[1:] * .25, p[:-1] * .25 + p[1:] * .75], 1).reshape(-1, 2), p[-1:]])
    return p
def flakon(m, seed=0):
    g = drehteil(rund([(1e-4, 0), (.030, 0), (.050, .012), (.060, .042), (.052, .075), (.028, .10), (.017, .115), (.016, .145), (.022, .150), (.022, .156), (.013, .156)]), 48, m=GLAS); s = drehteil(rund([(1e-4, .004), (.026, .004), (.044, .014), (.054, .042), (.049, .066), (.04, .068), (1e-4, .068)]), 40, m=m)
    k = drehteil([(1e-4, .140), (.0125, .140), (.015, .172), (.012, .180), (1e-4, .182)], 24, m=HOLZ); L = [g, s, k, reif(.019, .0035, GOLD, 40).schieb(0, 0, .118)]
    for i in range(6): a = i * pi / 3; L.append(rohr([(np.cos(a) * r, np.sin(a) * r, z) for r, z in rund(((.020, .117), (.030, .10), (.056, .075), (.064, .042), (.053, .010), (.030, -.002)), 2)], .0022, 6, GOLD))
    return summe(L + [reif(.0615, .0028, GOLD, 48).schieb(0, 0, .043)])
@ding
def BlasseTraene(): return flakon(SEELE).rot('y', 12)
@ding
def Flasche():
    import flasche as Q; N = Q.flasche(); N.M = N.M + FL; return N.rot('z', 20).rot('y', 24)
@ding
def Seelensplitter():
    z = np.random.default_rng(9); L = [kristall(.13, .028, 5, 4, SEELE).schieb(0, 0, -.04)]
    for i in range(6): L.append(kristall(z.uniform(.05, .09), .014, 5, 30 + i, SEELE).rot('y', z.uniform(-70, 70)).rot('z', i * 60).schieb(0, 0, -.03))
    L.append(huelle(lambda Q: ellipsoid(Q, (0, 0, -.055), (.062, .045, .026)) + .006 * fbm(Q, 60, 3, 2), (-.09, -.07, -.1), (.09, .07, 0), 60).mat(STEIN)); return summe(L)
@ding
def BandDerWaechterin():
    w = np.linspace(0, 2 * pi, 121)[:-1]; L = [zug(np.c_[np.cos(w + v) * .05, np.sin(w + v) * .05, .0055 * np.sin(w * 9 + v)], kreis(.0052, 10), zu_pfad=True, m=GOLD) for v in (0, pi / 9)]; L.append(reif(.0455, .004, METALL))
    L += [drehteil([(1e-4, .0), (.018, 0), (.020, .006), (.015, .010), (1e-4, .010)], 32, m=GOLD).rot('x', 90).schieb(0, -.050, 0), kugel(.0125, 20, RUBIN).skal(1, .7, 1).schieb(0, -.062, 0)]; return summe(L).rot('x', 28).rot('z', 18)
@ding
def Drachenzahn():
    t = np.linspace(0, 1, 26); L = [rohr(np.c_[.055 * t ** 2, 0 * t, -.20 * t], .030, 20, KNOCHEN, skal=(1 - t) ** .72 + .012).rauh(.0012, 40, 3, 2), drehteil([(.021, .014), (.031, .008), (.034, -.012), (.031, -.030), (.027, -.026)], 40, m=GOLD), kugel(.024, 20, GOLD).skal(1, 1, .7).schieb(0, 0, .012), reif(.012, .0035, GOLD, 32, eben='y').schieb(0, 0, .038)]
    for v in (-1, 1): L.append(rohr([(v * .10 * sin(s * 1.5), 0, .045 + .13 * s ** .8) for s in np.linspace(0, 1, 18)], .0032, 8, LEDER))
    return summe(L).rot('y', -8)
@ding
def SiegelDerAsche():
    L = [scheibe(.075, .014, 64, GOLD), reif(.072, .006, GOLD).schieb(0, 0, .006), reif(.050, .0028, GOLD).schieb(0, 0, .009), reif(.022, .0035, GOLD).schieb(0, 0, .010), kugel(.013, 20, GLUT).skal(1, 1, .6).schieb(0, 0, .010)]
    for i in range(12): a = i * pi / 6; l = .047 if i % 2 else .068; L.append(rohr([(cos(a) * r, sin(a) * r, .0085) for r in np.linspace(.026, l, 6)], .0032, 8, GOLD, skal=np.linspace(1, .25, 6)))
    N = summe(L).rot('x', 90); N = summe([N, reif(.011, .003, GOLD, 32, eben='y').schieb(0, 0, .086)] + [rohr([(v * .085 * sin(s * 1.5), 0, .092 + .09 * s ** .8) for s in np.linspace(0, 1, 16)], .0028, 8, LEDER) for v in (-1, 1)]); return N
@ding
def RingDesTraegers():
    L = [reif(.05, .0085, EISEN, 96, .012), reif(.05, .003, GOLD).schieb(0, 0, .011), reif(.05, .003, GOLD).schieb(0, 0, -.011)]
    L += [quader(.034, .02, .034, .004, n=6).mat(EISEN).schieb(0, -.056, 0), quader(.022, .008, .022, .004, n=4).mat(METALL).rot('y', 45).schieb(0, -.068, 0)] + [niet((cos(a) * .06, sin(a) * .06, 0), .004, GOLD) for a in np.linspace(0, pi, 9)]; return summe(L).rot('x', 30).rot('z', 22)

def halter():
    """Einschub, mit dem jedes Modul in der Prothese sitzt"""
    L = [quader(.15, .05, .022, .005, n=8).mat(EISEN).schieb(0, 0, -.052), quader(.05, .054, .03, .004, n=5).mat(LEDER).schieb(-.03, 0, -.05)] + [niet((x, -.027, -.052), .005) for x in (-.064, -.045, .0, .045, .064)]; return summe(L)
@ding
def Dornenbolzen():
    L = [halter(), scheibe(.044, .05, 48, EISEN).rot('x', 90).schieb(-.005, 0, .0), reif(.044, .004, GOLD, eben='y').schieb(-.005, -.024, 0), scheibe(.014, .06, 24, GOLD).rot('x', 90).schieb(-.005, 0, 0)]
    for i in range(7): a = i * 2 * pi / 7 + .2; L.append(scheibe(.0075, .055, 16, METALL).rot('x', 90).schieb(-.005 + cos(a) * .029, -.001, sin(a) * .029))
    L += [rohr([(x, 0, .022) for x in (-.03, .10)], .011, 16, METALL), reif(.0125, .003, GOLD, 32).rot('y', 90).schieb(.10, 0, .022), rohr([(x, 0, .022) for x in np.linspace(.09, .175, 8)], .0042, 8, HOLZ), zug([(x, 0, .022) for x in (.165, .180, .225)], [(-.012, 0), (0, .004), (.012, 0), (0, -.004)], skal=[.3, 1, .04], m=METALL)]
    for v in (-1, 1): L.append(rohr([(.065 - .05 * t * t, 0, .022 + v * (.012 + .085 * t)) for t in np.linspace(0, 1, 12)], .0065, 10, METALL, skal=np.linspace(1, .5, 12))); L.append(rohr([(.015, 0, .022 + v * .097), (-.045, 0, .022)], .0014, 6, LEDER))
    return summe(L).rot('y', -14)
@ding
def Glutspeier():
    k = drehteil([(1e-4, -.045), (.030, -.045), (.046, -.022), (.050, .012), (.038, .030), (.020, .038), (.020, .046), (1e-4, .046)], 48, m=EISEN); L = [halter(), k.schieb(-.02, 0, .012)]
    d = drehteil([(.016, 0), (.018, .03), (.026, .062), (.043, .088), (.046, .092), (.040, .090), (.022, .060), (.012, .02)], 40, m=METALL).rot('y', 90).schieb(.022, 0, .012); L += [d, drehteil([(1e-4, .05), (.018, .05), (.026, .066), (1e-4, .070)], 24, m=GLUT).rot('y', 90).schieb(.022, 0, .012)]
    for i in range(8): a = i * pi / 4 + .2; L.append(quader(.004, .010, .034, .0018, n=3).mat(GLUT).schieb(.0485, 0, 0).rot('z', np.degrees(a)).schieb(-.02, 0, .010))
    L += [reif(.0505, .0035, GOLD).schieb(-.02, 0, .032), reif(.049, .0035, GOLD).schieb(-.02, 0, -.018), reif(.045, .003, GOLD, eben='z').rot('y', 90).schieb(.113, 0, .012), rohr([(-.055, 0, .03), (-.095, 0, .045), (-.105, 0, .0), (-.07, 0, -.045)], .006, 10, KETTE)]
    for i in range(3): L.append(rohr([(.12 + .05 * t + .006 * sin(t * 6 + i * 2), .006 * (i - 1), .012 + (i - 1) * .018 + .012 * t * sin(t * 5 + i)) for t in np.linspace(0, 1, 14)], .010, 8, GLUT, skal=np.sin(np.linspace(.6, pi - .02, 14))))
    return summe(L).rot('y', -12)
@ding
def Kettenhaken():
    L = [halter(), scheibe(.036, .036, 40, HOLZ).rot('x', 90).schieb(-.035, 0, .0)]
    for y in (-.02, .02): L.append(scheibe(.046, .006, 48, EISEN).rot('x', 90).schieb(-.035, y, 0))
    L.append(scheibe(.012, .06, 24, GOLD).rot('x', 90).schieb(-.035, 0, 0)); w = np.linspace(0, 6 * 2 * pi, 60); L.append(kette((-.02, 0, .040), (.085, 0, .022), .0105, durchhang=.006))
    for i in range(3): L.append(reif(.040, .0035, KETTE, 48).rot('x', 90).schieb(-.035, -.010 + i * .010, 0))
    b = np.array([.105, 0, .022]); L += [scheibe(.012, .03, 24, GOLD).rot('y', 90).schieb(*(b - [.008, 0, 0]))]
    for i in range(4):
        t = np.linspace(0, 1, 18); p = np.c_[.10 * np.sin(t * 1.9), 0 * t, .062 * (1 - np.cos(t * 2.2)) * .75 - .055 * np.maximum(0, t - .6) ** 1.3 * 3]; L.append(rohr(p, .0085, 10, METALL, skal=np.linspace(1, .10, 18)).rot('x', 45 + i * 90).schieb(*b))
    return summe(L).rot('y', -16)
@ding
def Bruchschild():
    L = [halter()]
    for i in range(7):
        a = -66 + i * 22; t = np.linspace(0, 1, 12); q = np.linspace(-1, 1, 9); br = np.interp(t, [0, .25, .8, 1], [.010, .024, .034, .006]); P = np.stack([np.outer(br, q), -.006 * (1 - q[None] ** 2) * np.ones((12, 1)) - .0028 * i, np.outer(.02 + t * .15, np.ones(9))], -1); f = flaeche(P, M=METALL); h = f.kopie().dreh_um().schieb(0, .003, 0)
        r = [rohr(P[:, k], .0024, 6, GOLD if i % 3 == 0 else EISEN) for k in (0, -1)]; L.append(summe([f, h] + r + [niet((0, -.010 - .0028 * i, .145), .0045, GOLD)]).rot('y', a))
    L += [scheibe(.026, .045, 40, EISEN).rot('x', 90), scheibe(.014, .056, 32, GOLD).rot('x', 90)]; return summe(L)
@ding
def Prothese():
    """Unterarm aus Eisen und Holz, Hand nach rechts, drei Fassungen fuer Module"""
    t = np.linspace(0, 1, 20); L = [rohr(np.c_[-.17 + t * .27, 0 * t, 0 * t], .030, 24, HOLZ, skal=1.12 - .25 * t).rauh(.0010, 50, 3, 1)]
    for i in range(6): a = i * pi / 3 + .3; L.append(rohr([(x, cos(a) * r, sin(a) * r) for x, r in ((-.175, .043), (-.10, .046), (0, .040), (.095, .031))], .0050, 10, EISEN))
    for x, r, b, m in ((-.175, .052, .030, EISEN), (-.05, .047, .014, EISEN), (.092, .037, .020, EISEN)): L += [drehteil([(r - .008, -b / 2), (r, -b / 2), (r + .003, 0), (r, b / 2), (r - .008, b / 2)], 48, m=m).rot('y', 90).schieb(x, 0, 0)] + [reif(r + .001, .0028, GOLD).rot('y', 90).schieb(x + v * b / 2, 0, 0) for v in (-1, 1)] + [niet((x, cos(a) * (r + .002), sin(a) * (r + .002)), .0036, METALL) for a in np.linspace(0, 2 * pi, 11)[:-1]]
    for x in (-.115, -.018, .046): # Fassungen
        L += [scheibe(.026, .020, 40, EISEN).rot('x', 90).schieb(x, -.046, 0), reif(.0245, .0034, GOLD, eben='y').schieb(x, -.057, 0), zahnrad(.019, .008, 10, METALL).rot('x', 90).schieb(x, -.055, 0), kugel(.0055, 14, GLUT).schieb(x, -.060, 0)]
    # lederne Stulpe am Ellbogen
    L += [drehteil([(.046, 0), (.056, -.02), (.062, -.055), (.066, -.075), (.060, -.074), (.050, -.02)], 48, m=LEDER).rot('y', 90).schieb(-.185, 0, 0).rauh(.0012, 40, 3, 4), reif(.064, .0032, EISEN).rot('y', 90).schieb(-.258, 0, 0), reif(.058, .006, LEDER, r2=.004).rot('y', 90).schieb(-.222, 0, 0)]
    # Hand: Handteller aus Platten, Finger mit Gelenken
    L += [kugel(.022, 24, GOLD).schieb(.112, 0, 0), quader(.062, .024, .066, .008, n=8).mat(EISEN).schieb(.153, 0, .0), quader(.050, .008, .050, .003, n=6).mat(METALL).schieb(.152, -.015, .0), zahnrad(.012, .006, 8, GOLD).rot('x', 90).schieb(.142, -.021, .004)]
    for i, (z, l, w) in enumerate(((.027, .90, 10), (.009, 1.05, 4), (-.009, 1.0, -3), (-.026, .82, -9))):
        p = np.array([.184, -.002, z]); g = 6. + i * 5
        for k, s in enumerate((.034, .027, .021)):
            s *= l; d = np.array([cos(np.radians(g)) * cos(np.radians(w)), -sin(np.radians(g)) * .8, sin(np.radians(w)) - .22 * sin(np.radians(g))]); d /= np.linalg.norm(d); q = p + d * s; L += [kugel(.0072 - k * .0008, 14, GOLD).schieb(*p), rohr([p + d * s * .12, p + d * s * .5, q - d * s * .06], .0074 - k * .0011, 12, METALL, skal=[.85, 1.05, .8])]; p = q; g += 17 + i * 3
        L.append(rohr([p, p + d * .008], .005, 10, METALL, skal=[1, .2]))
    p = np.array([.128, -.012, .030])
    for k, (d, s) in enumerate((((.45, -.35, .82), .034), ((.75, -.45, .50), .028))): d = np.array(d) / np.linalg.norm(d); q = p + d * s; L += [kugel(.0085 - k * .001, 14, GOLD).schieb(*p), rohr([p, (p + q) / 2, q], .0082 - k * .0012, 12, METALL, skal=[.85, 1.05, .75])]; p = q
    L.append(kugel(.006, 12, METALL).schieb(*p)); return summe(L)
@ding
def Schluessel():
    L = [rohr([(0, 0, z) for z in (-.12, .05)], .0085, 16, METALL), reif(.034, .0075, METALL, eben='y').schieb(0, 0, .087), reif(.013, .005, METALL, eben='y').schieb(0, 0, .087), scheibe(.015, .012, 24, METALL).schieb(0, 0, .045), scheibe(.0135, .008, 24, METALL).schieb(0, 0, .030)]
    for z, l in ((-.112, .044), (-.092, .030), (-.074, .040)): L.append(quader(l, .010, .012, .002, n=3).mat(METALL).schieb(l / 2, 0, z))
    for a in range(3): L.append(rohr([(cos(a * 2 * pi / 3 + pi / 2) * r, 0, .087 + sin(a * 2 * pi / 3 + pi / 2) * r) for r in (.015, .032)], .004, 8, METALL))
    return summe(L).rot('y', 38)
@ding
def Zauber():
    """Flamme in einer Schale, das Zeichen fuer Zauber"""
    f = lambda Q: vereine(vereine(kapsel(Q, (0, 0, -.02), (.012, 0, .115), .042, .003), kapsel(Q, (-.028, 0, -.015), (-.040, 0, .065), .022, .002), .012), kapsel(Q, (.028, 0, -.02), (.046, 0, .045), .022, .002), .012); F = huelle(lambda Q: f(Q) + .004 * np.sin(Q[:, 2] * 60 + Q[:, 0] * 40), (-.09, -.06, -.08), (.09, .06, .14), 80).mat(METALL)
    return summe([F, drehteil([(1e-4, -.105), (.030, -.105), (.012, -.090), (.014, -.080), (.050, -.066), (.072, -.036), (.076, -.030), (.066, -.034), (.03, -.055), (1e-4, -.058)], 48, m=METALL)])
@ding
def Ritterhandschuhe():
    """Eiserner Handschuh, Finger nach oben, aus uebereinanderliegenden Platten"""
    L = [drehteil(rund([(.044, -.15), (.050, -.148), (.046, -.12), (.034, -.06), (.031, -.035), (.028, -.035), (.030, -.06), (.042, -.12)], 2), 56, m=METALL).skal(1, .80, 1), reif(.0485, .0042, METALL).skal(1, .8, 1).schieb(0, 0, -.147), reif(.0375, .0026, GOLD).skal(1, .8, 1).schieb(0, 0, -.082), reif(.033, .004, LEDER).skal(1, .8, 1).schieb(0, 0, -.045)]
    for i in range(9): a = i * 2 * pi / 9; L.append(niet((cos(a) * .046, sin(a) * .037, -.128), .0030))
    L.append(huelle(lambda Q: np.maximum(ellipsoid(Q, (0, 0, .015), (.041, .022, .062)), Q[:, 2] - .052), (-.05, -.03, -.05), (.05, .03, .07), 60).mat(LEDER))
    for i in range(5):
        z = -.030 + i * .017; b = .032 + .0022 * i; w = np.radians(np.linspace(-100, 100, 21)); t = np.linspace(0, 1, 5); P = np.stack([np.outer(np.ones(5), np.sin(w) * b), np.outer(np.ones(5), -np.cos(w) * .024) - .012 * (t * (1 - t))[:, None], np.outer(t * .024, np.ones(21)) + z], -1); f = flaeche(P, M=METALL); L += [f, f.kopie().dreh_um().schieb(0, .002, 0), rohr(P[-1], .0016, 6, METALL), rohr(P[0], .0013, 6, METALL)]
    for i, (x, l, g0) in enumerate(((-.029, .88, -9), (-.010, 1.02, -3), (.010, 1.05, 3), (.029, .93, 9))):
        p = np.array([x, -.004, .056]); L.append(kugel(.0112, 16, METALL).schieb(x, -.012, .054)); b = 4.
        for k, s in enumerate((.036, .027, .023)):
            s *= l; d = np.array([sin(np.radians(g0)), -sin(np.radians(b)), cos(np.radians(b))]); d /= np.linalg.norm(d); q = p + d * s; L += [rohr([p - d * .004, p + d * s * .5, q], .0102 - .0011 * k, 14, METALL, skal=[1.12, 1, .94], oben=(0, 1, 0)), rohr([q - d * .002, q + d * .004], .0083 - .001 * k, 12, LEDER, oben=(0, 1, 0))]; p = q; b += 14
        L.append(kugel(.0072, 14, METALL).schieb(*p))
    p = np.array([.036, -.006, -.002])
    for k, (d, s) in enumerate((((.62, -.35, .70), .036), ((.42, -.45, .85), .028), ((.2, -.4, .9), .018))): d = np.array(d) / np.linalg.norm(d); q = p + d * s; L += [rohr([p - d * .003, (p + q) / 2, q], .0112 - .0014 * k, 14, METALL, skal=[1.1, 1, .9]), kugel(.0085 - .001 * k, 12, METALL).schieb(*q)]; p = q
    return summe(L).rot('y', 16)
@ding
def Fassung():
    """Eiserner Ring um einen Modulplatz, von vorn"""
    L = [reif(.100, .0062, EISEN, 120), reif(.0925, .0028, GOLD, 120).schieb(0, 0, .004), reif(.1075, .0026, GOLD, 120).schieb(0, 0, .003)]
    for i in range(8): a = i * pi / 4 + pi / 8; L += [quader(.024, .012, .012, .003, n=4).mat(EISEN).schieb(0, .1055, .002).rot('z', np.degrees(a)), niet((-sin(a) * .1055, cos(a) * .1055, .010), .0036, GOLD)]
    for i in range(4): a = i * pi / 2; L.append(kristall(.022, .008, 4, 2, METALL).rot('x', -90).schieb(0, .108, .003).rot('z', np.degrees(a)))
    return summe(L).rot('x', 90)
@ding
def Schloss():
    L = [quader(.13, .045, .095, .012, n=10).mat(EISEN), quader(.112, .008, .078, .004, n=8).mat(METALL).schieb(0, -.023, 0), reif(.017, .0035, GOLD, 40, eben='y').schieb(0, -.028, .006), scheibe(.012, .004, 24, STOFF).rot('x', 90).schieb(0, -.028, .006), quader(.008, .004, .030, .001, n=3).mat(STOFF).schieb(0, -.028, -.014)]
    w = np.linspace(0, pi, 24); L.append(rohr(np.r_[[[.042, 0, .035]], np.c_[np.cos(w) * .042, 0 * w, .070 + np.sin(w) * .045], [[-.042, 0, .035]]], .0105, 14, METALL))
    for x in (-.048, .048):
        for z in (-.032, .032): L.append(niet((x, -.028, z), .006, GOLD))
    return summe(L)
