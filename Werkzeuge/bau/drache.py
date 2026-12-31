"""Sunfyre der Goldene, Teil 1: Skelett, Anatomie als Distanzfeld, Roehren, Hoerner, Haeute, Gewichte.
Kopf nach +x, Meter, links (_l) bei +y. Teil 2 (drache_haut.py) legt Schuppen und Bilder darauf und schreibt die FBX, Teil 3 (drache_schau.py) stellt ihn und rendert.
Bewegt wird er im Spiel vom Programm (WRDrache.cpp), darum gibt es keine Animationsdatei."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *
Z = 'D:/WeldenRing_Cache/bau/drache/'; os.makedirs(Z + 'zw', exist_ok=True)
MATS = ('Schuppen', 'Bauch', 'Kopf', 'Horn', 'Flughaut', 'Auge'); SCHUPPEN, BAUCH, KOPF, HORN, FLUG, AUGE = range(6)
A = lambda *v: np.array(v, float); laenge = lambda v: np.linalg.norm(v, axis=-1, keepdims=True); eins = lambda v: v / np.maximum(laenge(v), 1e-9)
def leise(): # laeuft neben anderem: niedrige Prioritaet
    import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(ctypes.windll.kernel32.GetCurrentProcess()), 0x4000)

# ---------------------------------------------------------------- Mittellinie: x, z, halbe Breite, Hoehe oben, Hoehe unten, Form oben, Form unten (2 rund, <2 kantig, >2 voll)
ST = np.array([(-9.3, .02, .012, .014, .012, 2, 2), (-8.8, .02, .035, .042, .034, 1.8, 2), (-7.6, -.01, .078, .092, .072, 1.7, 2.1), (-6.0, -.06, .135, .155, .125, 1.7, 2.2), (-4.4, -.10, .205, .230, .195, 1.7, 2.3), (-3.0, -.12, .295, .315, .285, 1.75, 2.3), (-1.8, -.10, .415, .425, .405, 1.8, 2.2), (-.8, -.05, .53, .53, .51, 1.85, 2.1), (.1, .00, .60, .58, .55, 1.9, 2.1), (.9, .04, .61, .58, .61, 1.85, 2.1),
    (1.7, .12, .75, .62, .87, 1.85, 1.9), (2.4, .24, .80, .66, .97, 1.85, 1.7), (3.0, .43, .70, .62, .90, 1.85, 1.65), (3.6, .70, .54, .55, .745, 1.85, 1.75), (4.3, 1.05, .41, .455, .53, 1.8, 2.0), (5.1, 1.42, .325, .385, .375, 1.75, 2.2), (5.9, 1.74, .285, .345, .32, 1.75, 2.2), (6.6, 1.93, .27, .325, .30, 1.8, 2.2), (7.2, 2.0, .275, .32, .30, 1.8, 2.2), (7.45, 2.0, .24, .28, .24, 1.9, 2.2)])
def _tafel(st, n, s):
    x = np.linspace(st[0, 0], st[-1, 0], n); T = np.stack([np.interp(x, st[:, 0], st[:, k]) for k in range(1, st.shape[1])], 1); b = s / (x[1] - x[0]); r = int(b * 3) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) / b) ** 2); k /= k.sum()
    for j in range(T.shape[1]): q = np.r_[2 * T[0, j] - T[r:0:-1, j], T[:, j], 2 * T[-1, j] - T[-2:-r - 2:-1, j]]; T[:, j] = np.convolve(q, k, 'valid')
    return x, T
TX, TT = _tafel(ST, 1600, .16); TT[:, 1:4] = np.maximum(TT[:, 1:4], .010)
_dz = np.gradient(TT[:, 0], TX); _n = np.sqrt(1 + _dz ** 2); TS = np.r_[0, np.cumsum(np.hypot(np.diff(TX), np.diff(TT[:, 0])))]; TA = np.stack([1 / _n, _dz / _n], 1); TKR = np.gradient(np.arctan(_dz), TS); S_VON_X = lambda x: np.interp(x, TX, TS); X_VON_S = lambda s: np.interp(s, TS, TX)
def achse(P):
    """Lage an der Mittellinie: Bogenlaenge s, Hoehe a, Ueberstand am Ende"""
    s = np.interp(P[:, 0], TX, TS)
    for _ in range(5):
        dx = P[:, 0] - np.interp(s, TS, TX); dz = P[:, 2] - np.interp(s, TS, TT[:, 0]); tx = np.interp(s, TS, TA[:, 0]); tz = np.interp(s, TS, TA[:, 1]); s = np.clip(s + (dx * tx + dz * tz) / np.clip(1 - np.interp(s, TS, TKR) * (dz * tx - dx * tz), .35, 3), 0, TS[-1])
    dx = P[:, 0] - np.interp(s, TS, TX); dz = P[:, 2] - np.interp(s, TS, TT[:, 0]); tx = np.interp(s, TS, TA[:, 0]); tz = np.interp(s, TS, TA[:, 1]); return s, -dx * tz + dz * tx, dx * tx + dz * tz
def mitte(s): return np.stack([np.interp(s, TS, TX), 0 * s, np.interp(s, TS, TT[:, 0])], -1)
def vorn(s): return np.stack([np.interp(s, TS, TA[:, 0]), 0 * s, np.interp(s, TS, TA[:, 1])], -1)
def d_rumpf(P):
    s, a, u = achse(P); y = np.abs(P[:, 1]); K = [np.interp(s, TS, TT[:, k]) for k in range(1, 6)]; w, ho, hu, eo, eu = K; x = np.interp(s, TS, TX)
    ob = a > 0; h = np.where(ob, ho, hu); e = np.where(ob, eo, eu); L = np.hypot(y, a) + 1e-9; ph = np.arctan2(a / h, y / w)   # -pi/2 unten, 0 Seite, pi/2 oben
    # Muskelstraenge: Rueckenstrecker neben dem Grat, Laengsfurche an Hals und Schwanz, Rippen, Bauchkante
    hals = glatt(3.2, 4.2, x) * glatt(7.3, 6.7, x); schw = glatt(-1., -2.4, x) * glatt(-9, -7, x); leib = glatt(-.6, .4, x) * glatt(3.4, 2.6, x)
    g = 1 + .085 * np.exp(-((ph - 1.12) / .20) ** 2) * (leib + .7 * hals + .8 * schw) - .080 * np.exp(-((ph - .72) / .13) ** 2) * (leib + 1.0 * hals + 1.1 * schw) + .060 * np.exp(-((ph - .28) / .24) ** 2) * (hals + schw) - .060 * np.exp(-((ph + .42) / .11) ** 2) * (hals + schw * .8 + leib * .5) - .035 * np.exp(-((ph - 1.5708) / .06) ** 2)
    g += .022 * np.sin(x * 17 + ph * 1.7) * np.exp(-((ph + .05) / .42) ** 2) * glatt(.3, .9, x) * glatt(2.5, 1.9, x)
    ro = (np.abs(y / w) ** e + np.abs(a / h) ** e) ** (1 / e) / g; d = L - L / np.maximum(ro, 1e-6); d = np.where(ro < 1e-3, -np.minimum(w, h), d) * .88
    return np.where(np.abs(u) > 1e-4, np.hypot(np.maximum(d, 0), u), d)
# ---------------------------------------------------------------- Kopf, eigener Raum: u nach vorn, y, v nach oben
K0 = A(7.18, 0, 2.02); KN = np.radians(7.); KL = 1.86
def zu_kopf(P): q = P - K0; c, s = np.cos(KN), np.sin(KN); return np.stack([q[:, 0] * c - q[:, 2] * s, q[:, 1], q[:, 0] * s + q[:, 2] * c], 1)
def von_kopf(Q): Q = np.atleast_2d(np.asarray(Q, float)); c, s = np.cos(KN), np.sin(KN); return np.stack([Q[:, 0] * c + Q[:, 2] * s, Q[:, 1], -Q[:, 0] * s + Q[:, 2] * c], 1) + K0
# u, oben, Breite, unten, Mitte der groessten Breite, Form oben, Form unten
KO = np.array([(-.40, .27, .23, -.26, .00, 2, 2), (-.15, .325, .30, -.29, .00, 1.9, 2), (.10, .37, .375, -.27, .00, 1.75, 2.1), (.32, .400, .395, -.22, .00, 1.60, 2.3), (.55, .385, .350, -.165, .01, 1.5, 2.5), (.80, .322, .285, -.135, .01, 1.45, 2.6), (1.05, .256, .226, -.12, .00, 1.45, 2.6), (1.30, .208, .188, -.118, -.01, 1.55, 2.6), (1.52, .182, .170, -.125, -.015, 1.75, 2.5), (1.70, .142, .142, -.140, -.02, 1.9, 2.3), (1.82, .065, .092, -.150, -.03, 2, 2), (1.88, -.02, .035, -.13, -.05, 2, 2)])
KU, KT = _tafel(KO, 500, .045)
# Unterkiefer: u, Breite, Tiefe unter der Lippe
UK = np.array([(-.10, .17, .16), (.10, .28, .21), (.32, .365, .260), (.55, .322, .235), (.80, .236, .195), (1.05, .182, .158), (1.30, .148, .134), (1.52, .128, .128), (1.68, .100, .122), (1.78, .052, .082), (1.82, .02, .03)]); UU, UT = _tafel(UK, 400, .045)
def lippe(u): return -.115 - .050 * glatt(.75, .30, u) + .016 * np.sin(np.clip((u - .5) / 1.2, 0, 1) * 2 * pi) - .018 * glatt(1.5, 1.8, u)   # Hoehe des Mundspalts
def quer(y, a, w, h, e): y = np.abs(y); L = np.hypot(y, a) + 1e-9; ro = (np.abs(y / w) ** e + np.abs(a / h) ** e) ** (1 / e); return np.where(ro < 1e-3, -np.minimum(w, h), L - L / np.maximum(ro, 1e-6)) * .85
MUNDECKE = .50; AUGE_M = A(.735, .245, .142); AUGE_R = .064
def d_kopf(P):
    q = zu_kopf(P); u = q[:, 0]; y = np.abs(q[:, 1]); v = q[:, 2]; Q = np.stack([u, y, v], 1); uc = np.clip(u, KO[0, 0], KO[-1, 0]); o, w, un, m, eo, eu = [np.interp(uc, KU, KT[:, k]) for k in range(6)]; a = v - m; ob = a > 0
    d = quer(y, a, w, np.where(ob, o - m, m - un), np.where(ob, eo, eu)); ue = np.maximum(np.maximum(u - KO[-1, 0], KO[0, 0] - u), 0); d = np.where(ue > 0, np.hypot(np.maximum(d, 0), ue), d); V = vereine
    # Schaedelbau: Brauenwulst, Jochbogen, Kaumuskel, Nasenruecken, Lippenwulst, Hornansatz
    d = V(d, kapsel(Q, (.20, .290, .300), (.76, .252, .262), .072, .062), .07); d = V(d, kapsel(Q, (.76, .252, .262), (1.16, .118, .200), .060, .020), .06); d = V(d, kapsel(Q, (.30, .345, .02), (.86, .240, .012), .072, .040), .05); d = V(d, kapsel(Q, (.86, .240, .012), (1.38, .162, .000), .040, .020), .05)
    d = V(d, ellipsoid(Q, (.28, .27, -.12), (.30, .150, .185)), .08); d = V(d, kapsel(Q, (.55, 0, .372), (1.50, 0, .176), .030, .020), .045); d = V(d, kapsel(Q, (.12, .29, .235), (-.08, .35, .305), .110, .090), .10); d = V(d, kapsel(Q, (.18, .35, .04), (-.04, .41, .035), .085, .060), .09)
    d = V(d, kapsel(Q, (1.10, .080, .198), (1.60, .062, .152), .028, .030), .035); d = V(d, ellipsoid(Q, (1.66, .076, .112), (.095, .058, .046)), .035); d = V(d, kapsel(Q, (.62, .238, -.098), (1.25, .158, -.092), .024, .022), .025); d = V(d, kapsel(Q, (1.25, .158, -.092), (1.74, .092, -.112), .022, .026), .025)
    d = V(d, kapsel(Q, (.40, .19, .322), (.22, .185, .350), .030, .042), .09)
    gr = lambda d, b, k: -vereine(-d, b, k)   # weich abziehen
    d = gr(d, ellipsoid(Q, (.745, .318, .132), (.140, .085, .070)), .030); d = gr(d, kapsel(Q, (.92, .262, .098), (1.46, .176, .082), .042, .024), .035); d = gr(d, ellipsoid(Q, (.44, .44, .145), (.24, .085, .080)), .04); d = gr(d, kapsel(Q, (1.680, .116, .110), (1.605, .078, .122), .022, .016), .018); d = gr(d, kapsel(Q, (.02, .44, .15), (.26, .42, .13), .04, .03), .05)
    # Lider: Wulst um das Auge mit mandelfoermigem, nach vorn geneigtem Spalt
    e = Q - AUGE_M; eu_ = e[:, 0] * .970 + e[:, 2] * -.242; ev = e[:, 0] * .242 + e[:, 2] * .970; d = V(d, np.maximum(ellipsoid(Q, AUGE_M, (AUGE_R * 1.55, AUGE_R * 1.16, AUGE_R * 1.22)), -(y - .21)), .022)
    d = gr(d, np.maximum(np.maximum((np.abs(ev + .002) - .036 * (1 - (eu_ / .084) ** 2)) * .8, np.abs(eu_) - .084), .218 - y), .012)
    # Mundspalt: unterhalb der Lippe bleibt vor der Mundecke nichts; Gaumen ausgehoehlt
    li = lippe(u); d = np.where(u > MUNDECKE - .06, np.maximum(d, li - v), np.maximum(d, np.minimum(li - v, (u - (MUNDECKE - .06) + 1.1 * (li - v)) * .67)))
    return gr(d, quer(y, v - (li - .01), np.maximum(w * .70, .01), .055, 2.2) + 9 * np.maximum(0, MUNDECKE - .02 - u) + 9 * np.maximum(0, u - 1.70), .012)
def d_kiefer(P):
    q = zu_kopf(P); u = q[:, 0]; y = np.abs(q[:, 1]); v = q[:, 2]; Q = np.stack([u, y, v], 1); uc = np.clip(u, UK[0, 0], UK[-1, 0]); w, t = [np.interp(uc, UU, UT[:, k]) for k in range(2)]; li = lippe(np.maximum(u, .3)) - .006; a = v - li
    d = quer(y, a, np.maximum(w, .01), np.maximum(t, .01), 2.15); ue = np.maximum(np.maximum(u - UK[-1, 0], UK[0, 0] - u), 0); d = np.where(ue > 0, np.hypot(np.maximum(d, 0), ue), d)
    d = vereine(d, kapsel(Q, (.34, .285, -.245), (1.60, .100, -.185), .040, .016), .05); d = vereine(d, ellipsoid(Q, (1.64, 0, -.215), (.10, .075, .050)), .04); d = vereine(d, kapsel(Q, (.60, .225, -.150), (1.60, .120, -.150), .022, .022), .022)
    d = np.maximum(d, a - .10 * glatt(.52, .30, u)); mu = quer(y, a - .01, np.maximum(w * .72, .01), .075, 2.4) + 9 * np.maximum(0, .42 - u) + .22 * np.maximum(0, u - 1.22); d = -vereine(-d, mu, .012)
    return vereine(d, np.maximum(quer(y, a + .062 - .016 * np.sin(np.clip(u, .3, 1.6) * 2.2), .062 * glatt(1.50, 1.15, u) + .008, .032 * (.4 + .6 * glatt(1.5, 1.2, u)), 2.), np.maximum(.36 - u, u - 1.50)), .012)   # Zunge
# ---------------------------------------------------------------- Beine und Arme (linke Seite, y > 0)
HU, KN_, KNO = A(0, .50, -.22), A(.82, .88, -1.28), A(-.12, .90, -2.40)
def _zehe(fuss, gier, laengen, nicks):
    p = [np.array(fuss, float)]; 
    for l, n in zip(laengen, nicks): g, k = np.radians(gier), np.radians(n); p.append(p[-1] + l * A(np.cos(g) * np.cos(k), np.sin(g) * np.cos(k), np.sin(k)))
    return np.array(p)
ZEH = [_zehe((.165, .90 + y, -2.540), g, np.array((.175, .150, .120)) * f, (6, -14, -38)) for y, g, f in ((-.105, -17, .95), (0, 0, 1.08), (.105, 17, .95))]; DAU = _zehe((-.085, .885, -2.54), 187, (.165, .135), (-2, -34)); ZR = (.074, .066, .058, .046)
SOHLE = A(.045, .90, -2.625)   # Mitte der Fussinnenflaeche
def d_bein(P):
    V = vereine; k = lambda a, b, r, q: kapsel(P, a, b, r, q)
    d = V(k(HU, KN_, .40, .21), ellipsoid(P, (-.16, .47, -.10), (.66, .30, .42)), .2); d = V(d, k((.36, .72, -.28), (.89, .90, -1.12), .30, .145), .07); d = V(d, k((-.30, .56, -.36), (.40, .87, -1.38), .30, .11), .10); d = V(d, k((.10, .92, -.42), (.70, 1.02, -1.12), .22, .10), .06); d = V(d, k(KN_ + A(.05, 0, .06), KN_ + A(.03, 0, -.10), .180, .145), .06)
    u = V(k(KN_, KNO, .150, .100), k((.50, .87, -1.44), (.10, .895, -2.02), .225, .090), .05); u = V(u, k((.80, .90, -1.42), (.16, .92, -2.14), .125, .070), .04); u = V(u, k((.48, .99, -1.50), (.10, .98, -2.08), .115, .058), .04); u = V(u, k((.10, .895, -2.02), (-.23, .895, -2.42), .060, .086), .05); u = V(u, k(KNO + A(0, .07, .0), KNO + A(0, -.07, 0), .108, .108), .05); d = V(d, u, .08)
    f = V(ellipsoid(P, (.035, .90, -2.528), (.215, .165, .092)), k(KNO, (.08, .90, -2.50), .112, .095), .07)
    for z in ZEH:
        f = V(f, k((-.02, .5 * (.9 + z[0][1]), -2.46), z[0], .070, ZR[0]), .045); t = None
        for i in range(3): e = V(k(z[i], z[i + 1], ZR[i] * .93, ZR[i + 1] * .97), ellipsoid(P, z[i + 1] + A(0, 0, .010), (ZR[i + 1] * 1.02,) * 3), .05); e = V(e, ellipsoid(P, (z[i] + z[i + 1]) / 2 - A(0, 0, .024), (.075, ZR[i] * .68, .036)), .05); t = e if t is None else V(t, e, .02)
        f = V(f, t, .04); f = V(f, k(KNO + A(.07, (z[0][1] - .9) * .35, .02), z[0] + A(.02, 0, ZR[0] * .80), .030, .020), .03); f = V(f, k(z[0] + A(.02, 0, ZR[0] * .80), z[2] + A(0, 0, ZR[2] * .72), .020, .016), .025)   # Strecksehne
    t = k((-.10, .895, -2.47), DAU[0], .075, .066); 
    for i in range(2): t = V(t, V(k(DAU[i], DAU[i + 1], ZR[i + 1] * .96, ZR[i + 2] * .97), ellipsoid(P, DAU[i + 1], (ZR[i + 2] * 1.05,) * 3), .035), .02)
    return V(d, V(f, t, .04), .06)
SCH, ELL, HAG = A(2.42, .58, .52), A(1.42, 2.72, 1.00), A(3.18, 5.20, 1.22)
_fw = np.radians((5, 26, 47, 67, 86)); FT = [HAG + A(-l * np.sin(w), l * np.cos(w), z) for w, l, z in zip(_fw, (6.75, 6.90, 6.90, 6.70, 6.25), (-.20, -.26, -.34, -.44, -.56))]; FB = [HAG + (t_ - HAG) * .5 + A(.42 * np.cos(w), .42 * np.sin(w), .42) for w, t_ in zip(_fw, FT)]; FR = (.100, .088, .082, .076, .074)
def finger(j, t): t = np.asarray(t, float)[..., None]; o = HAG + A(.05 - .035 * j, .10 - .030 * j, -.01); return (1 - t) ** 2 * o + 2 * t * (1 - t) * FB[j] + t * t * FT[j]
FG = (0, .34, .68, 1.)   # Gelenke der Fluegelfinger
def d_arm(P):
    V = vereine; k = lambda a, b, r, q: kapsel(P, a, b, r, q); m = lambda a, b, t: a + (b - a) * t
    d = V(k(SCH, ELL, .28, .180), ellipsoid(P, (2.36, .98, .82), (.44, .52, .27)), .10); d = V(d, k((2.30, 1.10, .86), (1.84, 1.98, .98), .22, .13), .08); d = V(d, ellipsoid(P, (2.36, .42, -.24), (.74, .42, .50)), .22); d = V(d, ellipsoid(P, (2.52, .70, .28), (.46, .40, .46)), .16); d = V(d, ellipsoid(P, (2.66, .76, .56), (.42, .40, .32)), .16); d = V(d, k((2.60, .70, .02), (2.02, 1.72, .74), .33, .12), .09); d = V(d, k((2.08, .74, .02), (1.82, 1.84, .76), .29, .11), .08)
    d = V(d, k((1.90, .66, .62), (1.44, 2.50, 1.02), .29, .15), .06); d = V(d, k((.75, .50, .14), (2.04, 1.12, .66), .27, .17), .20); d = V(d, k((2.44, .98, .66), (1.62, 2.42, 1.02), .21, .10), .05); d = V(d, k((1.20, .34, .60), (2.50, .52, .84), .15, .22), .10); d = V(d, k((3.15, .30, .80), (2.45, .84, .92), .20, .20), .10)
    d = V(d, ellipsoid(P, ELL + A(-.05, .02, 0), (.205, .190, .175)), .06); u = V(k(ELL, HAG, .150, .110), k(m(ELL, HAG, .05) + A(.03, 0, .07), m(ELL, HAG, .62) + A(0, 0, .045), .190, .070), .04); u = V(u, k(m(ELL, HAG, .04) + A(-.07, .04, -.03), m(ELL, HAG, .58) + A(-.04, .02, -.02), .150, .060), .035); u = V(u, k(m(ELL, HAG, .08) + A(.12, -.07, 0), m(ELL, HAG, .74) + A(.06, -.03, 0), .125, .060), .035)
    d = V(d, u, .07); h = V(ellipsoid(P, HAG + A(.02, .03, .0), (.195, .205, .150)), k(HAG + A(.05, -.02, .02), HAG + A(.30, .06, .09), .095, .070), .06)
    for j in range(5): h = V(h, k(finger(j, 0.), finger(j, .055), .098, FR[j] * .98), .035)
    return V(d, h, .05)
TEILE = dict(rumpf=d_rumpf, kopf=d_kopf, bein=lambda P: d_bein(P * A(1, 0, 1) + np.abs(P) * A(0, 1, 0)), arm=lambda P: d_arm(P * A(1, 0, 1) + np.abs(P) * A(0, 1, 0)))
KAN = dict(rumpf=0, kopf=.11, bein=.30, arm=.30)
def teile(P, nur=None): return {n: f(P) if nur is None or n in nur else np.full(len(P), 5.) for n, f in TEILE.items()}
def ganz(D):
    d = D['rumpf']
    for n in ('kopf', 'bein', 'arm'): d = vereine(d, D[n], KAN[n])
    return d
def d_leib(P, nur=None): return ganz(teile(P, nur))
def grad(f, P, e=.004): d = [f(P + e * np.eye(3)[k]) - f(P - e * np.eye(3)[k]) for k in range(3)]; return np.stack(d, 1) / (2 * e)
def auf_flaeche(f, P, n=5):
    for _ in range(n): g = grad(f, P); P = P - (f(P) / np.maximum((g * g).sum(1), .2))[:, None] * g
    return P
# ---------------------------------------------------------------- Netz aus dem Feld, nur nahe der Oberflaeche gerechnet
def huelle_fein(teil, verb, lo, hi, h, m=16):
    lo = np.array(lo, float); B = h * m; nb = np.ceil((np.array(hi) - lo) / B).astype(int); I = np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing='ij'), -1).reshape(-1, 3); M = lo + (I + .5) * B; R = B * .87 * 1.35
    D = {}; 
    for q in np.array_split(np.arange(len(M)), max(1, len(M) // 200000)):
        for n, d in teil(M[q], None).items(): D.setdefault(n, []).append(d)
    D = {n: np.concatenate(d) for n, d in D.items()}; akt = np.abs(verb(D)) < R; nam = list(D); maske = sum(((np.abs(D[n]) < R + .30) | (D[n] < 0)).astype(int) << i for i, n in enumerate(nam)); W = 2097152
    schl = lambda c: (c[:, 0] * W + c[:, 1]) * W + c[:, 2]; g = np.stack(np.meshgrid(*[np.arange(m + 1)] * 3, indexing='ij'), -1).reshape(-1, 3); VK, VV, QK = [], [], []
    for ma in np.unique(maske[akt]):
        idx = np.flatnonzero(akt & (maske == ma)); nur = [n for i, n in enumerate(nam) if ma >> i & 1]
        for q in np.array_split(idx, max(1, len(idx) // 180 + 1)):
            if not len(q): continue
            E = (I[q][:, None] * m + g[None]).reshape(-1, 3); w = verb(teil(lo + E * h, nur)).reshape(-1, m + 1, m + 1, m + 1); S = np.zeros((len(q), m, m, m, 3), np.float32); Zz = np.zeros((len(q), m, m, m), np.float32)
            sl = lambda d: (slice(None),) + tuple(slice(d[i], d[i] + m) for i in range(3))
            for a in range(3):
                for p in (0, 1):
                    for r in (0, 1):
                        d0 = [0, 0, 0]; d0[(a + 1) % 3] = p; d0[(a + 2) % 3] = r; d1 = list(d0); d1[a] = 1; x0, x1 = w[sl(d0)], w[sl(d1)]; x = (x0 < 0) != (x1 < 0); t = np.where(x, x0 / np.where(x, x0 - x1, 1), 0); v = np.zeros(x.shape + (3,), np.float32); v[..., (a + 1) % 3] = p; v[..., (a + 2) % 3] = r; v[..., a] = t; S += v * x[..., None]; Zz += x
                        if p == 0 and r == 0:
                            for um, y in ((False, (x0 < 0) & (x1 >= 0)), (True, (x0 >= 0) & (x1 < 0))):
                                j = np.argwhere(y)
                                if len(j): c = I[q][j[:, 0]] * m + j[:, 1:]; QK.append(np.c_[c, np.full(len(c), a), np.full(len(c), um)])
            j = np.argwhere(Zz > 0)
            if len(j): c = I[q][j[:, 0]] * m + j[:, 1:]; VK.append(schl(c)); VV.append(lo + (c + S[tuple(j.T)] / Zz[tuple(j.T)][:, None]) * h)
    VK = np.concatenate(VK); VV = np.concatenate(VV); o = np.argsort(VK); VK = VK[o]; VV = VV[o]; Q = np.concatenate(QK); F = []
    def nr(c): k = schl(c); i = np.minimum(np.searchsorted(VK, k), len(VK) - 1); return np.where(VK[i] == k, i, -1)
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3; e = Q[Q[:, 3] == a]; c = e[:, :3]
        def z(p, r): k = c.copy(); k[:, u] -= p; k[:, v] -= r; return nr(k)
        f = np.c_[z(1, 1), z(0, 1), z(0, 0), z(1, 0)]; um = e[:, 4] == 1; f[um] = f[um][:, ::-1]; F.append(f)
    F = np.vstack(F); schlecht = (F < 0).any(1)
    if schlecht.any(): print('WRI Luecken im Netz', schlecht.sum(), flush=True); F = F[~schlecht]
    return Netz(VV, F)
def groesster(N):
    """nur das groesste zusammenhaengende Stueck (innere Hohlraeume fallen weg)"""
    p = np.arange(len(N.V)); E = np.vstack([N.F[:, [0, 1]], N.F[:, [1, 2]], N.F[:, [2, 3]]])
    while True:
        a = np.minimum(p[E[:, 0]], p[E[:, 1]]); q = p.copy(); np.minimum.at(q, E[:, 0], a); np.minimum.at(q, E[:, 1], a); np.minimum.at(q, p, q); q = q[q]
        if (q == p).all(): break
        p = q
    w, z = np.unique(p, return_counts=True); g = p == w[z.argmax()]; neu = np.cumsum(g) - 1; f = N.F[g[N.F[:, 0]]]; return Netz(N.V[g], neu[f])

# ---------------------------------------------------------------- Skelett: Name: (Eltern, Anfang, Ende)
B = {}
def _kette(namen, punkte, eltern):
    for i, n in enumerate(namen): B[n] = (eltern if i == 0 else namen[i - 1], np.array(punkte[i], float), np.array(punkte[i + 1], float))
_m = lambda x: mitte(np.atleast_1d(S_VON_X(x)))[0]
B['becken'] = (None, A(0, 0, 0), _m(1.0)); _kette(['lende', 'brust'], [_m(1.0), _m(2.0), _m(3.05)], 'becken'); HX = (3.05, 3.80, 4.52, 5.22, 5.90, 6.55, 7.18); _kette([f'hals{i}' for i in range(1, 7)], [_m(x) for x in HX[:-1]] + [K0], 'brust')
B['kopf'] = ('hals6', K0, von_kopf((1.80, 0, 0))[0]); KG = von_kopf((.24, 0, -.10))[0]; B['kiefer'] = ('kopf', KG, von_kopf((1.70, 0, -.20))[0]); B['zunge'] = ('kiefer', von_kopf((.60, 0, -.18))[0], von_kopf((1.5, 0, -.18))[0]); B['kamm'] = ('kopf', von_kopf((.18, 0, .36))[0], von_kopf((-.12, 0, .92))[0])
SX = (0, -1.25, -2.45, -3.6, -4.7, -5.75, -6.75, -7.7, -9.3); _kette([f'schwanz{i}' for i in range(1, 9)], [A(0, 0, 0)] + [_m(x) for x in SX[1:]], 'becken')
for _s, _v in (('l', A(1, 1, 1)), ('r', A(1, -1, 1))):
    B[f'auge_{_s}'] = ('kopf', von_kopf(AUGE_M)[0] * _v, von_kopf(AUGE_M + A(0, .1, 0))[0] * _v)
    _kette([f'schenkel_{_s}', f'wade_{_s}', f'fuss_{_s}'], [HU * _v, KN_ * _v, KNO * _v, A(.165, .90, -2.540) * _v], 'becken')
    for _i, _z in enumerate(ZEH): _kette([f'zehe{_i + 1}{c}_{_s}' for c in 'abc'], [p * _v for p in _z], f'fuss_{_s}')
    _kette([f'daumen{c}_{_s}' for c in 'ab'], [p * _v for p in DAU], f'fuss_{_s}'); _kette([f'arm_{_s}', f'unterarm_{_s}', f'hand_{_s}'], [SCH * _v, ELL * _v, HAG * _v, (HAG + A(.05, .25, 0)) * _v], 'brust'); B[f'kralle_{_s}'] = (f'hand_{_s}', (HAG + A(.22, .04, .06)) * _v, (HAG + A(.55, .12, .10)) * _v)
    for _j in range(5): _kette([f'finger{_j + 1}{c}_{_s}' for c in 'abc'], [finger(_j, t) * _v for t in FG], f'hand_{_s}')
K = list(B); NR = {n: i for i, n in enumerate(K)}; P0 = {n: b[1] for n, b in B.items()}; P1 = {n: b[2] for n, b in B.items()}
def voll(n, z): W = np.zeros((z, len(K)), np.float32); W[:, NR[n]] = 1; return W
def entlang(t, namen, grenzen, breite):
    """weicher Uebergang von Knochen zu Knochen laengs einer Kette; grenzen = Lage der Gelenke, breite = halbe Uebergangslaenge"""
    W = np.zeros((len(t), len(K)), np.float32); r = np.ones(len(t)); br = np.broadcast_to(np.asarray(breite, float), (len(grenzen),))
    for i, n in enumerate(namen[:-1]): g = glatt(grenzen[i] - br[i], grenzen[i] + br[i], t); W[:, NR[n]] = r * (1 - g); r = r * g
    W[:, NR[namen[-1]]] += r; return W
AXK = [f'schwanz{i}' for i in range(8, 0, -1)] + ['becken', 'lende', 'brust'] + [f'hals{i}' for i in range(1, 7)] + ['kopf']; AXG = S_VON_X(np.array(list(SX[7:0:-1]) + [-.35, 1.0, 2.0] + list(HX[:-1]) + [7.12])); AXB = np.array([.22, .26, .3, .33, .36, .4, .42, .5, .5, .45, .42, .36, .33, .32, .30, .28, .20])
def w_achse(P): return entlang(achse(P)[0], AXK, AXG, AXB)
def _seg(P, a, b): d = b - a; return np.clip((P - a) @ d / (d @ d), 0, 1)
def _dseg(P, a, b): return np.linalg.norm(P - a - _seg(P, a, b)[:, None] * (b - a), axis=1)
def _winkel(P, a, g, c, br):
    """Anteil des hinteren Knochens am Gelenk g zwischen a-g und g-c: Ebene durch die Winkelhalbierende"""
    n = eins(eins(g - a) + eins(c - g)); return glatt(-br, br, (P - g) @ n)
def w_bein(P, s):
    """P schon auf der linken Seite"""
    W = np.zeros((len(P), len(K)), np.float32); k = _winkel(P, HU, KN_, KNO, .20); k = np.where((P - KN_) @ eins(KNO - HU) > .5, 1, k); f = glatt(-.085, .085, -(P[:, 2] - KNO[2]) - .02 + .25 * (P[:, 0] - KNO[0]) * 0); f = np.where(P[:, 2] > -2.0, 0, f); W[:, NR[f'schenkel_{s}']] = 1 - k; W[:, NR[f'wade_{s}']] = k * (1 - f); r = k * f
    dz = np.stack([np.min([_dseg(P, z[i], z[i + 1]) for i in range(3)], 0) for z in ZEH] + [np.min([_dseg(P, DAU[i], DAU[i + 1]) for i in range(2)], 0)] + [np.minimum(_dseg(P, KNO, A(.10, .90, -2.50)), _dseg(P, KNO, A(-.06, .90, -2.48))) * .62], 1); w = 1 / (dz + .004) ** 6; w /= w.sum(1, keepdims=True); rest = r * w[:, 4]
    for i, z in enumerate(ZEH + [DAU]):
        ri = eins(z[1] - z[0]); an = glatt(-.055, .055, (P - z[0]) @ ri); n = [f'zehe{i + 1}{c}_{s}' for c in 'abc'] if i < 3 else [f'daumen{c}_{s}' for c in 'ab']; g1 = _winkel(P, z[0], z[1], z[2], .040); g2 = _winkel(P, z[1], z[2], z[3], .036) if i < 3 else 0 * g1; q = r * w[:, i]; rest += q * (1 - an); q = q * an; W[:, NR[n[0]]] += q * (1 - g1)
        W[:, NR[n[1]]] += q * g1 * (1 - g2)
        if i < 3: W[:, NR[n[2]]] += q * g1 * g2
    W[:, NR[f'fuss_{s}']] += rest; return W
def w_arm(P, s):
    W = np.zeros((len(P), len(K)), np.float32); k = _winkel(P, SCH, ELL, HAG, .20); k = np.where(P[:, 1] > ELL[1] + .5, 1, k); h = glatt(-.14, .10, (P - HAG) @ eins(HAG - ELL)); h = np.where(P[:, 1] < ELL[1] + .8, 0, h); W[:, NR[f'arm_{s}']] = 1 - k; W[:, NR[f'unterarm_{s}']] = k * (1 - h); r = k * h
    kr = r * glatt(.17, .30, (P - HAG) @ eins(A(.30, .06, .09))) * (P[:, 1] < HAG[1] + .22); W[:, NR[f'kralle_{s}']] = kr; W[:, NR[f'hand_{s}']] = r - kr; return W
def gewichte(P):
    D = teile(P); m = np.minimum(D['rumpf'], D['kopf']); W = w_achse(P); Q = P * A(1, 0, 1) + np.abs(P) * A(0, 1, 0)
    for n, w, br in (('bein', w_bein, .30), ('arm', w_arm, .34)):
        a = glatt(-br * .55, br, np.minimum(m, D['arm' if n == 'bein' else 'bein']) - D[n])
        for s, v in (('l', 1), ('r', -1)):
            i = np.flatnonzero((a > 0) & (P[:, 1] * v > 0)); L = w(Q[i], s); W[i] = W[i] * (1 - a[i, None]) + L * a[i, None]
    return W / W.sum(1, keepdims=True)
def grob(W, F, n):
    """glaettet Gewichte ueber die Kanten des Netzes"""
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]) if (F[:, 3] < 0).all() else np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); E = E[(E >= 0).all(1)]; E = np.unique(np.sort(E, 1), axis=0); z = np.bincount(E.ravel(), minlength=len(W)).astype(np.float32)[:, None]
    for _ in range(n):
        S = np.zeros_like(W)
        for k in np.flatnonzero(W.any(0)): S[:, k] = np.bincount(E[:, 0], W[E[:, 1], k], len(W)) + np.bincount(E[:, 1], W[E[:, 0], k], len(W))
        W = .5 * W + .5 * S / np.maximum(z, 1)
    return W
def vier(W):
    """hoechstens vier Knochen je Punkt"""
    s = -np.sort(-W, 1)[:, 4:5]; W = np.where(W <= s, 0, W); return W / W.sum(1, keepdims=True)
# ---------------------------------------------------------------- Roehren, Hoerner, Haeute. Jedes Teil: (Netz mit UV, Gewichte)
def bezier(*p):
    p = np.array(p, float); n = len(p) - 1; bi = [1., 1.] if n == 1 else [1, 2, 1] if n == 2 else [1, 3, 3, 1]
    return lambda t: sum(b * (1 - np.asarray(t, float)[..., None]) ** (n - i) * np.asarray(t, float)[..., None] ** i * p[i] for i, b in enumerate(bi))
def roehre(pfad, r, n, uv, m=HORN, flach=1., oben=(0, 0, 1), spitz=True, tv=None):
    """Roehre mit eigenem Radius je Ring; uv = (u0, u1, v0, v1): einmal herum, einmal entlang. flach < 1 macht sie schmaler quer zu 'oben'"""
    p = np.asarray(pfad, float); r = np.broadcast_to(np.asarray(r, float), (len(p),)); T = eins(np.gradient(p, axis=0)); o = np.array(oben, float); o = o if abs(T[0] @ eins(o)) < .97 else A(1, .1, 0); S = np.zeros_like(p); S[0] = eins(np.cross(T[0], o))
    for i in range(1, len(p)): S[i] = eins(S[i - 1] - T[i] * (S[i - 1] @ T[i]))   # Rahmen mitgefuehrt, damit nichts verdreht
    H = np.cross(S, T)
    w = np.arange(n) / n * 2 * pi; X = p[:, None] + (S[:, None] * (np.cos(w)[None, :, None] * flach) + H[:, None] * np.sin(w)[None, :, None]) * r[:, None, None]; R_ = len(p); V = X.reshape(-1, 3); F = gitter(R_, n, zu_v=True); i, j = np.divmod(F[:, 0], n); L = np.linspace(0, 1, R_) if tv is None else np.asarray(tv, float); u0, u1, v0, v1 = uv
    U = np.stack([np.c_[j, i], np.c_[j, i + 1], np.c_[j + 1, i + 1], np.c_[j + 1, i]], 1).astype(float); U = np.stack([u0 + (u1 - u0) * U[..., 0] / n, v0 + (v1 - v0) * L[U[..., 1].astype(int)]], -1)
    if spitz: # letzter Ring laeuft in einem Punkt zusammen
        V = np.vstack([V[:-n], p[-1:]]); o = (R_ - 2) * n; k = np.arange(n); F = np.vstack([F[:-n], np.c_[o + k, np.full(n, o + n), o + (k + 1) % n, -np.ones(n, int)]]); q = U[-n:].copy(); U = np.concatenate([U[:-n], np.stack([q[:, 0], .5 * (q[:, 1] + q[:, 2]), q[:, 3], q[:, 3]], 1)])
    N = Netz(V, F, None, m); N.UV = U; f = N.F[:len(N.F) // 2]; return N if np.einsum('ij,ij->i', N.normalen()[:n * 2], (N.V[:n * 2] - np.repeat(p[:2], n, 0))).sum() > 0 else N.dreh_um()
SP_HORN, SP_KRALLE, SP_STACHEL, SP_ZAHN = (.005, .495, .01, .99), (.505, .745, .01, .99), (.755, .895, .01, .99), (.905, .995, .01, .99)
def spiegeln(N): N = N.kopie(); N.V = N.V * [1, -1, 1]; return N.dreh_um()
def tauschen(W):
    i = np.arange(len(K))
    for n in K:
        if n.endswith('_l'): i[NR[n]] = NR[n[:-1] + 'r']; i[NR[n[:-1] + 'r']] = NR[n]
    return W[:, i]
def beide(T, N, W): T.append((N, W)); T.append((spiegeln(N), tauschen(W)))
def kopfhaut(u, v0, y=0., n=40):
    """Hoehe der Schaedeldecke bei u, y"""
    v = np.linspace(v0, v0 + .6, 400); d = d_kopf(von_kopf(np.c_[np.full(400, u), np.full(400, y), v])); i = np.flatnonzero(d < 0); return v[i[-1]] if len(i) else v0
def hoerner():
    T = []; hk = lambda *p: bezier(*[von_kopf(q)[0] for q in p]); t = np.linspace(0, 1, 26); wulst = 1 + .022 * np.sin(t * 60 + 2 * np.sin(t * 9)) * (1 - t) ** .5; g = lambda t, e=.8: (1 - t) ** e
    beide(T, roehre(hk((.10, .295, .245), (-.34, .43, .335), (-.74, .56, .62), (-.86, .53, 1.02))(t), .118 * (g(t) * wulst + .004), 14, SP_HORN, tv=t), voll('kopf', 25 * 14 + 1))
    t = np.linspace(0, 1, 18); wulst = 1 + .025 * np.sin(t * 44) * (1 - t) ** .5
    for p, r in ((((.10, .37, .035), (-.20, .49, .035), (-.44, .57, .10), (-.60, .56, .25)), .074), (((.20, .355, -.13), (-.02, .44, -.17), (-.20, .49, -.17), (-.33, .49, -.09)), .052), (((.30, .235, .315), (.10, .275, .385), (-.08, .295, .48), (-.17, .285, .62)), .044)): beide(T, roehre(hk(*p)(t), r * (g(t) * wulst + .004), 10, SP_HORN, tv=t), voll('kopf', 17 * 10 + 1))
    rg = np.random.default_rng(5); t = np.linspace(0, 1, 5); st = lambda p, h, r, zu, n=6, sp=SP_STACHEL, fl=.6: roehre(bezier(p - eins(h) * r * .7, p + h * .55, p + h + zu)(t), r * np.array([1.25, .95, .62, .30, 0]), n, sp, flach=fl, tv=t)
    H3 = lambda v: von_kopf(A(*v))[0] - K0
    # kleine Dornen: Nasenruecken, Brauen, Wangen, Kiefer
    for u in np.r_[np.linspace(.62, 1.52, 9)]: h = rg.uniform(.028, .055); v = kopfhaut(u, -.05); N = st(von_kopf((u, 0, v))[0], H3((-.25 * h, 0, h)), h * .42, H3((-.7 * h, 0, .1 * h))); T.append((N, voll('kopf', len(N.V))))
    for u, y, v, h in ((.42, .285, .315, .085), (.55, .268, .285, .07), (.66, .250, .275, .055), (.77, .228, .25, .045), (.24, .395, -.06, .10), (.36, .392, -.035, .075), (.47, .362, -.02, .055), (.16, .30, -.27, .11)): N = st(von_kopf((u, y, v))[0], H3((-.55 * h, .55 * h, .55 * h if v > .1 else 0)), h * .33, H3((-.8 * h, 0, .15 * h))); beide(T, N, voll('kopf', len(N.V)))
    for u, y, v, h in ((.46, .285, -.285, .115), (.62, .245, -.27, .10), (.80, .200, -.255, .08), (.98, .165, -.245, .065), (1.16, .135, -.24, .05), (1.34, .115, -.24, .045)): N = st(von_kopf((u, y, v))[0], H3((-.6 * h, .55 * h, -.45 * h)), h * .30, H3((-.7 * h, 0, .0))); beide(T, N, voll('kiefer', len(N.V)))
    return T
LIP = np.array([(.50, .262), (.62, .240), (.80, .207), (1.05, .171), (1.25, .148), (1.45, .124), (1.60, .104), (1.70, .080), (1.765, .045)])
def zaehne():
    T = []; rg = np.random.default_rng(11); t = np.linspace(0, 1, 6); H3 = lambda v: von_kopf(A(*v))[0] - K0
    for oben, us in ((True, np.r_[np.linspace(.64, 1.62, 18), 1.675, 1.72, 1.752]), (False, np.r_[np.linspace(.68, 1.55, 16), 1.61, 1.655, 1.69])):
        for i, u in enumerate(us):
            h = .030 + .018 * rg.random() + (.055 if abs(u - 1.53) < .03 else .030 if abs(u - 1.19) < .03 or abs(u - .93) < .03 else 0) + (.012 if u > 1.6 else 0); h = h if oben else h * .85 + (.02 if abs(u - 1.61) < .01 else 0); y = np.interp(u, LIP[:, 0], LIP[:, 1]) * (1 if oben else .86) - (0 if oben else .006); v = lippe(u); s = -1 if oben else 1; r = .0125 + h * .10; a = eins(H3((.22, .10 * -s, s)))
            p = von_kopf((u, y, v - s * (.012 if oben else .020)))[0]; q = p + a * (h + .014) ; N = roehre(bezier(p, p + (q - p) * .55 + H3((.12 * h, .06 * h, 0)), q + H3((-.22 * h, 0, 0)))(t), r * np.array([.9, 1, .86, .62, .34, 0]), 7, SP_ZAHN, tv=t); beide(T, N, voll('kopf' if oben else 'kiefer', len(N.V)))
    return T
def auf_leib(x, phi, seite=1):
    """Punkt und Normale der Oberflaeche bei x, Winkel phi (90 oben, 0 Seite, -90 unten)"""
    s = np.atleast_1d(S_VON_X(x)); phi = np.radians(phi); c = mitte(s); f = vorn(s); n = np.cross(f, A(0, 1, 0)) * -1; n = np.where(n[:, 2:] < 0, -n, n); d = eins(A(0, np.cos(phi) * seite, 0) + n * np.sin(phi)); r = np.linspace(.0, 1.8, 900)[:, None]; w = d_leib(c + d * r, ('rumpf', 'arm', 'bein')); i = np.flatnonzero(w < 0); p = c[0] + d[0] * r[i[-1] if len(i) else 0]; return p, eins(grad(d_leib, p[None]))[0], -f[0]
def stacheln():
    T = []; rg = np.random.default_rng(3); t = np.linspace(0, 1, 5)
    def st(p, n, zu, h, r, w, lage=.55, fl=.5, sp=SP_STACHEL): N = roehre(bezier(p - n * r * .8, p + n * h * .55 + zu * h * .15, p + n * h + zu * h * lage)(t), r * np.array([1.35, 1., .66, .33, 0]), 6, sp, flach=fl, oben=zu, tv=t); return N, np.repeat(w, len(N.V), 0)
    x = 7.02
    while x > -9.05: # Grat
        g = np.interp(x, [-9.1, -8, -5, -1.5, 1, 2.6, 3.6, 5, 7], [.16, .14, .13, .15, .17, .24, .19, .11, .085]) * rg.uniform(.55, 1.45); p, n, zu = auf_leib(x, 90 + rg.uniform(-2, 2)); T.append(st(p, n, zu, g, g * .30 + .010, w_achse(p[None]), .75, .42)); x -= g * .55 + .055
    for phi, xa, xe, gr in ((66, 6.9, 3.2, .060), (68, -1.0, -8.2, .085), (30, -2.2, -8.9, .080), (72, 3.0, .6, .085)): # Nebenreihen
        x = xa
        while x > xe:
            f = np.clip((x - xe) / (xa - xe), 0, 1); h = gr * rg.uniform(.7, 1.35) * (.75 + .5 * np.sin(f * pi)); p, n, zu = auf_leib(x, phi + rg.uniform(-3, 3)); N, W = st(p, n, zu, h, h * .33 + .006, w_achse(p[None]), .8); beide(T, N, W); x -= h * rg.uniform(1.7, 2.6) + .05
    for x, phi, h in ((2.75, 58, .20), (2.45, 52, .25), (2.12, 55, .22), (1.80, 60, .18), (2.62, 40, .17), (2.30, 36, .19)): p, n, zu = auf_leib(x, phi); N, W = st(p, n, zu, h, h * .26, gewichte(p[None]), .8); beide(T, N, W)   # Schultern
    for x, phi, h in ((-8.55, 50, .20), (-8.78, 20, .24), (-8.98, 60, .22), (-9.12, 10, .20), (-8.72, -35, .15), (-9.02, -30, .15)): p, n, zu = auf_leib(x, phi); N, W = st(p, n, zu, h, .026, w_achse(p[None]), 1.1); beide(T, N, W)   # Schwanzende
    N = roehre(bezier(_m(-9.05), _m(-9.4) + A(0, 0, .02), _m(-9.3) + A(-.55, 0, .10))(np.linspace(0, 1, 8)), .036 * np.array([.8, 1, 1.05, .95, .75, .5, .25, 0]), 8, SP_KRALLE); T.append((N, voll('schwanz8', len(N.V))))
    q_ = lambda P: auf_flaeche(d_leib, np.array(P)[None])[0]; nn = lambda p: eins(grad(d_leib, p[None]))[0]
    for i, f in enumerate(np.linspace(.04, .93, 13)): c = ELL + (HAG - ELL) * f; h = (.10 + .07 * np.sin(f * pi)) * rg.uniform(.75, 1.25); p = q_(c + A(.16, -.10, .11)); n = eins(nn(p) + A(.3, 0, .1)); N, W = st(p, n, eins(HAG - ELL), h, h * .28 + .008, gewichte(p[None]), .55); beide(T, N, W)   # Unterarm vorn
    for i, f in enumerate(np.linspace(.12, .86, 7)): c = ELL + (HAG - ELL) * f; h = .075 * rg.uniform(.75, 1.3); p = q_(c + A(.02, -.02, .22)); N, W = st(p, nn(p), eins(HAG - ELL), h, h * .3 + .006, gewichte(p[None]), .6); beide(T, N, W)
    for o, h in ((A(-.20, .02, .06), .26), (A(-.18, -.10, .10), .17), (A(-.14, .16, .10), .15)): p = q_(ELL + o); N, W = st(p, eins(nn(p) + A(-.5, 0, 0)), A(-.4, 0, .5), h, h * .25, gewichte(p[None]), .3); beide(T, N, W)   # Ellbogen
    for f in np.linspace(.35, .95, 6): p = q_(KN_ + (KNO - KN_) * f + A(-.18, 0, -.10)); h = .07 * rg.uniform(.7, 1.3); N, W = st(p, nn(p), A(0, 0, -1), h, h * .3 + .006, gewichte(p[None]), .5); beide(T, N, W)   # Ferse
    return T
def krallen():
    T = []; t = np.linspace(0, 1, 9); r = np.array([.92, 1.10, 1.06, .96, .82, .64, .44, .22, 0])
    def k(a, b, l, w, ra, n): f = eins(b - a); u = eins(A(0, 0, -1) - f * -f[2]); N = roehre(bezier(b - f * .045, b + f * l * .55 - u * l * .10, b + f * l * .72 + u * l * .62)(t), ra * r, 10, SP_KRALLE, flach=.80, tv=t); beide(T, N, voll(n, len(N.V)))
    for i, z in enumerate(ZEH): k(z[2], z[3], (.215, .24, .215)[i], 0, .050, f'zehe{i + 1}c_l')
    k(DAU[1], DAU[2], .215, 0, .050, 'daumenb_l'); o = HAG
    N = roehre(bezier(o + A(.20, .035, .055), o + A(.50, .10, .14), o + A(.66, .16, -.14))(t), .066 * r, 10, SP_KRALLE, flach=.8, tv=t); beide(T, N, voll('kralle_l', len(N.V)))
    for p in ((A(.10, .15, .08), A(.30, .30, .18), A(.40, .40, .02), .040), (A(.13, -.10, .06), A(.33, -.13, .14), A(.44, -.12, -.04), .040)): N = roehre(bezier(*[o + q for q in p[:3]])(t), p[3] * r, 9, SP_KRALLE, flach=.8, tv=t); beide(T, N, voll('hand_l', len(N.V)))
    return T
def w_finger(j, t, s='l'): return entlang(np.asarray(t, float), [f'finger{j + 1}{c}_{s}' for c in 'abc'], FG[1:3], .045)
def finger_r(j, t): t = np.asarray(t, float); return FR[j] * (np.interp(t, [0, .08, .34, .68, .93, 1], [1.05, .92, .70, .47, .27, .0]) + .20 * np.exp(-((t - .34) / .018) ** 2) + .14 * np.exp(-((t - .68) / .015) ** 2) + .10 * np.exp(-((t - .05) / .03) ** 2))
def fingerroehren():
    """goldene Fluegelfinger; UV-Streifen am Rand des Schuppenbilds, links und rechts gemeinsam"""
    T = []; t = np.r_[np.linspace(.02, .30, 9), .322, .34, .358, np.linspace(.40, .645, 7), .665, .68, .695, np.linspace(.73, 1, 9)]
    for j in range(5): N = roehre(finger(j, t), finger_r(j, t), 9, (j, j + 1, 0, 1), SCHUPPEN, flach=.86, tv=t); beide(T, N, w_finger(j, np.r_[np.repeat(t[:-1], 9), 1.]))
    return T
# Flughaut. UV: Aufsicht in Ruhehaltung, beide Fluegel teilen sich das Bild; rechts oben Platz fuer Kamm und Fransen
FL = (-3.75, .30, 11.7)   # x0, y0, Kantenlaenge des Bilds in m
def uv_flug(V): return np.stack([(V[..., 1] - FL[1]) / FL[2], (V[..., 0] - FL[0]) / FL[2]], -1)
RAND = .925   # so weit reicht die Haut am Finger, danach steht die Spitze frei
def bahn(j, nu=30, nv=17):
    """Haut zwischen Finger j und j+1"""
    t = np.linspace(0, 1, nu); q = np.linspace(0, 1, nv); Tt, Q = np.meshgrid(t, q, indexing='ij'); ein = .150 * np.sin(Q * pi) ** .75 * (1 + .10 * np.sin(Q * 23 + j)) + .012 * np.sin(Q * 61 + j * 2) * np.sin(Q * pi); tt = RAND * (Tt - ein * Tt ** 2.2); a = np.stack([finger(j, tt[:, k]) for k in range(nv)], 1); b = np.stack([finger(j + 1, tt[:, k]) for k in range(nv)], 1); V = a + (b - a) * Q[..., None]; auf = np.sin(Q * pi) * np.sin(np.clip(Tt * 1.05, 0, 1) * pi * .80)
    V[..., 2] += .20 * auf - .5 * (finger_r(j, tt) * (1 - Q) + finger_r(j + 1, tt) * Q) * (1 - np.sin(Q * pi)); V[..., 2] += (.022 * np.sin(Q * 27 + j) + .014 * np.sin(Q * 41 + Tt * 3)) * np.sin(Q * pi) * Tt ** .7
    W = np.zeros((nu, nv, len(K)), np.float32)
    for k in range(nv): W[:, k] = w_finger(j, tt[:, k]) * (1 - q[k]) + w_finger(j + 1, tt[:, k]) * q[k]
    N = flaeche(V, M=FLUG); N.UV = uv_flug(V).reshape(-1, 2)[N.F]; return N, W.reshape(-1, len(K))
def innenbahn(nr=30, nq=26):
    """letzte Bahn: Finger 5, Unterarm, Oberarm, Flanke bis zur Huefte"""
    r = np.linspace(0, 1, nr); q = np.linspace(0, 1, nq); L1, L2 = np.linalg.norm(HAG - ELL), np.linalg.norm(ELL - A(1.75, .95, .62)); g = L1 / (L1 + L2); ACH = A(1.75, .95, .62); FLA = np.array([auf_flaeche(d_leib, (mitte(np.atleast_1d(S_VON_X(1.75 - 3.35 * k)))[0] + A(0, .66 - .16 * k, .30 - .10 * k))[None])[0] for k in r]); FLA[0] = ACH; FLA[1] = .5 * (FLA[1] + ACH)
    arm = lambda k: np.where((k < g)[:, None], HAG + (ELL - HAG) * (k / g)[:, None], ELL + (ACH - ELL) * ((k - g) / (1 - g))[:, None]); o = arm(q) - A(0, 0, .05); f5 = finger(4, r * RAND); f5[:, 2] -= .5 * finger_r(4, r * RAND); u = f5[-1] * (1 - q)[:, None] + FLA[-1] * q[:, None]; mi = A(1.0, 2.4, .72); u = u + (mi - u) * (.30 * np.sin(q * pi) ** .8)[:, None]; u[:, 0] += .05 * np.sin(q * 21) * np.sin(q * pi)
    V = np.zeros((nr, nq, 3)); W = np.zeros((nr, nq, len(K)), np.float32); wa = entlang(q, ['unterarm_l', 'arm_l', 'brust'], [g, .97], .06); wa = grob(wa, np.c_[np.arange(nq - 2), np.arange(1, nq - 1), np.arange(2, nq), -np.ones(nq - 2, int)], 2); wf = w_finger(4, r * RAND); wk = w_achse(FLA); wu = wf[-1:] * ((1 - q) ** 1.5)[:, None] + wk[-1:] * (1 - (1 - q) ** 1.5)[:, None]
    for i, k in enumerate(r):
        V[i] = o * (1 - k) + u * k; e = (f5[i] - V[i, 0]), (FLA[i] - V[i, -1]); V[i] += e[0] * ((1 - q) ** 3)[:, None] + e[1] * (q ** 3)[:, None]; W[i] = wa * (1 - k) + wu * k; W[i] += (wf[i] - W[i, 0]) * ((1 - q) ** 2)[:, None] + (wk[i] - W[i, -1]) * (q ** 2)[:, None]
    Q, Rr = np.meshgrid(q, r); V[..., 2] += .16 * np.sin(Q * pi) * np.sin(Rr * pi * .85) + .02 * np.sin(Q * 31) * np.sin(Q * pi) * Rr; W = np.maximum(W, 0); W /= W.sum(-1, keepdims=True); N = flaeche(V, M=FLUG); N.UV = uv_flug(V).reshape(-1, 2)[N.F]; return N, W.reshape(-1, len(K))
def oben_normal(N): return N if N.normalen()[:, 2].mean() > 0 else N.dreh_um()
def haeute():
    T = []
    for j in range(4): N, W = bahn(j); beide(T, oben_normal(N), W)
    N, W = innenbahn(); beide(T, oben_normal(N), W); return T
KAMM_UV = (.745, .995, .765, .995); OHR_UV = (.745, .87, .60, .755); FRANSE_UV = (.88, .995, .60, .755)
def kammstrahl(a):
    """Strahl a (0 vorn, 1 hinten) des Kopfkamms: Fuss, Spitze"""
    u = .40 - .70 * a; h = np.interp(a, [0, .15, .32, .5, .68, .85, 1], [.10, .34, .62, .80, .72, .50, .26]); f = von_kopf((u, 0, kopfhaut(max(u, -.2), .1) - .03))[0]; return f, f + (von_kopf((-.30 * h - .12 * a - .05, 0, h))[0] - K0)
def fach(fuss, spitze, uv, w, T, nr=7, je=5, r0=.014, dell=.16, wolb=None):
    """Hautfaecher zwischen Strahlen, je Strahl eine duenne Graete"""
    n = len(fuss); q = np.linspace(0, n - 1, (n - 1) * je + 1); t = np.linspace(0, 1, nr); F_ = np.stack([np.interp(q, np.arange(n), fuss[:, k]) for k in range(3)], -1); S_ = np.stack([np.interp(q, np.arange(n), spitze[:, k]) for k in range(3)], -1); f = q - np.floor(q); L = .93 * (1 - dell * np.sin(f * pi) ** .8)
    V = F_[None] + (S_ - F_)[None] * (t[:, None] * L[None])[..., None]; N = flaeche(V, M=FLUG); U = np.stack(np.broadcast_arrays(uv[0] + (uv[1] - uv[0]) * (q / (n - 1))[None], uv[2] + (uv[3] - uv[2]) * (t[:, None] * L[None])), -1); N.UV = U.reshape(-1, 2)[N.F]; T.append((N, voll(w, len(N.V)))); s = np.linspace(0, 1, 6)
    for i in range(n): p = fuss[i] + (spitze[i] - fuss[i]) * s[:, None]; G = roehre(p, r0 * (1 - .8 * s) * (.7 + .3 * (i % 2 == 0)), 6, SP_STACHEL, tv=s); T.append((G, voll(w, len(G.V))))
def kamm_fransen():
    T = []; S = [kammstrahl(a) for a in np.linspace(0, 1, 8)]; fach(np.array([s[0] for s in S]), np.array([s[1] for s in S]), KAMM_UV, 'kamm', T)
    H = lambda P: np.array([von_kopf(p)[0] for p in P]); L = []; w = np.linspace(0, 1, 5); fu = H([(.06 - .02 * a, .375 + .02 * a, .02 - .17 * a) for a in w]); sp = H([(-.30 - .16 * np.sin(a * pi), .60 - .05 * a, .02 - .34 * a) for a in w]); fach(fu, sp, OHR_UV, 'kopf', L, 6, 4, .011, .22)
    for N, W in L: beide(T, N, W)
    rg = np.random.default_rng(8)
    for i, (u, y) in enumerate(((.52, .13), (.66, -.10), (.80, .03), (.97, -.07), (1.08, .06), (1.30, -.05), (1.42, .045), (1.53, -.03), (1.585, .02), (1.64, 0.))): # Kinnfransen, unregelmaessig, vorn dichter
        l = rg.uniform(.10, .20) + (.16 if i in (0, 8) else .08 if i in (3, 6) else 0); v = float(np.interp(u, UU, UT[:, 1])) * -.96 + lippe(max(u, .3)); t = np.linspace(0, 1, 8); s = rg.uniform(-.05, .05); p0 = (u, y, v + .02); m = bezier(p0, (u + rg.uniform(-.02, .05), y + s, v - l * .45), (u - l * rg.uniform(.25, .75), y + 2.2 * s, v - l * .75), (u - l * rg.uniform(.4, .7), y + 2.6 * s, v - l * 1.1))(t); b = .040 * (1 - t) ** .6 * (1 + .30 * np.sin(t * 9 + i)) + .002; V = np.stack([von_kopf(m), von_kopf(m + np.c_[b, .5 * b * np.sin(t * 5 + i), 0 * b])], 1); N = flaeche(V, M=FLUG); x0 = FRANSE_UV[0] + (FRANSE_UV[1] - FRANSE_UV[0]) * i / 10; Uv = np.stack(np.broadcast_arrays(x0 + np.array([0, .009])[None], (FRANSE_UV[3] - (FRANSE_UV[3] - FRANSE_UV[2]) * t)[:, None]), -1); N.UV = Uv.reshape(-1, 2)[N.F]; T.append((N, voll('kiefer', len(N.V))))
    # Wangenhaut im Mundwinkel: geschlossen liegt sie zusammengefaltet, beim Oeffnen spannt sie sich
    q = np.linspace(0, 1, 9); u = .43 + .33 * q; y = np.interp(np.maximum(u, .5), LIP[:, 0], LIP[:, 1]) - .022; o = von_kopf(np.stack([u, y, lippe(u) + .012], 1)); g = von_kopf(np.stack([u, y - .004, lippe(u) - .014], 1)); s = np.linspace(0, 1, 7); V = o[None] + (g - o)[None] * s[:, None, None]; V[..., 0] -= (.10 * np.sin(s * pi)[:, None] * q[None] ** 2); N = flaeche(V, M=FLUG); N.UV = np.stack(np.broadcast_arrays(OHR_UV[0] + .10 * q[None], OHR_UV[2] + .10 * s[:, None]), -1).reshape(-1, 2)[N.F]; W = (voll('kopf', 63).reshape(7, 9, -1) * (1 - s)[:, None, None] + voll('kiefer', 63).reshape(7, 9, -1) * s[:, None, None]).reshape(63, -1); beide(T, N, W)
    return T
def im_maul(P, kiefer):
    """0..1: Schleimhaut statt Schuppen"""
    q = zu_kopf(P); u, y, v = q[:, 0], np.abs(q[:, 1]), q[:, 2]
    if not kiefer: w = np.interp(u, KU, KT[:, 1]); return glatt(.018, .006, quer(y, v - (lippe(u) - .01), np.maximum(w * .70, .01), .055, 2.2)) * glatt(1.73, 1.70, u) * glatt(MUNDECKE - .06, MUNDECKE - .03, u)
    w = np.interp(u, UU, UT[:, 0]); a = v - lippe(np.maximum(u, .3)) + .006; return np.maximum(np.maximum(glatt(.020, .008, quer(y, a - .01, np.maximum(w * .72, .01), .075, 2.4)), glatt(.03, .01, quer(y, a + .055, .065, .036, 2.)) * (a > -.095)) * glatt(1.72, 1.68, u), glatt(-.026, -.012, a) * glatt(.97, .88, y / np.maximum(w, .01))) * glatt(.40, .44, u)
def augen():
    """Halbkugeln, UV von vorn: Mitte = Pupille"""
    a = np.r_[np.linspace(0, 1.0, 9), np.linspace(1.15, 1.75, 4)]; n = 20; w = np.arange(n) / n * 2 * pi; blick = eins(A(.42, 1., .05)); hoch = eins(A(-.24, 0, .97) - blick * (A(-.24, 0, .97) @ blick)); quer_ = np.cross(hoch, blick); X = np.sin(a)[:, None, None] * (np.cos(w)[None, :, None] * quer_ + np.sin(w)[None, :, None] * hoch) + np.cos(a)[:, None, None] * blick; V = von_kopf((AUGE_M + X * AUGE_R).reshape(-1, 3)); N = flaeche(V.reshape(len(a), n, 3), zu_v=True, M=AUGE)
    U = np.stack([.5 + np.cos(w)[None] * a[:, None] / 3.6, .5 + np.sin(w)[None] * a[:, None] / 3.6], -1).reshape(-1, 2); N.UV = U[N.F]; m = von_kopf(AUGE_M)[0]; N = N if ((N.V - m) * N.normalen()).sum() > 0 else N.dreh_um(); T = []; beide(T, N, voll('auge_l', len(N.V))); return T
def anbau(): return hoerner() + zaehne() + stacheln() + krallen() + fingerroehren() + haeute() + kamm_fransen() + augen()
if __name__ == '__main__':
    leise(); a = sys.argv[sys.argv.index('--') + 1:]; h = float(a[0]); import time; t = time.time()
    N = groesster(huelle_fein(teile, ganz, (-9.6, -6.2, -3.1), (9.4, 6.2, 3.1), h)); print('WRI Leib', len(N.V), len(N.F), round(time.time() - t), flush=True); J = groesster(huelle_fein(lambda P, nur: dict(k=d_kiefer(P)), lambda D: D['k'], (6.6, -.6, 1.0), (9.4, .6, 2.4), min(h, .012))); print('WRI Kiefer', len(J.V), round(time.time() - t))
    np.savez(Z + f'zw/form_{a[1]}.npz', V=N.V.astype(np.float32), F=N.F, JV=J.V.astype(np.float32), JF=J.F)
