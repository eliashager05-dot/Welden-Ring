"""Bauteile fuer die Stadt hinter der Hohen Mauer: Steinverband, Fenster, Gesimse, Ziegel, Balkone. mauer.py setzt daraus Haeuser, Tuerme, Burg und Dom zusammen.
Jedes Teil entsteht im Raum einer Wand: u laengs, v hoch, d nach aussen (Meter). Eine Abbildung (ebene, rund, schraege) legt ihn auf Wand, Turm oder Dach.
Farbe je Ecke: R Vertiefung (1 = offen), G Kante, B Zufall je Stein oder Ziegel (waehlt im Material den Farbton).
Materialplaetze: STEIN Kalkstein, GOLD Ziegel, METALL Eisen, KNOCHEN dunkles Fensterinneres, HOLZ Eiche, STOFF Banner."""
from netz import *; import architektur as A
from architektur import STEIN, METALL, GOLD, KNOCHEN, STOFF, HOLZ

# ---------- Abbildungen ----------
def ebene(u, v, d): return np.stack([u, d, v], -1)
def rund(rad):
    """Turm: u ist der Winkel (Bogenmass), rad(v) der Halbmesser in der Hoehe v"""
    def f(u, v, d): r = rad(v) + d; return np.stack([r * np.cos(u), r * np.sin(u), v], -1)
    return f
def schraege(h, st):
    """Dachflaeche: Traufe bei v=0 auf Hoehe h, steigt um st (Grad) an und faellt nach +y; y wird vom Aufrufer verschoben"""
    c, s = cos(np.radians(st)), sin(np.radians(st))
    def f(u, v, d): return np.stack([u, -v * c + d * s, h + v * s + d * c], -1)
    return f
def flach(N):
    """Kanten hart: jede Flaeche bekommt eigene Ecken"""
    t = N.F[:, 3] < 0; F = np.where(N.F < 0, 0, N.F); V = N.V[F].reshape(-1, 3); C = N.C[F].reshape(-1, 3); G = np.arange(len(V)).reshape(-1, 4).copy(); G[t, 3] = -1; M = Netz(V, G, C, N.M.copy()); M.UV = N.UV; return M
def _gitter(P, f, C, m):
    """P (n,a,b,3) viele gleiche Gitter auf einmal; f: nach aussen zeigender Vergleichsvektor aus der Abbildung"""
    n, a, b = P.shape[:3]; g = gitter(a, b); F = (g[None] + (np.arange(n) * a * b)[:, None, None]).reshape(-1, 4); N = Netz(P.reshape(-1, 3), F, C.reshape(-1, 3), m); i = len(g) // 2; q = N.V[F[i, :3]]; no = np.cross(q[1] - q[0], q[2] - q[0]); return N.dreh_um() if no @ f < 0 else N

# ---------- Steinverband ----------
def lagen(z0, z1, kurs, r):
    z = [z0]
    while z[-1] < z1 - 1e-6: h = r.uniform(*kurs); z.append(z1 if z1 - z[-1] - h < kurs[0] * .6 else z[-1] + h)
    return np.array(z)
def rasten(L, v): return float(L[np.abs(L - v).argmin()])
def verband(L, u0, u1, lang, r, off=(), ring=False, grenze=None):
    """Steine (u0,u1,v0,v1) zwischen den Lagen L; off: Oeffnungen, deren Hoehen auf Lagen liegen; grenze(v) -> (u0,u1) fuer Giebel"""
    B = []; offen = [(o[0] + k, o[1] + k, o[2], o[3]) for o in off for k in ((-2 * pi, 0, 2 * pi) if ring else (0,))]
    for a, b in zip(L[:-1], L[1:]):
        m = (a + b) / 2; x0, x1 = (u0, u1) if grenze is None else grenze(m)
        if x1 - x0 < .05 * abs(u1 - u0) and grenze is not None: continue
        ver = r.uniform(0, lang[0]) if ring else 0; frei = [(x0 + ver, x1 + ver)]
        for o in offen:
            if o[2] < m < o[3]: frei = [t for p, q in frei for t in ((p, min(q, o[0])), (max(p, o[1]), q)) if t[1] - t[0] > 1e-3]
        for p, q in frei:
            x = p; erst = True
            while x < q - 1e-4: s = r.uniform(*lang) * (r.uniform(.45, .8) if erst else 1); e = x + s; e = q if q - e < lang[0] * .45 else e; B.append((x, e, a, b)); x = e; erst = False
    return np.array(B)
def steine(f, B, r, mass=1., tief=.05, buckel=.02, m=STEIN):
    """Steine mit eigener Fase, Tiefe, ausgebrochenen Ecken; die Fuge liegt tief zurueck. mass: Meter je Einheit u"""
    if not len(B): return None
    n = len(B); w = (B[:, 1] - B[:, 0]); h = B[:, 3] - B[:, 2]; k = 1 / mass
    U = np.stack([0 * w, .028 * k + 0 * w, np.minimum(.085 * k, w * .3), w / 2, w - np.minimum(.085 * k, w * .3), w - .028 * k, w], 1) + B[:, :1]; V = np.stack([0 * h, .026 + 0 * h, np.minimum(.08, h * .3), h - np.minimum(.08, h * .3), h - .026, h], 1) + B[:, 2:3]
    u = np.repeat(U[:, :, None], 6, 2); v = np.repeat(V[:, None], 7, 1); D = np.zeros((7, 6)); D[[0, -1]] = -tief; D[:, [0, -1]] = -tief; d = np.repeat(D[None], n, 0) + 0; in_ = D == 0
    vor = r.uniform(-1, 1.2, n) * buckel; vor += (r.random(n) < .05) * r.uniform(-.05, -.02, n); d[:, in_] += vor[:, None] + r.normal(0, buckel * .35, (n, in_.sum()))
    for a, b in ((1, 1), (1, 4), (5, 1), (5, 4)): br = (r.random(n) < .16) * r.uniform(.02, .05, n); d[:, a, b] -= br; d[:, a + (1 if a == 1 else -1), b] -= br * .5
    C = np.ones((n, 7, 6, 3)); ra = np.zeros((7, 6)); ra[[0, -1]] = 1; ra[:, [0, -1]] = 1; ka = (D == 0) & ((np.arange(7)[:, None] % 4 == 1) | (np.arange(6)[None] % 3 == 1)); C[..., 0] = np.where(ra > 0, .18, np.where(ka, .82, 1)); C[..., 1] = np.where(ka, .55, 0); C[..., 2] = r.random(n)[:, None, None]
    P = f(u, v, d); s = f(u[0, 3, 2], v[0, 3, 2], np.array(1.)) - f(u[0, 3, 2], v[0, 3, 2], np.array(0.)); return _gitter(P, s, C, m)

# ---------- Kisten: viele gefaste Quader auf einmal ----------
def _kiste():
    F = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (1, -1): F.append([(np.eye(3)[a] * s + np.eye(3)[b] * i + np.eye(3)[c] * j, a) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))][::s])
        for s in (1, -1):
            for t in (1, -1): e = [np.eye(3)[b] * s + np.eye(3)[c] * t + np.eye(3)[a] * i for i in (-1, 1)]; q = [(e[0], b), (e[1], b), (e[1], c), (e[0], c)]; F.append(q if s * t > 0 else q[::-1])
    for s in np.stack(np.meshgrid((-1, 1), (-1, 1), (-1, 1), indexing='ij'), -1).reshape(-1, 3): q = [(s.astype(float), a) for a in range(3)]; q = q if s.prod() > 0 else q[::-1]; F.append(q + [q[-1]])
    H_ = lambda f: [p - .1 * (np.ones(3) - np.eye(3)[a]) * np.sign(p) for p, a in f]
    for i, f in enumerate(F):
        q = H_(f)
        if np.cross(q[1] - q[0], q[2] - q[0]) @ np.mean(q, 0) < 0: f = f[::-1]; F[i] = f if not np.allclose(H_(f)[0], H_(f)[1]) else f[1:] + [f[-1]]
    S = np.array([[p for p, _ in f] for f in F]); I = np.array([[[0. if k == a else 1. for k in range(3)] for _, a in f] for f in F]); K = np.array([0.] * 0 + [float(len({a for _, a in f}) > 1) for f in F]); return S.reshape(-1, 3), I.reshape(-1, 3), np.repeat(K, 4)
_KS, _KI, _KK = _kiste()
_E = [q * 4 + i for a in range(3) for q in (a * 6, a * 6 + 1) for i in range(4)]; GROB = [False]  # fuer die Ferne: Quader ohne Fase
def grob(f):
    def g(*a, **k):
        v = GROB[0]; GROB[0] = True
        try: return f(*a, **k)
        finally: GROB[0] = v
    return g
def kisten(f, L, r=None, fase=.02, m=STEIN):
    """L: (u, v, d, lu, lv, ld) Mitte und Masse im Wandraum. Ergebnis mit harten Kanten"""
    L = np.atleast_2d(np.array(L, float)); n = len(L)
    if not L.size: return None
    KS, KI, KK = (_KS[_E], _KI[_E] * 0, _KK[_E] * 0) if GROB[0] else (_KS, _KI, _KK); M = L[:, [0, 2, 1]]; H = L[:, [3, 5, 4]] / 2; fa = np.minimum(fase, H.min(1) * .6)[:, None, None]; P = M[:, None] + KS[None] * (H[:, None] - KI[None] * fa); V = f(P[..., 0], P[..., 2], P[..., 1]).reshape(-1, 3); F = np.arange(len(V)).reshape(-1, 4); dr = np.abs(V[F[:, 2]] - V[F[:, 3]]).max(1) < 1e-9; F = F.copy(); F[dr, 3] = -1
    z = np.random.default_rng(len(L) * 7 + int(abs(L[0, 1]) * 100)) if r is None else r; C = np.stack([np.ones(n * len(KK)), np.tile(KK * .6, n), np.repeat(z.random(n), len(KK))], -1); N = Netz(V, F, C, m); return richte(N)
def brett(p, q, b, d, m=HOLZ, oben=(0, 0, 1), z=.5):
    """Balken von p nach q, Querschnitt b x d"""
    N = zug([p, q], [(-b / 2, -d / 2), (b / 2, -d / 2), (b / 2, d / 2), (-b / 2, d / 2)], oben=oben, m=m); N.C[:, 2] = z; return flach(N)
def gesims(f, u0, u1, v, prof, r, stueck=1.1, mass=1., m=STEIN, teil=1, ring=False):
    """Zierleiste: prof [(d, dv)] von unten nach oben, in Werksteine geteilt"""
    g = (u1 - u0) * mass; k = max(1, int(round(g / stueck))); p = np.array(prof, float); p2 = np.repeat(p, 2, 0)[1:-1]; t = np.linspace(0, 1, teil + 1); fu = .006 / mass; e = np.linspace(u0, u1, k + 1); U = e[:-1, None] + fu + (np.diff(e)[:, None] - 2 * fu) * t; n = len(p2); j = r.uniform(-.006, .008, k)
    u = np.repeat(U[:, :, None], n, 2); d = np.broadcast_to(p2[:, 0], u.shape) + j[:, None, None]; w = np.broadcast_to(p2[:, 1], u.shape) + v; P = f(u, w, d); C = np.ones(u.shape + (3,)); C[..., 2] = r.random(k)[:, None, None]; C[..., 0] = np.where(p2[:, 0] < .02, .45, 1); C[..., 1] = np.where(p2[:, 0] > p[:, 0].max() - .01, .35, 0); L = []
    for i in range(0, n, 2): q = P[:, :, i:i + 2]; a = f(u[0, 0, 0], w[0, 0, i], np.array(0.)); s = np.cross(f(u[0, -1, 0], w[0, 0, i], np.array(0.)) - a, np.array([0, 0, 1.])); s = s * np.sign(s @ (f(u[0, 0, 0], w[0, 0, i], np.array(1.)) - a)); s = s / np.linalg.norm(s) * (p2[i + 1, 1] - p2[i, 1]) + np.array([0, 0, 1.]) * (p2[i, 0] - p2[i + 1, 0]); L.append(_gitter(q, s, C[:, :, i:i + 2], m))
    if k > 1 and not GROB[0]: L.append(gesims(f, u0, u1, v, [(a - .015, b) for a, b in prof], r, 1e9, mass, m, teil * k))  # durchgehender Kern hinter den Stossfugen
    return summe(L)
SIMS = [(-.05, 0), (.05, .0), (.07, .05), (.16, .10), (.18, .12), (.18, .22), (.13, .25), (-.05, .30)]
BAND = [(-.05, 0), (.08, .02), (.10, .05), (.10, .17), (.06, .21), (-.05, .23)]
TRAUF = [(-.05, 0), (.06, 0), (.10, .08), (.14, .10), (.26, .22), (.30, .24), (.30, .36), (.24, .40), (-.05, .42)]
sk = lambda P, a, b=None: [(x * a, y * (b or a)) for x, y in P]

# ---------- Fenster ----------
def fenster(w, h, art, r):
    """Fenster fuer eine Oeffnung w x h (Unterkante Mitte im Ursprung, aussen +y): Werksteinrahmen, tiefe Laibung, dunkles Inneres.
    art: schlitz, spitz, rund, doppel, gitter, laden"""
    L = []; bank = min(.16, h * .1); ra = .13 if art == 'schlitz' else min(.20, w * .2); b = w - 2 * ra; b = min(b, .20) if art == 'schlitz' else b; st = b / 2 * (.9 if art in ('rund', 'gitter') else 1.45 if art != 'schlitz' else 1.2); zk = h - ra * 1.3 - st; B = A.Bogen(0, b, bank, zk, st); n = 6; ri = []
    for q, d in ((0, .0), (ra * .28, .07), (ra * .62, .075), (ra * .72, .02)): ri.append((B.linie(q, n), d))
    o = ri[-1][0].copy(); hw = w / 2
    for i, (x, z) in enumerate(o):
        if z <= zk + 1e-6: o[i] = (np.sign(x) * hw, z)
        else: q = np.array([x, z - zk]); t = min(hw / max(abs(q[0]), 1e-9), (h - zk) / max(q[1], 1e-9)); o[i] = (q[0] * t, zk + q[1] * t)
    for s in (-1, 1): o[np.hypot(o[:, 0] - s * hw, o[:, 1] - h).argmin()] = (s * hw, h)
    ri.append((o, -.03)); P = np.array([np.c_[l[:, 0], np.full(len(l), d), l[:, 1]] for l, d in ri]); N = flaeche(P); q = N.V[N.F[:, :3]]; no = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].sum(); N = N.dreh_um() if no < 0 else N; N = flach(N); N.C[:, 2] = r.random(); N.C[:, 0] = np.where(np.abs(N.V[:, 1] + .03) < 1e-6, .35, 1); N.C[:, 1] = np.where(N.V[:, 1] > .06, .4, 0); L.append(N)
    i_ = ri[0][0]; t = -.42; P = np.array([np.c_[i_[:, 0], np.full(len(i_), d), i_[:, 1]] for d in (0., t)]); N = flaeche(P); q = N.V[N.F[:, :3]]; no = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); c = np.array([0, 0, (bank + h) / 2]); N = N.dreh_um() if ((c - q.mean(1)) * no)[:, [0, 2]].sum() < 0 else N; N.C[:, 0] = np.where(N.V[:, 1] < -.1, .15, .8); L.append(N)
    k = len(i_); V = np.vstack([np.c_[i_[:, 0], np.full(k, t + .01), i_[:, 1]], [0, t + .01, bank]]); F = np.c_[np.arange(k - 1), np.arange(1, k), np.full(k - 1, k)]; N = Netz(V, F, None, KNOCHEN); q = N.V[F]; N = N.dreh_um() if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].sum() < 0 else N; N.C[:, 0] = .3; N.C[:, 2] = r.random(); L.append(N)
    L.append(kisten(ebene, [(0, bank / 2, -.10, w + .10, bank, .62)], r, .025))  # Fensterbank
    if art != 'schlitz': L.append(kisten(ebene, [(0, h - ra * .55, .06, ra * .9, ra * 1.5, .16)], r, .02))  # Schlussstein
    if art == 'doppel': z1 = zk + st * .55; L.append(kisten(ebene, [(0, (bank + z1) / 2, -.16, .11, z1 - bank, .14), (0, bank + (zk - bank) * .62, -.17, b, .09, .10)] + [(0, bank + .08, -.16, .18, .14, .19), (0, zk - .02, -.16, .17, .11, .19)], r, .015))  # Mittelpfosten mit Fuss und Kaempfer
    if art == 'gitter': L.append(kisten(ebene, [(x, (bank + h - ra) / 2, -.07, .032, h - ra - bank, .032) for x in np.linspace(-b / 2, b / 2, 5)[1:-1]] + [(0, z, -.07, b + .05, .035, .04) for z in np.linspace(bank, zk, 5)[1:]], r, .004, METALL))
    if art in ('spitz', 'rund', 'laden'): L.append(kisten(ebene, [(0, (bank + h - ra) / 2, -.34, .05, h - ra - bank, .05), (0, bank + (zk - bank) * .55, -.34, b, .05, .05)], r, .006, HOLZ))  # Kreuzstock
    if art == 'laden':
        for s in (-1, 1):
            g = r.uniform(8, 34) if r.random() < .8 else r.uniform(60, 85); T = [kisten(ebene, [((i + .5) * b / 6, (bank + zk + st * .25) / 2, 0, b / 6 - .012, zk + st * .25 - bank, .035)], r, .006, HOLZ) for i in range(3)] + [kisten(ebene, [(b / 4, z, .03, b / 2 - .03, .07, .025)], r, .005, METALL) for z in (bank + .25, zk - .15)]; T = summe(T).rot('z', g).schieb(b / 2 + .02, .10, 0); L.append(T.spiegel(0) if s < 0 else T)
    return summe(L)
def setz_runde(N, r, w): return N.schieb(0, r, 0).rot('z', np.degrees(w) - 90)

# ---------- Ziegel ----------
def ziegel(f, T, r, mass=1., fehl=.012, dick=.05):
    """T: (u0,u1,v0,v1) je Ziegel. Gewoelbt, unten aufliegend, leicht schief; einige fehlen oder sind angeschlagen. mass: Meter je Einheit u in der Zeile"""
    T = np.array(T); T = T[r.random(len(T)) >= fehl]; n = len(T); w = T[:, 1] - T[:, 0]; h = T[:, 3] - T[:, 2]; mi = (T[:, 0] + T[:, 1]) / 2; x = np.array([-.49, -.28, .28, .49]); hu = r.uniform(0, .022, n); sch = r.normal(0, .05, n); ab = r.normal(0, .016, n) - (r.random(n) < .015) * r.uniform(.05, .14, n)
    u = mi[:, None, None] + w[:, None, None] * x[None, :, None] * np.ones(4); y = np.array([0., 0., .5, 1.]); wo = np.array([-.018, .006, .006, -.018]); v = T[:, 2][:, None, None] + h[:, None, None] * y + ab[:, None, None] + sch[:, None, None] * h[:, None, None] * x[None, :, None] * .5; d = np.array([-.01, dick, dick * .72, .004])[None, None] + wo[None, :, None] + hu[:, None, None] * np.array([1, 1, .6, 0]); v = v + 0; d = np.broadcast_to(d, v.shape) + 0
    for a in (0, 3): br = (r.random(n) < .10) * r.uniform(.04, .13, n); v[:, a, 0] += br; v[:, a, 1] += br
    C = np.ones((n, 4, 4, 3)); C[..., 0] = np.array([.15, .9, 1, .35]); C[..., 1] = np.array([0, .6, 0, 0]); C[..., 2] = r.random(n)[:, None, None]; P = f(u, v, d); s = f(u[0, 1, 2], v[0, 1, 2], np.array(1.)) - f(u[0, 1, 2], v[0, 1, 2], np.array(0.)); return _gitter(P, s, C, GOLD)
def dachseite(l, n, f, r, breit=.34, reihe=.36, aus=()):
    """eine Dachflaeche l x n; aus: Rechtecke (u0,u1,v0,v1) ohne Ziegel"""
    T = []
    for i in range(int(np.ceil(n / reihe))):
        v = i * reihe; o = (i % 2) * breit / 2 + r.uniform(-.02, .02); k = int(l / breit) + 2; u = -l / 2 - breit + o + breit * np.arange(k + 1); a, b = np.maximum(u, -l / 2), np.minimum(u + breit, l / 2); m = b - a > .08
        for p, q in zip(a[m], b[m]):
            if not any(c[0] < (p + q) / 2 < c[1] and c[2] < v + .1 < c[3] for c in aus): T.append((p, q, v, min(v + reihe * 1.3, n + .05)))
    u, v = np.meshgrid(np.linspace(-l / 2, l / 2, 3), np.linspace(0, n, 3), indexing='ij'); P = f(u, v, np.full(u.shape, -.03))[None]; C = np.tile([.12, 0, .9], (1, 3, 3, 1)); s = f(np.array(0.), np.array(0.), np.array(1.)) - f(np.array(0.), np.array(0.), np.array(0.)); return summe([ziegel(f, T, r), _gitter(P, s, C, GOLD)])
def spitzdach(r0, h, z, r, hoch=1.12, reihe=.36, breit=.34, fahne=0):
    """Kegeldach aus einzelnen Ziegeln; r0 Traufhalbmesser. fahne: 0 Knauf, 1 Wetterfahne, 2 Wimpel"""
    sl = np.hypot(r0, h); rad = lambda v: r0 * np.maximum(1 - (v - z) / h, 0) ** hoch + .03; f = rund(rad); k = max(6, int(sl / reihe)); T = []
    for i in range(k):
        t = i / k; R_ = rad(z + t * h); n = max(6, int(2 * pi * R_ / breit)); g = 2 * pi / n; o = (i % 2) * g / 2 + r.uniform(-.03, .03)
        T += [(o + j * g, o + (j + 1) * g, z + t * h, z + min(1., t + 1.3 / k) * h) for j in range(n)]
    L = [ziegel(f, T, r)]; U = drehteil(np.c_[rad(z + np.linspace(0, 1, 12) * h) - .03, z + np.linspace(0, 1, 12) * h], 28, m=GOLD); U.C[:] = [.12, 0, .9]; L.append(U)
    L.append(drehteil([(r0 - .02, z - .06), (r0 + .06, z - .05), (r0 + .06, z + .02), (r0 - .04, z + .05)], 40, m=HOLZ))  # Traufbrett
    s = .03 + r0 * .022; zt = z + h; bl = .5 + r0 * .05; L.append(drehteil([(rad(z + .93 * h) + .03, zt - .07 * h), (.07 + s, zt - .02 * h), (.05 + s, zt + .05), (s * 2.6, zt + .10), (s * 2.9, zt + .18), (s * 1.2, zt + .30), (s, zt + .34), (s * .8, zt + bl), (s * 2.2, zt + bl + .06), (s * 2.2, zt + bl + .16), (s * .6, zt + bl + .24), (.008, zt + bl + .24 + r0 * .42)], 12, m=METALL))  # Bleihaube und Spitze
    zf = zt + bl + .30
    if fahne == 1: q = .28 + r0 * .05; L += [kisten(ebene, [(q * .5, zf, 0, q * 1.4, .05, .02), (q * 1.0, zf + .02, 0, q * .5, q * .55, .02), (-q * .5, zf, 0, q * .3, q * .22, .02), (0, zf - .14, 0, q * .9, .03, .03)], r, .004, METALL), kisten(ebene, [(0, zf - .14, 0, .03, .03, q * .9)], r, .004, METALL)]
    if fahne == 2: L.append(wimpel(.5 + r0 * .22, .36 + r0 * .08, r).schieb(0, 0, zf))
    return summe(L)
def first(l, h, r):
    """Firstziegel laengs x"""
    k = max(1, int(l / .42)); t = np.linspace(-.25, pi + .25, 7); L = []
    for i in range(k): a = -l / 2 + l * i / k; b = a + l / k + .05; q = .15 + r.uniform(0, .012); P = np.stack([np.c_[np.full(7, x), np.cos(t) * y, h + np.sin(t) * y - .03] for x, y in ((a, q), (a + .02, q + .02), (b, q - .01))]); N = flaeche(P, M=GOLD); N = N.dreh_um() if N.normalen()[10, 2] < 0 else N; N.C[:, 2] = r.random(); N.C[:, 1] = np.repeat([.5, .5, 0], 7); L.append(N)
    return summe(L)

# ---------- Stoff, Holz, Eisen ----------
def wimpel(l, h, r):
    u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 4), indexing='ij'); P = np.stack([u * l, .10 * np.sin(u * 6) * u, -v * h * (1 - u * .75) - u * .04], -1); N = flaeche(P, M=STOFF); N.UV = np.stack([u * .25 + .05, v * .2], -1).reshape(-1, 2)[N.F]; N.C[:, 1] = u.ravel() * .25; return N
def banner(b, h, r):
    """haengendes Banner an eiserner Stange vor der Wand, Oberkante im Ursprung"""
    u, v = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 14), indexing='ij'); P = np.stack([(u - .5) * b, .34 + .05 * np.sin(u * 7 + v * 3) * v, -v * h - .16 * v * (1 - np.abs(2 * u - 1)) * b], -1); N = flaeche(P, M=STOFF); N.UV = np.stack([u, v], -1).reshape(-1, 2)[N.F]; N.C[:, 1] = v.ravel() * .25; return summe([N, brett((-b / 2 - .12, .34, .02), (b / 2 + .12, .34, .02), .05, .05, METALL)] + [brett((s * b * .42, 0, .02), (s * b * .42, .36, .02), .04, .04, METALL) for s in (-1, 1)] + [brett((s * b * .42, 0, -.3), (s * b * .42, .32, .0), .03, .03, METALL) for s in (-1, 1)])
def balkon(b, t, r, stein=False):
    """Erker-Balkon: Unterkante der Platte im Ursprung, ragt nach +y. Holz auf Streben oder Stein mit Balustern"""
    L = []; m = STEIN if stein else HOLZ
    if stein:
        L += [kisten(ebene, [(0, .09, t / 2, b, .18, t), (0, .22, t / 2, b + .1, .08, t + .06)], r, .03), kisten(ebene, [(x, -.18, t * .3, .22, .38, t * .6) for x in np.linspace(-b / 2 + .2, b / 2 - .2, max(2, int(b / .9)))] + [(x, -.42, t * .16, .2, .2, t * .3) for x in np.linspace(-b / 2 + .2, b / 2 - .2, max(2, int(b / .9)))], r, .03)]
        pr = [(.055, 0), (.055, .05), (.035, .09), (.06, .22), (.065, .30), (.035, .46), (.035, .52), (.055, .56), (.055, .62)]; bal = drehteil(pr, 8)
        for x in np.linspace(-b / 2 + .2, b / 2 - .2, max(3, int(b / .24))): N = bal.kopie().schieb(x, t - .1, .26); N.C[:, 2] = r.random(); L.append(N)
        for s in (-1, 1): L += [bal.kopie().schieb(s * (b / 2 - .1), y, .26) for y in np.arange(.2, t - .25, .24)]
        L.append(kisten(ebene, [(0, .94, t - .1, b + .06, .12, .2)] + [(s * (b / 2 - .1), .94, t / 2, .2, .12, t) for s in (-1, 1)] + [(s * (b / 2 - .1), .62, t - .1, .2, .74, .2) for s in (-1, 1)], r, .025)); return summe(L)
    L.append(kisten(ebene, [(-b / 2 + (i + .5) * .2, .05, t / 2, .19, .05, t + .05) for i in range(int(b / .2))] + [(0, -.04, t - .1, b, .14, .14)], r, .008, HOLZ))
    for x in np.linspace(-b / 2 + .1, b / 2 - .1, max(2, int(b / 1.3) + 1)): L += [brett((x, 0, -.05), (x, t, -.05), .13, .14), brett((x, .02, -.95), (x, t * .85, -.10), .11, .11, oben=(0, 1, 0)), kisten(ebene, [(x, .55, t - .08, .11, 1.0, .11)], r, .01, HOLZ)]
    L.append(kisten(ebene, [(0, 1.04, t - .08, b + .08, .09, .14), (0, .28, t - .08, b, .07, .07)] + [(x, .64, t - .08, .05, .74, .04) for x in np.linspace(-b / 2 + .15, b / 2 - .15, int(b / .2))] + [(s * (b / 2 - .05), 1.04, t / 2, .1, .09, t) for s in (-1, 1)], r, .008, HOLZ)); return summe(L)
def eckquader(x, y, sx, sy, z0, z1, r):
    """wechselnd lange Werksteine an einer Gebaeudeecke, treten leicht vor"""
    L = []; z = z0; i = 0
    while z < z1 - .05: h = min(r.uniform(.38, .52), z1 - z); a, b = (.78, .46) if i % 2 else (.46, .78); a *= r.uniform(.9, 1.12); b *= r.uniform(.9, 1.12); L.append((x - sx * (a / 2 - .07), z + h / 2, y - sy * (b / 2 - .07), a, h - .014, b)); z += h; i += 1
    return kisten(ebene, L, r, .03)
def konsolen(f, u0, u1, v, r, abst=.55, mass=1., b=.2, h=.34, t=.28, ring=False):
    n = max(2, int(round((u1 - u0) * mass / abst))); u = u0 + (u1 - u0) * (np.arange(n) + .5) / n; k = b / mass; return summe([kisten(f, [(x, v, t / 2 - .03, k, h * .5, t) for x in u], r, .02), kisten(f, [(x, v - h * .45, t * .28, k * .86, h * .5, t * .55) for x in u], r, .02)])
def rosette(x, z, g, r):
    """runde Steinscheibe mit Vierpass oder Stern als Relief"""
    N = drehteil([(.01, .05), (g * .2, .07), (g * .26, .03), (g * .74, .03), (g * .80, .09), (g * .94, .09), (g, .0), (g, -.06)], 20); N.V = N.V[:, [0, 2, 1]]; N = N if N.normalen()[3, 1] > 0 else N.dreh_um(); N.C[:, 2] = r.random(); k = r.choice([4, 5, 6, 8]); return summe([N] + [kisten(ebene, [(0, g * .48, .05, g * .15, g * .42, .05)], r, .012).rot('y', 360 * i / k) for i in range(k)]).schieb(x, 0, z)

# ---------- Turm ----------
def turm(r0, h, dach, seed, zinnen=False, fen=True, kl=True, fahne=None, fein=True):
    """Rundturm mit den Umrissen des alten f_turm: Fuss 1.12, Baender 1.07, Kranz 1.22, Kegel 1.3 mal Halbmesser"""
    r = np.random.default_rng(seed); gross = r0 > 1.3; zb = [0, h * .06, h * .08, h - r0 * .7, h - r0 * .25, h + r0 * .08]; rb = [r0 * 1.12, r0 * 1.12, r0, r0, r0 * 1.22, r0 * 1.22]; rad = lambda v: np.interp(v, zb, rb); f = rund(rad); L = []; z1 = h + r0 * .08; BA = [h * k for k in np.arange(.25, .95, max(.14, 7 / max(h, 8))) if h * k + 1 < h - r0 * .7]
    kurs = (.32, .48) if r0 < 3 else (.45, .62); lang = (.55 / r0, 1.0 / r0) if r0 < 3 else (.8 / r0, 1.45 / r0); La = lagen(0, z1, kurs, r); off = []
    if fen and gross:
        nf = max(3, int(r0 * 1.3)); arten = r.choice(['spitz', 'rund', 'gitter', 'doppel', 'schlitz'], 3); rh = np.arange(.2, .96, max(.10, 6 / max(h, 8)))
        for i, k in enumerate(rh):
            for j in range(nf):
                art = 'schlitz' if i < len(rh) * .35 and r.random() < .6 else str(arten[(i + j * (i % 2)) % 3]); w = .62 if art == 'schlitz' else min(1.25, r0 * .38); hh = min(2.9, r0 * .95) * (.85 if art == 'rund' else 1); a = rasten(La, h * k); b = rasten(La, a + hh); u = 2 * pi * j / nf + np.radians(37 * k) + r.uniform(-.12, .12)
                if b > h - r0 * .72 or b - a < .9 or any(a - .1 < q + .5 and b + .1 > q for q in BA) and not (a := rasten(La, [q for q in BA if a - .1 < q + .5 and b + .1 > q][0] + .75)) * (b := rasten(La, a + hh)): continue
                if b > h - r0 * .72 or b - a < .9 or r.random() < .10: continue
                ha = w / 2 / r0; off.append((u - ha, u + ha, a, b)); L.append(setz_runde(fenster(w, b - a, art, r).schieb(0, 0, a), r0 * cos(ha) + .02, u))
    L.append(steine(f, verband(La, 0, 2 * pi, lang, r, [(o[0] % (2 * pi), o[0] % (2 * pi) + o[1] - o[0], o[2], o[3]) for o in off], True), r, r0, .045, .018 if r0 < 3 else .025)); tl = 2
    G = lambda v, P, st=1.0: gesims(f, 0, 2 * pi, v, P, r, st, r0, teil=max(1, int(st / r0 / .16)))
    for i, q in enumerate(BA):
        L += [G(q + .1, sk(SIMS, min(1.3, .6 + r0 * .12)))]
        if gross and (seed + i) % 2: L.append(konsolen(f, 0, 2 * pi, q + .02, r, .42, r0, .15, .22, .15))
    L.append(G(h * .08, sk(BAND, 1.1)))
    if gross:
        L += [konsolen(f, 0, 2 * pi, h - r0 * .30, r, .52 if r0 < 3 else .8, r0 * 1.15, .2 if r0 < 3 else .32, .5 if r0 < 3 else .8, .24 if r0 < 3 else .4), G(h - r0 * .7 - .1, sk(BAND, 1.2)), G(h - r0 * .22, BAND), G(h - .32, sk(TRAUF, .8))]
        if seed % 3 == 0:  # Lisenen vom Fuss bis unter den Kranz
            n = 6 if r0 < 3 else 8; z = [(a, b) for a, b in zip(La[:-1], La[1:]) if h * .1 < a and b < h - r0 * .72]
            for j in range(n):
                u = 2 * pi * (j + .5) / n + .31
                if any(abs((u - (o[0] + o[1]) / 2 + pi) % (2 * pi) - pi) < (o[1] - o[0]) / 2 + .22 / r0 for o in off): continue
                L.append(kisten(f, [(u, (a + b) / 2, .07, .42 / r0, b - a - .01, .2) for a, b in z], r, .025))
    D = drehteil([(r0 * .95, 0), (r0 * .95, h)], 16); D.C[:] = [.12, 0, .5]; L.append(drehteil([(r0 * 1.2, z1 - .02), (.01, z1)], 20))
    if dach: L.append(spitzdach(r0 * 1.3, r0 * dach, h + .02, r, 1.12, .36 if r0 < 3 else .5, .34 if r0 < 3 else .46, (1 if r.random() < .3 else 2 if r.random() < .3 else 0) if fahne is None else fahne))
    if zinnen or not dach:
        n = 10; a = 2 * pi / n; f2 = rund(lambda v: r0 * 1.12); L += [kisten(f2, [(i * a + .0, h + r0 * .25, 0, r0 * .34 / (r0 * 1.12), r0 * .4, r0 * .24) for i in range(n)], r, .04), kisten(f2, [(i * a, h + r0 * .46, 0, r0 * .40 / (r0 * 1.12), .12, r0 * .32) for i in range(n)], r, .03), kisten(f2, [((i + .5) * a, h + r0 * .10, 0, r0 * .5 / (r0 * 1.12), r0 * .16, r0 * .2) for i in range(n)], r, .03)]
    if kl and r0 > 3:
        for i in range(4): L.append(turm(r0 * .22, r0 * 1.5, 3.2, seed * 5 + i, False, False, False, 0).schieb(cos(i * pi / 2 + .6) * r0 * 1.12, sin(i * pi / 2 + .6) * r0 * 1.12, h - r0 * 1.0)); L.append(drehteil([(.02, -r0 * .55), (r0 * .10, -r0 * .42), (r0 * .24, -r0 * .06), (r0 * .27, 0), (r0 * .27, .15)], 16).schieb(cos(i * pi / 2 + .6) * r0 * 1.12, sin(i * pi / 2 + .6) * r0 * 1.12, h - r0))
    return summe(L)

# ---------- Haus ----------
def haus(seed, l, t, h, d, mit_turm):
    """Steinhaus mit Satteldach laengs x, Umrisse wie bisher. Jede Nummer gibt andere Fenster, Gesimse, Balkone, Strebepfeiler und Wappen"""
    r = np.random.default_rng(seed); L = []; La = lagen(0, h, (.30, .46), r); st = [0] + [rasten(La, h * k) for k in ((.36, .70) if h > 10 else (.44,))]; stil = list(r.permutation(['spitz', 'rund', 'doppel', 'laden', 'gitter'])); pf = bool(seed % 2); ho = bool(r.random() < .6)
    for w_, (lw, ab) in enumerate(((l, t / 2), (t, l / 2), (l, t / 2), (t, l / 2))):
        T = []; off = []; stiege = seed % 3 == 0 and w_ == 0
        if stiege:  # schmale Aussentreppe zu einer Tuer im ersten Stock
            z = st[1]; zo = rasten(La, z + 2.5); off.append((-.75, .75, z, zo)); N = fenster(1.5, zo - z, 'rund', r); N.M[N.M == KNOCHEN] = HOLZ; T.append(N.schieb(0, 0, z)); k = int(z / .24); T.append(kisten(ebene, [(0, z / 2, .62, 2.0, z, 1.26), (0, z - .08, .66, 2.16, .18, 1.38)] + [(1.0 + (i + .5) * .27, (z - (i + 1) * z / (k + 1)) / 2, .6, .29, z - (i + 1) * z / (k + 1), 1.2) for i in range(k) if 1.2 + i * .27 < lw / 2 + 1.5], r, .025)); q = min(k, int((lw / 2 + .3) / .27)); T += [brett((-.9, 1.2, z + .95), (.95, 1.2, z + .95), .08, .08), brett((.95, 1.2, z + .95), (1.0 + q * .27, 1.2, z + .95 - q * z / (k + 1)), .08, .08)] + [brett((x, 1.2, z - .1 - max(0, x - 1) / .27 * z / (k + 1)), (x, 1.2, z + .95 - max(0, x - 1) / .27 * z / (k + 1)), .07, .07, oben=(0, 1, 0)) for x in np.arange(-.9, 1.0 + q * .27, .95)]
        for g, z in enumerate(st):
            n = max(1, int(lw / r.uniform(2.3, 3.2))); art = stil[(g + w_) % 5] if g else str(r.choice(['gitter', 'schlitz', 'rund'])); art = 'laden' if g and r.random() < .3 else art; w = .62 if art == 'schlitz' else r.choice([.95, 1.1, 1.3]) if art != 'doppel' else 1.45; top = st[g + 1] if g + 1 < len(st) else h; a = rasten(La, z + .95); b = rasten(La, min(a + r.uniform(1.6, 2.2), top - .55)); nische = r.random() < .5
            for i in range(n):
                x = -lw / 2 + (i + .5) * lw / n + r.uniform(-.12, .12)
                if abs(x) > lw / 2 - w / 2 - .85 or r.random() < .12 or stiege and (abs(x) < 1.8 or g == 0 and x > 0): continue
                if g == 0 and i == n // 2 and w_ in (0, 2):  # Tuer mit Bogen
                    b_ = rasten(La, 2.9); off.append((x - .85, x + .85, 0, b_)); N = fenster(1.7, b_, 'rund', r); N.M[N.M == KNOCHEN] = HOLZ; T += [N, kisten(ebene, [(x_, 1.3, -.36, .035, .08, .05) for x_ in (-.3, .3)], r, .01, METALL)]; T[-2].schieb(x, 0, 0); T[-1].schieb(x, 0, 0); continue
                off.append((x - w / 2, x + w / 2, a, b)); T.append(fenster(w, b - a, art, r).schieb(x, 0, a))
                if nische and g: T.append(gesims(ebene, x - w / 2 - .14, x + w / 2 + .14, b + .03, sk(SIMS, .62), r, 3))  # Verdachung
                elif g and b + .9 < top and r.random() < .3: T.append(rosette(x, b + .42, .26, r))
            if g: T.append(gesims(ebene, -lw / 2 - .06, lw / 2 + .06, z, sk(SIMS if (seed + g) % 2 else BAND, .9), r))
        T.append(steine(ebene, verband(La, -lw / 2, lw / 2, (.5, 1.05), r, off), r, 1., .05, .022)); T += [gesims(ebene, -lw / 2 - .1, lw / 2 + .1, .55, sk(BAND, 1.2), r), gesims(ebene, -lw / 2 - .28, lw / 2 + .28, h - .42, TRAUF, r), konsolen(ebene, -lw / 2, lw / 2, h - .52, r, .5 if w_ % 2 == 0 else .62, 1., .16, .26, .2)]
        frei = lambda x, b_, z0, z1: not any(o[0] < x + b_ and o[1] > x - b_ and o[2] < z1 and o[3] > z0 for o in off)
        if pf:  # Strebepfeiler mit abgeschraegten Stufen
            for x in np.linspace(-lw / 2 + .8, lw / 2 - .8, max(2, int(lw / 4) + 1)):
                if frei(x, .42, 0, h * .8): T += [kisten(ebene, [(x, (i + .5) * h * .8 / 12, .36 - .018 * i, .72, h * .8 / 12 - .014, .86 - .036 * i) for i in range(12)], r, .035), kisten(ebene, [(x, h * .8 + .08, .2, .86, .16, .66)], r, .04)]
        if w_ in (0, 2) and ho and not stiege:
            x = r.uniform(-lw * .22, lw * .22); z = st[1] + .55; B = balkon(r.uniform(2.4, 3.6), 1.0, r, bool((seed + w_) % 3 == 0)); T.append(B.schieb(x, 0, z))
        if r.random() < .45:
            for x in r.permutation(np.linspace(-lw / 2 + 1, lw / 2 - 1, 9)):
                if frei(x, .55, h - 3.6, h - .8): T.append(banner(.95, 2.3, r).schieb(x, 0, h - 1.0)); break
        L.append(summe(T).schieb(0, ab, 0).rot('z', -90 * w_))
    for sx in (-1, 1):
        for sy in (-1, 1): L.append(eckquader(sx * l / 2, sy * t / 2, sx, sy, 0, h - .45, r))
    # Giebel aus Steinen mit Abdeckplatten, darin Rundfenster oder Ladeluke
    hb = t / 2 + .0; n_ = np.hypot(t / 2 + .6, d); wi = np.degrees(np.arctan2(d, t / 2 + .6)); Lg = lagen(h, h + d, (.30, .46), r); gz = lambda v: (t / 2 + .6) * (1 - (v - h) / d) - .25
    for s in (0, 1):
        a = rasten(Lg, h + d * .16); b = rasten(Lg, a + 1.9); w = 1.15; T = [fenster(w, b - a, 'laden' if (seed + s) % 2 else 'doppel', r).schieb(0, 0, a), steine(ebene, verband(Lg, -hb, hb, (.5, 1.0), r, [(-w / 2, w / 2, a, b)], grenze=lambda v: (-min(hb, max(gz(v), 0)), min(hb, max(gz(v), 0)))), r), rosette(0, h + d * .66, .42, r)]
        R_ = Netz([[-hb - .3, -.12, h], [hb + .3, -.12, h], [0, -.12, h + d - .1]], [[1, 0, 2]]); R_.C[:] = [.15, 0, .5]; T.append(R_)
        k = int(n_ / .8)
        for v in (-1, 1): T.append(kisten(ebene, [(-n_ / 2 + (i + .5) * n_ / k, .0, .0, n_ / k - .012, .17, .52) for i in range(k)], r, .03).rot('y', v * wi).schieb(v * (t / 2 + .6) / 2, .08, h + d / 2 + .10))
        L.append(summe(T).schieb(0, l / 2, 0).rot('z', 90 if s else -90))
    L.append(kisten(ebene, [(sx * (l / 2 + .08), h + d + .22, 0, .42, .42, .5) for sx in (-1, 1)], r, .05))
    # Dach mit Gauben, First und den kleinen Spitzen auf dem First
    sx_, sy_ = l * .3, t * .2; gaube = [(u * l, .30) for u in ((-.24, .12) if seed % 3 == 1 else (-.1,) if seed % 3 == 2 else ())]
    for s in (0, 1):
        f = schraege(h, wi); aus = []
        for u, k in gaube: u = -u if s else u; aus.append((u - .5, u + .5, n_ * k - .1, n_ * k + 1.25))
        K = dachseite(l + .9, n_, f, r, aus=aus).schieb(0, t / 2 + .6, 0); E = [K]
        for u, k in gaube:
            u = -u if s else u; z = h + sin(np.radians(wi)) * n_ * k - .1; y = t / 2 + .6 - cos(np.radians(wi)) * n_ * k; G = [fenster(.9, 1.15, 'laden' if r.random() < .4 else 'rund', r).schieb(0, 0, .05), kisten(ebene, [(v * .55, .62, -.45, .18, 1.25, .9) for v in (-1, 1)], r, .03)]
            for v in (-1, 1): q = dachseite(1.5, .95, schraege(1.1, 42), r, .26, .28).rot('z', -90 * v).schieb(v * .72, -.55, 0); G.append(q)
            G += [Netz([[-.62, -.02, 1.18], [.62, -.02, 1.18], [0, -.02, 1.74]], [[1, 0, 2]]), first(1.5, 1.78, r).rot('z', 90).schieb(0, -.55, 0)]; E.append(summe(G).schieb(u, y, z))
        E = summe(E); L.append(E.rot('z', 180) if s else E)
    L.append(first(l + .9, h + d + .04, r))
    for x in np.arange(-l / 2, l / 2 + .1, 4): L += [kisten(ebene, [(x, h + d + .10, 0, .44, .34, .44), (x, h + d + .30, 0, .56, .10, .56)], r, .03), spitzdach(.455, 1.4, h + d + .34, r, 1.12, .2, .2, 0)]
    # Schornstein
    z0, z1 = h + d * .5 - d / 2 - .8, h + d * .5 + d / 2 + .8; z0 = max(z0, h); Lc = lagen(z0, z1, (.24, .36), r); C_ = [summe([steine(ebene, verband(Lc, -.6, .6, (.34, .62), r), r, 1., .03, .015).schieb(0, .6, 0).rot('z', 90 * i) for i in range(4)]), kisten(ebene, [(0, z1 + .05, 0, 1.46, .14, 1.46), (0, z1 - .35, 0, 1.36, .12, 1.36)], r, .03)] + [drehteil([(.17, z1 + .1), (.14, z1 + .5), (.18, z1 + .52), (.18, z1 + .6), (.11, z1 + .6), (.10, z1 + .2)], 10, m=GOLD).schieb(x, 0, 0) for x in (-.3, .3)]; L.append(summe(C_).schieb(sx_, sy_, 0))
    if mit_turm: L.append(turm(2.2, h + d + 3, 3.4, seed * 11 + 3).schieb(-l / 2, t / 2, 0))
    return summe(L)

def sockel(seed, l, t, h, mit_turm):
    """Gemauerter Unterbau unter einem Haus am Hang, oben buendig bei h; der Fuss verschwindet im Nebel"""
    r = np.random.default_rng(seed); L = []; l, t = l + .5, t + .5; La = lagen(0, h, (.36, .52), r); st = [h - 5.2 * i for i in range(1, int(h / 5.2) + 1)]
    for w_, (lw, ab) in enumerate(((l, t / 2), (t, l / 2), (l, t / 2), (t, l / 2))):
        T = []; off = []; xs = np.linspace(-lw / 2 + .7, lw / 2 - .7, max(3, int(lw / 3.6) + 1))
        for g, z in enumerate(st):
            art = str(r.choice(['schlitz', 'rund', 'gitter', 'spitz'])); w = .62 if art == 'schlitz' else 1.1; a = rasten(La, z + 1.3); b = rasten(La, a + 1.9)
            for x in (xs[:-1] + xs[1:]) / 2:
                if r.random() < .35 or b > h - 1: continue
                off.append((x - w / 2, x + w / 2, a, b)); T.append(fenster(w, b - a, art, r).schieb(x, 0, a))
            T.append(gesims(ebene, -lw / 2 - .06, lw / 2 + .06, z, sk(SIMS if g % 2 else BAND, .9), r))
        T.append(steine(ebene, verband(La, -lw / 2, lw / 2, (.6, 1.2), r, off), r, 1., .05, .025)); T += [gesims(ebene, -lw / 2 - .2, lw / 2 + .2, h - .36, sk(TRAUF, .9), r), konsolen(ebene, -lw / 2, lw / 2, h - .5, r, .6, 1., .18, .3, .22)]
        for x in xs:  # Strebepfeiler, nach oben schmaler
            n = int(h * .86 / .62); T += [kisten(ebene, [(x, (i + .5) * h * .86 / n, .55 - .25 * i / n, .8, h * .86 / n - .014, 1.3 - .5 * i / n) for i in range(n)], r, .035), kisten(ebene, [(x, h * .86 + .1, .25, .94, .2, .8)], r, .04)]
        L.append(summe(T).schieb(0, ab, 0).rot('z', -90 * w_))
    for sx in (-1, 1):
        for sy in (-1, 1): L.append(eckquader(sx * l / 2, sy * t / 2, sx, sy, 0, h - .4, r))
    L.append(kisten(ebene, [(0, h - .1, 0, l + .3, .18, t + .3)], r, .03))
    if mit_turm:  # Fuss des Treppenturms
        R0 = 2.62; f = rund(lambda v: np.full(np.shape(v), R0)); Lt = lagen(0, h, (.34, .5), r); E = [steine(f, verband(Lt, 0, 2 * pi, (.6 / R0, 1.05 / R0), r, [], True), r, R0, .045, .018)] + [gesims(f, 0, 2 * pi, z, sk(SIMS, .9), r, 1., R0, teil=3) for z in st + [h - .36]] + [drehteil([(R0 * .95, 0), (R0 * .95, h - .05), (.01, h - .05)], 20)]; E[-1].C[:] = [.12, 0, .5]; L.append(summe(E).schieb(-l / 2 + .25, t / 2 - .25, 0))
    return summe(L)

# ---------- Grobe Fassung fuer Burg und Dom: gleiche Bauglieder, weniger Ecken, der Steinverband kommt aus der Textur ----------
def ffenster(b, h, r):
    """Fernfenster: vorstehender Rahmen, Laibung, dunkle Flaeche, Bank"""
    w = b / 2; I = np.array([(-w, 0), (-w, h - b * .9), (-w * .55, h - b * .32), (0, h), (w * .55, h - b * .32), (w, h - b * .9), (w, 0)]); c = np.array([0, h * .45]); ra = .16 + b * .12; O = I + np.array([(-ra, 0), (-ra, 0), (-ra * .8, ra * .6), (0, ra * 1.5), (ra * .8, ra * .6), (ra, 0), (ra, 0)])
    k = lambda P, d: np.c_[P[:, 0], np.full(7, d), P[:, 1]]; N = flaeche(np.array([k(O, -.05), k(O, .40), k(I, .40), k(I, .03)])); N = N.dreh_um() if N.normalen()[7 + 3, 1] < 0 else N; N = flach(N); N.C[:, 2] = r.random(); N.C[:, 0] = np.where(N.V[:, 1] < .1, .15, 1); V = k(I, .05); D = Netz(np.vstack([V, [0, .05, 0]]), np.c_[np.arange(6), np.arange(1, 7), np.full(6, 7)], None, KNOCHEN); D = D.dreh_um() if D.normalen()[7, 1] < 0 else D; return summe([N, D, kisten(ebene, [(0, -.1, .2, b + ra * 2.6, .22, .6), (0, h * .5, .12, b * .12, h * .95, .12)], r, .03)])
def fkegel(r0, h, z, r, n, hoch=1.12):
    k = max(4, int(np.hypot(r0, h) / .9)); t = np.linspace(0, 1, k + 1); R_ = r0 * (1 - t) ** hoch + .02; p = []
    for i in range(k): p += [(R_[i] + .10 * min(1, R_[i]), z + t[i] * h), (R_[i + 1] + .005, z + t[i + 1] * h)]
    N = drehteil(p, n, m=GOLD); N = flach(N); j = np.repeat(r.random(len(N.F)), 4); N.C[:, 2] = j; N.C[:, 0] = np.where(np.repeat(np.tile(np.arange(2 * k - 1), n) % 2 == 1, 4), .25, 1); return summe([N, rohr([(0, 0, z + h * .97), (0, 0, z + h + r0 * .46)], r0 * .027 + .03, 5, METALL, skal=[1, .2]), kugel(r0 * .06 + .05, 8, METALL).schieb(0, 0, z + h + r0 * .1)])
@grob
def fturm(r0, h, dach, n, seed, zinnen=False, fen=True, kl=True):
    n = max(n, 12) if r0 > 1.3 else 7
    r = np.random.default_rng(seed); f = rund(lambda v: r0); z = [(r0 * 1.12, 0), (r0 * 1.12, h * .06), (r0, h * .08)]; gross = r0 > 1.1; BA = list(np.arange(.25, .95, max(.14, 7 / max(h, 8))))
    for k in BA: z += [(r0, h * k), (r0 * 1.03, h * k + .05), (r0 * 1.07, h * k + .25), (r0 * 1.07, h * k + .5), (r0 * 1.02, h * k + .6), (r0, h * k + .7)]
    z += [(r0, h - r0 * .7), (r0 * 1.05, h - r0 * .66), (r0 * 1.05, h - r0 * .6), (r0 * 1.17, h - r0 * .30), (r0 * 1.22, h - r0 * .25), (r0 * 1.22, h + r0 * .08), (r0 * .9, h + r0 * .08), (.01, h + r0 * .08)]; N = drehteil(z, n); N.C[:, 2] = r.random(); N.C[:, 0] = np.where(np.abs(np.hypot(N.V[:, 0], N.V[:, 1]) - r0) < .01, .9, 1); L = [N]
    if gross: a = 2 * pi / max(8, int(r0 * 4)); L.append(kisten(rund(lambda v: r0), [(i * a, h - r0 * .5, r0 * .09, a * .45, r0 * .34, r0 * .2) for i in range(max(8, int(r0 * 4)))], r, .05))
    if r0 > 2.4 and seed % 2: m = 8; L.append(kisten(f, [(i * 2 * pi / m + .2, h * .5 - r0 * .3, .10, .7 / r0, h * .82 - r0 * .6, .34) for i in range(m)], r, .06))
    if fen:
        for k in np.arange(.2, .96, max(.10, 6 / max(h, 8))):
            if h * k + min(2.6, r0 * .9) > h - r0 * .7 and gross: continue
            for j in range(max(3, int(r0 * 1.3))): L.append(ffenster(min(.9, r0 * .3), min(2.6, r0 * .9), r).schieb(0, r0 * .985, h * k).rot('z', j * 360 / max(3, int(r0 * 1.3)) + 37 * k))
    if dach: L.append(fkegel(r0 * 1.3, r0 * dach, h, r, n))
    if zinnen or not dach: f2 = rund(lambda v: r0 * 1.12); L.append(kisten(f2, [(i * pi / 5, h + r0 * .25, 0, .3, r0 * .4, r0 * .2) for i in range(10)] + [(i * pi / 5, h + r0 * .46, 0, .36, r0 * .06, r0 * .28) for i in range(10)], r, .04))
    if kl and r0 > 3:
        for i in range(4): L.append(fturm(r0 * .22, r0 * 1.5, 3.2, 8, seed * 3 + i, False, False, False).schieb(cos(i * pi / 2 + .6) * r0 * 1.12, sin(i * pi / 2 + .6) * r0 * 1.12, h - r0))
    return summe(L)
@grob
def fblock(l, t, h, dach, seed, fen=True, streben=True, kl=True):
    r = np.random.default_rng(seed); K = quader(l, t, h, .15, n=2).schieb(0, 0, h / 2); K.C[:, 2] = r.random(); L = [K]; RE = list(np.arange(h * .12, h - 4, 6.5 + r.random() * 2))
    for w_, (lw, ab) in enumerate(((l, t / 2), (t, l / 2), (l, t / 2), (t, l / 2))):
        T = []; lang = w_ % 2 == 0
        for z in (RE if lang else (h * .3, h * .65)):
            n = max(1, int((lw - 2) / 3.0)); hh = 3.6
            if fen: T += [ffenster(1.0, hh, r).schieb(-lw / 2 + 1 + (i + .5) * (lw - 2) / n, 0, z) for i in range(n)]
            T.append(gesims(ebene, -lw / 2 - .25, lw / 2 + .25, z - 1.0, sk(SIMS, 1.9), r, 6))
        T += [gesims(ebene, -lw / 2 - .3, lw / 2 + .3, h - .7, sk(TRAUF, 1.9), r, 6), konsolen(ebene, -lw / 2, lw / 2, h - .95, r, 1.5, 1., .5, .8, .5), gesims(ebene, -lw / 2 - .2, lw / 2 + .2, h * .05, sk(BAND, 2.2), r, 6)]
        if lang:
            if streben:
                n = max(2, int(l / 5.5)); X = [-l / 2 + i * l / n for i in range(n + 1)]; T += [kisten(ebene, [(x, h * .25, .55, 1.0, h * .5, 1.9) for x in X] + [(x, h * .7, .45, .85, h * .44, 1.5) for x in X] + [(x, h * .5, .6, 1.15, .4, 2.1) for x in X], r, .1)] + [fturm(.5, 1.6, 4.4, 8, seed + i, False, False, False).schieb(x, .6, h * .93) for i, x in enumerate(X)]
            T.append(kisten(ebene, [(x, h + .4, .05, 1.1, 1.2, .5) for x in np.arange(-l / 2 + 1, l / 2, 2.2)] + [(x, h + 1.05, .05, 1.25, .16, .66) for x in np.arange(-l / 2 + 1, l / 2, 2.2)], r, .05))
        L.append(summe(T).schieb(0, ab, 0).rot('z', -90 * w_))
    if dach:
        n_ = np.hypot(t / 2 + .6, dach); wi = np.degrees(np.arctan2(dach, t / 2 + .6)); k = max(4, int(n_ / .9)); lz = l + 1; sp = max(3, int(lz / 2.2))
        for s in (0, 1):
            f = schraege(h, wi); u = np.linspace(-lz / 2, lz / 2, sp + 1); P = np.array([[[(u[j], i * n_ / k, .14), (u[j], (i + 1) * n_ / k, .0)], [(u[j + 1], i * n_ / k, .14), (u[j + 1], (i + 1) * n_ / k, .0)]] for i in range(k) for j in range(sp)]); C = np.ones(P.shape[:3] + (3,)); C[..., 2] = r.random(len(P))[:, None, None]; C[:, :, 1, 0] = .3; N = _gitter(f(P[..., 0], P[..., 1], P[..., 2]), f(0., 0., np.array(1.)) - f(0., 0., np.array(0.)), C, GOLD).schieb(0, t / 2 + .6, 0); L.append(N.rot('z', 180) if s else N)
        G = Netz([[-l / 2, -t / 2, h], [-l / 2, t / 2, h], [-l / 2, 0, h + dach], [l / 2, -t / 2, h], [l / 2, t / 2, h], [l / 2, 0, h + dach]], [[0, 2, 1, -1], [3, 4, 5, -1]]); L += [G, brett((-lz / 2, 0, h + dach), (lz / 2, 0, h + dach), .5, .35, GOLD)] + [fturm(.35, .8, 4, 8, seed + i, False, False, False).schieb(x, 0, h + dach - .5) for i, x in enumerate(np.arange(-l / 2, l / 2 + .1, 4))]
    if kl: L += [fturm(min(l, t) * .11, h * 1.08, 3.6, 10, seed * 3 + i, False, True, False).schieb(sx * l / 2, sy * t / 2, 0) for i, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)))]
    return summe(L)

# ---------- Stadtmauer ----------
def ringmauer(seed):
    """60 m Stadtmauer, 4 m dick, 22 m hoch; Steinlagen, Pfeiler, Blendfelder, Pechnasen, Zinnen mit Abdeckung und Schiessscharten"""
    r = np.random.default_rng(seed); L = []; La = lagen(0, 22, (.55, .78), r)
    for s in (0, 1):
        off = []; T = []
        for z in (7., 13.2): a = rasten(La, z); b = rasten(La, z + 2.3); X = np.arange(-27, 28, 5.4) + (1.3 if z > 9 else 0); off += [(x - .45, x + .45, a, b) for x in X]; T += [fenster(.9, b - a, 'schlitz' if z < 9 else 'gitter', r).schieb(x, 0, a) for x in X]
        T += [steine(ebene, verband(La, -30, 30, (.9, 1.7), r, off), r, 1., .07, .035), gesims(ebene, -30, 30, 2.4, sk(BAND, 2.2), r, 1.6), gesims(ebene, -30, 30, 11.2, sk(SIMS, 1.6), r, 1.6), gesims(ebene, -30, 30, 20.9, sk(TRAUF, 1.7), r, 1.6), konsolen(ebene, -30, 30, 20.5, r, 1.1, 1., .42, 1.0, .55)]
        T.append(kisten(ebene, [(x, (i + .5) * 1.45, .55 - .03 * i, 1.5, 1.43, 1.3 - .06 * i) for x in np.arange(-27.6 + 2.7, 28, 10.8) for i in range(12)], r, .06)); Z = [-29 + i * 3 for i in range(20)]; zi = r.choice([1, 1, 1, .72], 20)
        T.append(kisten(ebene, [(x, 22 + .8 * k, -.2, 1.6, 1.6 * k, .8) for x, k in zip(Z, zi)] + [(x, 22.02 + 1.6 * k, -.2, 1.78, .18, 1.0) for x, k in zip(Z, zi)] + [(x + 1.5, 22.3, -.2, 1.45, .6, .7) for x in Z[:-1]], r, .05)); L.append(summe(T).schieb(0, 2, 0).rot('z', 180 * s))
    L.append(kisten(ebene, [(0, 21.95, 0, 60, .1, 3.8)], r)); return summe(L + [turm(4.4, 28 + 4 * i, 2.8 if i != 1 else 0, seed + 20 + i, i == 1).schieb(-24 + 24 * i, 0, 0) for i in range(3)])

def verwittert(N):
    """Farbkanal G traegt ab hier beides: ueber .5 Kantenabrieb, unter .5 Schmutz am Fuss der Mauern und in Schlieren darunter"""
    z = N.V[:, 2] - min(0, max(N.V[:, 2].min(), -1)); fuss = np.exp(-np.maximum(z, 0) / 1.3) * (.75 + .5 * rausch(N.V, .9, 3)); lauf = np.clip(rausch(N.V * [1, 1, .10], 2.1, 7) * 1.6 - .35, 0, 1) * np.clip(.55 + .6 * rausch(N.V, .22, 9), 0, 1); s = np.clip(np.maximum(fuss, lauf * .75), 0, 1); k = np.clip(N.C[:, 1], 0, 1); N.C[:, 1] = np.clip(.5 + .5 * k * (1 - s) - .5 * s, 0, 1); return N
