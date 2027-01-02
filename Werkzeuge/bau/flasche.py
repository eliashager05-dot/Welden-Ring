"""Die Glutflasche: geschliffener Bauch mit rotem Inhalt, geschwungene gehaemmerte Goldbaender, grauer Hals, loechriger Korken.
21 cm hoch, Griffmitte im Ursprung. Farbe des Bauchs: R Hoehe (0 unten, 1 oben), G Schliffkante, B Zufall je Schliffflaeche. Vorschau: schau.py flasche"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *
MATS = ('Glut', 'Gold', 'Metall', 'Holz'); GLUT, GOLD, HALS, KORK = range(4)
MITTE = np.array([0, 0, -.046]); RAD = np.array([.060, .060, .053])

def _schnitt(P, K, n, d, nr):
    """Schneidet das ebene Vieleck P mit dem Halbraum n.x<=d. K[i] nennt den Nachbarn an der Kante i -> i+1"""
    a = P @ n - d; A = []; B = []; m = len(P)
    for i in range(m):
        j = (i + 1) % m; p, q = a[i] <= 0, a[j] <= 0
        if p: A.append(P[i]); B.append(K[i])
        if p != q: A.append(P[i] + (P[j] - P[i]) * a[i] / (a[i] - a[j])); B.append(nr if p else K[i])
    return np.array(A).reshape(-1, 3), B
def bauch(n=66, kante=.0007):
    """Geschliffenes Glas: Schnitt von n Halbraeumen an einer Ellipse, jede Flaeche mit eigenen Ecken, dazwischen schmale Fasen"""
    z = np.random.default_rng(11); i = np.arange(n) + .5; t = np.arccos(1 - 2 * i / n); w = i * pi * (1 + 5 ** .5); N = np.c_[np.cos(w) * np.sin(t), np.sin(w) * np.sin(t), np.cos(t)] + z.normal(size=(n, 3)) * .055
    N = N / RAD; N /= np.linalg.norm(N, axis=1, keepdims=True); D = np.linalg.norm(N * RAD, axis=1) * .975; V = []; F = []; C = []; E = {}; X = []
    def dazu(P, g, b):
        if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), P.mean(0)) < 0: P = P[::-1]
        a = len(V); V.extend(P); C.extend([[0, g, b]] * len(P)); F.extend([[a, a + k, a + k + 1, -1] for k in range(1, len(P) - 1)])
    for i in range(n):
        u = np.cross(N[i], [0, 0, 1.] if abs(N[i, 2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); v = np.cross(N[i], u); P = N[i] * D[i] + np.array([u + v, v - u, -u - v, u - v]) * .2; K = [-1] * 4
        for j in np.argsort(-(N @ N[i]))[1:30]: P, K = _schnitt(P, K, N[j], D[j], j)
        R_ = P; c = P.mean(0)  # die Flaeche um die Fase einruecken
        for k, j in enumerate(K): e = P[(k + 1) % len(P)] - P[k]; q = np.cross(e, N[i]); q /= np.linalg.norm(q) + 1e-12; q = q if q @ (P[k] - c) > 0 else -q; R_, _ = _schnitt(R_, [0] * len(R_), q, q @ P[k] - kante, 0)
        if len(R_) < 3: continue
        b = z.random(); dazu(R_, 0, b); X += [(p, R_[np.linalg.norm(R_ - p, axis=1).argmin()], b) for p in P]
        for k, j in enumerate(K): E.setdefault((min(i, j), max(i, j)), []).append((P[k], P[(k + 1) % len(P)], R_, b))
    for x in E.values():  # Fase: die zugewandten Raender beider Nachbarn verbinden
        if len(x) < 2: continue
        L = []
        for p, q, R_, b in x: d = (q - p) / (np.linalg.norm(q - p) + 1e-12); ab = np.linalg.norm(np.cross(R_ - p, d), axis=1); s = np.argsort(ab)[:2]; s = s[np.argsort(R_[s] @ (x[0][1] - x[0][0]))]; L.append(R_[s])
        dazu(np.array([L[0][0], L[0][1], L[1][1], L[1][0]]), 1, (x[0][3] + x[1][3]) / 2)
    for p in {tuple(np.round(x[0], 5)): x[0] for x in X}.values():  # Ecken, an denen drei Flaechen zusammenstossen
        Q = [x for x in X if np.linalg.norm(x[0] - p) < 2e-5]
        if len(Q) == 3 and np.linalg.norm(np.cross(Q[1][1] - Q[0][1], Q[2][1] - Q[0][1])) > 1e-12: dazu(np.array([q[1] for q in Q]), 1, Q[0][2])
    G = Netz(np.array(V), F, np.array(C), GLUT); K = kugel(1, 48, GLUT).skal(*(RAD * .968)); K.C[:, 1] = 1; G = summe([G, K]); G.C[:, 0] = np.clip(G.V[:, 2] / RAD[2] * .5 + .5, 0, 1); return G.schieb(*MITTE)
def hart(p, n, m, fase=()):
    """Drehteil mit harten Kanten: jeder Abschnitt hat eigene Ecken. fase = Nummern der Abschnitte, die als abgegriffene Kante gelten"""
    L = []
    for i in range(len(p) - 1): N = drehteil([p[i], p[i + 1]], n, m=m); N.C[:, 1] = i in fase; L.append(N)
    return summe(L)
def scheibe(r0, r1, z0, z1, m, n=28, f=.0016): return hart([(r0, z0), (r1 - f, z0), (r1, z0 + f), (r1, z1 - f), (r1 - f, z1), (r0, z1)], n, m, (1, 3))
def dellen(N, staerke, f, seed):
    """Hammerschlag: flache Mulden mit Graten dazwischen"""
    z = np.random.default_rng(seed); lo, hi = N.V.min(0), N.V.max(0); P = z.uniform(lo, hi, (int(np.prod((hi - lo) * f)) + 8, 3)); d = np.full(len(N.V), 9.); e = d.copy()
    for p in P: q = np.linalg.norm(N.V - p, axis=1); e = np.where(q < d, d, np.minimum(e, q)); d = np.minimum(d, q)
    g = np.clip((e - d) * f, 0, 1); N.V = N.V - N.normalen() * (g * staerke)[:, None]; N.C[:, 1] = np.clip(N.C[:, 1] + (1 - g) ** 4 * .35, 0, 1); N.C[:, 0] = 1 - .25 * g; return N
def auf_bauch(t, w, ab): return MITTE + np.stack([np.sin(t) * np.cos(w), np.sin(t) * np.sin(w), np.cos(t)], -1) * (RAD + ab)
def band(w0, seed, dreh=2.15):
    """Ein Goldband, das sich vom Kragen schraeg um den Bauch zum Fuss windet"""
    u = np.linspace(0, 1, 90); t = .60 + (pi - .60 - .46) * u; w = w0 + dreh * (u + .10 * np.sin(u * 2 * pi)); p = auf_bauch(t, w, .0026); n = (p - MITTE) / RAD ** 2; n /= np.linalg.norm(n, axis=1, keepdims=True)
    b = .0050 * (1 + .45 * (1 - u) ** 5 + .25 * u ** 6); q = [(-1, -.55), (-1, .25), (-.82, .55), (-.4, .68), (0, .72), (.4, .68), (.82, .55), (1, .25), (1, -.55)]; P = []
    T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(T, n)
    for a, h in q: P.append(p + S * (a * b)[:, None] + n * h * .0036)
    N = richte(flaeche(np.stack(P, 1), zu_v=True, M=GOLD)); N.C[:, 1] = np.tile([.2, .7, .9, .1, 0, .1, .9, .7, .2], len(u)); return dellen(N, .0007, 130, seed)
def reifen(p, seed, n=96):
    """Gehaemmerter Ring aus einem geschlossenen Profil (r, z)"""
    N = drehteil(list(p) + [p[0]], n, m=GOLD); return dellen(richte(N), .0007, 130, seed)
def korken():
    a = np.array([0, 0, .052]); h = .047; z = np.random.default_rng(4); L = []
    for zz, k, v in ((.024, 5, .2), (.036, 5, .85), (.014, 4, .5)): L += [((i + v + z.uniform(-.12, .12)) / k * 2 * pi, zz + z.uniform(-.002, .002), z.uniform(.0034, .0054)) for i in range(k)]
    r = lambda q: .0135 + .0095 * np.clip(q / h, 0, 1)
    O = [np.array([np.cos(w) * r(q) * 1.04, np.sin(w) * r(q) * 1.04, q]) for w, q, _ in L]
    def f(P):
        P = P - a; d = np.hypot(P[:, 0], P[:, 1]); s = np.maximum((d - r(P[:, 2])) * .985, np.abs(P[:, 2] - h / 2) - h / 2); s = np.maximum(s, (d - r(P[:, 2]) + np.abs(P[:, 2] - h / 2) - h / 2 + .0022) * .707)
        for o, (_, _, g) in zip(O, L): s = np.maximum(s, g - np.linalg.norm(P - o, axis=1))
        return s
    N = huelle(f, a - [.024, .024, .003], a + [.024, .024, h + .003], 84).mat(KORK); Q = N.V - a; loch = np.zeros(len(Q))
    for o, (_, _, g) in zip(O, L): loch = np.maximum(loch, 1 - glatt(g * .98, g * 1.12, np.linalg.norm(Q - o, axis=1)))
    N.C[:, 0] = 1 - .9 * loch * (np.hypot(Q[:, 0], Q[:, 1]) < r(Q[:, 2]) - .0004); N.C[:, 1] = glatt(h - .004, h - .001, Q[:, 2]) * .8; return N
def flasche():
    L = [bauch()] + [band(i * 2 * pi / 5, 20 + i) for i in range(5)]
    L.append(reifen([(.026, -.0030), (.0350, -.0075), (.0400, -.0050), (.0395, -.0010), (.0320, .0040), (.026, .0040)], 1)); L.append(reifen([(.016, -.1020), (.0300, -.1020), (.0345, -.0985), (.0335, -.0945), (.0270, -.0900), (.016, -.0930)], 2)); L.append(scheibe(1e-4, .020, -.1005, -.097, GOLD))
    u = np.linspace(0, 1, 14); s = drehteil(np.c_[.0165 + .0060 * (2 * u - 1) ** 2 - .0022 * u, .0125 + u * .0315], 28, m=HALS)
    return summe(L + [scheibe(.012, .0300, .0035, .0135, HALS), s, scheibe(.012, .0245, .0430, .0545, HALS), korken()])
TEILE = {'Flasche': flasche}
