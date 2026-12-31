"""Lady Gwen of the Astral Clock Tower: Dreispitz, silberweisses Haar, Lederkragen, Brokatmantel mit Goldborte, Saebel und Dolch. blender -b -P gwen.py -- [namen]. Raum und Aufhaengung wie in ruestung.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import ruestung as RR, ringvolk as RV; from ruestung import *
_n = ('Brokat', 'Borte', 'Spitze', 'Haut', 'Haar', 'Juwel', 'Silber', 'Feder', 'Weste', 'Hut', 'Auge'); MATS = RR.MATS + _n; BROKAT, BORTE, SPITZE, HAUT, HAAR, JUWEL, SILBER, FEDER, WESTE, HUT, AUGE = range(len(RR.MATS), len(MATS))
TEILE = {}; ORT = {}; HANDRAUM = {'Gwen_Dolch'}; FREI = {'Gwen_Saebel', 'Gwen_Zwilling'}
def teil(b):
    def d(f): TEILE[f.__name__] = f; ORT[f.__name__] = b; return f
    return d
def fertig(L):
    for n in L:
        if n.UV is None: n.UV = kasten_uv(n, 1.2)
    return summe(L)
g2 = np.radians
LEIB = Achse((0, -.012, .80), (0, -.012, 1.50), MV[(np.abs(MV[:, 0]) < .19) & (MV[:, 2] > .78) & (MV[:, 2] < 1.52)], nt=44, nw=48)
def leib(z, w, ab):
    """Punkt auf dem Rumpf in Hoehe z, Winkel w (0 vorn, positiv links), Abstand ab"""
    z, w, ab = np.broadcast_arrays(np.asarray(z, float), np.asarray(w, float), np.asarray(ab, float)); r = LEIB.radius((z - .80) / .70, w) + ab; return np.stack([np.sin(w) * r, -.012 - np.cos(w) * r, z], -1)
if leib(1.2, .5, 0)[0] < 0: raise SystemExit('Seite verkehrt')
def bahn(z0, z1, w0, w1, ab, m, n=40, k=46, dick=.004, saum=None):
    """Tuchbahn um den Leib von oben z0 nach unten z1; ab(T, W) Abstand, saum(W) zusaetzliche Laenge"""
    T, W = np.meshgrid(np.linspace(0, 1, k), g2(np.linspace(w0, w1, n)), indexing='ij'); zz1 = z1 if saum is None else z1 + saum(W); Q = leib(np.maximum(z0 + (zz1 - z0) * T, .0), W, ab(T, W) if callable(ab) else ab); N = flaeche(Q, M=m); n0 = N.normalen(); aus_ = Q.reshape(-1, 3) * [1, 1, 0]
    if (n0 * aus_).sum() < 0: N.dreh_um(); n0 = -n0
    I = N.kopie().dreh_um(); I.V = N.V - n0 * dick; I.C[:, 0] = .25; r = summe([N, I]); r.gitter = Q; return r
def borte(P, breite, hoch, m=BORTE, dick=.003):
    """Goldborte: Band entlang des Wegs P, hoch = Normale je Punkt; eigene UV, das Muster laeuft mit"""
    P = np.asarray(P, float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); h = np.broadcast_to(np.asarray(hoch, float), P.shape); h = h - (h * d).sum(1, keepdims=True) * d; h = h / np.linalg.norm(h, axis=1, keepdims=True); q = np.cross(h, d); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; X = np.array([-1, -.92, 0, .92, 1]); H = np.array([-.2, 1, 1.15, 1, -.2]) * dick; B_ = np.broadcast_to(np.asarray(breite, float), (len(P),))
    G = P[:, None] + q[:, None] * (X[None, :, None] * B_[:, None, None] / 2) + h[:, None] * H[None, :, None]; N = flaeche(G, M=m); U = np.stack(np.meshgrid(s / B_.mean() / 2, (X + 1) / 2, indexing='ij'), -1).reshape(-1, 2); N.UV = U[np.maximum(N.F, 0)]
    if (N.normalen() * np.repeat(h, 5, 0)).sum() < 0: N.dreh_um()
    N.C[:, 1] = np.tile([1, .5, .1, .5, 1], len(P)); return N
def knopf(p, r, m=GOLD): return kugel(r, 10, m).skal(1, 1, 1).schieb(*p)
def kragenpunkt(w, u):
    """Schulterkragen: u 0 am Hals, 1 am Saum. Vier Ecken, vorn offen"""
    s = np.abs(np.sin(w)); ecke = np.maximum(0, np.cos(2 * (np.abs(w) - g2(52)))) ** 9 * (np.abs(w) < g2(92)) + .55 * np.maximum(0, np.cos(2 * (np.abs(w) - g2(132)))) ** 5 * (np.abs(w) >= g2(92)); R = .082 + u * (.150 + .055 * s ** 2 + .055 * ecke); y = .072 + u * (.095 + .050 * ecke + .02 * (np.abs(w) > g2(110)))
    fall = (1 - s ** 2) * .20 * u ** 1.15 + s ** 2 * .125 * u ** 2.9 + .055 * ecke * u ** 2; Q = np.stack([np.sin(w) * R, .010 - np.cos(w) * y, 1.545 - fall], -1)
    if Q.ndim < 3: return Q
    for _ in range(3):  # nirgends tiefer als Schulter und Nacken des Koerpers
        f = Q.reshape(-1, 3); K = MV[(MV[:, 2] > 1.25) & (MV[:, 2] < 1.60) & (np.abs(MV[:, 0]) < .30) & (np.hypot(MV[:, 0], MV[:, 1]) > .085)]; e = ((f[:, None, :2] - K[None, :, :2]) ** 2).sum(-1); oben = np.where(e < .021 ** 2, K[None, :, 2], 0).max(1) + .020; h = np.maximum(f[:, 2], np.where((u.ravel() < .97) & (u.ravel() > .12), np.minimum(oben, 1.560), 0)).reshape(Q.shape[:2])
        for _ in range(4): h[1:-1] = (h[:-2] + 2 * h[1:-1] + h[2:]) / 4; h[:, 1:-1] = (h[:, :-2] + 2 * h[:, 1:-1] + h[:, 2:]) / 4
        Q[..., 2] = np.maximum(h, Q[..., 2])
    return Q

@teil('spine_05')
def Gwen_Brust():
    """Mantel ueber der Brust, Weste mit Knoepfen, Lederkragen mit Spitzen, Stehkragen, Jabot mit Brosche"""
    L = []; fa = lambda T, W: .017 + .0025 * np.sin(W * 9 + T * 3); L.append(bahn(1.47, 1.13, 21, 339, lambda T, W: fa(T, W) + .004 * T, BROKAT, n=90)); L.append(bahn(1.46, 1.13, -27, 27, .008, STOFF, n=20))
    for v in (-1, 1):
        z = np.linspace(1.465, 1.13, 34); w = v * g2(np.linspace(20, 24.5, 34)); P0 = leib(z, w, .023); L.append(borte(P0, .040, P0 * [1, 1, 0] - [0, -.012, 0])); w2 = v * (abs(w) + g2(15)); L.append(rohr(leib(z, w2, .021), .0016, 6, GOLD))
        for z_ in np.linspace(1.24, 1.155, 4): L.append(knopf(leib(z_, v * g2(6), .013), .0055, SILBER))
        L.append(rohr(leib(np.linspace(1.42, 1.13, 20), np.full(20, v * g2(.9)), .010), .0022, 6, STOFF))
    # Stehkragen
    w = g2(np.linspace(32, 328, 60)); u = np.linspace(0, 1, 9); W, U = np.meshgrid(w, u, indexing='ij'); Q = np.stack([np.sin(W) * (.070 + .022 * U), .012 - np.cos(W) * (.070 + .020 * U), 1.500 + U * (.066 + .020 * (1 - np.cos(W)) / 2)], -1); L.append(aus_(RV.tuchbahn(Q, -.005, BROKAT))); L.append(rohr(Q[:, -1], .0035, 7, GOLD))
    # Lederkragen: zwei Haelften, dicker Saum, Naht
    for v in (-1, 1):
        w = v * g2(np.linspace(27, 180, 74)); u = np.linspace(0, 1, 22); W, U = np.meshgrid(w, u, indexing='ij'); Q = kragenpunkt(W, U); N = flaeche(Q, M=LEDER); N = N if N.normalen()[74 * 22 // 2, 2] > 0 else N.dreh_um(); n0 = N.normalen(); N.V += n0 * (fbm(N.V, 9, 3, 4) * .004)[:, None]; N.C[:, 1] = np.clip(np.exp(-((U - 1) / .05) ** 2) + .6 * np.exp(-((np.abs(W) - g2(27)) / .06) ** 2) + np.maximum(0, fbm(Q.reshape(-1, 3), 14, 4, 2).reshape(U.shape)) * .5, 0, 1).ravel(); I = N.kopie().dreh_um(); I.V = N.V - n0 * .006; I.C[:, 0] = .2; L += [N, I]
        G = N.V.reshape(74, 22, 3); L += [rohr(np.vstack([G[0], G[1:, -1]]), .0038, 7, LEDER), rohr(np.vstack([G[2, 1:-3], G[3:, -4]]) + [0, 0, .0022], .0012, 5, GOLD)]; L.append(rohr([G[0, 1], G[0, 1] + [0, -.004, .012]], .004, 6, GOLD))
        L.append(ellip(leib(1.462, v * g2(33), .040), (.013, .008, .016), GOLD)); L.append(ellip(leib(1.462, v * g2(33), .045), (.0095, .008, .012), JUWEL))
    # Jabot: gefaeltelte Lagen, unten blutig
    r = np.random.default_rng(3)
    for i in range(5):
        z0 = 1.492 - .034 * i; la = .135 + .012 * (i % 3) + (.02 if i == 4 else 0); br = .040 + .010 * i - .012 * (i == 4); t = np.linspace(0, 1, 16); s = np.linspace(-1, 1, 64); T, X = np.meshgrid(t, s, indexing='ij'); ph = r.uniform(0, 6); f = (np.sin(X * (5.2 + .5 * i) + ph + .5 * T) * (.003 + .013 * T) + .0035 * np.sin(X * 12 + ph * 2 + T * 2) * T); x = X * (br * (.45 + .75 * T - .55 * T ** 3)); vorn = LEIB.radius((np.clip(z0 - la * T, .8, 1.5) - .80) / .70, 0 * T) + .012 + .036 * np.sin(np.clip(T * 1.3 + .15, 0, 1) * pi) + .003 * (5 - i)
        Q = np.stack([x, -.014 - vorn - f + 1.2 * X ** 2 * .02, z0 - la * T * (1 - .22 * X ** 2 + .04 * np.sin(X * 5.2 + ph))], -1); N = RV.tuchbahn(Q, .0016, SPITZE); N = N if N.normalen()[32 * 8, 1] < 0 else N; q = N.V; blut = glatt(-.10, .32, fbm(q, 13, 4, 7) + (1.33 - q[:, 2]) * 2.6 - np.abs(q[:, 0]) * 2.); N.C[:, 1] = blut * (.75 + .25 * rausch(q, 60, 3)); L.append(N)
    b = leib(1.490, 0., .040); L += [ellip(b, (.026, .012, .032), GOLD), ellip(b + [0, -.006, 0], (.0195, .014, .025), JUWEL), RV.ring(.0245, .0032, 32, GOLD, .0305).rot('x', 90).schieb(*(b + [0, -.008, 0]))] + [knopf(b + [np.sin(a) * .0265, -.007, np.cos(a) * .0325], .0032) for a in np.arange(12) * pi / 6]
    return fertig(L)
def aus_(N): return N
def ellip(p, r, m): return kugel(1., 18, m).skal(*r).schieb(*p)

def gesicht(P):
    """schmales junges Gesicht: hohe Wangen, spitzes Kinn, gesenkte Lider, volle Lippen, ruhige Brauen"""
    ax = np.abs(P[:, 0]); Q = np.c_[ax, P[:, 1:]]; d = vereine(ellipsoid(P, (0, .012, .155), (.070, .088, .088)), ellipsoid(P, (0, -.020, .118), (.053, .068, .080)), .025); d = vereine(d, ellipsoid(P, (0, -.056, .056), (.015, .024, .018)), .040)
    d = vereine(d, ellipsoid(Q, (.038, -.052, .116), (.018, .022, .014)), .024); d = -vereine(-d, ellipsoid(Q, (.0285, -.099, .139), (.018, .017, .010)), .014); d = vereine(d, ellipsoid(Q, (.0285, -.0725, .139), (.0130, .0135, .0130)), .003)
    d = vereine(d, kapsel(Q, (.0165, -.0835, .1470), (.0405, -.0745, .1475), .0036, .0030), .004); d = vereine(d, kapsel(Q, (.012, -.080, .157), (.040, -.070, .160), .0050, .0035), .014)
    d = vereine(d, kapsel(P, (0, -.086, .146), (0, -.1015, .1130), .0040, .0052), .009); d = vereine(d, ellipsoid(Q, (.0058, -.0935, .1095), (.0042, .007, .0042)), .005)
    d = vereine(d, ellipsoid(P, (0, -.0835, .0850), (.0175, .0120, .0050)), .004); d = vereine(d, ellipsoid(P, (0, -.0815, .0760), (.0145, .0128, .0064)), .004); d = -vereine(-d, kapsel(Q, (0, -.0975, .0806), (.018, -.087, .0808), .0010), .002)
    d = vereine(d, ellipsoid(Q, (.070, .012, .125), (.008, .018, .026)), .008); return vereine(d, kapsel(P, (0, .016, -.06), (0, .012, .08), .043, .040), .025)
@teil('head')
def Gwen_Kopf():
    """Blasses schmales Gesicht, silberweisses Haar mit Zopf, Dreispitz mit abgewetzter Goldkante und gruener Feder. Der Kopf der Puppe ist im Spiel ausgeblendet"""
    o = np.array([0., .004, 1.518]); K = huelle(gesicht, (-.10, -.13, -.07), (.10, .12, .26), 200).mat(HAUT); K.V[:, 0] *= .93 - .20 * glatt(.112, .048, K.V[:, 2]) * glatt(.03, -.02, K.V[:, 1]); q = K.V; ax = np.abs(q[:, 0]); lippe = np.exp(-((ax / .0200) ** 4 + ((q[:, 2] - .0792) / .0078) ** 2)) * (q[:, 1] < -.07); auge = np.exp(-(((ax - .0275) / .0175) ** 2 + ((q[:, 2] - .1405) / .0125) ** 2)) * (q[:, 1] < -.05); K.C[:, 1] = np.clip(lippe * 1. + auge * .72, 0, 1); K.C[:, 0] = 1 - .45 * auge; L = [K]
    for v in (-1, 1):
        c = np.array([v * .0285, -.0722, .1385]); L += [kugel(.0129, 18, SPITZE).schieb(*c), kugel(.0074, 16, AUGE).skal(1, .5, 1).schieb(*(c + [-.0008 * v, -.0104, -.0006])), kugel(.0058, 16, SILBER).skal(1, .5, 1).schieb(*(c + [-.0008 * v, -.0118, -.0006])), kugel(.0028, 12, AUGE).skal(1, .5, 1).schieb(*(c + [-.0008 * v, -.0139, -.0006]))]; lid = kugel(.0142, 40, HAUT); lid.F = lid.F[lid.V[lid.F[:, 0], 2] > .0030 + .0012 * v * lid.V[lid.F[:, 0], 0] / .012]; lid.M = lid.M[:len(lid.F)] * 0 + HAUT; lid.C[:, 1] = .75; lid.C[:, 0] = .6; L.append(lid.schieb(*c)); a = np.linspace(-1.2, 1.2, 16); L.append(rohr(c + np.c_[np.sin(a) * .0152, -np.cos(a) * .0138, -.0002 + .0036 * np.cos(a) + .0014 * v * np.sin(a)], .0017, 6, AUGE, oben=(0, 0, 1), skal=.55 + .45 * (1 + v * np.sin(a)))); L.append(rohr(c + np.c_[np.sin(a) * .0146, -np.cos(a) * .0134, -.0036 - .0034 * np.cos(a) + .0014 * v * np.sin(a)], .0008, 5, AUGE, oben=(0, 0, 1))); L.append(rohr(np.c_[v * np.linspace(.012, .046, 10), -.092 + .030 * np.linspace(0, 1, 10) ** 2, .1558 + .0062 * np.sin(np.linspace(.1, 2.5, 10))], .0017, 5, HUT, skal=np.linspace(1, .3, 10)))
    kappe = huelle(lambda P: np.maximum(ellipsoid(P, (0, .014, .152), (.079, .096, .096)), .10 + .080 * glatt(-.02, -.07, P[:, 1]) - P[:, 2]), (-.1, -.11, .08), (.1, .13, .26), 70).mat(HAAR); L += [kappe, RV.haare(560, 11, .20, HAAR, .045, False, .0085)]; r = np.random.default_rng(8)
    def straehne(P0, br, sk=None): P0 = np.asarray(P0); d = np.gradient(P0, axis=0); L.append(zug(P0, [(-br, 0), (0, br * .28), (br, 0), (0, -br * .28)], oben=(0, -1, .01), skal=np.r_[np.linspace(.4, 1, 6), np.linspace(1, .08, 14)] if sk is None else sk, m=HAAR).zufall(r.random()))
    for v in (-1, 1):  # Straehnen vor den Ohren, die das Gesicht einrahmen
        for i in range(34): t = np.linspace(0, 1, 20); a = r.uniform(0, 1); l = r.uniform(.17, .33) * (1.15 if v < 0 else 1.); s0 = r.normal(); x = v * (.046 + .030 * a + .012 * np.sin(t * 5 + s0) * t + .022 * t ** 1.5 * (1.6 if v < 0 else .7)); y = -.062 + .050 * a - .020 * np.sin(t * pi) - .012 * t + .006 * np.cos(t * 7 + s0) * t; straehne(np.c_[x, y, .200 - .02 * a - l * t], r.uniform(.003, .0065))
    for i in range(120):  # langer Zopf, nach rechts verweht
        t = np.linspace(0, 1, 20); a = r.uniform(0, 2 * pi); b_ = np.sqrt(r.uniform(0, 1)); buend = .020 * b_ * (1 + 1.7 * np.clip(t - .2, 0, 1)) * (1 - .3 * t); s0 = r.normal() * .5; m = np.c_[-.012 - .150 * t ** 1.3 + .016 * np.sin(t * 6), .088 + .070 * np.sin(np.clip(t * 1.6, 0, 1) * pi / 2) - .015 * t, .120 - .42 * t * r.uniform(.72, 1.08)]; straehne(m + np.c_[np.cos(a + t * 2 + s0) * buend, np.sin(a + t * 2 + s0) * buend * .8, 0 * t], r.uniform(.004, .008))
    L.append(kugel(.024, 14, HUT).skal(1, 1, .7).schieb(-.013, .100, .112))
    # Dreispitz
    H = []; w = np.linspace(0, 2 * pi, 121)[:-1]; u = np.linspace(0, 1, 16); W, U = np.meshgrid(w, u, indexing='ij'); f = ((1 - np.cos(3 * W)) / 2) ** .75; hint = (1 - np.cos(W)) / 2; R0x, R0y = .090, .108; aus = .112 + .030 * ((1 + np.cos(3 * W)) / 2) ** 2; rr = U * aus * (1 - .70 * f * U); z = U * (.012 + .030 * (1 - f) * (1 - hint)) + f * U ** 1.25 * (.112 - .022 * hint) + .010 * np.sin(U * pi) * (1 - f); Q = np.stack([np.sin(W) * (R0x + rr), -np.cos(W) * (R0y + rr), z], -1); N = flaeche(Q, zu_u=True, M=HUT); N = N if N.normalen()[5, 2] > 0 else N.dreh_um(); N.V += N.normalen() * (fbm(N.V, 11, 3, 6) * .0035)[:, None]; n0 = N.normalen(); I = N.kopie().dreh_um(); I.V = N.V - n0 * .004; H += [N, I]; kante = N.V.reshape(120, 16, 3)[:, -1]; H.append(rohr(kante, .0040, 7, GOLD, zu_pfad=True)); H.append(rohr(N.V.reshape(120, 16, 3)[:, -3] + n0.reshape(120, 16, 3)[:, -3] * .001, .0014, 5, GOLD, zu_pfad=True))
    kr = [(R0x + .003, -.012), (R0x + .001, .010), (R0x - .004, .050), (R0x - .010, .078), (R0x - .026, .098), (R0x - .055, .107), (.001, .109)]; Kr = drehteil(kr, 48, m=HUT); Kr.V[:, 1] *= R0y / R0x; Kr.rauh(.006, 12, 3, 9); H += [Kr, rohr(np.c_[np.sin(w) * (R0x + .004), -np.cos(w) * (R0y + .004), 0 * w + .010], .0055, 7, LEDER, zu_pfad=True)]
    p = np.array([.076, .012, .075]); t = np.linspace(0, 1, 14)
    for i, (l, b, dx, dy, dz, k, m) in enumerate(((.150, .017, .22, .35, 1., .35, FEDER), (.125, .015, .42, .10, 1., .5, FEDER), (.110, .014, .10, .62, .9, .3, FEDER), (.092, .012, .62, -.12, .85, .6, FEDER), (.165, .010, .30, .75, .75, .9, SPITZE))):
        d = np.array([dx, dy, dz]); d /= np.linalg.norm(d); weg = p + d * l * t[:, None] + np.outer(t ** 2.2 * l * k, [.55, .35, -.45]); br = b * np.sin(np.clip(t * 1.08 + .10, 0, 1) * pi) ** .6 + .0012
        for q_ in np.linspace(.04, .98, 46):  # einzelne Fahnen links und rechts vom Kiel
            j = q_ * 13; a_ = np.array([np.interp(j, range(14), weg[:, c_]) for c_ in range(3)]); e_ = np.array([np.interp(min(j + .6, 13), range(14), weg[:, c_]) for c_ in range(3)]) - a_ + d * 1e-4; e_ /= np.linalg.norm(e_); s_ = np.cross(e_, [.3, -1, .2]); s_ /= np.linalg.norm(s_); bb = np.interp(j, range(14), br)
            for v in (-1, 1): z_ = np.linspace(0, 1, 4)[:, None]; H.append(zug(a_ + (s_ * v * .85 + e_ * .75) * bb * 1.25 * z_ + np.array([.1, .1, -.5]) * bb * .4 * z_ ** 2, [(-.0022, 0), (0, .0006), (.0022, 0), (0, -.0006)], oben=(.3, -1, .2), skal=[1, 1, .8, .15], m=m).zufall(.3 + .5 * q_))
        H.append(rohr(weg, .0013, 5, m))
    H = fertig(H); H.rot('x', 3).schieb(0, .010, .208); L.append(H); N = fertig(L); return N.schieb(*o)

def aermel(v):
    L = [platte(OARM, -.04, .98, ab=.013, rand=0, n=26, m=BROKAT, form=lambda T, W: .004 * np.sin(T * 26 + np.sin(W * 2) * 2) * (T > .1) + .006 * (1 - T))]; G, n0 = L[0].gitter; k = G[21] + n0[21] * .003; L.append(rohr(k, .0035, 6, GOLD, zu_pfad=True, oben=OARM.d)); s = np.array([G[int(3 + 15 * q), int(.25 * G.shape[1]) % G.shape[1]] + n0[int(3 + 15 * q), int(.25 * G.shape[1])] * .003 for q in np.linspace(0, 1, 16)]); L.append(rohr(s, .0045, 6, LEDER)); L.append(knopf(s[-1], .007)); N = fertig([x for x in L]); return N if v > 0 else spiegel(N)
def spiegel(N): N = N.kopie(); return N.spiegel(0)
@teil('upperarm_l')
def Gwen_Oberarm_l(): return aermel(1)
@teil('upperarm_r')
def Gwen_Oberarm_r(): return aermel(-1)
def stulpe(v):
    """Lange Lederstulpe mit umgeschlagenem Rand und Knopfreihe"""
    a = platte(UARM, -.10, 1.02, ab=.010, rand=.003, n=34, m=LEDER, form=lambda T, W: .018 * np.exp(-T * 7) + .0035 * np.sin(T * 34 + np.sin(W * 3)) * glatt(.2, .5, T) + .002 * np.sin(W * 3 + T * 9)); G, n0 = a.gitter; L = [a, platte(UARM, -.12, .16, ab=.022, rand=.0035, n=14, m=LEDER, form=lambda T, W: .012 * (1 - T))]; m_ = G.shape[1]
    for i, q in enumerate(np.linspace(.12, .86, 7)): j = int(q * (len(G) - 1)); L.append(knopf(G[j, int(.30 * m_)] + n0[j, int(.30 * m_)] * .003, .0062))
    for q in (.62, .92): j = int(q * (len(G) - 1)); L.append(zug(G[j] + n0[j] * .002, [(-.007, -.002), (.007, -.002), (.007, .003), (-.007, .003)], zu_pfad=True, oben=n0[j], m=LEDER))
    N = fertig(L); return N if v > 0 else spiegel(N)
@teil('lowerarm_l')
def Gwen_Stulpe_l(): return stulpe(1)
@teil('lowerarm_r')
def Gwen_Stulpe_r(): return stulpe(-1)

FALT = lambda T, W: .012 * np.sin(W * 13 + 1.5 * np.sin(W * 3)) * T
@teil('pelvis')
def Gwen_Schoss():
    """Taille, zwei gekreuzte Guertel mit Goldschnallen, Rockbahn aus tuerkisgoldenem Brokat, hintere Mantelschoesse"""
    L = [bahn(1.19, .95, 21, 339, lambda T, W: .017 + .012 * T, BROKAT, n=80, k=20), bahn(1.18, .95, -27, 27, .010, STOFF, n=20, k=14)]
    for v in (-1, 1):
        z = np.linspace(1.18, .95, 16); w = v * g2(np.linspace(24, 21, 16)); P0 = leib(z, w, .030); L.append(borte(P0, .040, P0 * [1, 1, 0])); L += [knopf(leib(z_, v * g2(6), .015), .0055, SILBER) for z_ in np.linspace(1.15, 1.08, 3)]
    L.append(bahn(1.00, .52, -30, 30, lambda T, W: .012 + .050 * T + FALT(T, W) * .6, WESTE, n=40, saum=lambda W: .02 * np.cos(W * 9)))
    h = bahn(1.00, .30, 98, 262, lambda T, W: .026 + .215 * T ** 1.15 + FALT(T, W) * 1.8, BROKAT, n=110, saum=lambda W: .03 * np.abs(np.sin(W * 5)) + .02 * rausch(np.c_[W.ravel() * 9, 0 * W.ravel(), 0 * W.ravel()], 1, 3).reshape(W.shape)); L.append(h); G = h.gitter
    for j in (2, -3): L.append(borte(G[:, j] + (G[:, j] - [0, 0, 0]) * [1, 1, 0] * .02, .046, G[:, j] * [1, 1, 0]))
    L.append(borte(G[-2, 3:-3] * [1.012, 1.012, 1], .050, G[-2, 3:-3] * [1, 1, 0])); m_ = G.shape[1] // 2
    for d in (-6, 6): L.append(borte(G[4:, m_ + d] * [1.012, 1.012, 1], .030, G[4:, m_ + d] * [1, 1, 0]))
    w = np.linspace(-pi, pi, 90)[:-1]
    for z0, ki, ph, br in ((1.045, .020, .3, .032), (1.005, -.030, .1, .030)):
        P0 = leib(z0 + ki * np.sin(w + ph), w, .034 + .008 * (ki < 0)); r_ = P0 * [1, 1, 0]; r_ /= np.linalg.norm(r_, axis=1, keepdims=True); L.append(zug(P0, [(-br / 2, -.002), (br / 2, -.002), (br / 2, .003), (-br / 2, .003)], zu_pfad=True, oben=r_, m=METALL if False else LEDER))
        j = np.argmin(np.abs(w - (.10 if ki > 0 else -.16))); b = P0[j] + r_[j] * .008; a = np.linspace(0, 2 * pi, 33)[:-1]; e = np.array([-r_[j][1], r_[j][0], 0]); form = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .6 * .032, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6 * .025; L.append(rohr(b + e * form[0][:, None] + np.outer(form[1], [0, 0, 1]), .0048, 8, GOLD, zu_pfad=True, oben=r_[j])); L.append(rohr([b - e * .03, b + r_[j] * .006, b + e * .034], .0032, 7, GOLD)); L += [ellip(b + e * form[0][i] * 1.05 + np.array([0, 0, form[1][i] * 1.08]), (.0062, .0062, .0062), GOLD) for i in range(0, 32, 4)]
    for v, z_, l in ((1, 1.02, .24), (-1, 1.0, .20), (1, .985, .15)):  # herabhaengende Riemen mit Beschlag
        t = np.linspace(0, 1, 14); W_ = v * g2(46 - 16 * t if l > .2 else 30 + 10 * t); P0 = leib(np.maximum(z_ - l * t, .80), W_, .045 + .035 * t); r_ = P0 * [1, 1, 0]; L.append(zug(P0, [(-.009, -.0015), (.009, -.0015), (.009, .002), (-.009, .002)], oben=r_, m=LEDER)); L.append(RV.ring(.013, .003, 20, GOLD).rot('x', 90).schieb(*(P0[-1] + [0, -.004, -.012]))); L.append(ellip(P0[7] + r_[7] * .03, (.010, .005, .013), GOLD))
    return fertig(L)
def flanke(v):
    """seitlicher Mantelschoss, bewegt sich mit dem Oberschenkel, Goldborte vorn und am Saum"""
    h = bahn(.985, .40, 17, 108, lambda T, W: .030 + (.035 + .125 * glatt(.35, 1.5, W)) * T ** 1.1 + FALT(T, W) * 1.4, BROKAT, n=70, saum=lambda W: .025 * np.abs(np.sin(W * 5))); G = h.gitter; L = [h]; aussen = lambda P0: P0 * [1.014, 1.014, 1]
    L.append(borte(aussen(G[:, 3]), .055, G[:, 3] * [1, 1, 0])); L.append(rohr(aussen(G[:, 6]), .0018, 6, GOLD)); L.append(rohr(aussen(G[:, 0]), .0030, 6, GOLD)); L.append(borte(aussen(G[-3, 5:-1]), .050, G[-3, 5:-1] * [1, 1, 0])); N = fertig(L); return N if v > 0 else spiegel(N)
@teil('thigh_l')
def Gwen_Flanke_l(): return flanke(1)
@teil('thigh_r')
def Gwen_Flanke_r(): return flanke(-1)
def stiefel(v):
    """Kniehoher Stiefel: Schaft mit Falten, umgeschlagene Stulpe, Riemen mit Schnallen"""
    a = platte(USCH, .02, 1.02, ab=.011, rand=0, n=36, m=LEDER, form=lambda T, W: .004 * np.sin(T * 40 + np.sin(W * 2 + 1) * 2) * glatt(.45, .8, T) + .010 * np.exp(-((T - 1) / .10) ** 2)); G, n0 = a.gitter; L = [a, platte(USCH, -.14, .20, ab=.022, rand=.004, n=18, m=HUT, form=lambda T, W: .022 * (1 - T) + .004 * np.sin(W * 4), kontur=lambda W: (-.14 - .05 * np.cos(W), .20 + .03 * np.sin(W * 2)))]
    for q in (.30, .52, .80):
        j = int(q * (len(G) - 1)); L.append(zug(G[j] + n0[j] * .003, [(-.010, -.002), (.010, -.002), (.010, .003), (-.010, .003)], zu_pfad=True, oben=n0[j], m=HUT)); i = int(.17 * G.shape[1]); s = quader(.020, .006, .024, .002, masch=.01).mat(GOLD); s.rot('z', 40).schieb(*(G[j, i] + n0[j, i] * .008)); L.append(s)
    N = fertig(L); return N if v > 0 else spiegel(N)
@teil('calf_l')
def Gwen_Stiefel_l(): return stiefel(1)
@teil('calf_r')
def Gwen_Stiefel_r(): return stiefel(-1)

# ---------- Waffen (X Klinge, Y Schneide) ----------
def ranken(x0, x1, r, m=SILBER, gang=7, d=.0022):
    """erhabenes Rankenwerk auf einem Schaft: gegenlaeufige Schrauben und kleine Voluten"""
    L = []; n = int((x1 - x0) * 420); x = np.linspace(x0, x1, n)
    for v in (-1, 1):
        for p in (0, pi): a = v * (x - x0) * gang * 2 * pi + p; R_ = r + d * .3; L.append(rohr(np.c_[x, np.cos(a) * R_, np.sin(a) * R_], d, 5, m, oben=(1, 0, 0)))
    for i in range(int((x1 - x0) * gang * 4)):
        a = i * 1.9; xm = x0 + (i + .5) / (gang * 4); t = np.linspace(0, 1, 12); q = a + (.55 - .4 * t) * np.sin(t * 7) * (.010 / r); L.append(rohr(np.c_[xm + (.012 - .008 * t) * np.cos(t * 7), np.cos(q) * (r + d * .4), np.sin(q) * (r + d * .4)], d * .8, 5, m, oben=(1, 0, 0)))
    return L
def korb(x, k=1.):
    """Stichblatt und geschwungener Buegel aus Silber"""
    t = np.linspace(0, 1, 26); L = [drehteil([(.010, -.006), (.040 * k, -.004), (.044 * k, .001), (.036 * k, .006), (.012, .010)], 36, m=SILBER).rot('y', 90).schieb(x, 0, 0)]
    for v, l in ((1, 1.), (-1, .55)): L.append(rohr(np.c_[x - .165 * l * t, v * (.018 + .050 * np.sin(t * pi) ** .8 * k + .004 * np.sin(t * 19)), .006 * np.sin(t * 9)], .0045, 8, SILBER, skal=1 + .35 * np.sin(t * 21) ** 2)); a = np.linspace(0, 5, 18); L.append(rohr(np.c_[x + .010 + .020 * np.sin(a) * (1 - a / 8), v * (.040 + .018 * np.cos(a) * (1 - a / 8)) * k, 0 * a], .0036, 7, SILBER))
    return L
def saebelklinge(l, x0, br, kr):
    N = klinge(l, x0, br, .0085, .20, True, .0); x = (N.V[:, 0] - x0) / l; N.V[:, 1] -= kr * np.clip(x, 0, 1) ** 2; return N
@teil('weapon_r')
def Gwen_Saebel(): return fertig([saebelklinge(.98, .115, .036, .060), griffwickel(.17, .0145, HUT), drehteil([(.001, 0), (.016, .004), (.021, .018), (.016, .032), (.012, .036)], 20, m=SILBER).rot('y', 90).schieb(-.120, 0, 0), drehteil([(.014, 0), (.020, .006), (.018, .030), (.013, .036)], 20, m=SILBER).rot('y', 90).schieb(.085, 0, 0)] + korb(.092) + ranken(.120, .200, .0125, d=.0016, gang=16))
@teil('hand_l')
def Gwen_Dolch(): N = fertig([saebelklinge(.50, .100, .033, .028), griffwickel(.15, .0140, HUT), drehteil([(.001, 0), (.014, .004), (.018, .016), (.012, .028)], 18, m=SILBER).rot('y', 90).schieb(-.100, 0, 0)] + korb(.078, .82)); return handlage(N, 'l')
@teil('weapon_r')
def Gwen_Zwilling():
    """Beide Klingen als ein Stab in der Scheide, wie er im Sessel auf ihrem Schoss liegt"""
    x = np.linspace(-.62, .22, 40); L = [rohr(np.c_[x, 0 * x, 0 * x], .0205, 20, HUT, oben=(0, 0, 1))] + ranken(-.60, -.04, .0205) + ranken(.10, .21, .0205); ka = lambda x0, r=.027: drehteil([(.012, -.018), (r, -.015), (r * 1.08, 0), (r, .015), (.012, .018)], 24, m=SILBER).rot('y', 90).schieb(x0, 0, 0)
    L += [ka(-.63, .026), ka(-.02), ka(.10), ka(.225, .029), griffwickel(.10, .0215, HUT).schieb(.04, 0, 0)] + [q.schieb(.24, 0, 0) for q in korb(.0, 1.15)] + [griffwickel(.24, .0150, HUT).schieb(.36, 0, 0), ka(.49, .024)] + ranken(.27, .47, .0155, d=.0018, gang=9); t = np.linspace(0, 1, 22); L.append(rohr(np.c_[.25 + .25 * t, .018 + .072 * np.sin(t * pi) ** .7 + .006 * np.sin(t * 15), 0 * t], .0052, 8, SILBER, skal=1 + .4 * np.sin(t * 18) ** 2)); return fertig(L)
def figur(waffen=True, sitz=False):
    L = [koerper()]
    for n in TEILE:
        if n.startswith('Figur') or n == 'Gwen_Zwilling' or (n[5:] in ('Saebel', 'Dolch') and not waffen): continue
        N = TEILE[n](); L.append(aus_knochen(N, ORT[n]) if n in HANDRAUM else aus_knochen(RR.handlage(N, 'r'), 'hand_r') if n in FREI else N)
    return summe(L)
if __name__ == '__main__':
    import bpy, traceback; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in list(TEILE.items()):
        if nur and n not in nur: continue
        try:
            N = f(); U = N.UV
            if n not in HANDRAUM and n not in FREI: N = in_knochen(N, ORT[n])
            N.UV = U; o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), N.V.min(0).round(2), N.V.max(0).round(2), flush=True); bpy.data.objects.remove(o)
        except Exception as e: print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-5:], flush=True)
TEILE['Figur'] = figur; TEILE['Figur_Kopf'] = lambda: TEILE['Gwen_Kopf']()
