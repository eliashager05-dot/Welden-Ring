"""Kleine Schmiede neben der Halle des Ringhorts. blender -b -P schmiede.py -- [namen]
Ursprung der Kammer: Mitte der Tuerschwelle, +x geht hinein, Boden bei z=0. Masse stehen auch in WRRinghort.cpp (Namensraum SM)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from ringvolk import *; import ringvolk as RV, ringhort as RI
TEILE = {}
def teil(f): TEILE[f.__name__] = f; return f
X0, X1, BR, KA, TB, TH = .95, 7.15, 3.1, 2.2, .98, 2.05      # Kammer von/bis, halbe Breite, Kaempferhoehe, halbe Tuerbreite, Tuerkaempfer
def imtor(y, z, r): return (np.abs(y) < TB + r) & (z < TH) | (np.hypot(y, z - TH) < TB + r)
@teil
def Hub_Wandtor():
    """Wandfeld wie Hub_Wand, in den Blendbogen ist eine Tuer gebrochen"""
    N = RI.Hub_Wand(); q = N.V[np.maximum(N.F, 0)]; weg = imtor(q[..., 1], q[..., 2], .10).all(1); N.F = N.F[~weg]; N.M = N.M[~weg]
    if N.UV is not None: N.UV = N.UV[~weg]
    return N
def mauerwerk(b0, b1, hoehe, frei, seed, tief=.16, rh=.30):
    """Quader in Lagen auf der Flaeche (u, z), Vorderseite bei w=0 nach +w; frei(u,z,halb) laesst Steine weg"""
    r = np.random.default_rng(seed); L = []; z = 0; i = 0
    while z < hoehe:
        h = rh * r.uniform(.85, 1.15); u = b0 - (.3 if i % 2 else 0)
        while u < b1:
            l = r.uniform(.42, .78); a, b = max(u, b0), min(u + l, b1); u += l
            if b - a < .08 or frei((a + b) / 2, z + h / 2, (b - a) / 2): continue
            v = r.uniform(-.025, .02) - (.05 if r.random() < .06 else 0); q = quader(b - a - .012, tief, h - .012, .016, zufall=r.random(), rauh=.010, seed=int(r.integers(999)), masch=.11).schieb((a + b) / 2, tief / 2 - v, z + h / 2); L.append(q)
        z += h; i += 1
    return summe(L).mat(STEIN)
def platte_(P): return flaeche(np.array(P, float), M=STEIN)
@teil
def Schmiede_Kammer():
    r = np.random.default_rng(21); L = []; bog = lambda u, z, h: np.hypot(u, max(0, z - KA)) > BR + .12 and z > KA
    # Mauerwerk: Vorderseite zeigt nach -y, wird an die Waende gedreht
    ST = mauerwerk(-BR - .1, BR + .1, KA + BR, lambda u, z, h: bog(u, z, h), 3); L.append(ST.kopie().rot('z', -90).schieb(X1, 0, 0))           # hinten, Blick nach -x
    L.append(mauerwerk(-BR - .1, BR + .1, KA + BR, lambda u, z, h: bog(u, z, h) or (abs(u) - h < TB + .12 and z < TH) or np.hypot(max(0, abs(u) - h * .7), z - TH) < TB + .12, 5).rot('z', 90).schieb(X0, 0, 0))
    for v, sd in ((1, 7), (-1, 9)): S1 = mauerwerk(X0, X1, KA, lambda u, z, h: False, sd); S1 = S1.schieb(0, BR, 0) if v > 0 else S1.schieb(-(X0 + X1) / 2, 0, 0).rot('z', 180).schieb((X0 + X1) / 2, -BR, 0); L.append(S1)
    # Tonne aus Steinen
    n = 22
    for i in range(n):
        a = (i + .5) / n * pi; x = X0 - r.uniform(0, .3)
        while x < X1: l = r.uniform(.45, .8); a0, b0 = max(x, X0), min(x + l, X1); x += l; L.append(quader(b0 - a0 - .012, pi * BR / n - .012, .16, .016, zufall=r.random(), rauh=.010, seed=i, masch=.13).mat(STEIN).rot('x', np.degrees(a) + 90).schieb((a0 + b0) / 2, cos(a) * (BR + .08 + r.uniform(-.02, .02)), KA + sin(a) * (BR + .08))) if b0 - a0 > .08 else None
    for x in (X0 + .35, (X0 + X1) / 2, X1 - .35): # Gurtboegen auf Konsolen
        w = np.linspace(0, pi, 40); L.append(zug(np.c_[0 * w + x, np.cos(w) * (BR - .05), KA + np.sin(w) * (BR - .05)], [(-.15, -.10), (.15, -.10), (.15, .08), (.10, .13), (-.10, .13), (-.15, .08)], oben=np.c_[0 * w, -np.cos(w), -np.sin(w)], m=STEIN).rauh(.008, 6, 3, 2))
        for v in (-1, 1): L.append(drehteil([(.001, -.42), (.05, -.40), (.09, -.25), (.17, -.08), (.19, 0), (.001, 0)], 16, m=STEIN).schieb(x, v * (BR - .05), KA + .02))
    # Laibung der Tuer von der Hallenwand bis in die Kammer, dazu ein kraeftiger Rahmen zur Halle
    w = np.linspace(-pi / 2, pi / 2, 30); u = np.r_[np.full(8, -TB), np.sin(w) * TB, np.full(8, TB)]; z = np.r_[np.linspace(0, TH - .05, 8), TH + np.cos(w) * TB, np.linspace(TH - .05, 0, 8)]
    xs = np.linspace(-.18, X0 + .05, 12); T = np.stack([np.stack([np.full_like(u, x), u, z], -1) for x in xs]); N = flaeche(T, M=STEIN); N = N if (N.normalen() * [0, 1, 1] * (N.V - [0, 0, 1.4])).sum() < 0 else N.dreh_um(); L.append(N.rauh(.015, 5, 3, 6))
    k = len(u)
    for i in range(0, k - 1):
        a = np.array([u[i], z[i]]); b = np.array([u[i + 1], z[i + 1]])
        if np.linalg.norm(b - a) < .02 or i % 2: continue
        b = np.array([u[min(k - 1, i + 2)], z[min(k - 1, i + 2)]]); m_ = (a + b) / 2; d = b - a; l = np.linalg.norm(d); g = np.degrees(np.arctan2(d[1], d[0]))
        for x, t, br in ((-.13, .30, .34), (X0 + .02, .16, .26)): L.append(quader(t, l - .014, br, .025, zufall=r.random(), rauh=.012, seed=i, masch=.08).mat(STEIN).schieb(0, 0, br / 2 - .02).rot('x', g).schieb(x, m_[0], m_[1]))
    # Rueckseiten, damit durch die Fugen kein Himmel faellt
    w = np.linspace(0, pi, 30); q = np.r_[[[BR + .13, 0.]], np.c_[np.cos(w) * (BR + .13), KA + np.sin(w) * (BR + .13)], [[-BR - .13, 0.]]]; H = flaeche(np.stack([np.c_[np.full(len(q), x), q] for x in (X0 - .1, X1 + .1)]), M=STEIN); H = H if (H.normalen() * (H.V - [4, 0, 2])).sum() < 0 else H.dreh_um(); L.append(H)
    for x, v in ((X1 + .1, -1), (X0 - .09, 1)):
        yy, zz = np.meshgrid(np.linspace(-BR - .1, BR + .1, 60), np.linspace(0, KA + BR + .1, 60), indexing='ij'); F = flaeche(np.stack([0 * yy + x, yy, zz], -1), M=STEIN); F = F if F.normalen()[0, 0] * v > 0 else F.dreh_um()
        if v > 0: qv = F.V[F.F]; g = ~imtor(qv[..., 1], qv[..., 2], .08).any(1); F.F = F.F[g]; F.M = F.M[g]
        L.append(F)
    # Boden
    y = -BR - .1
    while y < BR + .1:
        b = r.uniform(.5, .75); x = X0 - .1 - r.uniform(0, .4)
        while x < X1 + .1: l = r.uniform(.6, 1.0); L.append(quader(l - .015, b - .015, .10, .012, zufall=r.random(), rauh=.008, seed=int(r.integers(999)), masch=.14).mat(STEIN).schieb(x + l / 2, y + b / 2, -.05 + r.uniform(-.008, .006))); x += l
        y += b
    for x in (-.35, .10, .55): L.append(quader(.44, 2.5, .12, .015, zufall=r.random(), rauh=.008, seed=3, masch=.12).mat(STEIN).schieb(x + .08, 0, -.055))
    return summe(L)
@teil
def Schmiede_Ofen():
    """Gemauerte Esse mit Glutbett und Rauchfang. Feuer oeffnet nach -y, Rueckseite bei y=.55"""
    r = np.random.default_rng(8); L = []
    for z in range(4):
        for i in range(6): L.append(quader(.285, .24, .20, .018, zufall=r.random(), rauh=.010, seed=i + z * 9, masch=.05).mat(STEIN).schieb(-.75 + .30 * i + (.05 if z % 2 else -.05), -.47 + r.uniform(-.015, .01), .10 + .21 * z))
        for v in (-1, 1):
            for i in range(4): L.append(quader(.24, .285, .20, .018, zufall=r.random(), rauh=.010, seed=i + z * 5, masch=.05).mat(STEIN).schieb(v * .80, -.32 + .29 * i, .10 + .21 * z))
    L.append(quader(1.6, 1.0, .5, .02).mat(STEIN).schieb(0, .02, .45)); 
    for v in (-1, 1): L.append(quader(.26, 1.02, .10, .015, rauh=.006, masch=.08).mat(STEIN).schieb(v * .79, .03, .89))
    L.append(quader(1.84, .22, .10, .015, rauh=.006, masch=.08).mat(STEIN).schieb(0, -.47, .89))
    a, b = np.meshgrid(np.linspace(-.68, .68, 60), np.linspace(-.36, .50, 40), indexing='ij'); k = np.c_[a.ravel(), b.ravel(), 0 * a.ravel()]; h = .80 + .14 * np.exp(-((a / .42) ** 2 + ((b - .1) / .3) ** 2)) + .03 * fbm(k, 14, 3, 2).reshape(a.shape); A = flaeche(np.stack([a, b, h], -1), M=ASCHE); L.append(A if A.normalen()[:, 2].mean() > 0 else A.dreh_um())
    for i in range(170): x, y = r.normal() * .22, .1 + r.normal() * .14; x = np.clip(x, -.6, .6); y = np.clip(y, -.32, .45); z = .81 + .14 * np.exp(-((x / .42) ** 2 + ((y - .1) / .3) ** 2)); g = r.uniform(.018, .042); L.append(kugel(g, 7).mat(GLUT if np.hypot(x, y - .1) < .30 and r.random() < .85 else ASCHE).rauh(.008, 30, 2, i).schieb(x, y, z))
    # Rueckwand und Rauchfang
    for z in range(5):
        for i in range(6): L.append(quader(.295, .20, .21, .016, zufall=r.random(), rauh=.010, seed=i + z, masch=.06).mat(STEIN).schieb(-.75 + .30 * i, .52, 1.02 + .215 * z))
    pz = [1.72, 1.78, 1.86, 2.5, 3.1, 4.8]; px = [.96, .98, .93, .50, .36, .34]; pv = [-.55, -.57, -.52, -.12, .02, .05]; ringe = [np.array([(-x, v, z), (x, v, z), (x, .62, z), (-x, .62, z)]) for x, v, z in zip(px, pv, pz)]
    def dicht(q): return np.concatenate([q[i] + (q[(i + 1) % 4] - q[i]) * np.linspace(0, 1, 14)[:-1, None] for i in range(4)])
    R1 = [dicht(q) for q in ringe]; F = []
    for a_, b_ in zip(R1[:-1], R1[1:]): F += [a_ + (b_ - a_) * t for t in np.linspace(0, 1, 9)[:-1]]
    F.append(R1[-1]); N = flaeche(np.stack(F), zu_v=True, M=METALL); N = N if (N.normalen() * (N.V - [0, .1, 2.6]) * [1, 1, 0]).sum() > 0 else N.dreh_um(); I = N.kopie().dreh_um(); I.V += (I.normalen()) * .012; L += [N.rauh(.008, 4, 3, 4), I]
    for z, x, v in ((1.79, .985, -.575), (2.5, .51, -.13)): L += [quader(2 * x + .03, .02, .05, .004).mat(METALL).schieb(0, v, z)] + [kugel(.012, 8, METALL).schieb(-x + .1 + i * (2 * x - .2) / 7, v - .012, z) for i in range(8)]
    for i, (x, ro) in enumerate(((-.35, 12), (-.15, -8))): L.append(rohr([(x, -.62, .97), (x + .03, -.2, .95), (x + .05 + ro * .003, .1, .96)], .009, 7, METALL)) # Eisen in der Glut
    return summe(L)
@teil
def Schmiede_Amboss():
    """Amboss auf dem Holzblock, Bahn bei z=.905, Horn nach +x"""
    N = drehteil([(.001, 0), (.27, 0), (.275, .02), (.255, .25), (.262, .53), (.25, .56), (.001, .565)], 40, m=HOLZ); w = np.arctan2(N.V[:, 1], N.V[:, 0]); k = 1 + .012 * np.sin(w * 23) + .02 * np.sin(w * 3 + 1); N.V[:, :2] *= k[:, None]; L = [N.rauh(.006, 12, 3, 2)]
    for z in (.10, .46): L.append(drehteil([(.262, z - .025), (.278, z - .025), (.278, z + .025), (.262, z + .025)], 40, m=METALL))
    def f(P):
        x, y, z = P.T; q = lambda c, h, r: np.linalg.norm(np.maximum(np.abs(P - c) - (np.array(h) - r), 0), axis=1) - r; fu = q([0, 0, .605], (.17, .12, .042), .015); t = np.clip((z - .62) / .16, 0, 1); br = .055 + .05 * np.abs(t * 2 - 1) ** 2.2; tw = .060 + .07 * np.abs(t * 2 - 1) ** 2.2; ta = np.maximum(np.maximum(np.abs(x) - tw * 1.6, np.abs(y) - br), np.abs(z - .70) - .11); ko = q([-.03, 0, .845], (.235, .070, .060), .008); d = vereine(vereine(fu, ta, .02), ko, .02)
        s = np.clip((x - .17) / .27, 0, 1); ho = np.maximum(np.hypot(y / (1 - s * .93 + 1e-3), (z - .862 - .025 * s) / (1 - s * .9 + 1e-3)) - .058, np.maximum(.15 - x, x - .435)) * .6; return vereine(d, ho, .012)
    A = huelle(f, (-.30, -.15, .55), (.46, .15, .93), 190).mat(METALL); A.C[:, 1] = glatt(.88, .905, A.V[:, 2]); L.append(A); L.append(quader(.028, .028, .004, .001).mat(STEIN).schieb(-.21, .02, .906)); return summe(L)
def bottich(r, h, n=16, m=HOLZ):
    L = []; q = np.random.default_rng(n)
    for i in range(n): a = (i + .5) / n * 2 * pi; L.append(quader(.035, 2 * pi * r / n - .004, h * q.uniform(.985, 1), .006, zufall=q.random(), rauh=.002, seed=i, masch=.06).mat(m).rot('y', -4).schieb(r, 0, h / 2).rot('z', np.degrees(a)))
    return L + [drehteil([(r * k + .012, z - .02), (r * k + .026, z - .02), (r * k + .026, z + .02), (r * k + .012, z + .02)], 40, m=METALL) for z, k in ((h * .18, .975), (h * .82, 1.03))] + [drehteil([(.001, .02), (r, .02)], 24, m=m)]
@teil
def Schmiede_Trog(): # Loeschwasser, Spiegel bei z=.50
    a = np.linspace(0, 2 * pi, 41); W = flaeche(np.array([[(cos(w) * q, sin(w) * q, .50 + .003 * sin(q * 60)) for w in a] for q in np.linspace(.001, .325, 14)]), M=JUWEL); W = W if W.normalen()[100, 2] > 0 else W.dreh_um(); return summe(bottich(.33, .60) + [W, rohr([(.20, .05, .30), (.36, .10, .80)], .009, 7, METALL), rohr([(.23, .02, .30), (.39, .03, .78)], .009, 7, METALL)])
def hammer(l, k): return summe([rohr([(0, 0, 0), (0, 0, l)], .014, 9, HOLZ), quader(.055 * k, .14 * k, .06 * k, .009, n=5).mat(METALL).schieb(0, 0, l)])
def zange(l): return summe([rohr([(v * .035, 0, 0), (v * .016, 0, l * .5), (-v * .004, .004 * v, l * .72), (-v * .028, 0, l * .85), (-v * .006, 0, l)], .0075, 7, METALL) for v in (-1, 1)] + [kugel(.013, 9, METALL).schieb(0, 0, l * .72)])
@teil
def Schmiede_Werkzeug():
    """Balken mit Werkzeug fuer die Wand, Rueckseite y=0, haengt nach -y; Balken bei z=0"""
    r = np.random.default_rng(5); L = [quader(2.5, .06, .13, .01, rauh=.004, masch=.08).mat(HOLZ).schieb(0, -.03, 0), quader(2.5, .05, .10, .01, rauh=.004, masch=.08).mat(HOLZ).schieb(0, -.03, -.62)]
    for i in range(10):
        x = -1.12 + .25 * i; L.append(rohr([(x, -.05, 0), (x, -.10, .005), (x, -.115, .035)], .008, 7, METALL)); T = hammer(.40, r.uniform(.8, 1.15)).rot('x', 180) if i % 3 == 0 else zange(r.uniform(.5, .62)).rot('x', 180) if i % 3 == 1 else summe([RI.klinge(.62, .030, .008).rot('x', 180), rohr([(0, 0, 0), (0, 0, .10)], .010, 7, METALL)]).schieb(0, 0, -.05)
        L.append(T.rot('y', r.uniform(-4, 4)).schieb(x, -.10, .03 if i % 3 else .03))
    return summe(L)
@teil
def Schmiede_Balg():
    """Blasebalg auf Gestell, Duese nach +x"""
    L = []; n = 40; w = np.linspace(-pi, pi, n + 1)[:-1]; um = lambda k: np.stack([np.where(np.abs(w) < 1.0, .50 - .25 * np.abs(w) ** 2 * .6, .36 * np.cos(w) * 1.0) * k + .05, np.sin(w) * .27 * k], -1)
    for z0, z1, t in ((.70, .735, 0), (1.02, 1.055, 0)): q = um(1); D = summe([flaeche(np.stack([np.c_[q * .001, 0 * w + z1], np.c_[q, 0 * w + z1], np.c_[q, 0 * w + z0], np.c_[q * .001, 0 * w + z0]]), zu_v=True, M=HOLZ)]); L.append(aus(D).rot('y', t))
    S1 = np.linspace(0, 1, 34); B = flaeche(np.stack([np.c_[um(.96 - .07 * abs(sin(s * 4 * pi)) ) + [0, 0], np.full(n, .735 + s * .29)] for s in S1]), zu_v=True, M=LEDER); L.append(aus(B)); L += [drehteil([(.05, 0), (.045, .1), (.022, .42), (.026, .43), (.014, .43)], 18, m=METALL).rot('y', 90).schieb(.50, 0, .80), rohr([(-.3, 0, 1.10), (-.62, 0, 1.16)], .018, 9, HOLZ)]
    for x in (-.22, .30):
        for v in (-1, 1): L.append(quader(.06, .06, .72, .008, masch=.1).mat(HOLZ).schieb(x, v * .24, .36))
        L.append(quader(.05, .52, .06, .008).mat(HOLZ).schieb(x, 0, .25))
    return summe(L)
TEILE['Figur_Schmiede'] = lambda: summe([Schmiede_Kammer(), Schmiede_Ofen().rot('z', -90).schieb(6.55, 1.0, 0), Schmiede_Amboss().schieb(3.4, 0, 0)])
if __name__ == '__main__':
    import bpy, traceback; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in TEILE.items():
        if n.startswith('Figur') or (nur and n not in nur): continue
        try:
            N = f(); N.UV = kasten_uv(N, .5 if n in ('Schmiede_Kammer', 'Hub_Wandtor') else .9); o = nach_blender(N, 'SM_' + n, RI.MATS if n == 'Hub_Wandtor' else MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), N.V.min(0).round(2), N.V.max(0).round(2), flush=True); bpy.data.objects.remove(o)
        except Exception as e: print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-5:], flush=True)
