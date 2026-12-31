"""Leute und Dinge im Ringhort: Maiden, Haendler, Schmied, Rabe, Leuchtfeuer, Koeder. blender -b -P ringvolk.py -- [namen]
Meter, vorn ist -y, links der Figur ist +x. Bewegliche Teile haben ihren Drehpunkt im Ursprung; wo sie sitzen, steht in WRRinghort.cpp"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import numpy as np; from netz import *; from math import sin, cos, pi
STEIN, METALL, GOLD, GLUT, WACHS, KNOCHEN, STOFF, HOLZ, LEDER, HAUT, HAAR, JUWEL, TUCH, SILBER, ASCHE = range(15)
MATS = ('Stein', 'Metall', 'Gold', 'Glut', 'Wachs', 'Knochen', 'Stoff', 'Holz', 'Leder', 'Haut', 'Haar', 'Juwel', 'Tuch', 'Silber', 'Asche'); TEILE = {}; Z = 'D:/WeldenRing_Cache/bau/fbx/'
def teil(f): TEILE[f.__name__] = f; return f
def aus(N): return N if (N.normalen() * (N.V - N.V.mean(0))).sum() > 0 else N.dreh_um()
def ring(r, d, n=40, m=METALL, r2=None): w = np.linspace(0, 2 * pi, n + 1)[:-1]; return zug(np.c_[np.cos(w) * r, np.sin(w) * (r2 or r), 0 * w], kreis(d, 7), zu_pfad=True, m=m)
def kette(p, r, m=SILBER, n=8): return [kugel(r, n, m).schieb(*q) for q in np.asarray(p)]
def lauf(p, ab): # gleichmaessig verteilte Punkte auf einem Weg
    p = np.asarray(p, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.arange(0, s[-1], ab); return np.stack([np.interp(t, s, p[:, i]) for i in range(3)], -1)
def tuchbahn(P, dick, m): # Flaeche mit Dicke, beide Seiten sichtbar
    N = flaeche(P, M=m); I = N.kopie().dreh_um(); I.V += N.normalen() * dick; return summe([N, I])

# ---------- Koepfe ----------
def gesicht(P, mann=0.):
    """Kopf mit Hals, Drehpunkt am Halsansatz. mann 0: schmal und jung, 1: breit und alt"""
    a = mann; ax = np.abs(P[:, 0]); Q = np.c_[ax, P[:, 1:]]
    d = vereine(ellipsoid(P, (0, .012, .155), (.071 + .006 * a, .088, .088)), ellipsoid(P, (0, -.022, .115), (.056 + .010 * a, .068, .082)), .02); d = vereine(d, ellipsoid(P, (0, -.045, .062 - .006 * a), (.034 + .014 * a, .038 + .006 * a, .028 + .006 * a)), .035)
    d = vereine(d, ellipsoid(Q, (.040, -.052, .112), (.018, .022, .016)), .02) # Wangen
    d = -vereine(-d, ellipsoid(Q, (.0285, -.098, .140), (.019, .020, .012)), .012) # Augenhoehlen
    d = vereine(d, ellipsoid(Q, (.0285, -.072, .139), (.0125, .0125, .0125)), .003); d = vereine(d, kapsel(Q, (.010, -.088, .156), (.042, -.070, .154), .0055 + .004 * a, .004), .010) # Lider, Brauen
    d = vereine(d, kapsel(P, (0, -.087, .143), (0, -.103 - .006 * a, .110), .0058 + .002 * a, .0082 + .003 * a), .010); d = vereine(d, ellipsoid(Q, (.0085, -.094, .107), (.0062 + .002 * a, .009, .006)), .005)
    d = vereine(d, ellipsoid(P, (0, -.083, .0835), (.021 + .003 * a, .0115, .0052)), .004); d = vereine(d, ellipsoid(P, (0, -.081, .0745), (.0165 + .003 * a, .0118, .006)), .004); d = -vereine(-d, kapsel(Q, (0, -.0965, .0792), (.021, -.086, .0785), .0012), .002)
    d = vereine(d, ellipsoid(Q, (.072 + .006 * a, .012, .125), (.008, .018, .028)), .008); return vereine(d, kapsel(P, (0, .016, -.06), (0, .012, .08), .046 + .018 * a, .043 + .014 * a), .025)
def wachs(P, striche):
    """Schicht auf dem Gesicht: Dicke aus Strichen (x0,z0,x1,z1,r) in der Ansicht von vorn"""
    q = P[:, [0, 2]]; t = np.full(len(P), -.004)
    for x0, z0, x1, z1, r in striche:
        a = np.array([x0, z0]); b = np.array([x1, z1]) - a; s = np.clip((q - a) @ b / (b @ b + 1e-12), 0, 1); e = np.linalg.norm(q - a - s[:, None] * b, axis=1) / r; t = np.maximum(t, np.where(e < 1, .0062 * np.sqrt(np.clip(1 - e * e, 0, 1)), -.004 * np.minimum(e - 1, 1)))
    return np.maximum(gesicht(P) - t, P[:, 1] + .03)
def haare(n, seed, lang, m=HAAR, streu=.03, pony=True, breit=.010):
    """Straehnen vom Scheitel ueber den Schaedel, dann frei fallend"""
    r = np.random.default_rng(seed); L = []; c = np.array([0, .012, .150]); R3 = np.array([.080, .097, .097])
    for i in range(n):
        w = r.uniform(-pi, pi); th0 = r.uniform(.05, 1.25); vorn = abs(w) < .62; h = r.uniform(.0, .010); T = np.linspace(0, 1, 14); ende = r.uniform(1.12, 1.42) if vorn else 1.62; schw = r.uniform(-.25, .25) + (.35 * np.sign(w if w else 1) if vorn else 0)
        th = th0 + (ende - th0) * (T if vorn else np.minimum(T / .55, 1)); ww = w + schw * T; k = 1 + h / .09; p = c + np.c_[np.sin(ww) * np.sin(th), -np.cos(ww) * np.sin(th), np.cos(th)] * R3 * k
        if ende - th0 < .30: continue
        if not vorn:
            f = np.clip((T - .55) / .45, 0, 1); l = lang * r.uniform(.65, 1.15); p[:, 2] -= f * l; b = .012 * np.sin(f * pi) - .016 * f + r.normal() * streu * f ** 2; p[:, 0] += np.sin(w) * b; p[:, 1] -= np.cos(w) * b; p[:, :2] += np.c_[np.sin(f * 7 + i), np.cos(f * 6 + i * 2)] * .003 * f[:, None]
        elif not pony: continue
        O = p - c; O /= np.linalg.norm(O, axis=1, keepdims=True); L.append(zug(p, [(-breit, 0), (0, .0028), (breit, 0), (0, -.0015)], oben=O, skal=np.r_[np.linspace(.55, 1, 5), np.linspace(1, .10, 9)] * r.uniform(.6, 1.15), m=m).zufall(r.random()))
    return summe(L)
def finger(P, h, vor, quer, kr, l=1., d=.0088):
    """Hand aus Kapseln: h Handgelenk, vor Fingerrichtung, quer zum Daumen hin, kr Beugung in Grad je Glied"""
    vor = np.array(vor, float); vor /= np.linalg.norm(vor); quer = np.array(quer, float); quer -= vor * (quer @ vor); quer /= np.linalg.norm(quer); inn = np.cross(vor, quer); h = np.array(h, float); f = vereine(kapsel(P, h, h + vor * .035 * l, .021 * l, .024 * l), kapsel(P, h + vor * .045 * l - quer * .014 * l, h + vor * .06 * l + quer * .018 * l, .017 * l), .02)
    for i in range(4):
        p = h + vor * (.074 - .004 * abs(i - 1.4)) * l + quer * (.028 - .0185 * i) * l; w = 0
        for g in (.034, .025, .019): w += np.radians(kr); q = p + (vor * cos(w) + inn * sin(w)) * g * l * (1 - .1 * abs(i - 1.3)); f = vereine(f, kapsel(P, p, q, d * l, d * .88 * l), .005); p = q
    a = h + vor * .02 * l + quer * .022 * l; b = a + (vor * .6 + quer * .65 + inn * .35) * .036 * l; c = b + (vor * .8 + inn * .55) * .03 * l; return vereine(f, vereine(kapsel(P, a, b, .0115 * l, .0098 * l), kapsel(P, b, c, .0098 * l, .008 * l), .004), .008)
def hand(*a, l=1., **k): h = np.array(a[0], float); return huelle(lambda P: finger(P, *a, l=l, **k), h - .15 * l, h + .15 * l, 100).mat(HAUT)

# ---------- Maiden ----------
MZ = np.array([0, .10, .30, .55, .80, .90, 1.02, 1.12, 1.22, 1.31, 1.37, 1.40, 1.45]); MX = np.array([.215, .205, .185, .170, .172, .165, .125, .130, .150, .150, .105, .058, .048]); MY = np.array([.200, .190, .165, .140, .132, .125, .098, .100, .112, .096, .070, .056, .048])
def maid_leib(P):
    x, y, z = P.T; w = np.arctan2(x, -y); rx = np.interp(z, MZ, MX); ry = np.interp(z, MZ, MY); d = (np.hypot(x / rx, y / ry) - 1) * np.minimum(rx, ry); Q = np.c_[np.abs(x), y, z]
    d = vereine(d, ellipsoid(Q, (.062, -.070, 1.215), (.058, .050, .060)), .035); d = vereine(d, kapsel(Q, (.03, .008, 1.365), (.150, .008, 1.338), .046, .050), .05)
    d = vereine(d, vereine(kapsel(P, (.158, .010, 1.335), (.205, .035, 1.075), .050, .042), kapsel(P, (.205, .035, 1.075), (.150, -.130, .925), .041, .030), .03), .025); d = vereine(d, vereine(kapsel(P, (-.158, .010, 1.335), (-.222, .020, 1.085), .050, .042), kapsel(P, (-.222, .020, 1.085), (-.262, -.170, 1.145), .041, .030), .03), .025)
    n = rausch(P, 5, 3); a = z * 10.5 + w * .75 + .55 * n; b = z * 8 - w * 1.05 + .6 * rausch(P, 4, 9); k = np.abs(np.sin(a * pi)) ** .45 * .0062 + np.abs(np.sin(b * pi)) ** .5 * .0026 * glatt(1.25, .9, z) + .0030 * np.abs(rausch(P * [1, 1, 3.2], 13, 6)); fall = np.sin(w * 11 + 2.2 * n + z * 2) * .011 * glatt(.75, .15, z)
    d = d - k - fall - .0022 * rausch(P, 38, 5); return np.maximum(d, .085 + .045 * rausch(np.c_[w * 3, 0 * w, 0 * w], 1, 4) + .02 * rausch(np.c_[w * 14, 0 * w, 0 * w], 1, 7) - z)
def fuss(v):
    def f(P):
        Q = (P - [v * .085, 0, 0]) * [v, 1, 1]; d = vereine(kapsel(Q, (0, .045, .30), (0, .045, .085), .040, .031), vereine(ellipsoid(Q, (0, .055, .035), (.030, .040, .036)), kapsel(Q, (0, .03, .050), (.004, -.085, .026), .032, .026), .03), .03)
        for i in range(5): d = vereine(d, kapsel(Q, (-.024 + .0135 * i, -.085 + .006 * i, .020), (-.026 + .0145 * i, -.135 + .010 * i, .012), .0115 if not i else .009, .0105 if not i else .0075), .008)
        return np.maximum(d, .001 - Q[:, 2])
    return huelle(f, (v * .085 - .07, -.17, -.01), (v * .085 + .07, .12, .30), 110).mat(HAUT)
@teil
def Maid_Koerper():
    """Umwickeltes, zerknittertes Kleid, blosse Fuesse mit Fussreif, dunkler Umhang, Perlenkette am Guertel"""
    N = huelle(maid_leib, (-.34, -.27, .02), (.30, .27, 1.46), 330).mat(STOFF); N.C[:, 0] = glatt(.0, .5, rausch(N.V, 6, 2)) * .25; L = [N, fuss(1), fuss(-1), hand((.146, -.142, .915), (-.10, -.55, -.80), (-.6, -.5, .3), 16, l=.88), hand((-.263, -.182, 1.148), (-.20, -1, .10), (0, .1, 1), 58, l=.88)]
    # Fussreif links
    L += [ring(.0385, .0035, m=GOLD).schieb(.085, .045, .105), ring(.0395, .002, m=GOLD).schieb(.085, .045, .118)] + kette([(.085 + .041 * cos(w), .045 + .041 * sin(w), .093) for w in np.linspace(0, 2 * pi, 19)[:-1]], .0036, GOLD) + [drehteil([(.001, -.02), (.007, -.012), (.0075, -.004), (.001, 0)], 10, m=JUWEL).schieb(.085 + .042 * cos(w), .045 + .042 * sin(w), .092) for w in (-2.1, -1.57, -1.0)]
    # Umhang ueber den Schultern
    n, m = 90, 70; T, W = np.meshgrid(np.linspace(0, 1, m), np.radians(np.linspace(-124, 124, n)), indexing='ij'); lang = 1.02 + .05 * rausch(np.c_[W[0] * 4, 0 * W[0], 0 * W[0]], 1, 6) + .03 * rausch(np.c_[W[0] * 15, 0 * W[0], 0 * W[0]], 1, 8); s = T * lang[None]
    sch = glatt(0, .17, s); rx = .068 + .160 * sch + .06 * glatt(.15, 1, s); ry = .066 + .085 * sch + .10 * glatt(.15, 1, s); fa = 1 + .055 * np.sin(W * 13 + 1.3 * np.sin(s * 3)) * glatt(.10, .6, s) + .015 * np.sin(W * 29 + s * 5) * glatt(.1, .5, s); zz = 1.415 - .055 * glatt(0, .16, s) * 1.0 - np.maximum(0, s - .10) - .02 * np.abs(np.sin(W)) * sch
    Q = np.stack([np.sin(W) * rx * fa, np.cos(W) * ry * fa + .012 + .04 * T, zz], -1); L.append(tuchbahn(Q, .004, TUCH)); L[-1].rauh(.003, 16, 3, 5)
    kr = np.linspace(-124, 124, 60) * pi / 180; L.append(zug(np.c_[np.sin(kr) * .070, np.cos(kr) * .068 + .012, 1.412 + .010 * np.cos(kr) + .004 * np.sin(kr * 9)], [(-.018, -.008), (.016, -.006), (.012, .012), (-.014, .012)], m=TUCH).rauh(.004, 25, 3, 3))
    # Brosche mit Tuerkis, die den Umhang haelt
    B = [drehteil([(.001, -.004), (.030, -.004), (.034, 0), (.030, .006), (.022, .008), (.019, .006), (.001, .006)], 36, m=GOLD), drehteil([(.017, .005), (.016, .011), (.010, .015), (.001, .016)], 24, m=JUWEL)] + [kugel(.0042, 8, GOLD).schieb(cos(a) * .0265, sin(a) * .0265, .008) for a in np.linspace(0, 2 * pi, 15)[:-1]] + [zug([(cos(a) * .030, sin(a) * .030, 0), (cos(a + .1) * .046, sin(a + .1) * .046, 0)], kreis(.006, 6), skal=[1, .1], m=GOLD) for a in np.linspace(0, 2 * pi, 9)[:-1]]
    L.append(summe(B).rot('x', 74).schieb(.030, -.116, 1.318)); L.append(rohr([(-.10, -.085, 1.355), (-.03, -.105, 1.338), (.03, -.108, 1.322), (.11, -.088, 1.345)], .0085, 8, TUCH))
    # Perlenkette am Guertel, ein Ende haengt
    w = np.linspace(0, 2 * pi, 70)[:-1]; g = np.c_[np.sin(w) * .146, -np.cos(w) * .119, .995 - .030 * np.cos(w) + .008 * np.sin(w * 2)]; L += kette(lauf(g, .0135), .0058); g2 = g + [0, -.003, -.022 - 0]; g2[:, 2] -= .018 * np.maximum(0, np.cos(w)); L += kette(lauf(g2, .0135), .0050)
    h = np.array([(.040, -.126, .955), (.045, -.146, .88), (.046, -.156, .78), (.048, -.163, .66), (.046, -.171, .56)]); L += kette(lauf(h, .0135), .0055); L += [kugel(.012, 14, SILBER).schieb(.046, -.171, .548), drehteil([(.001, -.05), (.009, -.03), (.010, -.012), (.001, 0)], 12, m=SILBER).schieb(.046, -.172, .54)] + [rohr([(.046 + .006 * cos(a), -.172 + .006 * sin(a), .50), (.046 + .011 * cos(a), -.175 + .011 * sin(a), .43)], .0016, 5, SILBER) for a in np.linspace(0, 6.28, 8)[:-1]]
    return summe(L)
@teil
def Maid_Kopf():
    """Struppiges dunkles Haar bis zum Kinn, die Augen unter hellem Wachs, Halsband und blauer Anhaenger. Sitz: (0, .008, 1.40)"""
    K = huelle(gesicht, (-.10, -.13, -.05), (.10, .12, .26), 190).mat(HAUT); r = np.random.default_rng(5)
    S = [(-.046, .142, .046, .142, .0135), (-.040, .152, .040, .152, .011), (-.028, .136, -.028, .128, .016), (.028, .136, .028, .128, .016)] + [(x, .138, x * 1.03, e, rr) for x, e, rr in ((-.047, .098, .0042), (-.038, .075, .0050), (-.029, .104, .0040), (-.020, .088, .0045), (-.011, .118, .0034), (.013, .112, .0036), (.022, .070, .0050), (.031, .096, .0042), (.040, .082, .0048), (.048, .106, .0038))] + [(x * 1.03, e, x * 1.03, e - .001, rr * 1.45) for x, e, rr in ((-.038, .075, .005), (.022, .070, .005), (.040, .082, .0048), (-.020, .088, .0045))]
    W = huelle(lambda P: wachs(P, S), (-.07, -.125, .055), (.07, -.025, .175), 150).mat(WACHS); W.C[:, 1] = .3
    kappe = huelle(lambda P: np.maximum(ellipsoid(P, (0, .014, .152), (.079, .096, .096)), .10 + .075 * glatt(-.02, -.07, P[:, 1]) - P[:, 2]), (-.1, -.11, .08), (.1, .13, .26), 70).mat(HAAR)
    L = [K, W, kappe, haare(430, 3, .165)]
    # Halsband, Kette mit blauem Stein
    L += [drehteil([(.0475, .020), (.0500, .018), (.0505, .036), (.0480, .038)], 36, m=LEDER).schieb(0, .013, 0), kugel(.006, 12, SILBER).schieb(0, -.039, .026)]; t = np.linspace(-1, 1, 40); p = np.c_[.058 * t, -.055 - .035 * (1 - t ** 2) + .045 * t ** 4, .004 - .070 * (1 - t ** 2)]; L += kette(lauf(p, .006), .0022); L += [drehteil([(.001, -.034), (.010, -.022), (.0125, -.010), (.007, .002), (.001, .006)], 14, m=JUWEL).schieb(0, -.094, -.072), ring(.0085, .0018, 20, SILBER).rot('x', 90).schieb(0, -.093, -.066)]
    return summe(L)
@teil
def Maid_Stab():
    """Langer dunkler Stab mit Silberringen, Fuss bei z=0. Sitz: (-.283, -.268, 0)"""
    z = np.linspace(0, 1.86, 60); L = [rohr(np.c_[.004 * np.sin(z * 5), .004 * np.sin(z * 3.7 + 1), z], .0125, 12, HOLZ, skal=1 + .12 * np.sin(z * 23) * .5 + .15 * (z > 1.5))]
    for h, d in ((.05, .017), (.42, .0165), (.46, .0165), (.90, .0165), (1.34, .017), (1.38, .017), (1.60, .018), (1.64, .018), (1.68, .018)): L.append(drehteil([(.012, -.008), (d, -.007), (d + .002, 0), (d, .007), (.012, .008)], 20, m=SILBER).schieb(.004 * sin(h * 5), .004 * sin(h * 3.7 + 1), h))
    w = np.linspace(-.5 * pi + .35, 1.5 * pi - .35, 40); L.append(zug(np.c_[np.cos(w) * .062, 0 * w, 1.945 + np.sin(w) * .068], kreis(.008, 8), oben=(0, 1, 0), m=SILBER, skal=1 + .5 * np.sin(np.linspace(0, pi, 40)))); L.append(drehteil([(.012, 1.84), (.022, 1.85), (.026, 1.866), (.016, 1.885), (.001, 1.89)], 20, m=SILBER)); L.append(drehteil([(.001, -.024), (.014, -.008), (.016, .004), (.010, .018), (.001, .026)], 8, m=JUWEL).schieb(0, 0, 1.945))
    for a in (-.8, .8): L.append(ring(.017, .0022, 18, SILBER).rot('x', 90).schieb(sin(a) * .066, 0, 1.945 - cos(a) * .072 - .012))
    return summe(L)

# ---------- Haendler ----------
@teil
def Haendler_Koerper():
    """Sitzt mit gekreuzten Beinen: Mantel in Lagen, Schultertuch, Haende im Schoss"""
    def f(P):
        x, y, z = P.T; w = np.arctan2(x, -y); Q = np.c_[np.abs(x), y, z]; d = ellipsoid(P, (0, .02, .16), (.36, .33, .20)); d = vereine(d, vereine(kapsel(Q, (.12, .02, .18), (.34, -.20, .14), .13, .11), kapsel(Q, (.34, -.20, .13), (.02, -.34, .10), .10, .08), .06), .08)
        d = vereine(d, ellipsoid(P, (0, .06, .54), (.235, .185, .34)), .12); d = vereine(d, kapsel(Q, (.05, .05, .80), (.20, .045, .765), .085, .085), .08); d = vereine(d, vereine(kapsel(Q, (.225, .045, .75), (.335, -.045, .47), .080, .075), kapsel(Q, (.335, -.045, .47), (.120, -.285, .375), .072, .062), .05), .05)
        n = rausch(P, 4, 2); fa = np.sin(w * 13 + z * 5 + 2 * n) * .010 * glatt(.8, .3, z) + np.abs(np.sin((z * 7 + w * .6 + n) * pi)) ** .6 * .008; d = d - fa - .0025 * rausch(P, 30, 4); return np.maximum(d, .004 - z)
    N = huelle(f, (-.52, -.48, -.02), (.52, .42, .96), 270).mat(STOFF)
    def g(P): # Schultertuch
        x, y, z = P.T; w = np.arctan2(x, -y); Q = np.c_[np.abs(x), y, z]; d = vereine(ellipsoid(P, (0, .05, .70), (.265, .215, .20)), kapsel(Q, (.0, .05, .84), (.24, .04, .745), .085, .10), .08) - .008 * np.sin(w * 17 + 2 * rausch(P, 5, 1)) * glatt(.85, .65, z) - .003 * rausch(P, 28, 8); return np.maximum(d, .575 + .05 * np.sin(w * 2 + 1) + .03 * rausch(np.c_[w * 9, 0 * w, 0 * w], 1, 3) - z)
    T = huelle(g, (-.36, -.22, .48), (.36, .32, .95), 170).mat(TUCH); L = [N, T, hand((.115, -.300, .372), (-.75, -.55, -.12), (-.2, -.3, .9), 34, l=1.02), hand((-.120, -.292, .385), (.75, -.50, -.05), (.2, -.3, .9), 34, l=1.02)]
    for v in (-1, 1): L.append(zug([(v * .165, -.255, .372), (v * .145, -.275, .374)], kreis(.066, 20), m=LEDER))
    b = np.linspace(0, 1, 30); L.append(zug(np.c_[.22 - .42 * b, -.165 - .045 * np.sin(b * pi), .74 - .36 * b], [(-.022, -.004), (.022, -.004), (.022, .006), (-.022, .006)], oben=(0, -1, .1), m=LEDER)); L.append(quader(.055, .012, .055, .004, n=4).mat(GOLD).schieb(.02, -.218, .565))
    for i in range(5): L.append(drehteil([(.001, 0), (.014, .004), (.015, .040), (.008, .048), (.009, .056), (.001, .057)], 12, m=(JUWEL, GOLD, KNOCHEN)[i % 3]).schieb(.17 - .075 * i, -.205 - .025 * sin((i + .5) / 5 * pi), .655 - .066 * i))
    return summe(L)
@teil
def Haendler_Kopf():
    """Breiter Schlapphut mit Rabenfeder, Tuch ueber dem Mund, grauer Bart. Sitz: (0, .045, .86)"""
    K = huelle(lambda P: gesicht(P, 1.), (-.11, -.14, -.05), (.11, .12, .26), 150).mat(HAUT); L = [K, haare(200, 8, .15, pony=False, m=HAAR)]; r = np.random.default_rng(2)
    for i in range(130): x = r.uniform(-1, 1); t = np.linspace(0, 1, 10); l = r.uniform(.12, .24) * (1 - .45 * abs(x)); p = np.c_[x * .055 * (1 - .4 * t) + r.normal() * .008 * t, -.070 - .028 * (1 - x * x) - .035 * np.sin(t * 2) + r.uniform(-.006, .006), .082 - .035 * (1 - x * x) + .035 * x * x - l * t]; L.append(zug(p, [(-.007, 0), (0, .003), (.007, 0), (0, -.002)], oben=(0, -1, .2), skal=np.linspace(1, .12, 10), m=HAAR).zufall(r.random()))
    for i in (-1, 1): L.append(zug([(i * .003, -.106, .096), (i * .025, -.105, .088), (i * .052, -.092, .068), (i * .062, -.086, .050)], [(-.007, 0), (0, .005), (.007, 0), (0, -.004)], oben=(0, -1, 0), skal=[1, 1.1, .7, .1], m=HAAR))
    p = [(.001, .315), (.045, .312), (.072, .290), (.086, .235), (.092, .188), (.130, .180), (.200, .176), (.262, .166), (.266, .160), (.200, .168), (.125, .172), (.088, .176)]; H = drehteil(p, 72, m=LEDER); w = np.arctan2(H.V[:, 0], -H.V[:, 1]); q = np.hypot(H.V[:, 0], H.V[:, 1]); H.V[:, 2] += glatt(.09, .27, q) * (.030 * np.sin(w * 2 + .8) + .018 * np.sin(w * 5) - .012); H.V[:, 0] *= .96; H.V[:, 1] = H.V[:, 1] * 1.10 + .008; H.rauh(.006, 9, 3, 5); L.append(aus(H)); L.append(drehteil([(.090, .186), (.0955, .188), (.0935, .216), (.088, .216)], 48, m=STOFF).skal(.96, 1.10, 1).schieb(0, .008, 0))
    t = np.linspace(0, 1, 16); f = np.c_[.088 + .055 * t, -.01 + .16 * t, .205 + .13 * t - .05 * t ** 2]; L += [zug(f, [(-.020, 0), (0, .002), (.020, 0), (0, -.002)], oben=(.8, -.3, .4), skal=np.sin(np.linspace(.25, pi - .03, 16)), m=HAAR), rohr(f, .0018, 5, KNOCHEN)]
    return summe(L)
def flasche(h=.12, r=.03, m=JUWEL): return summe([drehteil([(.001, 0), (r, .002), (r, h * .5), (r * .35, h * .72), (r * .35, h * .92), (r * .45, h)], 18, m=m), drehteil([(r * .3, h * .95), (r * .3, h * 1.1), (.001, h * 1.12)], 10, m=HOLZ)])
def laterne():
    L = [drehteil([(.001, 0), (.055, 0), (.058, .015), (.045, .02), (.001, .02)], 20, m=METALL), drehteil([(.05, .15), (.058, .155), (.03, .19), (.008, .2), (.001, .2)], 20, m=METALL), ring(.018, .003, 16, METALL).rot('x', 90).schieb(0, 0, .215), drehteil([(.001, .02), (.020, .02), (.020, .075), (.001, .078)], 12, m=WACHS), drehteil([(.001, .076), (.008, .085), (.005, .105), (.001, .122)], 10, m=GLUT)]
    return summe(L + [rohr([(cos(a) * .047, sin(a) * .047, .015), (cos(a) * .047, sin(a) * .047, .155)], .0035, 6, METALL) for a in np.linspace(0, 2 * pi, 7)[:-1]])
@teil
def Haendler_Kram():
    """Teppich, Tragegestell mit Buendeln, Kiste mit den wenigen Waren. Der Haendler sitzt im Ursprung"""
    r = np.random.default_rng(7); L = []; a, b = np.meshgrid(np.linspace(-1, 1, 70), np.linspace(-1, 1, 50), indexing='ij'); q = np.c_[a.ravel() * 2, b.ravel() * 2, 0 * a.ravel()]; h = (.010 + .012 * np.maximum(0, rausch(q, 1.6, 3)) ** 1).reshape(a.shape); T = np.stack([a * 1.15, b * .78 - .12, h], -1); N = flaeche(T, M=TUCH); L.append(N if N.normalen()[:, 2].mean() > 0 else N.dreh_um())
    for i in range(46):
        for v in (-1, 1): y = -.88 + 1.52 * i / 45; L.append(rohr([(v * 1.145, y, .012), (v * (1.20 + r.uniform(0, .03)), y + r.normal() * .01, .004)], .004, 5, KNOCHEN))
    # Gestell hinten
    G = []
    for x in (-.27, .27): G.append(rohr([(x, 0, 0), (x * .96, .03, .7), (x * .85, .05, 1.42)], .021, 9, HOLZ))
    for z in (.18, .55, .95, 1.32): G.append(rohr([(-.33, .02, z), (.33, .02, z)], .017, 8, HOLZ))
    def sack(c, s, sd): c = np.array(c); s = np.array(s); return huelle(lambda P: ellipsoid(P, c, s) - .012 * np.sin(np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]) * 9 + sd) * glatt(-1, 1, (P[:, 2] - c[2]) / s[2]) - .008 * rausch(P, 12, sd), c - s * 1.3, c + s * 1.3, 60)
    G += [sack((0, .17, .36), (.29, .19, .30), 1).mat(LEDER), sack((-.10, .16, .80), (.20, .16, .20), 4).mat(STOFF), sack((.17, .14, .76), (.13, .13, .15), 6).mat(LEDER)]
    for z, y, rr, m in ((1.08, .13, .085, TUCH), (1.24, .12, .075, STOFF)): s = np.linspace(0, 5 * 2 * pi, 90); p = np.c_[0 * s, np.cos(s) * rr * (1 - .13 * s / 10), np.sin(s) * rr * (1 - .13 * s / 10)]; G += [zug([(-.36, y, z), (-.2, y, z + .008), (.2, y, z - .006), (.37, y, z)], kreis(rr, 22), m=m).rauh(.006, 12, 3, 2)] + [zug([(x - .02, y, z), (x + .02, y, z)], kreis(rr + .006, 22), m=LEDER) for x in (-.2, .2)]
    G += [laterne().schieb(.36, -.03, .98), rohr([(.31, .02, 1.32), (.36, -.02, 1.30), (.36, -.03, 1.21)], .006, 6, METALL)]; G += [summe([drehteil([(.001, 0), (.06, .005), (.085, .05), (.085, .09), (.090, .092), (.080, .09), (.078, .05), (.001, .012)], 24, m=METALL), rohr([(.085, 0, .085), (.25, 0, .10)], .008, 6, METALL)]).rot('y', 85).schieb(-.36, .02, .74)]
    for i in range(6): x = -.28 + .10 * i; G.append(rohr([(x, -.015, 1.31), (x + .01, -.02, 1.20)], .003, 5, LEDER)); G.append(drehteil([(.001, -.05), (.012, -.03), (.010, 0), (.001, .004)], 8, m=(KNOCHEN, SILBER, GOLD)[i % 3]).schieb(x + .01, -.02, 1.19))
    L.append(summe(G).rot('x', -4).schieb(0, .48, 0))
    # Kiste mit Waren rechts vorn
    K = [quader(.62, .40, .03, .006, zufall=i / 5, rauh=.003, seed=i).mat(HOLZ).schieb(0, 0, .30) for i in range(1)]
    for i in range(4):
        for v in (-1, 1): K.append(quader(.60, .02, .062, .004, zufall=r.random(), rauh=.002, seed=i).mat(HOLZ).schieb(0, v * .185, .035 + .070 * i)); K.append(quader(.02, .36, .062, .004, zufall=r.random(), rauh=.002, seed=i + 9).mat(HOLZ).schieb(v * .295, 0, .035 + .070 * i))
    K += [quader(.045, .045, .29, .004, n=3).mat(METALL).schieb(x, y, .145) for x in (-.29, .29) for y in (-.18, .18)]; K.append(tuchbahn(np.stack([a[::2, ::2] * .24, b[::2, ::2] * .15, .322 + .003 * np.sin(a[::2, ::2] * 9)], -1), -.003, STOFF)); K += [flasche(.14, .032).schieb(-.18, .06, .322), flasche(.11, .027, JUWEL).schieb(-.11, .10, .322), flasche(.10, .024, GLUT).schieb(-.20, -.04, .322)]
    K += [rohr([(.02, .02, .345), (.20, .07, .345)], .021, 14, KNOCHEN), rohr([(.04, -.05, .340), (.21, -.015, .340)], .016, 14, KNOCHEN), laterne().skal(.8, .8, .8).schieb(.24, .13, .322)]; K += [quader(.03, .022, .045, .009, seed=i, rauh=.004).rot('x', 60 + 40 * i).rot('z', 50 * i).mat(SILBER).schieb(-.06 + .035 * i, -.09, .338) for i in range(3)]
    L.append(summe(K).rot('z', 14).schieb(-.80, -.30, 0)); return summe(L)
@teil
def Haendler_Stange():
    """Sitzstange, auf der der Rabe wohnt. Griffhoehe 1.12"""
    z = np.linspace(0, 1.12, 24); L = [rohr(np.c_[.010 * np.sin(z * 5), .008 * np.sin(z * 4 + 1), z], .019, 9, HOLZ), rohr([(-.24, .006, 1.115), (-.1, 0, 1.12), (.1, .003, 1.125), (.25, -.004, 1.115)], .0145, 9, HOLZ)] + [rohr([(0, 0, .30), (cos(a) * .13, sin(a) * .13, .12), (cos(a) * .22, sin(a) * .22, .0)], .013, 7, HOLZ) for a in (.4, 2.5, 4.6)]
    L += [rohr([(.018 * cos(t), .018 * sin(t), 1.09 + .06 * t / 20) for t in np.linspace(0, 20, 60)], .004, 5, LEDER), rohr([(-.20, 0, 1.11), (-.20, 0, .98)], .002, 5, LEDER), drehteil([(.030, 0), (.034, .002), (.036, .035), (.033, .036), (.028, .006), (.001, .005), (.001, 0)], 18, m=METALL).schieb(-.20, 0, .945)]; return summe(L)

# ---------- Schmied ----------
SCH = np.array([-.262, -.035, 1.475]); ELL = .315
@teil
def Schmied_Koerper():
    """Beugt sich leicht vor: Lederschuerze ueber blossem Oberkoerper, die Linke haelt mit der Zange das Werkstueck. Rechter Arm getrennt"""
    def haut(P):
        x, y, z = P.T; Q = np.c_[np.abs(x), y, z]; d = vereine(ellipsoid(P, (0, .02, 1.12), (.205, .165, .20)), ellipsoid(P, (0, -.020, 1.34), (.235, .165, .20)), .10); d = vereine(d, ellipsoid(Q, (.095, -.135, 1.375), (.105, .060, .070)), .035); d = vereine(d, kapsel(Q, (.05, .015, 1.515), (.215, -.005, 1.490), .070, .080), .06); d = vereine(d, ellipsoid(Q, (.255, -.025, 1.475), (.090, .095, .095)), .045)
        d = vereine(d, kapsel(P, (.265, -.035, 1.455), (.355, -.140, 1.205), .078, .062), .04); d = vereine(d, ellipsoid(P, (.318, -.120, 1.31), (.066, .070, .085)), .03); d = vereine(d, kapsel(P, (.355, -.140, 1.205), (.225, -.385, 1.075), .064, .038), .03); d = vereine(d, kapsel(P, (0, .02, 1.50), (0, -.035, 1.60), .080, .068), .05); return d - .0012 * rausch(P, 40, 3)
    N = huelle(haut, (-.40, -.45, .95), (.46, .26, 1.66), 230).mat(HAUT)
    def hose(P):
        x, y, z = P.T; w = np.arctan2(x, -y); d = vereine(ellipsoid(P, (0, .02, .99), (.200, .165, .15)), vereine(kapsel(P, (.095, .01, .95), (.150, -.090, .50), .108, .075), kapsel(P, (.150, -.090, .50), (.165, -.040, .13), .078, .066), .03), .05); d = vereine(d, vereine(kapsel(P, (-.095, .01, .95), (-.155, .030, .50), .108, .075), kapsel(P, (-.155, .030, .50), (-.175, .110, .13), .078, .066), .03), .05); return d - .006 * np.sin(z * 34 + 4 * rausch(P, 5, 2)) - .003 * rausch(P, 25, 1)
    H = huelle(hose, (-.32, -.24, .08), (.32, .24, 1.16), 190).mat(STOFF)
    def stiefel(P):
        d = 9 * np.ones(len(P))
        for x, y, g in ((.168, -.04, .10), (-.180, .11, -.22)):
            v = np.array([sin(g) , -cos(g), 0]); a = np.array([x, y, 0]); e = vereine(kapsel(P, a + [0, 0, .30], a + [0, .01, .09], .078, .064), kapsel(P, a + v * -.03 + [0, 0, .055], a + v * .15 + [0, 0, .045], .055, .050), .05); e = np.minimum(e, np.maximum(kapsel(P, a + v * -.04 + [0, 0, .02], a + v * .16 + [0, 0, .02], .064), P[:, 2] - .022)); d = np.minimum(d, e)
        return np.maximum(d - .003 * rausch(P, 18, 6), .001 - P[:, 2])
    B = huelle(stiefel, (-.32, -.29, -.01), (.32, .24, .40), 150).mat(LEDER); L = [N, H, B]
    # Schuerze: folgt vorn dem Leib, faellt frei bis unter die Knie
    n, m = 44, 60; T, W = np.meshgrid(np.linspace(0, 1, m), np.linspace(-1, 1, n), indexing='ij'); z = 1.44 - 1.02 * T; br = np.interp(z, [.4, .9, 1.10, 1.25, 1.44], [.27, .25, .235, .185, .115]); x = W * br; vo = np.interp(z, [.42, .75, .95, 1.10, 1.25, 1.36, 1.44], [.235, .215, .190, .175, .190, .215, .195]); y = -vo + (np.abs(W) ** 2.4) * np.interp(z, [.4, .9, 1.15, 1.44], [.06, .13, .13, .055]) - .010 * np.sin(W * 8 + 2) * glatt(.95, .5, z); L.append(tuchbahn(np.stack([x, y, z + .018 * rausch(np.c_[W[0] * 5, 0 * W[0], 0 * W[0]], 1, 3)[None] * T ** 6], -1), .007, LEDER)); L[-1].rauh(.004, 9, 3, 6)
    for v in (-1, 1): L.append(zug([(v * .105, -.185, 1.435), (v * .115, -.110, 1.545), (v * .085, .030, 1.585), (0, .115, 1.545)], [(-.014, -.003), (.014, -.003), (.014, .005), (-.014, .005)], oben=(0, -.3, 1), m=LEDER)); L.append(kugel(.009, 10, METALL).schieb(v * .100, -.200, 1.425))
    w = np.radians(np.linspace(50, 310, 40)); L.append(zug(np.c_[np.sin(w) * .222, -np.cos(w) * .188 + .012, 1.055 + .008 * np.cos(w)], [(-.025, -.004), (.025, -.004), (.025, .007), (-.025, .007)], oben=np.c_[np.sin(w), -np.cos(w), 0 * w], m=LEDER))
    # linke Hand mit Zange und gluehendem Eisen
    L.append(hand((.222, -.392, 1.070), (-.42, -.86, -.30), (.2, .15, .95), 62, l=1.12)); a = np.array([.215, -.44, 1.052]); b = np.array([.085, -.745, .930]); r = b - a
    for v in (-1, 1): L.append(rohr([a - r * .55 + [v * .030, 0, .02], a + [v * .012, 0, .005], a + r * .55 - [v * .002, 0, 0], a + r * .70 + [v * .016, 0, 0], b + [v * .006, 0, .004]], .0072, 8, METALL))
    L += [kugel(.013, 12, METALL).schieb(*(a + r * .55)), quader(.24, .038, .012, .004, n=4).rot('z', 66).mat(GLUT).schieb(.052, -.800, .925)]
    L.append(zug(np.array([(.250, -.335, 1.103), (.228, -.378, 1.080)]), kreis(.046, 20), m=LEDER)); return summe(L)
@teil
def Schmied_Kopf():
    """Kahl, Stirnriemen, geflochtener Bart. Sitz: (0, -.030, 1.585)"""
    K = huelle(lambda P: gesicht(P, 1.) - .002 * rausch(P, 30, 2), (-.12, -.15, -.06), (.12, .13, .27), 170).mat(HAUT); L = [K, drehteil([(.0795, .168), (.0835, .168), (.0815, .192), (.0775, .192)], 40, m=LEDER).skal(.945, 1.10, 1).rot('x', 6).schieb(0, .030, -.004)]; r = np.random.default_rng(4)
    for i in range(210): x = r.uniform(-1, 1); t = np.linspace(0, 1, 9); l = r.uniform(.07, .13) * (1 - .3 * abs(x)); p = np.c_[x * .066 * (1 - .45 * t), -.066 - .030 * (1 - x * x) - .020 * np.sin(t * 2.2) + .05 * abs(x) ** 3 + r.uniform(-.006, .008), .085 - .040 * (1 - x * x) + .045 * abs(x) ** 2.5 - l * t]; L.append(zug(p, [(-.0075, 0), (0, .004), (.0075, 0), (0, -.002)], oben=(0, -1, .2), skal=np.linspace(1, .2, 9), m=HAAR).zufall(r.random()))
    for i in (-1, 1): L.append(zug([(i * .002, -.110, .098), (i * .025, -.108, .091), (i * .050, -.094, .070), (i * .060, -.086, .045)], [(-.008, 0), (0, .006), (.008, 0), (0, -.004)], oben=(0, -1, 0), skal=[1, 1.2, .8, .15], m=HAAR)); L.append(zug([(i * .012, -.099, .163), (i * .030, -.093, .168), (i * .050, -.076, .158)], [(-.006, 0), (0, .006), (.006, 0), (0, -.003)], oben=(0, -1, .2), skal=[.8, 1.1, .3], m=HAAR))
    for v in (-1, 0, 1): t = np.linspace(0, 1, 30); L.append(rohr(np.c_[.011 * np.sin(t * 16 + v * 2.09), -.118 - .008 * np.cos(t * 32 + v * 2.09) + .01 * t, -.035 - .13 * t], .010, 7, HAAR, skal=np.linspace(1.1, .6, 30)))
    L.append(drehteil([(.012, 0), (.016, .003), (.016, .02), (.012, .023)], 16, m=METALL).schieb(0, -.109, -.163)); return summe(L)
@teil
def Schmied_Oberarm(): # Sitz (-.262,-.035,1.475), haengt nach -z
    return huelle(lambda P: vereine(vereine(kapsel(P, (0, 0, 0), (0, 0, -ELL), .080, .062), ellipsoid(P, (0, -.012, -.17), (.072, .078, .095)), .03), ellipsoid(P, (-.005, 0, .005), (.086, .092, .092)), .04) - .001 * rausch(P, 40, 2), (-.12, -.12, -.40), (.12, .12, .12), 110).mat(HAUT)
@teil
def Schmied_Unterarm(): # Drehpunkt Ellbogen, zeigt nach -y, Hammer nach oben
    N = huelle(lambda P: vereine(kapsel(P, (0, 0, 0), (0, -.265, 0), .066, .038), ellipsoid(P, (0, -.075, .0), (.064, .085, .062)), .03) - .001 * rausch(P, 40, 5), (-.09, -.32, -.09), (.09, .09, .09), 100).mat(HAUT); L = [N, zug([(0, -.175, 0), (0, -.250, 0)], kreis(.049, 20), oben=(0, 0, 1), m=LEDER), hand((0, -.268, 0), (0, -1, -.12), (0, 0, 1), 64, l=1.15)]
    y = -.345; L += [rohr([(0, y, -.10), (0, y, .14), (0, y - .004, .42)], .0155, 10, HOLZ), quader(.062, .150, .068, .010, n=6).mat(METALL).schieb(0, y - .004, .42), quader(.050, .012, .056, .004, n=4).mat(METALL).schieb(0, y - .082, .42)]; L[-2].C[:, 1] = .4; return summe(L)

# ---------- Rabe ----------
def federn(L, p, richt, oben, l, b, m=HAAR, z=.5): # eine Feder
    t = np.linspace(0, 1, 9); r = np.asarray(richt, float); r /= np.linalg.norm(r); L.append(zug(np.asarray(p) + r * l * t[:, None] + np.outer(-.10 * l * t ** 2, oben), [(-b, 0), (0, b * .16), (b, 0), (0, -b * .08)], oben=oben, skal=np.array([.35, .7, .9, 1, 1, .97, .88, .65, .12]), m=m).zufall(z))
def rabenleib(P):
    a = np.radians(-30); y = P[:, 1] * cos(a) + P[:, 2] * sin(a); z = -P[:, 1] * sin(a) + P[:, 2] * cos(a); Q = np.c_[P[:, 0], y, z]; d = ellipsoid(Q, (0, 0, 0), (.060, .128, .064)); d = vereine(d, kapsel(Q, (0, -.07, .015), (0, -.115, .020), .050, .040), .04); return d - .0035 * np.abs(np.sin(Q[:, 1] * 90 + 5 * np.sin(np.arctan2(Q[:, 0], Q[:, 2]) * 9))) * .8
def rabenbeine(L, zu):
    for v in (-1, 1):
        if zu: L.append(kapselnetz((v * .025, .02, -.055), (v * .025, .10, -.050), .010, .005, METALL)); continue
        L.append(kapselnetz((v * .028, .015, -.045), (v * .030, .005, -.105), .020, .008, HAAR)); L.append(rohr([(v * .030, .005, -.10), (v * .031, -.004, -.150)], .0045, 7, METALL))
        for w in (-.45, 0, .45, pi): L.append(rohr([(v * .031, -.004, -.150), (v * .031 + sin(w) * .03, -.004 - cos(w) * .03, -.150), (v * .031 + sin(w) * .045, -.004 - cos(w) * .042, -.166)], .0040, 6, METALL, skal=[1, .9, .3]))
def kapselnetz(a, b, r1, r2, m): return rohr([a, np.array(a) * .5 + np.array(b) * .5, b], r1, 9, m, skal=[1, .5 + r2 / r1 / 2, r2 / r1])
def schwanz(L, a=28):
    for i in range(7): w = np.radians(-15 + 5 * i); e = np.radians(a); federn(L, (sin(w) * .04, .095, -.055), (sin(w), cos(w) * cos(e), -cos(w) * sin(e)), (0, sin(e), cos(e)), .150 - .006 * abs(i - 3), .016, z=i / 7)
@teil
def Rabe_Sitz():
    """Sitzend, Fluegel angelegt. Ursprung im Leib, Krallen bei z=-.155"""
    L = [huelle(rabenleib, (-.09, -.17, -.12), (.09, .17, .14), 110).mat(HAAR)]; schwanz(L); rabenbeine(L, False)
    for v in (-1, 1):
        for i in range(9): f = i / 8; e = np.radians(24 + 6 * f); federn(L, (v * (.057 - .012 * f), -.050 + .055 * f, .045 - .035 * f), (-v * .10, cos(e), -sin(e)), (v * .93, .1, .35), .165 + .03 * f - .02 * abs(f - .6), .019, z=f)
        for i in range(7): f = i / 6; federn(L, (v * .060, -.060 + .022 * i, .048 - .016 * i), (-v * .03, .85, -.45), (v * .95, .1, .3), .070, .017, z=1 - f)
    return summe(L)
@teil
def Rabe_Flug(): L = [huelle(rabenleib, (-.09, -.17, -.12), (.09, .17, .14), 110).mat(HAAR)]; schwanz(L, 14); rabenbeine(L, True); return summe(L).rot('x', 18)
def schwinge(v):
    L = [rohr([(0, 0, 0), (v * .11, -.030, .012), (v * .25, -.005, .010), (v * .33, .035, .004)], .014, 8, HAAR, skal=[1.3, 1, .7, .2])]
    for i in range(19):
        f = i / 18; x = .02 + .30 * f; w = np.radians(4 + 72 * f ** 2.2); p = (v * x, -.022 * sin(min(1, x / .2) * pi / 2) + .05 * max(0, f - .5), .008); federn(L, p, (v * sin(w), cos(w), -.02), (0, 0, 1), .135 + .095 * f ** 1.5, .017, z=f)
        if i % 2 == 0: federn(L, (p[0], p[1] - .008, p[2] + .007), (v * sin(w), cos(w), -.02), (0, 0, 1), .080, .018, z=1 - f)
    return summe(L)
@teil
def Rabe_Schwinge_l(): return schwinge(1)
@teil
def Rabe_Schwinge_r(): return schwinge(-1)
@teil
def Rabe_Kopf():
    """Sitz: (0, -.100, .078)"""
    f = lambda P: vereine(ellipsoid(P, (0, -.012, .022), (.031, .040, .031)), kapsel(P, (0, .02, -.02), (0, 0, .012), .040, .032), .02) - .002 * np.abs(np.sin(P[:, 1] * 130 + 4 * np.sin(P[:, 2] * 90))); L = [huelle(f, (-.06, -.07, -.07), (.06, .08, .07), 80).mat(HAAR)]
    t = np.linspace(0, 1, 9); L.append(zug(np.c_[0 * t, -.044 - .058 * t, .026 - .003 * t - .012 * t ** 3], [(-.0095, -.004), (.0095, -.004), (.006, .008), (0, .011), (-.006, .008)], oben=(0, 0, 1), skal=np.linspace(1.15, .12, 9), m=METALL)); L.append(zug(np.c_[0 * t, -.042 - .046 * t, .015 - .001 * t], [(-.008, .003), (.008, .003), (0, -.007)], oben=(0, 0, 1), skal=np.linspace(1, .12, 9), m=METALL))
    for v in (-1, 1): L.append(kugel(.0052, 12, JUWEL).schieb(v * .0262, -.030, .032))
    for i in range(12): w = i * .55 - 3; federn(L, (sin(w) * .032, -.02 + .01 * cos(w), -.012), (sin(w) * .3, .1 - .2 * cos(w), -1), (sin(w), -cos(w), .1), .045, .009, z=i / 12)
    return summe(L)

# ---------- Leuchtfeuer und Koeder ----------
def knochen(l, r=.012): return summe([rohr([(-l / 2, 0, 0), (0, 0, r * .3), (l / 2, 0, 0)], r, 9, KNOCHEN, skal=[1.1, .75, 1.1])] + [kugel(r * 1.25, 10, KNOCHEN).schieb(s * l / 2, v * r * .8, 0) for s in (-1, 1) for v in (-1, 1)])
@teil
def Leuchtfeuer():
    """Schwert mit gedrehter Klinge in einem Haufen aus Asche und Knochen, runder Kranz aus dunklen Steinplatten"""
    r = np.random.default_rng(11); L = []; n, m = 96, 40; W, S = np.meshgrid(np.linspace(0, 2 * pi, n + 1)[:-1], np.linspace(0, 1, m), indexing='ij'); q = S * .56 * (1 + .10 * np.sin(W * 3 + 1) + .06 * np.sin(W * 7)); P = np.stack([np.cos(W) * q, np.sin(W) * q, 0 * q], -1); k = P.reshape(-1, 3); P[..., 2] = .20 * (1 - S ** 1.25) ** 1.25 + .034 * (fbm(k, 9, 4, 3) * 1.1).reshape(S.shape) * (1 - S ** 6) - .012 * S ** 8; A = flaeche(P, zu_u=True, M=ASCHE); A = A if A.normalen()[:, 2].mean() > 0 else A.dreh_um(); A.C[:, 0] = glatt(.0, .5, fbm(k, 14, 3, 5)) * .6; L.append(A)
    for R0, R1, an, h in ((.60, .86, 11, .050), (.89, 1.20, 15, .034)):
        for i in range(an): # Steinplatten
            a = (i + r.uniform(-.06, .06)) / an * 2 * pi; br = 2 * pi * (R0 + R1) / 2 / an - .020; p = quader(R1 - R0 - r.uniform(0, .03), br, .09, .014, zufall=r.random(), rauh=.009, seed=i + int(R0 * 50), masch=.03).mat(STEIN); p.V[:, 1] *= 1 + (p.V[:, 0]) / ((R0 + R1) / 2); L.append(p.rot('x', r.uniform(-3, 3)).rot('y', r.uniform(-3, 3)).schieb((R0 + R1) / 2, 0, h - .045 + r.uniform(-.008, .008)).rot('z', np.degrees(a)))
    for i in range(34): a = r.uniform(0, 2 * pi); d = r.uniform(.10, .50); L.append(knochen(r.uniform(.10, .26), r.uniform(.007, .013)).rot('y', r.uniform(-25, 25)).rot('z', r.uniform(0, 360)).schieb(cos(a) * d, sin(a) * d, .20 * (1 - (d / .56) ** 1.25) ** 1.25 + .016).zufall(r.random()))
    for i in range(3): # Rippen
        a = 1.1 + i * .16; t = np.linspace(0, 1, 12); L.append(rohr(np.c_[.30 + .02 * np.sin(t * pi), 0 * t + .05 * i, .06 + .15 * np.sin(t * 2.4)] + np.c_[-.16 * t, 0 * t, 0 * t], .0085, 7, KNOCHEN, skal=np.linspace(1, .5, 12)).rot('z', 70 + 9 * i))
    f = lambda P: np.maximum(np.maximum(vereine(ellipsoid(P, (0, 0, .055), (.062, .078, .060)), ellipsoid(P, (0, -.050, .022), (.040, .040, .040)), .02), -ellipsoid(np.c_[np.abs(P[:, 0]), P[:, 1:]], (.026, -.075, .042), (.017, .022, .016))), -ellipsoid(P, (0, -.088, .014), (.008, .012, .012))); S1 = huelle(f, (-.08, -.1, -.03), (.08, .09, .12), 60).mat(KNOCHEN); L += [S1.kopie().rot('x', -14).rot('z', -28).schieb(-.24, -.24, .070), S1.kopie().rot('x', 20).rot('y', 30).rot('z', 150).schieb(.27, .17, .065)]
    for i in range(80): a = r.uniform(0, 2 * pi); d = abs(r.normal()) * .16 + .03; h = .20 * (1 - min(1, d / .56) ** 1.25) ** 1.25; g = r.uniform(.010, .026); L.append(kugel(g, 7, GLUT if r.random() < .75 else STEIN).skal(1, r.uniform(.6, 1), r.uniform(.5, .9)).rauh(.004, 40, 2, i).schieb(cos(a) * d, sin(a) * d, h + .006))
    # Schwert: Spirale statt glatter Klinge
    z = np.linspace(.05, .98, 130); t = (z - .05) / .93; b = .030 * (1 + .10 * np.sin(z * 40)); G = []
    ph = z * 15; profil = [(-1, 0), (-.5, .42), (0, .30), (.5, .42), (1, 0), (.5, -.42), (0, -.30), (-.5, -.42)]; K = np.stack([np.stack([(np.cos(ph) * a - np.sin(ph) * c) * b + .010 * np.sin(z * 6), (np.sin(ph) * a + np.cos(ph) * c) * b + .008 * np.sin(z * 5 + 1), z], -1) for a, c in profil], 1); K = aus(flaeche(K, zu_v=True, M=METALL)); K.C[:, 1] = np.tile([.9, .2, 0, .2, .9, .2, 0, .2], 130); K.rauh(.003, 30, 3, 4); L.append(K)
    x = np.linspace(-1, 1, 15); L += [zug(np.c_[x * .125, 0 * x, .985 - .018 * np.abs(x) ** 2], [(-.013, -.012), (.013, -.012), (.013, .012), (-.013, .012)], skal=1 + .35 * np.abs(x) ** 3, m=METALL).rot('z', 24), rohr([(0, 0, .985), (.002, 0, 1.09), (0, 0, 1.185)], .0145, 10, LEDER), rohr([(.0155 * cos(w), .0155 * sin(w), .995 + .18 * w / 60) for w in np.linspace(0, 60, 160)], .0028, 5, LEDER), kugel(.026, 16, METALL).skal(1, 1, .85).schieb(0, 0, 1.205)]
    N = summe(L); return N
def koeder():
    """Koeder: getrocknetes Fleisch und rote Beeren an einer Schnur, dazu blanker Tand, den Raben lieben"""
    r = np.random.default_rng(3); L = [huelle(lambda P: ellipsoid(P, (0, 0, .045), (.070, .052, .046)) - .006 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 8) * glatt(.02, .09, P[:, 2]) - .004 * rausch(P, 30, 2), (-.1, -.08, -.02), (.1, .08, .12), 70).mat(LEDER), ring(.028, .005, 24, KNOCHEN).schieb(0, 0, .092), drehteil([(.024, .090), (.040, .118), (.047, .135), (.044, .136), (.034, .115), (.018, .092)], 26, m=LEDER).rauh(.006, 25, 3, 2)]
    for i in range(3): a = -.7 + .7 * i; t = np.linspace(0, 1, 10); L.append(zug(np.c_[.012 * i - .012 + .03 * a * t, -.02 - .06 * t + .02 * t ** 2, .118 + .045 * np.sin(t * 2.6) - .02 * t], [(-.011, 0), (0, .006), (.011, 0), (0, -.005)], oben=(0, 0, 1), skal=1 + .2 * np.sin(t * 14 + i) - .4 * t ** 4, m=STOFF))
    for i in range(9): a = r.uniform(-2.6, -.5); d = r.uniform(.045, .085); L.append(kugel(.0095, 12, GLUT).schieb(cos(a) * d, sin(a) * d - .012, .010 + .02 * r.random()))
    for i, a in enumerate((.3, .75, 1.2)): federn(L, (.018 * cos(a), .010, .105), (cos(a) * .7, .35, .85), (0, -1, .35), .125, .012, z=i / 3)
    L += [ring(.016, .0035, 24, GOLD).rot('x', 60).schieb(.055, -.052, .016), drehteil([(.001, 0), (.015, 0), (.015, .003), (.001, .003)], 20, m=SILBER).rot('x', 20).schieb(-.055, -.055, .006)]; return summe(L)
@teil
def Koeder(): return koeder().skal(1.7, 1.7, 1.7)
def figur(*T): return lambda: summe([TEILE[n]().rot('z', w).schieb(*o) for n, w, o in T])
TEILE['Figur_Maid'] = figur(('Maid_Koerper', 0, (0, 0, 0)), ('Maid_Kopf', 0, (0, .008, 1.40)), ('Maid_Stab', 0, (-.283, -.268, 0))); TEILE['Figur_Haendler'] = figur(('Haendler_Koerper', 0, (0, 0, 0)), ('Haendler_Kopf', 0, (0, .045, .86)), ('Haendler_Kram', 0, (0, 0, 0)), ('Haendler_Stange', 0, (.75, .1, 0)))
TEILE['Figur_Schmied'] = figur(('Schmied_Koerper', 0, (0, 0, 0)), ('Schmied_Kopf', 0, (0, -.030, 1.585)), ('Schmied_Oberarm', 0, tuple(SCH)), ('Schmied_Unterarm', 0, tuple(SCH - [0, 0, ELL]))); TEILE['Figur_Rabe'] = figur(('Rabe_Sitz', 0, (0, 0, 0)), ('Rabe_Kopf', 0, (0, -.1, .078))); TEILE['Figur_Rabeflug'] = figur(('Rabe_Flug', 0, (0, 0, 0)), ('Rabe_Kopf', 0, (0, -.118, .042)), ('Rabe_Schwinge_l', 0, (.045, -.04, .035)), ('Rabe_Schwinge_r', 0, (-.045, -.04, .035)))
if __name__ == '__main__':
    import bpy, traceback; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in TEILE.items():
        if n.startswith('Figur') or (nur and n not in nur): continue
        try: N = f(); N.UV = kasten_uv(N, 1.6); o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), N.V.min(0).round(2), N.V.max(0).round(2), flush=True); bpy.data.objects.remove(o)
        except Exception as e: print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-5:], flush=True)
