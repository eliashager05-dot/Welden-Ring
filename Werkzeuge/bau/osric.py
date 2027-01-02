"""Osric, der verwilderte Jaeger: eine Haut aus Muskeln, Fell, Mantelresten und Riemen (bekommt in einbau.py, Teil osric, die Gewichte der Gliederpuppe),
dazu Kopf, Unterkiefer und das Mondlichtschwert als starre Teile. blender -b -P osric.py -- [namen]. Blender-Meter, vorn ist -Y, links ist +X"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import ruestung as RR, ringvolk as RV; from ruestung import *
MATS = ('Haut', 'Fell', 'Knochen', 'Mantel', 'Leder', 'Glut', 'Eisen', 'Mond', 'Gravur', 'Auge', 'Maul', 'Maehne')
HAUT, FELL, KNOCHEN, MANTEL, LEDER, GLUT, EISEN, MOND, GRAVUR, AUGE, MAUL, MAEHNE = range(len(MATS))
TEILE = {}; ORT = {}; HANDRAUM = set(); FREI = {'Osric_Schwert'}
def teil(b):
    def d(f): TEILE[f.__name__] = f; ORT[f.__name__] = b; return f
    return d
def fertig(L):
    L = [n for n in L if n is not None]
    for n in L:
        if n.UV is None: n.UV = kasten_uv(n, 1.2)
    return summe(L)
def normiert(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def strecke(P, n): P = np.asarray(P, float); return np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(P)), P[:, k]) for k in range(P.shape[1])], -1)
def bogen(P, n):
    """weiche Kurve durch wenige Punkte"""
    Q = strecke(P, n)
    for _ in range(max(1, n // len(P)) * 3): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    return Q

# ---------- Leib ----------
def rumpf(Q):
    """Q mit |x|: schwerer Brustkorb, Buckel, schmale Flanken, Arme und Beine"""
    K = lambda a, b, r, s=None: kapsel(Q, a, b, r, s); E_ = lambda c, r: ellipsoid(Q, c, r); p = P
    d = E_((0, .0, 1.335), (.205, .165, .215)); d = vereine(d, E_((0, .085, 1.455), (.17, .105, .135)), .07); d = vereine(d, K((0, .0, 1.20), (0, -.01, .97), .118, .112), .07); d = vereine(d, E_((0, -.015, .935), (.150, .118, .105)), .05)
    d = vereine(d, K((0, .045, 1.47), (0, -.005, 1.625), .105, .078), .06); d = vereine(d, E_((.085, -.118, 1.355), (.088, .050, .075)), .035); d = vereine(d, E_((.095, .115, 1.33), (.085, .055, .13)), .04)
    sch, ell, han = p('upperarm_l'), p('lowerarm_l'), p('hand_l'); d = vereine(d, K((.05, .05, 1.49), sch, .080, .088), .05); d = vereine(d, ellipsoid(Q, sch + [.018, -.004, -.010], (.088, .092, .100)), .03); d = vereine(d, K(sch, ell, .072, .050), .035)
    m = (sch + ell) / 2; d = vereine(d, ellipsoid(Q, m + [-.012, -.030, .0], (.048, .046, .085)), .03); d = vereine(d, ellipsoid(Q, m + [.020, .030, .01], (.045, .045, .090)), .03); d = vereine(d, K(ell, han, .060, .036), .025); d = vereine(d, ellipsoid(Q, ell + (han - ell) * .28 + [.018, .004, .01], (.050, .052, .066)), .03)
    hue, kn, fu, ba = p('thigh_l'), p('calf_l'), p('foot_l'), p('ball_l'); d = vereine(d, K(hue + [.012, 0, .02], kn, .108, .058), .05); d = vereine(d, ellipsoid(Q, (.128, -.060, .735), (.072, .066, .150)), .04); d = vereine(d, ellipsoid(Q, (.118, .045, .760), (.066, .066, .150)), .04)
    d = vereine(d, K(kn, fu + [0, .006, .03], .056, .031), .03); d = vereine(d, ellipsoid(Q, (.135, .048, .375), (.050, .052, .110)), .035); d = vereine(d, ellipsoid(Q, kn + [0, -.030, .008], (.036, .030, .046)), .02); d = vereine(d, K(fu, (.145, .050, .085), .034, .020), .02)
    d = vereine(d, K(fu + [0, -.01, -.005], ba + [.004, .0, .035], .044, .042), .03)
    for i, x in enumerate((-.045, -.015, .016, .046)): d = vereine(d, K(ba + [x * .6, .01, .030], ba + [x * 1.25, -.082 + .012 * abs(i - 1.5), .014], .022, .016), .010)
    return d
def spiegelq(P_): return np.c_[np.abs(P_[:, 0]), P_[:, 1:]]
def leibsdf(P_):
    Q = spiegelq(P_); d = rumpf(Q); x, y, z = Q.T; ax = P_[:, 0]
    rip = sum(np.exp(-((z - (zz + .28 * y * (y < .05) + .06 * x)) / .0085) ** 2) for zz in (1.305, 1.262, 1.219, 1.178)) * glatt(.05, .10, x) * glatt(.20, .16, np.abs(x - .02)) * glatt(.10, .02, y); d = d - .0085 * rip
    wirbel = sum(np.exp(-((z - zz) / .012) ** 2) for zz in np.arange(1.02, 1.60, .047)) * np.exp(-(x / .022) ** 2) * glatt(.02, .07, y); d = d - .014 * wirbel + .007 * np.exp(-(x / .05) ** 2) * (1 - np.exp(-(x / .02) ** 2)) * glatt(.03, .07, y) * (z > .95) * (z < 1.5)
    d = d + .008 * np.exp(-(x / .010) ** 2) * glatt(-.05, -.09, y) * glatt(1.05, 1.1, z) * glatt(1.44, 1.40, z); return d
def auf(Pk, ab=0., n=14):
    """Punkte auf die Haut ziehen, ab = Abstand nach aussen. Liefert Punkte und Normalen"""
    f = np.asarray(Pk, float); form = f.shape; Q = f.reshape(-1, 3).copy(); ab = np.broadcast_to(ab, form[:-1]).ravel(); e = 1e-3
    def grad(Q): return normiert(np.stack([leibsdf(Q + np.eye(3)[k] * e) - leibsdf(Q - np.eye(3)[k] * e) for k in range(3)], -1))
    for _ in range(n): Q = Q - (leibsdf(Q) - ab)[:, None] * grad(Q) * .8
    return Q.reshape(form), grad(Q).reshape(form)
def band(weg, breit, ab, m, dick=.005, n=60, zu=False):
    """Riemen auf der Haut entlang weniger Stuetzpunkte"""
    Q, N0 = auf(bogen(weg, n), ab)
    if zu: Q, N0 = Q[:-1], N0[:-1]
    for _ in range(8 if zu else 3): X = (np.roll(Q, 1, 0) + 2 * Q + np.roll(Q, -1, 0)) / 4; Q = X if zu else np.vstack([Q[:1], X[1:-1], Q[-1:]])
    b = breit / 2; return zug(Q, [(-b, -dick / 2), (b, -dick / 2), (b * 1.02, 0), (b, dick / 2), (-b, dick / 2), (-b * 1.02, 0)], oben=N0, m=m, zu_pfad=zu), Q, N0
def zotteln(P0, N0, zug_, lang, breit, seed, m=FELL, k=5, kraus=.25, hebe=.45):
    """viele Fellbueschel auf einmal: P0 Wurzeln, N0 Hautnormalen, zug_ Strichrichtung (n,3), lang (n,), breit (n,)"""
    r = np.random.default_rng(seed); n = len(P0); t = np.linspace(0, 1, k); z = zug_ - (zug_ * N0).sum(1, keepdims=True) * N0; z = normiert(z + r.normal(size=(n, 3)) * .22); s = normiert(np.cross(N0, z)); la = lang[:, None, None]; T = t[None, :, None]
    weg = P0[:, None] + z[:, None] * T * la + N0[:, None] * (np.sin(T * pi * .62) * hebe - .05) * la * .55 + np.array([0, 0, -1.]) * T ** 2 * la * .30 + s[:, None] * np.sin(T * 5 + r.uniform(0, 6, n)[:, None, None]) * kraus * la * .22 * T
    d = np.gradient(weg, axis=1); d = normiert(d); S_ = normiert(np.cross(d, N0[:, None])); H = np.cross(S_, d); w = breit[:, None] * np.array(np.sin(np.clip(.28 + t * .95, 0, 1) * pi) ** .7 * (1 - t ** 3) + .03)[None]
    ring_ = [(-1, 0), (0, .42), (1, 0)]; V = np.stack([weg + S_ * (w * a)[..., None] + H * (w * b)[..., None] for a, b in ring_], 2); a = len(ring_); V = V.reshape(-1, 3); g = gitter(k, a, zu_v=True); F = (g[None] + (np.arange(n) * k * a)[:, None, None]).reshape(-1, 4)
    N = Netz(V, F, None, m); vol = zug(weg[0], ring_, m=m); 
    f0 = F[:len(g)]; q = V[f0]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); aus = ((q.mean(1) - np.repeat(weg[0][:-1], a, 0).reshape(-1, 3)[:len(f0)]) * nn).sum(); N = N.dreh_um() if aus < 0 else N
    N.C[:, 0] = np.tile(np.repeat(np.linspace(.35, 1, k), a), n); N.C[:, 1] = np.tile(np.repeat(t ** 2, a), n); N.C[:, 2] = np.repeat(r.uniform(0, 1, n), k * a); N.UV = kasten_uv(N, 1.2); return N
def kralle(a, richt, l, d, unten, m=KNOCHEN):
    """gebogene Kralle von a in Richtung richt, biegt sich nach unten"""
    t = np.linspace(0, 1, 12); w = np.asarray(a) + normiert(np.asarray(richt, float)) * l * (t - .10)[:, None] + np.asarray(unten, float) * l * .42 * (t ** 2)[:, None]; N = rohr(w, d, 9, m, skal=np.sqrt(np.maximum(1 - t, 0)) * (1 - .25 * t) + .02, oben=np.cross(richt, unten) + [1e-4, 0, 0]); N.C[:, 1] = .7; N.C[:, 0] = np.r_[np.repeat(np.linspace(.3, 1, 12), 9), .3, 1][:len(N.V)]; return N
FINGER = {'thumb': (.016, .012, .075), 'index': (.0145, .0110, .105), 'middle': (.0150, .0112, .112), 'ring': (.0142, .0108, .104), 'pinky': (.0128, .0098, .085)}
def hand():
    """linke Hand: knochige Finger, Ballen, lange Krallen"""
    h = P('hand_l'); G = {f: [P(f'{f}_0{i}_l') for i in (1, 2, 3)] for f in FINGER}; E_ = {}
    for f, g in G.items(): d = g[2] - g[1]; E_[f] = g[2] + d / np.linalg.norm(d) * .030
    def f_(Q):
        d = kapsel(Q, P('lowerarm_l') * .25 + h * .75, h, .040, .037)
        for f, g in G.items(): r0, r1, _ = FINGER[f]; d = vereine(d, kapsel(Q, h, g[0], .030 if f != 'thumb' else .022, r0 * 1.15), .012); d = vereine(d, kapsel(Q, g[0], g[1], r0, r0 * .9), .005); d = vereine(d, kapsel(Q, g[1], g[2], r0 * .92, r1), .004); d = vereine(d, kapsel(Q, g[2], E_[f], r1, r1 * .85), .003); d = vereine(d, ellipsoid(Q, g[1], (r0 * 1.15,) * 3), .004)
        return d
    A = np.array([h] + [x for g in G.values() for x in g] + list(E_.values())); N = huelle(f_, A.min(0) - .05, A.max(0) + .05, 105).mat(HAUT); N.rauh(.0016, 60, 3, 4); L = [N]; innen = normiert(np.cross(G['index'][0] - h, G['pinky'][0] - h)); innen = innen * np.sign((G['middle'][2] - G['middle'][0]) @ innen)
    for f, g in G.items(): d = normiert(E_[f] - g[1]); L.append(kralle(E_[f] - d * .006, d, FINGER[f][2], FINGER[f][1] * .86, innen))
    return fertig(L)
_haut = None
def haut():
    global _haut
    if _haut is None: N = huelle(leibsdf, (-.60, -.29, -.01), (.60, .24, 1.70), 225).mat(HAUT); N.rauh(.0045, 9, 4, 2, auf=glatt(.05, .2, N.V[:, 2])); N.rauh(.0018, 42, 3, 8); _haut = N
    return _haut.kopie()
def ader(weg, d, n=46, seed=0):
    Q, N0 = auf(bogen(weg, n) + np.random.default_rng(seed).normal(size=(n, 3)) * .006, .0006)
    if np.linalg.norm(np.diff(Q, axis=0), axis=1).max() > .035: return None  # springt ueber eine Luecke
    for _ in range(2): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    return rohr(Q, d, 6, GLUT, skal=np.sin(np.linspace(.15, pi - .05, n)) ** .6 * (1 + .25 * np.sin(np.arange(n) * 1.3)), oben=N0)
def fetzen(oben, unten, ab0, ab1, seed, m=MANTEL, n=46, k=30, risse=9, dick=.004):
    """Mantelbahn zwischen zwei Linien auf der Haut, unten ausgerissen"""
    O, U = bogen(oben, n), bogen(unten, n); r = np.random.default_rng(seed); x = np.linspace(0, 1, n); zack = .70 + .30 * rausch(np.c_[x * risse, x * 0 + seed, x * 0], 1, seed) + .20 * rausch(np.c_[x * risse * 3.1, x * 0, x * 0 + seed], 1, 3); t = np.linspace(0, 1, k)[:, None] * zack[None]
    G = O[None] * (1 - t[..., None]) + U[None] * t[..., None]; Q, N0 = auf(G, ab0 + (ab1 - ab0) * t + .013 * np.sin(x * 31 + 3 * np.sin(x * 7) + seed)[None] * t ** .7 + .012 * rausch(np.c_[(x[None] * 6 + 0 * t).ravel(), (t * 5).ravel(), 0 * t.ravel() + seed], 1, 5).reshape(t.shape) * t + .006)
    for _ in range(2): Q[1:-1, 1:-1] = (Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:] + 2 * Q[1:-1, 1:-1]) / 6
    N = flaeche(Q, M=m)
    if (N.normalen() * N0.reshape(-1, 3)).sum() < 0: N.dreh_um()
    ii, jj = np.meshgrid(np.arange(k - 1), np.arange(n - 1), indexing='ij'); loch = rausch(np.c_[ii.ravel() * .16, jj.ravel() * .34, 0 * ii.ravel() + seed * 3.], 1, 7) > .74 - .42 * ii.ravel() / k; N.F = N.F[~loch]; N.M = N.M[~loch]
    I = N.kopie().dreh_um(); I.V = N.V - N.normalen() * dick; I.C[:, 0] = .25; rand = np.clip((np.linspace(0, 1, k)[:, None] * np.ones(n) - .9) * 10, 0, 1); rand[:, [0, -1]] = 1; N.C[:, 1] = rand.ravel(); return summe([N, I])
def sp(N): return N.kopie().spiegel(0)
@teil(None)
def Osric_Leib():
    H = haut(); L = [H]; h = hand(); L += [h, sp(h)]; r = np.random.default_rng(5); ba = P('ball_l')
    for i, x in enumerate((-.045, -.015, .016, .046)):
        a = ba + [x * 1.25, -.088 + .012 * abs(i - 1.5), .018]; z = kralle(a, (x * 2, -1, .12), .070, .0125, (0, 0, -.55)); L += [z, sp(z)]
    # ---- Fell: Dichte, Laenge und Strich je nach Gegend
    V, N0 = H.V, H.normalen(); Q = np.c_[np.abs(V[:, 0]), V[:, 1:]]; x, y, z = Q.T; a, b, c = P('upperarm_l'), P('lowerarm_l'), P('hand_l'); ta = ((Q - b) @ (c - b)) / ((c - b) @ (c - b)); arm = x > .235
    nacken = glatt(.02, .10, y) * glatt(1.20, 1.42, z) * glatt(.25, .12, x) + glatt(1.50, 1.58, z) * (x < .14); schul = glatt(1.36, 1.45, z) * (x > .08) * (x < .30); ua = arm * glatt(-.15, .25, ta) * glatt(1.0, .80, ta); ober = arm * (ta < 0) * .55
    wade = glatt(.50, .40, z) * glatt(.07, .14, z) * glatt(-.05, .03, y); huef = glatt(.66, .80, z) * glatt(1.02, .92, z) * (x > .05) * (x < .26) * (~arm); bauch = .0 * x; dichte = np.clip(nacken * 1.5 + schul * .9 + ua * 1.25 + ober + wade * 1.1 + huef * .8 + .10, 0, 1.5) * (z > .09)
    gew = dichte / dichte.sum(); n = 7600; j = r.choice(len(V), n, p=gew); s = np.sign(V[j, 0]); armr = normiert(np.where((ta[j] > 0)[:, None], c - b, b - a)) * np.c_[s, np.ones(n), np.ones(n)]; zg = np.where(arm[j][:, None], armr, np.array([0, .25, -1.])); zg = zg + np.c_[s * .25, .2 * np.ones(n), 0 * s] * (~arm[j])[:, None]
    lang = (.045 + .115 * nacken[j].clip(0, 1) + .055 * ua[j] + .035 * schul[j] + .05 * wade[j] + .03 * huef[j]) * r.uniform(.7, 1.3, n); breit = .0045 + .026 * lang; mae = nacken[j] > .45
    for w, m in ((mae, MAEHNE), (~mae, FELL)): L.append(zotteln(V[j][w] - N0[j][w] * .004, N0[j][w], zg[w], lang[w], breit[w], 3 + m, m))
    # ---- Adern der Krankheit
    for i, w in enumerate([[(.02, -.15, 1.37), (.07, -.16, 1.30), (.12, -.13, 1.24), (.10, -.12, 1.13)], [(.03, -.14, 1.34), (-.05, -.16, 1.28), (-.09, -.14, 1.19), (-.06, -.13, 1.08)], [(.06, -.16, 1.40), (.13, -.12, 1.43), (.19, -.07, 1.42), (.25, -.06, 1.36), (.32, -.05, 1.26)], [(.05, -.14, 1.33), (.14, -.12, 1.34), (.17, -.09, 1.27)], [(-.02, -.15, 1.38), (-.06, -.14, 1.46), (-.04, -.09, 1.56)],
                           [(.34, -.04, 1.20), (.40, -.09, 1.16), (.45, -.15, 1.08), (.49, -.19, 1.03)], [(.33, .05, 1.22), (.40, -.02, 1.17), (.46, -.10, 1.10)], [(-.35, -.04, 1.19), (-.42, -.11, 1.13), (-.47, -.17, 1.06)], [(.14, -.11, .88), (.16, -.12, .74), (.13, -.10, .60), (.15, -.07, .44), (.14, -.05, .25)], [(-.10, -.12, .84), (-.13, -.12, .70), (-.17, -.08, .58)],
                           [(.06, .14, 1.38), (.10, .15, 1.28), (.07, .12, 1.14)], [(-.05, .15, 1.40), (-.12, .15, 1.30), (-.09, .12, 1.16)]]):
        L.append(ader(w, .0052, seed=i)); w = np.array(w); m_ = w[1]
        for q in range(2): L.append(ader([m_, m_ + r.normal(size=3) * .04, m_ + r.normal(size=3) * [.10, .03, .11]], .0032, 24, 20 + i * 3 + q))
    # ---- Reste des Jaegermantels: Schulterumhang links, Ruecken, Schoesse
    L.append(fetzen([(.03, -.10, 1.53), (.16, -.06, 1.53), (.20, .05, 1.53), (.12, .14, 1.55), (-.02, .16, 1.56)], [(.10, -.20, 1.26), (.33, -.08, 1.25), (.36, .10, 1.26), (.20, .24, 1.12), (.0, .24, 1.10)], .014, .050, 1))
    L.append(fetzen([(-.02, .16, 1.55), (-.13, .13, 1.53), (-.18, .04, 1.52)], [(-.02, .24, 1.20), (-.20, .22, 1.24), (-.30, .06, 1.34)], .014, .040, 6, n=34))
    for w, o, u, se in ((1, [(.07, -.12, 1.0), (.16, -.06, 1.0), (.17, .04, 1.0), (.08, .11, 1.0)], [(.14, -.20, .58), (.27, -.06, .54), (.27, .10, .50), (.10, .20, .44)], 2), (-1, [(-.08, .11, 1.0), (-.17, .04, 1.0), (-.165, -.05, 1.0)], [(-.08, .20, .46), (-.27, .10, .56), (-.25, -.08, .66)], 4), (0, [(-.05, -.12, .99), (.05, -.12, .99)], [(-.06, -.18, .66), (.06, -.18, .62)], 5)):
        L.append(fetzen(o, u, .016, .075, se, n=40 if w else 18, k=26))
    # ---- Riemen, Guertel, Schnallen
    for w, br in (([(.17, -.02, 1.49), (.09, -.13, 1.42), (-.03, -.17, 1.27), (-.14, -.10, 1.12), (-.15, .03, 1.06), (-.04, .13, 1.12), (.09, .15, 1.32), (.17, .08, 1.48), (.18, .0, 1.50)], .042), ([(np.sin(w) * .17, -.01 - np.cos(w) * .13, 1.01 - .012 * np.sin(w + .6)) for w in np.linspace(0, 2 * pi, 25)], .050)):
        N, Qb, Nb = band(w, br, .020, LEDER, .007, 90, br == .050); L.append(N)
        for i in np.linspace(5, 84, 11).astype(int): k_ = kugel(.0052, 8, EISEN).schieb(*(Qb[i] + Nb[i] * .005)); k_.C[:, 1] = 1; L.append(k_)
    def schnalle(p, g):
        c, n_ = auf(np.array([p]), .027); c, n_ = c[0], n_[0]; s_ = normiert(np.cross(n_, [0, 0, 1.])); o = np.cross(s_, n_); w = np.linspace(0, 2 * pi, 29)[:-1]; f = lambda v: np.sign(v) * np.abs(v) ** .45; R_ = zug(c + s_ * (f(np.cos(w)) * g)[:, None] + o * (f(np.sin(w)) * g * .85)[:, None], kreis(g * .16, 8), zu_pfad=True, oben=n_, m=EISEN); R_.C[:, 1] = .8; L.append(R_); L.append(rohr([c - s_ * g, c + s_ * g * 1.05], g * .10, 7, EISEN))
    schnalle((.0, -.16, 1.31), .030); schnalle((.0, -.13, 1.01), .036)
    # Mondsichel am Guertel: das Zeichen seiner Zunft
    for v in (1,): L.append(rohr([(.10, -.155, .985), (.105, -.165, .93), (.10, -.170, .885)], .0022, 6, EISEN)); L.append(sichel(.030, .0085, 7).rot('x', 90).schieb(.10, -.172, .852))
    # Armwickel rechts, zerrissen
    for i in range(7):
        q = .30 + .075 * i; m_ = b + (c - b) * q; e = normiert(c - b); u = normiert(np.cross(e, [0, 1, 0])); v = np.cross(e, u); w = np.linspace(0, 2 * pi, 40)[:-1]; W = m_ + u * (np.cos(w) * .07)[:, None] + v * (np.sin(w) * .07)[:, None] + e * (.012 * np.sin(w + i))[:, None]; G, n_ = auf(W, .004 + .0015 * (i % 2)); N = zug(G, [(-.014, -.002), (.014, -.002), (.014, .003), (-.014, .003)], zu_pfad=True, oben=n_, m=LEDER); L.append(sp(N))
    return fertig(L)
def sichel(r, d, k=9, m=EISEN):
    """Mondsichel in der XY-Ebene, offen nach +Y"""
    w = np.linspace(-1.15 * pi, .15 * pi, 44); s = np.sin(np.linspace(0, pi, 44)) ** .7; N = rohr(np.c_[np.cos(w) * r, np.sin(w) * r, 0 * w], d, k, m, oben=(0, 0, 1), skal=s + .06); N.C[:, 1] = .7; return N

# ---------- Kopf (Drehpunkt Halsansatz, wie in gwen.py) ----------
KO = np.array([0., -.005, 1.560]); GELENK = np.array([0, -.005, .085])
def schaedel(P_):
    """Oberkopf: flacher langer Windhundschaedel, Jochbogen, tiefe Augenhoehlen, blosser Nasenruecken"""
    Q = spiegelq(P_); d = vereine(ellipsoid(Q, (0, .022, .130), (.078, .108, .080)), kapsel(Q, (0, .05, .07), (0, .03, .00), .088, .100), .05); d = vereine(d, kapsel(Q, (0, -.05, .135), (0, -.290, .088), .060, .030), .035); d = vereine(d, kapsel(Q, (0, -.06, .168), (0, -.285, .108), .026, .017), .018)
    d = vereine(d, kapsel(Q, (.030, -.06, .105), (.018, -.270, .076), .034, .018), .018); d = vereine(d, kapsel(Q, (.068, .020, .118), (.046, -.105, .108), .024, .018), .020); d = vereine(d, kapsel(Q, (.058, -.040, .176), (.026, -.100, .160), .017, .012), .012)
    d = -vereine(-d, ellipsoid(Q, (.056, -.092, .140), (.020, .027, .015)), .008); d = vereine(d, ellipsoid(Q, (.0, -.300, .104), (.022, .017, .017)), .010); d = -vereine(-d, ellipsoid(Q, (.011, -.316, .104), (.005, .010, .006)), .004)
    for yy in (-.125, -.150, -.175, -.200): d = d + .0045 * np.exp(-((Q[:, 1] - yy - .25 * (Q[:, 2] - .12)) / .0045) ** 2) * glatt(.012, .022, Q[:, 0])
    gaumen = (.072 + .018 * glatt(-.02, .03, Q[:, 1])) - Q[:, 2] - .10 * (Q[:, 1] > .02); return np.where(Q[:, 1] < .02, -vereine(-d, -gaumen * 0 + (Q[:, 2] - .070), .006), d)
def kiefer(P_):
    Q = spiegelq(P_); d = vereine(kapsel(Q, (.050, .0, .080), (.040, -.10, .038), .026, .022), kapsel(Q, (.040, -.10, .038), (.008, -.262, .042), .022, .016), .02); d = vereine(d, kapsel(Q, (0, -.262, .042), (0, -.20, .034), .020, .018), .015); d = vereine(d, kapsel(Q, (0, -.05, .030), (0, -.25, .036), .020, .012), .03); return -vereine(-d, .062 + .030 * glatt(-.06, .0, Q[:, 1]) - Q[:, 2], .006) if False else d
def zahn(p, l, r, unten, schief=(0, 0, 0)):
    t = np.linspace(0, 1, 8); w = np.asarray(p) + (np.array([0, .10, -1. if unten else 1.]) + schief) * l * t[:, None] + np.array([0, .32, 0]) * l * (t ** 2)[:, None]; N = rohr(w, r, 8, KNOCHEN, skal=(1 - t) ** .6 + .03); N.C[:, 1] = .5; N.C[:, 0] = np.r_[np.repeat(np.linspace(.3, 1, 8), 8), .3, 1]; return N
def zaehne(oben):
    L = []; r = np.random.default_rng(3 + oben); z = .074 if oben else .050
    for y, l, d in ((-.296, .020, .0050), (-.278, .046, .0078), (-.246, .020, .0060), (-.222, .024, .0062), (-.196, .028, .0068), (-.168, .026, .0070), (-.140, .022, .0070), (-.112, .016, .0066)):
        y_ = y + (0 if oben else .020); x = np.interp(y_, [-.30, -.27, -.11], [.010, .020, .044]) * (1 if oben else .86); l *= 1 if oben else .85
        for v in (-1, 1):
            if r.uniform() < .07 and l < .03: continue
            L.append(zahn((v * x, y_, z), l * r.uniform(.85, 1.15), d, oben, (v * .14, r.normal() * .08, 0)))
    return L
@teil('head')
def Osric_Kopf():
    S_ = huelle(schaedel, (-.14, -.34, -.11), (.14, .16, .25), 190).mat(HAUT); q = S_.V; kn = glatt(-.10, -.16, q[:, 1]) * glatt(.100, .125, q[:, 2] + .18 * np.abs(q[:, 0])); S_.rauh(.0035, 30, 4, 1, auf=1 - kn * .8); m_ = q[S_.F[:, 0]]; S_.M[(glatt(-.10, -.16, m_[:, 1]) * glatt(.100, .125, m_[:, 2] + .18 * np.abs(m_[:, 0])) + .10 * rausch(m_, 60, 2)) > .5] = KNOCHEN; L = [S_]
    gr = huelle(lambda Q: kapsel(np.c_[Q[:, 0] * .7, Q[:, 1:]], (0, .0, .066), (0, -.255, .070), .030, .014), (-.07, -.29, .02), (.07, .05, .11), 60).mat(MAUL); gr.V[:, 2] = np.minimum(gr.V[:, 2], .074); L += [gr] + zaehne(True)
    for v in (-1, 1):
        c = np.array([v * .051, -.086, .140]); k = kugel(.0125, 16, AUGE).schieb(*c); L.append(k); lid = kugel(.0158, 18, HAUT).skal(1, 1, .8).schieb(*(c + [v * -.002, .004, .003])); lid.F = lid.F[lid.V[lid.F[:, 0]][:, 2] > c[2] + .004]; lid.M = lid.M[:len(lid.F)]; L.append(lid)
        # lange zurueckgelegte Ohren, das linke eingerissen
        t = np.linspace(0, 1, 22); u = np.linspace(-1, 1, 13); T, U = np.meshgrid(t, u, indexing='ij'); mitte = np.array([v * .058, .035, .185]) + np.stack([v * (.035 * T + .020 * T ** 2), .175 * T, .070 * T - .060 * T ** 2], -1); br = .034 * np.sin(np.clip(.25 + T * .78, 0, 1) * pi) ** .8 * (1 - .15 * T); riss_ = (v > 0) * .9 * np.exp(-((T - .62) / .05) ** 2) * (U > .2) + .25 * np.maximum(0, rausch(np.c_[T.ravel() * 9, U.ravel() * 0 + v, T.ravel() * 0], 1, 4)).reshape(T.shape) * (np.abs(U) > .6)
        G = mitte + np.stack([v * .35 * U * br * (1 - riss_), -.10 * U * br, U * br * (1 - riss_)], -1) + np.stack([v * .014 * (1 - U ** 2) * np.sin(T * pi), 0 * T, 0 * T], -1); N = flaeche(G, M=HAUT); I = N.kopie().dreh_um(); I.V = N.V + np.array([v * -.004, 0, 0]); N.C[:, 1] = (np.abs(U) ** 6).ravel(); I.C[:, 0] = .4; L += [N, I]
        # Maulkorb: er hat ihn sich selbst angelegt, als die Krankheit kam. Die vordere Spange ist gebrochen
        for y0, z1, br_ in ((-.120, .0, .011), (-.215, .01, .009)):
            a = np.linspace(-.1, 1, 24); rx, rz = np.interp(y0, [-.215, -.12], [.036, .066]), np.interp(y0, [-.215, -.12], [.046, .058]); w = a * pi * (.60 if y0 > -.2 or v < 0 else .44); Q = np.c_[v * np.sin(w) * rx, y0 - .010 * (1 - np.cos(w)) + 0 * w, np.interp(y0, [-.215, -.12], [.085, .108]) + np.cos(w) * rz]; L.append(zug(Q, [(-br_, -.002), (br_, -.002), (br_, .0025), (-br_, .0025)], oben=np.c_[v * np.sin(w), 0 * w, np.cos(w)], m=EISEN))
        L.append(zug(bogen([(v * .040, -.222, .092), (v * .060, -.16, .098), (v * .074, -.09, .100), (v * .086, .0, .108), (v * .086, .07, .100), (v * .03, .125, .090), (0, .13, .09)], 40), [(-.008, -.002), (.008, -.002), (.008, .002), (-.008, .002)], oben=np.c_[np.full(40, v * 1.), np.linspace(0, 1, 40) ** 3 * 2, np.zeros(40)], m=LEDER))
        for p in ((v * .070, -.118, .105), (v * .039, -.214, .09)): L.append(kugel(.0065, 10, EISEN).schieb(*p))
    N0 = S_.normalen(); r = np.random.default_rng(8); q = S_.V; x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; d_ = (glatt(-.02, .04, y) * glatt(.03, .08, z) * 1.3 + glatt(.07, .03, z) * (y > -.02) + .55 * glatt(-.08, -.03, y) * (x > .045) * (z < .15)) * (N0[:, 2] > -.9); j = r.choice(len(q), 2100, p=d_ / d_.sum()); l = (.055 + .085 * glatt(-.02, .08, y[j])) * r.uniform(.7, 1.3, len(j)); L.append(zotteln(q[j] - N0[j] * .003, N0[j], np.c_[np.sign(q[j, 0]) * .25, np.ones(len(j)), -.45 * np.ones(len(j))], l, .0038 + .027 * l, 12, MAEHNE))
    d2 = glatt(-.02, -.10, y) * glatt(.155, .12, z) * (x > .02) * (1 - kn) * (z > .07); j = r.choice(len(q), 260, p=d2 / d2.sum()); l = .024 * r.uniform(.6, 1.3, len(j)); L.append(zotteln(q[j] - N0[j] * .002, N0[j], np.c_[0 * l, 1 + 0 * l, -.5 + 0 * l], l, .0035 + 0 * l, 13, FELL))
    for v, w in ((1, [(.030, -.110, .175), (.045, -.05, .190), (.055, .02, .19)]), (-1, [(-.056, -.115, .125), (-.060, -.16, .100), (-.045, -.21, .09)]), (1, [(.066, -.075, .115), (.072, -.03, .09), (.08, .03, .07)])):
        w = bogen(w, 22); k_ = [np.argmin(((S_.V - p) ** 2).sum(1)) for p in w]; w = S_.V[k_] + N0[k_] * .001; w[1:-1] = (w[:-2] + 2 * w[1:-1] + w[2:]) / 4; L.append(rohr(w, .0032, 6, GLUT, skal=np.sin(np.linspace(.2, pi - .1, 22)) ** .6, oben=N0[k_]))
    return fertig(L).schieb(*KO)
@teil('head')
def Osric_Kiefer():
    """Unterkiefer mit Zunge, eigenes Teil: dreht sich im Spiel um GELENK"""
    K = huelle(kiefer, (-.10, -.31, -.02), (.10, .05, .13), 120).mat(HAUT); K.rauh(.0028, 34, 3, 5); L = [K] + zaehne(False); t = np.linspace(0, 1, 20); L.append(rohr(np.c_[.006 * np.sin(t * 4), -.03 - .215 * t, .050 + .014 * np.sin(t * 3)], .020, 12, MAUL, skal=np.sqrt(np.maximum(1 - t ** 3, 0)) * (1 - .3 * t) + .03, oben=(0, 0, 1))); L[-1].V[:, 2] = .052 + (L[-1].V[:, 2] - .052) * .45
    N0 = K.normalen(); r = np.random.default_rng(9); q = K.V; d = glatt(.05, .02, q[:, 2]) * glatt(-.27, -.20, q[:, 1]); j = r.choice(len(q), 330, p=d / d.sum()); l = .050 * r.uniform(.5, 1.4, len(j)); L.append(zotteln(q[j], N0[j], np.c_[0 * l, 1 + 0 * l, -.7 + 0 * l], l, .0045 + .03 * l, 14, FELL)); return fertig(L).schieb(*KO)

# ---------- Mondlichtschwert (X Klinge, Y Schneide) ----------
KL, KX, KB = 1.18, .175, .150   # Laenge, Ansatz, Breite
def breite(t):
    """ab der Parierstange breit, kaum merklich tailliert, dann in langem Bogen zur Spitze"""
    return KB / 2 * (1 - .10 * np.sin(np.clip(t / .55, 0, 1) * pi)) * np.where(t > .62, np.sqrt(np.maximum(0, 1 - ((t - .62) / .38) ** 2.1)), 1)
DICKE = lambda t, u: .0105 * (1 - .45 * t) * (1 - np.abs(u) ** 2.6) ** .75
def aufklinge(t, u, v, h=.0):
    """Punkt auf der Klingenflaeche: t Laenge, u -1..1 quer, v Seite"""
    return np.stack([KX + t * KL, u * breite(t), v * (DICKE(t, u) + h)], -1)
def mondklinge():
    n, m = 170, 25; t = np.linspace(0, 1, n); u = np.sin(np.linspace(-1, 1, m) * pi / 2); T, U = np.meshgrid(t, u, indexing='ij'); L = []
    for v in (-1, 1):
        N = flaeche(aufklinge(T, U, v), M=MOND); nz = N.normalen()[:, 2].mean(); N = N.dreh_um() if nz * v < 0 else N; N.C[:, 1] = (np.abs(U) ** 7).ravel(); N.C[:, 0] = 1; L.append(N)
    return L
def gravur():
    """eigenes Muster: die Mondphasen als Kette in der Mitte, dazwischen zwei ineinander geflochtene Ranken, am Rand feine Wellen"""
    L = []; weg = lambda t, u, v, d, k=1.: rohr(aufklinge(np.asarray(t), np.asarray(u), v, .0003), d, 5, GRAVUR, oben=(0, 0, v), skal=1.7 * np.broadcast_to(k, np.shape(t)))
    for v in (-1, 1):
        mond = [.10, .235, .37, .505, .64, .765]; ph = [-.75, -.4, 0, .4, .75, 0]
        for i, (tm, p) in enumerate(zip(mond, ph)):
            r = .030 * (1 - .28 * tm); w = np.linspace(0, 2 * pi, 41); rr = lambda q: (tm + np.cos(w) * r * q / KL, np.sin(w) * r * q / breite(tm)); L.append(weg(*rr(1), v, .0013)); L.append(weg(*rr(1.16), v, .0007))
            a = np.linspace(-pi / 2, pi / 2, 22)
            for q in np.linspace(0, .92, 7): si = np.sign(p) if p else 1; L.append(weg(tm + np.sin(a) * r * .93 / KL, si * np.cos(a) * r * .93 * ((1 - abs(p) * 1.5) * (1 - q) + q) / breite(tm), v, .0009))
        gr = [.015] + mond + [.90]
        for a, b in zip(gr[:-1], gr[1:]):
            r0 = .034 / KL if a > .02 else 0; r1 = .034 / KL if b < .9 else 0; s = np.linspace(0, 1, 60); tt = a + r0 + (b - r1 - a - r0) * s
            for g in range(4): u = np.sin(s * 2 * pi + g * pi / 2) * (.50 - .12 * s * (b > .85)) * (.35 + .65 * np.sin(s * pi) ** .5); L.append(weg(tt, u, v, .0010, .6 + .5 * np.abs(np.cos(s * 2 * pi + g * pi / 2))))
        for se in (-1, 1):
            t = np.linspace(.012, .93, 260); L.append(weg(t, se * (.80 + 0 * t), v, .0011)); L.append(weg(t, se * (.70 + .065 * np.sin(t * 92)), v, .0007)); L.append(weg(t, se * (.70 - .065 * np.sin(t * 92)), v, .0007))
            for tm in np.arange(.045, .86, .0335):  # Voluten zwischen Rand und Mitte
                q = np.linspace(0, 1, 16); k = q * 4.6; ra = .0125 * (1 - .78 * q) * (1 - .3 * tm); L.append(weg(tm + np.cos(k) * ra / KL, se * .52 + np.sin(k) * ra / breite(tm) * se, v, .0007, 1.2 - .7 * q))
    return L
def stange(v):
    """ein Arm der Parierstange: leicht zur Klinge geschwungen, Blattwerk, Mondsichel am Ende"""
    t = np.linspace(0, 1, 34); p = np.c_[.158 + .010 * np.sin(t * pi) + .058 * t ** 2.2, v * (.018 + .150 * t), 0 * t]; L = [zug(p, [(-.016, -.011), (0, -.017), (.016, -.011), (.020, 0), (.016, .011), (0, .017), (-.016, .011), (-.020, 0)], oben=(0, 0, 1), skal=1.05 - .55 * t + .25 * np.exp(-((t - .55) / .05) ** 2), m=EISEN)]
    si = sichel(.021, .0068, 9); si = si if v > 0 else si.rot('z', 180); L.append(si.schieb(p[-1, 0] + .010, p[-1, 1] + v * .020, 0)); L.append(kugel(.0085, 12, EISEN).schieb(*p[18]).skal(1, 1, 1))
    for s in (-1, 1):
        for i, a in enumerate((.10, .28, .46, .66)):  # Blaetter
            q = np.linspace(0, 1, 12); c = np.array([np.interp(a, t, p[:, k]) for k in range(3)]); w = c + np.c_[(.010 + .012 * q) * (1 if i % 2 else -1) * np.sin(q * 2.2), v * .034 * q, s * (.014 * (1 - .4 * a) + .006 * np.sin(q * pi))]; L.append(zug(w, [(-.006, 0), (0, -.0025), (.006, 0), (0, .0025)], oben=(0, 0, s), skal=np.sin(np.clip(q * .95 + .08, 0, 1) * pi) ** .7 + .05, m=EISEN))
    for n in L: n.C[:, 1] = .55
    return L
@teil('weapon_r')
def Osric_Schwert():
    """Breite tuerkis leuchtende Klinge mit Mondphasen und Flechtwerk, dunkle Parierstange, langer verzierter Griff"""
    L = mondklinge() + gravur() + stange(1) + stange(-1)
    for v in (-1, 1):  # Zungen, die die Klinge fassen
        t = np.linspace(0, 1, 20); L.append(zug(np.c_[.150 + .130 * t, 0 * t, v * (.0135 - .0035 * t)], [(-.024, -.004), (.024, -.004), (.014, .004), (-.014, .004)], oben=(0, 0, v), skal=(1 - t) ** .55 + .04, m=EISEN)); L.append(kugel(.0125, 18, MOND).skal(1, 1, .7).schieb(.158, 0, v * .019)); L.append(RV.ring(.0145, .0030, 30, EISEN).schieb(.158, 0, v * .0185))
    dr = lambda prof, x: drehteil(prof, 24, m=EISEN).rot('y', 90).schieb(x, 0, 0); L.append(dr([(.010, -.014), (.024, -.010), (.027, 0), (.024, .010), (.010, .014)], .138)); g = []
    x = np.linspace(-.235, .125, 120); gr = rohr(np.c_[x, 0 * x, 0 * x], .0150, 20, EISEN, oben=(0, 0, 1), skal=1 + .10 * np.sin((x + .235) / .36 * pi) + .05 * np.sin(x * 210)); g.append(gr)
    for v in (-1, 1):
        for p in (0, pi): s = np.linspace(-.225, .118, 150); a = v * s * 42 + p; R_ = .0162 + .0012 * np.sin((s + .235) / .36 * pi); g.append(rohr(np.c_[s, np.cos(a) * R_, np.sin(a) * R_], .0021, 5, EISEN, oben=(1, 0, 0)))
    for x0, r_ in ((-.060, .0205), (-.236, .0215), (.118, .0215)): g.append(dr([(.012, -.010), (r_, -.007), (r_ * 1.10, 0), (r_, .007), (.012, .010)], x0))
    g += [kugel(.0235, 20, EISEN).skal(1.05, 1, 1).schieb(-.262, 0, 0), sichel(.026, .0066, 9).rot('z', 90).schieb(-.283, 0, 0)] + [kugel(.0110, 14, MOND).schieb(-.262, 0, s * .0165) for s in (-1, 1)]
    for n in g: n.C[:, 1] = .5
    return fertig(L + g)
@teil(None)
def Osric_Welle():
    """Mondsichel aus Licht, die sein Hieb loslaesst: liegt flach, Bauch nach +X"""
    return fertig([sichel(1.30, .050, 8, GRAVUR).rot('z', 90).skal(.55, 1, .55), sichel(1.16, .026, 8, MOND).rot('z', 90).skal(.50, 1, .5).schieb(-.10, 0, 0)])
def figur(schwert='ruecken'):
    L = [TEILE['Osric_Leib'](), TEILE['Osric_Kopf'](), TEILE['Osric_Kiefer']()]; s = TEILE['Osric_Schwert']()
    if schwert == 'ruecken': s.rot('y', 90).rot('z', 90); s.rot('y', 32).schieb(*RUECKEN)
    return summe(L + [s])
RUECKEN = (.03, .235, 1.42)
if __name__ == '__main__':
    import bpy, traceback; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in list(TEILE.items()):
        if nur and n not in nur: continue
        try:
            N = f(); U = N.UV
            if ORT[n] and n not in FREI: N = in_knochen(N, ORT[n])
            N.UV = U; o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), N.V.min(0).round(2), N.V.max(0).round(2), flush=True); bpy.data.objects.remove(o)
        except Exception as e: print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-5:], flush=True)
TEILE['Figur'] = figur; TEILE['Figur_Kopf'] = lambda: summe([TEILE['Osric_Kopf'](), TEILE['Osric_Kiefer']()])
