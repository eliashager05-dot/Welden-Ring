"""Uhrwerkpuppe und Uhrmacher im Radstuhl, Garten der stehenden Stunde. blender -b -P traumvolk.py -- [namen]
Aufbau wie ringvolk.py: Meter, vorn ist -y, links der Figur ist +x, Koepfe haben ihren Drehpunkt im Ursprung"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import ringvolk as RV, gwen as GW; from ringvolk import *; from gwen import spiegel
MATS = RV.MATS + ('Spitze', 'Auge', 'Borte', 'Umhang', 'Hose', 'Hut', 'Filz'); SPITZE, AUGE, BORTE, UMHANG, HOSE, HUT, FILZ = range(len(RV.MATS), len(MATS)); TEILE = {}
def teil(f): TEILE[f.__name__] = f; return f
winkel = lambda P: np.arctan2(P[:, 0], -P[:, 1])
def rund(z, w, rx, ry, y0=0.): return np.stack([np.sin(w) * rx, y0 - np.cos(w) * ry, z], -1)
def fransen(Q, lang, n, seed, m=GOLD):
    """Fransen entlang einer Kante, gedrehte Faeden"""
    r = np.random.default_rng(seed); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; L = []
    for a in np.linspace(0, s[-1], n): p = np.array([np.interp(a, s, Q[:, c]) for c in range(3)]); l = lang * r.uniform(.8, 1.1); k = r.normal(size=2) * .006; aus_ = np.r_[p[:2], 0]; aus_ = aus_ / (np.linalg.norm(aus_) + 1e-9); L.append(rohr([p, p + [k[0] * .5, k[1] * .5, -l * .5] + aus_ * .004, p + [k[0], k[1], -l]], .0036, 4, m, skal=[1, .9, .55]).zufall(r.random()))
    return L
def augen(L, blick=0., lider=.0030, iris=JUWEL):
    for v in (-1, 1):
        c = np.array([v * .0285, -.0722, .1385]); L += [kugel(.0129, 18, SPITZE).schieb(*c), kugel(.0074, 16, AUGE).skal(1, .5, 1).schieb(*(c + [0, -.0104, -.0012])), kugel(.0058, 16, iris).skal(1, .5, 1).schieb(*(c + [0, -.0118, -.0012])), kugel(.0026, 12, AUGE).skal(1, .5, 1).schieb(*(c + [0, -.0139, -.0012]))]
        lid = kugel(.0142, 40, HAUT); k = lid.V[lid.F[:, 0], 2] > lider; lid.F = lid.F[k]; lid.M = lid.M[:len(lid.F)] * 0 + HAUT; lid.C[:, 0] = .7; L.append(lid.schieb(*c)); a = np.linspace(-1.2, 1.2, 16); L.append(rohr(c + np.c_[np.sin(a) * .0150, -np.cos(a) * .0138, .0002 + .0026 * np.cos(a)], .0013, 6, AUGE, oben=(0, 0, 1)))

# ---------- Puppe ----------
SZ = np.array([.08, .20, .45, .70, .92, 1.04, 1.12, 1.22, 1.32, 1.42, 1.48, 1.52, 1.60]); SX = np.array([.330, .318, .270, .222, .176, .128, .112, .128, .150, .150, .100, .056, .046]); SY = np.array([.315, .300, .250, .200, .150, .104, .092, .104, .118, .100, .072, .054, .046])
def puppe_leib(P):
    x, y, z = P.T; w = np.arctan2(x, -y); rx = np.interp(z, SZ, SX); ry = np.interp(z, SZ, SY); d = (np.hypot(x / rx, y / ry) - 1) * np.minimum(rx, ry); Q = np.c_[np.abs(x), y, z]
    d = vereine(d, ellipsoid(Q, (.056, -.070, 1.315), (.056, .046, .056)), .035); n = rausch(np.c_[np.sin(w) * 2, np.cos(w) * 2, z], 1.3, 3); t = glatt(1.06, .25, z); falt = np.abs(np.sin(w * 15 + 1.1 * n)) ** .75 * (.004 + .024 * t) * (z < 1.1); mieder = .0016 * np.sin(w * 34) * glatt(1.05, 1.1, z) * glatt(1.42, 1.36, z); d = d + falt * .9 - mieder - .0016 * rausch(P, 42, 5)
    return np.maximum(d, .135 + .010 * np.sin(w * 15 + 1.1 * n) - z)
SCHUL = (.143, .006, 1.402)
def arm_puppe(P, dick=1.):
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]; n = .004 * np.sin(P[:, 2] * 60 + np.abs(P[:, 0]) * 40) + .003 * rausch(P, 14, 2); return vereine(kapsel(Q, SCHUL, (.212, -.020, 1.165), (.044) * dick, .039 * dick), kapsel(Q, (.212, -.020, 1.165), (.070, -.182, 1.045), .040 * dick, .029 * dick), .03) - n
def scheibe(r, d, zaehne, m=GOLD):
    """Zahnrad in der xz-Ebene, Achse y, Mitte im Ursprung"""
    L = [ring(r, d, 48, m).rot('x', 90), ring(r * .30, d * .8, 24, m).rot('x', 90)]
    for a in np.arange(zaehne) * 2 * pi / zaehne: L.append(quader(d * 2.2, d * 2, d * 2.4, d * .3, n=3).mat(m).schieb(0, 0, r + d * 1.5).rot('y', np.degrees(a)))
    for a in np.arange(5) * 2 * pi / 5: L.append(rohr([(sin(a) * r * .3, 0, cos(a) * r * .3), (sin(a) * r, 0, cos(a) * r)], d * .7, 6, m))
    return summe(L)
@teil
def Traum_Puppe_Koerper():
    """Uhrwerkpuppe: Porzellanarme mit Messinggelenken, offenes Raederwerk in der Brust, glockiger Rock aus Stoffbahnen mit Stundenstrichen, Aufziehschluessel im Ruecken"""
    L = [huelle(puppe_leib, (-.37, -.36, .10), (.37, .36, 1.62), 380).mat(STOFF)]; w = np.linspace(0, 2 * pi, 181)[:-1]
    # Ueberrock aus zwoelf spitzen Bahnen, jede traegt einen Stundenstrich
    for i in range(12):
        c = i * pi / 6; t = np.linspace(0, 1, 26); s_ = np.linspace(-1, 1, 11); T, S_ = np.meshgrid(t, s_, indexing='ij'); z = 1.07 - .62 * T - .10 * T ** 3 * (1 - np.abs(S_)); W = c + S_ * .262 * (1 - .25 * T ** 4); r_ = 1.05 + .05 * T + .02 * np.cos(S_ * pi / 2); Q = np.stack([np.sin(W) * np.interp(z, SZ, SX) * r_, -np.cos(W) * np.interp(z, SZ, SY) * r_, z], -1); N = tuchbahn(Q, -.005, UMHANG if i % 2 else TUCH); L.append(N)
        L.append(rohr(np.vstack([Q[:, 0], Q[-1, 1:-1], Q[::-1, -1]]), .0034, 6, GOLD)); k = Q[17:23, 5]; L.append(rohr(k * [1.006, 1.006, 1], .0060 if i % 3 == 0 else .0035, 7, GOLD))
    for z, d in ((.15, .007), (.19, .003)): L.append(rohr(rund(0 * w + z, w, np.interp(z, SZ, SX) * 1.06, np.interp(z, SZ, SY) * 1.06), d, 7, GOLD, zu_pfad=True))
    # Messingmieder mit Raederwerk hinter einem runden Fenster
    for z in np.linspace(1.08, 1.20, 5): L.append(zug(rund(0 * w + z, w, np.interp(z, SZ, SX) + .010, np.interp(z, SZ, SY) + .010), [(-.011, 0), (.011, 0), (.009, .006), (-.009, .006)], zu_pfad=True, oben=rund(0 * w, w, 1, 1), m=BORTE))
    L += [drehteil([(.001, 0), (.062, 0), (.062, .012), (.001, .012)], 40, m=METALL).rot('x', 90).schieb(0, -.118, 1.345), ring(.064, .008, 48, GOLD).rot('x', 90).schieb(0, -.134, 1.345)]
    for x, z, r_, n in ((-.018, .016, .030, 14), (.026, -.006, .020, 10), (-.008, -.032, .016, 8)): L.append(scheibe(r_, .0026, n).schieb(x, -.136, 1.345 + z))
    L.append(kugel(.009, 12, JUWEL).schieb(-.018, -.142, 1.361))
    # Hals mit Ringkragen
    for i in range(4): L.append(ring(.070 - .003 * i, .0085, 40, GOLD if i % 2 == 0 else SILBER).schieb(0, .010, 1.492 + .016 * i))
    # Arme: rechts haengt locker, links angehoben mit offener Hand
    for S0, E_, H_ in (((-.168, .006, 1.400), (-.250, -.010, 1.165), (-.262, -.110, .960)), ((.168, .006, 1.400), (.245, -.030, 1.175), (.150, -.235, 1.170))):
        S0, E_, H_ = map(np.array, (S0, E_, H_)); L += [kugel(.050, 20, GOLD).schieb(*S0), kugel(.036, 18, GOLD).schieb(*E_), kugel(.025, 16, GOLD).schieb(*H_)]
        for a, b, r0, r1 in ((S0, E_, .038, .030), (E_, H_, .032, .021)): d = b - a; L.append(rohr([a + d * q for q in (.10, .25, .5, .75, .90)], r0, 20, HAUT, skal=[.7, 1, .96, r1 / r0 * 1.02, r1 / r0 * .8]))
        d = H_ - S0; W_ = np.linspace(0, 1, 9)[:, None]; L.append(zug(S0 + [0, 0, .035] + (E_ - S0) * W_ * .55, kreis(.056, 24), skal=np.linspace(.8, 1.35, 9), m=TUCH))
    L += [hand((-.264, -.122, .935), (.02, -.25, -.97), (.95, -.1, .05), 18, l=.95), hand((.136, -.262, 1.172), (-.35, -.93, .05), (-.1, .1, 1), 12, l=.95)]
    # Aufziehschluessel
    L += [rohr([(0, .09, 1.26), (0, .22, 1.26)], .010, 12, GOLD), ring(.036, .009, 30, GOLD).rot('x', 90).schieb(-.042, .225, 1.26), ring(.036, .009, 30, GOLD).rot('x', 90).schieb(.042, .225, 1.26), ring(.030, .006, 30, GOLD).rot('x', 90).schieb(0, .115, 1.26)]
    for v in (-1, 1): L.append(fuss(v).mat(SILBER)); L.append(rohr([(v * .085, .0, .05), (v * .085, .01, .24)], .036, 18, HAUT))
    return summe(L)
@teil
def Traum_Puppe_Kopf():
    """Porzellangesicht mit Goldader, kupferrotes hochgestecktes Haar, Kranz aus zwoelf Stundenstrahlen. Sitz: (0, .004, 1.518)"""
    K = huelle(GW.gesicht, (-.10, -.13, -.07), (.10, .12, .26), 190).mat(HAUT); q = K.V; ax = np.abs(q[:, 0]); lippe = np.exp(-((ax / .018) ** 4 + ((q[:, 2] - .0790) / .0075) ** 2)) * (q[:, 1] < -.07); K.C[:, 1] = np.clip(lippe * .6, 0, 1); L = [K]; augen(L, lider=.0036, iris=JUWEL); r = np.random.default_rng(8)
    gf = lambda x, z: -.5 * .0 + next((y for y in np.linspace(-.13, 0, 261) if GW.gesicht(np.array([[x, y, z]]))[0] < 0), 0.)
    A_ = [(.046, .182), (.041, .168), (.047, .150), (.044, .128), (.050, .112), (.043, .096)]; L.append(rohr([(x, gf(x, z) - .0006, z) for x, z in A_], .0014, 6, GOLD)); L.append(rohr([(x, gf(x, z) - .0006, z) for x, z in ((.044, .128), (.034, .119), (.030, .108))], .0011, 6, GOLD))
    for v in (-1, 1): L.append(rohr(np.c_[v * np.linspace(.014, .044, 10), -.092 + .030 * np.linspace(0, 1, 10) ** 2, .1560 + .0040 * np.sin(np.linspace(.1, 2.8, 10))], .0010, 5, FILZ, skal=np.linspace(1, .3, 10)))
    L.append(huelle(lambda P: np.maximum(ellipsoid(P, (0, .016, .154), (.081, .096, .096)), .095 + .115 * glatt(.0, -.060, P[:, 1]) - P[:, 2]), (-.1, -.11, .05), (.1, .13, .26), 90).mat(FILZ))
    for i in range(170):   # Straehnen laufen vom Haaransatz nach hinten in den Knoten
        a = r.uniform(-1.9, 1.9); t = np.linspace(0, 1, 16); p0 = np.array([np.sin(a) * .080, -.066 * np.cos(a) * (np.cos(a) > 0) + .03 * (np.cos(a) <= 0) * 1., .150 + .070 * max(np.cos(a), -.35)]); p1 = np.array([r.normal() * .012, .104, .196 + r.normal() * .010]); p = p0 + (p1 - p0) * t[:, None]; d = p - [0, .016, .154]; n = np.linalg.norm(d / [.085, .100, .100], axis=1); p = [0, .016, .154] + d / np.maximum(n, 1e-3)[:, None] * (1 + .015 * r.random()); L.append(zug(p, [(-.0046, 0), (0, .0018), (.0046, 0), (0, -.0012)], oben=d, skal=np.r_[np.linspace(.5, 1, 4), np.ones(9), np.linspace(1, .5, 3)], m=FILZ).zufall(r.random()))
    for i in range(5): t = np.linspace(0, 2 * pi, 40)[:-1]; L.append(rohr(np.c_[np.cos(t) * (.040 - .006 * i), .112 + .010 * i + .004 * np.sin(t * 3 + i), .196 + np.sin(t) * (.040 - .006 * i)], .0115, 9, FILZ, zu_pfad=True).zufall(i / 5))
    L.append(ring(.118, .0045, 60, GOLD).rot('x', 90).schieb(0, .060, .190))   # Stundenkranz hinter dem Kopf
    for i in range(12): a = i * pi / 6; l = .060 if i % 3 == 0 else .034; L.append(rohr([(sin(a) * .120, .060, .190 + cos(a) * .120), (sin(a) * (.120 + l), .060, .190 + cos(a) * (.120 + l))], .0052, 7, GOLD, skal=[1, .25]))
    L.append(rohr([(0, .060, .190), (0, .075, .19)], .008, 8, GOLD)); return summe(L)
@teil
def Traum_Laterne():
    """Standuhr im Kleinen: Messingpendel mit Glutlinse in einem offenen Bogen, 38 cm"""
    t = np.linspace(0, pi, 24); L = [quader(.20, .12, .030, .008).mat(HOLZ).schieb(0, 0, .015), rohr(np.vstack([[(.075, 0, .03)], np.c_[np.cos(t) * .075, 0 * t, .28 + np.sin(t) * .075], [(-.075, 0, .03)]]), .0085, 9, GOLD), rohr([(0, 0, .352), (.012, 0, .130)], .0030, 6, GOLD), kugel(1, 20, GLUT).skal(.030, .014, .030).schieb(.014, 0, .112), ring(.032, .0045, 30, GOLD).rot('x', 90).schieb(.014, 0, .112)]
    L.append(scheibe(.026, .0024, 12).schieb(0, -.006, .318)); return summe(L)
@teil
def Traum_Sitzstein():
    """Umgestuerzte Sonnenuhr: runde Steinscheibe auf gedrungenem Sockel, darauf steht das Pendel"""
    L = [drehteil([(.001, 0), (.42, 0), (.44, .05), (.30, .10), (.24, .20), (.24, .42), (.34, .50), (.60, .52), (.62, .56), (.60, .61), (.001, .61)], 48, m=STEIN).rauh(.010, 6, 3, 4).schieb(.2, .35, 0)]
    for i in range(12): a = i * pi / 6; L.append(quader(.030, .11, .012, .003, n=3).mat(METALL).schieb(0, .50, 0).rot('z', np.degrees(a)).schieb(.2, .35, .612))
    return summe(L)

# ---------- Der alte Mann ----------
SITZ = .56
@teil
def Traum_Alter_Koerper():
    """Uhrmacher im Radstuhl: Hemd, Lederschuerze mit Werkzeugtaschen, eine offene Taschenuhr in beiden Haenden, Decke ueber den Knien"""
    def leib(P):
        x, y, z = P.T; Q = np.c_[np.abs(x), y, z]; w = np.arctan2(x, -y - .05); d = vereine(ellipsoid(P, (0, .10, SITZ + .08), (.200, .175, .150)), ellipsoid(P, (0, .075, SITZ + .34), (.185, .140, .26)), .10); d = vereine(d, kapsel(Q, (.04, .065, SITZ + .535), (.175, .055, SITZ + .50), .075, .072), .07)
        n = rausch(P, 5, 2); return d - np.abs(np.sin((w * 2.6 + z * 1.8 + n * .8) * pi)) ** .8 * .006 * glatt(SITZ + .60, SITZ + .40, z) - .0012 * rausch(P, 34, 4)
    def arme(P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]; e = (.315, .010, SITZ + .215); d = vereine(kapsel(Q, (.205, .055, SITZ + .485), e, .070, .058), kapsel(Q, e, (.075, -.285, SITZ + .185), .056, .046), .04); t = Q[:, 1]; return d - .005 * np.abs(np.sin(t * 20 + P[:, 2] * 12 + 1.2 * rausch(P, 5, 1))) ** .9 - .0012 * rausch(P, 40, 7)
    def hose(P):
        x, y, z = P.T; l = vereine(kapsel(P, (.085, .06, SITZ + .02), (.165, -.360, SITZ + .010), .096, .078), kapsel(P, (.165, -.360, SITZ + .010), (.170, -.400, .17), .078, .066), .05); r_ = vereine(kapsel(P, (-.085, .06, SITZ + .02), (-.165, -.350, SITZ + .005), .096, .078), kapsel(P, (-.165, -.350, SITZ + .005), (-.170, -.400, .17), .078, .066), .05); d = vereine(l, r_, .03); n = rausch(P, 7, 5); d = d - .007 * np.abs(np.sin((y * 9 + z * 7 + n * 1.3) * pi)) ** .7 - .002 * rausch(P, 40, 2)
        u = .125 + .030 * rausch(P * [1, 1, 0], 30, 4); return np.maximum(d, u - z)
    L = [huelle(leib, (-.30, -.20, SITZ - .10), (.30, .32, SITZ + .66), 230).mat(STOFF), huelle(arme, (-.40, -.36, SITZ + .08), (.40, .16, SITZ + .60), 250).mat(STOFF), huelle(hose, (-.29, -.50, .07), (.29, .20, SITZ + .14), 260).mat(HOSE)]; r = np.random.default_rng(6)
    def front(P): # Weste
        h = P[:, 2] - SITZ; return np.maximum.reduce([leib(P) - .013, np.abs(P[:, 0]) - .098 - .07 * glatt(.34, .22, h), h - .455, P[:, 1] - .03])   # Latzschuerze, folgt dem Leib
    L.append(huelle(front, (-.20, -.18, SITZ), (.20, .05, SITZ + .6), 190).mat(LEDER)); L += [kugel(.0085, 10, GOLD).skal(1, .5, 1).schieb(.012, -.090 + .25 * (z - .25) ** 2 * 1.2, SITZ + z) for z in np.linspace(.10, .42, 6)]
    w = np.linspace(0, 2 * pi, 60)[:-1]; L.append(zug(np.c_[np.sin(w) * .080, .045 - np.cos(w) * .082, SITZ + .600 - .016 * np.cos(w)], kreis(.018, 12), zu_pfad=True, oben=(0, 0, 1), m=SPITZE).rauh(.003, 16, 3, 1))
    for v in (-1, 1): L.append(rohr([(v * .075, -.085, SITZ + .46), (v * .085, -.040, SITZ + .58), (v * .080, .100, SITZ + .58), (v * .05, .19, SITZ + .40)], .011, 8, LEDER))
    for x in (-.050, .050): L.append(quader(.070, .016, .080, .006, n=5).mat(LEDER).schieb(x, -.105, SITZ + .17))
    for x, h in ((-.065, .060), (-.045, .075), (.040, .055), (.060, .085)): L.append(rohr([(x, -.108, SITZ + .18), (x, -.110, SITZ + .20 + h)], .0045, 7, METALL))
    a = np.linspace(-1, 1, 60); c = np.linspace(0, 1, 40); S_, T_ = np.meshgrid(a, c, indexing='ij'); Q = np.stack([S_ * (.255 + .02 * T_), .0 - .47 * np.minimum(T_ / .6, 1) - .02 * np.maximum(T_ - .6, 0), SITZ + .152 - .07 * np.abs(S_) ** 4 - .035 * np.exp(-(S_ / .28) ** 2) - .80 * np.maximum(T_ - .6, 0) + .008 * np.sin(S_ * 14) * T_], -1); D_ = tuchbahn(Q, .008, UMHANG); L.append(D_); L.append(rohr(Q[:, -1], .007, 7, JUWEL))   # Decke
    # Haende halten die Taschenuhr
    L += [hand((.088, -.285, SITZ + .188), (-.80, -.45, .02), (-.35, .25, .9), 26, l=1.08), hand((-.088, -.290, SITZ + .214), (.80, -.42, .0), (.35, .25, .9), 28, l=1.08)]
    for v in (-1, 1): L.append(zug([(v * .125, -.235, SITZ + .188), (v * .090, -.275, SITZ + .195)], kreis(.030, 18), m=SPITZE))
    U_ = [drehteil([(.001, 0), (.040, 0), (.044, .006), (.040, .014), (.001, .012)], 36, m=GOLD), drehteil([(.001, .0135), (.035, .0135), (.035, .0150), (.001, .0150)], 36, m=SPITZE), rohr([(0, 0, .017), (0, .026, .017)], .0016, 5, METALL), rohr([(0, 0, .017), (.016, -.008, .017)], .0022, 5, METALL), ring(.010, .003, 16, GOLD).schieb(0, .054, .006)]; L.append(summe(U_).rot('x', 28).schieb(0, -.315, SITZ + .225))
    for v in (-1, 1): F_ = huelle(lambda P: np.maximum(vereine(kapsel(P, (.172, -.375, .085), (.180, -.520, .060), .050, .042), kapsel(P, (.170, -.385, .10), (.170, -.395, .18), .047, .050), .03), .020 - P[:, 2]), (.08, -.60, .0), (.28, -.30, .24), 90).mat(LEDER).schieb(0, 0, .03); L.append(F_ if v > 0 else spiegel(F_))
    return summe(L)
@teil
def Traum_Alter_Kopf():
    """Uhrmacher: kahler Schaedel, kurzer weisser Vollbart, Lupenbrille auf der Stirn. Sitz: (0, .030, 1.165)"""
    f = lambda P: RV.gesicht(P, 1.) - .0009 * rausch(P, 90, 3) + sum(.0012 * np.exp(-((P[:, 2] - z) / .0014) ** 2) * (P[:, 1] < -.05) for z in (.178, .187, .196))
    K = huelle(f, (-.11, -.14, -.07), (.11, .12, .26), 200).mat(HAUT); q = K.V; ax = np.abs(q[:, 0]); K.C[:, 0] = 1 - .4 * np.exp(-(((ax - .0285) / .017) ** 2 + ((q[:, 2] - .135) / .014) ** 2)) * (q[:, 1] < -.05); L = [K]; augen(L, lider=.0024, iris=JUWEL); r = np.random.default_rng(3)
    n = K.normalen(); M_ = np.flatnonzero((q[:, 2] > .020) & (q[:, 2] < .098 + .25 * np.maximum(ax - .045, 0)) & (q[:, 1] < .004) & ~((ax < .022) & (np.abs(q[:, 2] - .079) < .007)) & ~((ax < .020) & (q[:, 2] > .098)))
    for i in r.choice(M_, 900): p = q[i]; l = r.uniform(.016, .034); g = n[i] * .45 + [0, -.12, -.9]; L.append(rohr([p - n[i] * .002, p + n[i] * .006 + g * l * .5, p + g * l], .0013, 4, HAAR, skal=[1, .9, .3]).zufall(r.random()))
    R_ = np.flatnonzero((q[:, 2] > .110) & (q[:, 2] < .165) & (q[:, 1] > .012))
    for i in r.choice(R_, 450): p = q[i]; l = r.uniform(.014, .026); L.append(rohr([p - n[i] * .002, p + n[i] * .005 + [0, .002, -l * .5], p + n[i] * .004 + [0, .002, -l]], .0014, 4, HAAR, skal=[1, .9, .3]).zufall(r.random()))
    for v in (-1, 1):
        for i in range(26): x = r.uniform(.012, .046); L.append(rohr([(v * x, -.096 + 6 * (x - .01) ** 2, .158 + r.uniform(0, .005)), (v * (x + .006), -.104 + 6 * (x - .01) ** 2, .161), (v * (x + .013), -.100 + 6 * (x - .01) ** 2, .158)], .0011, 4, HAAR))
        L += [drehteil([(.018, 0), (.023, 0), (.021, .024), (.016, .024)], 28, m=GOLD).rot('x', 68).schieb(v * .030, -.074, .204), kugel(1, 16, SILBER).skal(.016, .004, .016).rot('x', -22).schieb(v * .030, -.088, .209)]
    w = np.linspace(0, 2 * pi, 60)[:-1]; L.append(zug(np.c_[np.sin(w) * .083, .012 - np.cos(w) * .094, .186 + .014 * np.cos(w)], [(-.008, 0), (.008, 0), (.008, .003), (-.008, .003)], zu_pfad=True, oben=np.c_[np.sin(w), -np.cos(w), 0 * w], m=LEDER))
    return summe(L).rot('x', 5)
@teil
def Traum_Rollstuhl():
    """Radstuhl aus Uhrwerk: zwei grosse Zahnraeder als Raeder, runde Lehne wie ein Zifferblatt"""
    L = []; w = np.linspace(0, 2 * pi, 80)[:-1]
    for v in (-1, 1):
        L.append(scheibe(.325, .013, 36).rot('z', 90).schieb(v * .345, .10, .365)); L.append(rohr([(v * .26, .10, .365), (v * .385, .10, .365)], .030, 16, GOLD)); L.append(scheibe(.085, .008, 14).rot('z', 90).schieb(v * .24, -.42, .100))
        L += [rohr([(v * .25, .27, SITZ - .09), (v * .25, -.24, SITZ - .09), (v * .24, -.40, .12), (v * .22, -.60, .05)], .016, 10, METALL), rohr([(v * .25, -.20, SITZ - .09), (v * .285, -.21, SITZ + .12), (v * .285, .22, SITZ + .15), (v * .25, .29, SITZ + .28)], .015, 10, METALL), quader(.055, .30, .028, .010, n=6).mat(HOLZ).schieb(v * .285, -.02, SITZ + .160)]
    L += [rohr([(-.36, .10, .365), (.36, .10, .365)], .014, 10, METALL), quader(.46, .46, .070, .030, masch=.06, rauh=.004).mat(LEDER).schieb(0, .02, SITZ - .060), quader(.44, .22, .022, .008, n=6).mat(HOLZ).schieb(0, -.52, .035)]
    L += [drehteil([(.001, 0), (.285, 0), (.300, .020), (.285, .045), (.001, .030)], 60, m=HOLZ).rot('x', 90).schieb(0, .330, SITZ + .36), drehteil([(.001, .0), (.235, .0), (.215, .030), (.001, .042)], 60, m=LEDER).rot('x', 90).schieb(0, .290, SITZ + .36), ring(.262, .007, 70, GOLD).rot('x', 90).schieb(0, .282, SITZ + .36)]
    for i in range(12): a = i * pi / 6; L.append(rohr([(sin(a) * .245, .280, SITZ + .36 + cos(a) * .245), (sin(a) * .280, .280, SITZ + .36 + cos(a) * .280)], .0075 if i % 3 == 0 else .0045, 6, GOLD))
    for v in (-1, 1): L.append(rohr([(v * .22, .29, SITZ - .09), (v * .20, .325, SITZ + .16)], .017, 10, METALL))
    return summe(L)
TEILE['Figur_Puppe'] = RV.figur if False else (lambda: summe([TEILE['Traum_Puppe_Koerper'](), TEILE['Traum_Puppe_Kopf']().schieb(0, .004, 1.518), TEILE['Traum_Laterne']().schieb(.55, .1, 0)]))
TEILE['Figur_Alter'] = lambda: summe([TEILE['Traum_Alter_Koerper'](), TEILE['Traum_Alter_Kopf']().schieb(0, .030, SITZ + .605), TEILE['Traum_Rollstuhl']()])
if __name__ == '__main__':
    import bpy, traceback; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in TEILE.items():
        if n.startswith('Figur') or (nur and n not in nur): continue
        try: N = f(); N.UV = kasten_uv(N, 1.2); o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), N.V.min(0).round(2), N.V.max(0).round(2), flush=True); bpy.data.objects.remove(o)
        except Exception as e: print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-6:], flush=True)
