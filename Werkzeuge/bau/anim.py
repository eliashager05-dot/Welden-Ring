"""Alle Bewegungen. Vorgaben im Raum (vorn, rechts, oben) in cm; IK rechnet daraus Gelenke. Ausgabe: anim.json und Source/WeldenRing/WRAktionen.inc"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import numpy as np, json; from skelett import *; from skelett import _kette; from gelenke import GRENZE, dreh_um
if os.path.exists('D:/WeldenRing_Cache/bau/m2m.json'): D['anims'].update(json.load(open('D:/WeldenRing_Cache/bau/m2m.json')))  # Gehen, Laufen, Sprint aus Mesh2Motion, siehe m2m.py
FPS = 30; KM = __import__('os').environ.get('WR_BEWEGUNGEN') or __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), *['..'] * 5, 'Claude Engines', 'Bewegungen', '')
C = lambda v: np.stack([-np.asarray(v, float)[..., 1], np.asarray(v, float)[..., 0], np.asarray(v, float)[..., 2]], -1)  # (vorn,rechts,oben) -> Unreal-Figurenraum
def dreh(y, p, r): return qm(qm(qa([0, 0, 1], y), qa([-1, 0, 0], p)), qa([0, -1, 0], r))  # Gier rechts+, Neigung vorn+, Seite rechts+
def pchip(t, y, x):
    t = np.asarray(t, float); y = np.asarray(y, float); x = np.clip(np.asarray(x, float), t[0], t[-1])
    if len(t) == 1: return np.repeat(y, len(x), 0)
    h = np.diff(t); d = np.diff(y, axis=0) / h[:, None]; m = np.zeros_like(y)
    for i in range(1, len(t) - 1): w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; g = d[i - 1] * d[i] > 0; m[i] = np.where(g, (w1 + w2) / (w1 / np.where(g, d[i - 1], 1) + w2 / np.where(g, d[i], 1)), 0)
    i = np.clip(np.searchsorted(t, x, 'right') - 1, 0, len(t) - 2); s = ((x - t[i]) / h[i])[:, None]; H = h[i][:, None]; return y[i] * (1 + 2 * s) * (1 - s) ** 2 + m[i] * H * s * (1 - s) ** 2 + y[i + 1] * s * s * (3 - 2 * s) + m[i + 1] * H * s * s * (s - 1)
def rahmen(x, y):
    """Quaternion mit X-Achse x und Y moeglichst nahe y"""
    x = np.asarray(x, float); x = x / np.linalg.norm(x); y = np.asarray(y, float); y = y - (y @ x) * x; y = y / np.linalg.norm(y); return qmat(np.c_[x, y, np.cross(x, y)])
N = lambda n: NR[n]
# ---------- Finger: Faust als lokale Drehung ----------
def _faust(s, staerke=1.):
    g = GR if s == 'r' else GL; h = RW[N('hand_' + s)]; X = qv(h[3:], qv(g[1], [1., 0, 0])); Nn = qv(h[3:], g[2]); L = {}
    W = RW.copy()
    for f, w in (('index', (48, 78, 50)), ('middle', (55, 80, 52)), ('ring', (60, 80, 52)), ('pinky', (64, 78, 48))):
        ges = 0
        F = pos(f + '_02_' + s) - pos(f + '_01_' + s); sg = np.sign(np.cross(X, F) @ Nn)
        for k, a in enumerate(w): ges += a * staerke; i = N(f'{f}_0{k + 1}_{s}'); W[i, 3:] = qm(qa(X * sg, ges), RW[i, 3:])
    F = pos('thumb_03_' + s) - pos('thumb_02_' + s); ax = np.cross(F, Nn * .8 + (pos('ring_01_' + s) - pos('index_01_' + s)) * .12)
    for k, a in enumerate((18, 38, 62)): i = N(f'thumb_0{k + 1}_{s}'); W[i, 3:] = qm(qa(ax, a * staerke), RW[i, 3:])
    for i, n in enumerate(NAMEN):
        if any(n == f'{f}_0{k}_{s}' for f in ('index', 'middle', 'ring', 'pinky', 'thumb') for k in (1, 2, 3)): L[i] = qm(qk(W[ELTERN[i], 3:]), W[i, 3:])
    return L
FAUST = {s: _faust(s) for s in 'lr'}; LOCKER = {s: _faust(s, .35) for s in 'lr'}; KRALLE = {s: _faust(s, .22) for s in 'lr'}
# ---------- IK ----------
def basis(d, n): d = d / np.linalg.norm(d); n = n - (n @ d) * d; n = n / np.linalg.norm(n); return qmat(np.c_[d, n, np.cross(d, n)])
class Glied:
    def __init__(s, a, b, c): s.a, s.b, s.c = N(a), N(b), N(c); A, B_, C_ = (RW[i, :3] for i in (s.a, s.b, s.c)); s.l1, s.l2 = np.linalg.norm(B_ - A), np.linalg.norm(C_ - B_); n = np.cross(B_ - A, C_ - B_); s.n = n / np.linalg.norm(n); s.q1 = qm(qk(basis(B_ - A, s.n)), RW[s.a, 3:]); s.q2 = qm(qk(basis(C_ - B_, s.n)), RW[s.b, 3:]); s.knick = np.cross(s.n, (C_ - A) / np.linalg.norm(C_ - A))
    def loese(s, A, T, pol):
        """pol: Richtung, in die das Mittelgelenk zeigen soll. Gibt Weltdrehung oben/unten und Endpunkt"""
        d = T - A; L = np.linalg.norm(d); m = (s.l1 + s.l2) * .997; 
        if L > m: d = d * m / L; L = m
        L = max(L, abs(s.l1 - s.l2) + 2); u = d / np.linalg.norm(d); p = pol - (pol @ u) * u; p = p / (np.linalg.norm(p) + 1e-9); x = (s.l1 ** 2 - s.l2 ** 2 + L * L) / (2 * L); h = np.sqrt(max(s.l1 ** 2 - x * x, 0)); K = A + u * x + p * h; E = A + u * L; n = np.cross(K - A, E - K); n = n / (np.linalg.norm(n) + 1e-9); return qm(basis(K - A, n), s.q1), qm(basis(E - K, n), s.q2), K, E
ARM = {s: Glied('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s) for s in 'lr'}; BEIN = {s: Glied('thigh_' + s, 'calf_' + s, 'foot_' + s) for s in 'lr'}
KINDER = [[j for j, p in enumerate(ELTERN) if p == i] for i in range(len(NAMEN))]
falte = lambda t: t if abs(t) < 110 else np.sign(t) * (180 - abs(t)) * 110 / 70  # ohne Sprung ueber 180 Grad
WIRBEL = ('spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05'); WANTEIL = np.array([(.05, .20, .16), (.07, .24, .20), (.10, .22, .22), (.38, .19, .22), (.40, .15, .20)])
class Haltung:
    """Weltlage je Knochen, von lokal ausgehend; setzt Teile nacheinander"""
    def __init__(s, L=None): s.griff = GR[1]; s.L = (REF if L is None else L).copy(); s.W = fk(s.L)
    def neu(s): s.W = fk(s.L)
    def welt(s, n, q):
        """setzt die Weltdrehung eines Knochens, Kinder folgen"""
        i = N(n); s.L[i, 3:] = qm(qk(s.W[ELTERN[i], 3:]), q); s.W[i, 3:] = q; k = NACH[i]
        if k: W = {i: s.W[i].tolist()}; _kette(k, W, dict(zip(k, s.L[k].tolist()))); s.W[k] = [W[j] for j in k]
    def p(s, n): return s.W[N(n), :3]
    def q(s, n): return s.W[N(n), 3:]
    def koerper(s, bo, bd, rd, kd=(0, 0, 0), kopf=.8):
        i = N('pelvis'); s.L[i, :3] = REF[i, :3] + C(bo); D = dreh(*bd); s.L[i, 3:] = qm(D, REF[i, 3:]); s.neu(); ges = np.zeros(3); rd = np.array(rd, float)  # Anteile (Drehen, Beugen, Neigen): die Lende beugt und dreht kaum, die Brustwirbel drehen
        for n, w in zip(WIRBEL, WANTEIL): ges = ges + rd * w; s.welt(n, qm(dreh(*(np.array(bd) + ges)), RW[N(n), 3:]))
        ges_ = bd[0] + rd[0]; s.kopf((np.clip(kd[0], ges_ - 66, ges_ + 66), kd[1], kd[2]), kopf)  # weiter dreht kein Hals
    def kopf(s, kd=(0, 0, 0), fest=.8):
        for n, w in (('neck_01', .45), ('neck_02', .7), ('head', 1.)): i = N(n); erb = qm(s.W[ELTERN[i], 3:], REF[i, 3:]); s.welt(n, slerp(erb, qm(dreh(*kd), RW[i, 3:]), fest * w))
    def bein(s, x, pf, yaw=0., nick=0., zeh=0., pol=None):
        """pf: Knoechel (vorn,rechts,oben) absolut im Figurenraum"""
        g = BEIN[x]; v = 1 if x == 'r' else -1; pol = C((np.cos(np.radians(yaw + v * 6)), np.sin(np.radians(yaw + v * 6)), .12)) if pol is None else C(pol); a, b, K, E = g.loese(s.p('thigh_' + x), C(pf), pol); s.welt('thigh_' + x, a); s.welt('calf_' + x, b); s.welt('foot_' + x, qm(dreh(yaw, nick, 0), RW[N('foot_' + x), 3:])); s.welt('ball_' + x, qm(dreh(yaw, nick - zeh, 0), RW[N('ball_' + x), 3:]))
    def hand(s, x, p, q, pol=None, verd=.35, ob=None):
        """Handgelenk nach p (Figurenraum) mit Weltdrehung q. ob: Richtung des Oberarms, falls schon bekannt"""
        v = 1 if x == 'r' else -1; g = ARM[x]; brust = qm(s.q('spine_05'), qk(RW[N('spine_05'), 3:])); pol = qv(brust, C((-.45, .55 * v, -.75))) if pol is None else C(pol)
        c = N('clavicle_' + x); ruhe = qm(s.W[ELTERN[c], 3:], REF[c, 3:]); s.welt('clavicle_' + x, ruhe)
        if ob is None: K = g.loese(s.p('upperarm_' + x), p, pol)[2]; ob = K - s.p('upperarm_' + x)
        # Schulterguertel: ab 30 Grad Hebung geht ein Teil von 3,3 aus ihm; er schiebt beim Greifen vor und zieht beim Ausholen zurueck
        o = qv(qk(brust), ob / np.linalg.norm(ob)); vorn, seit, hoch = o[1], -o[0] * v, o[2]; heb = np.degrees(np.arccos(np.clip(-hoch, -1, 1))); auf = np.clip((heb - 30) / 3.3, 0, 38) * .75; fern = np.linalg.norm(p - s.p('upperarm_' + x)) / (g.l1 + g.l2); vor = np.clip(vorn * 14 - min(seit, 0) * 16 + np.clip((fern - .9) / .12, 0, 1) * 10 * vorn, -14, 26)
        L_ = C((0, v, 0.)); s.welt('clavicle_' + x, qm(qm(brust, qm(qa(np.cross(L_, C((1., 0, 0))), vor), qa(np.cross(L_, C((0, 0, 1.))), auf))), qm(qk(brust), ruhe)))
        a, b, K, E = g.loese(s.p('upperarm_' + x), p, pol); s.welt('upperarm_' + x, a); s.welt('lowerarm_' + x, b)
        # Oberarm: die Drehung um die eigene Achse baut sich von der Schulter zum Ellbogen auf
        i = N('upperarm_' + x); oben = qm(s.W[ELTERN[i], 3:], REF[i, 3:]); d0 = qv(oben, REF[N('lowerarm_' + x), :3]); d1 = K - s.p('upperarm_' + x); d1 = d1 / np.linalg.norm(d1); t = dreh_um(qm(a, qk(qm(qzw(d0, d1), oben))), d1)
        for n, k in (('upperarm_twist_01_', -.66), ('upperarm_twist_02_', -.33)): j = N(n + x); s.welt(n + x, qm(qa(d1, falte(t) * k), qm(a, REF[j, 3:])))
        # Unterarm: Elle bleibt am Ellbogen stehen, die Speiche dreht zum Handgelenk hin immer mehr mit
        i = N('hand_' + x); ohne = qm(b, REF[i, 3:]); ach = (E - K) / np.linalg.norm(E - K); tw = float(dreh_um(qm(q, qk(ohne)), ach)); tw = falte(tw); s.welt('lowerarm_' + x, qm(qa(ach, tw * verd), b)); s.welt('hand_' + x, q); r = tw * (1 - verd)
        for n, k in (('lowerarm_twist_01_', .72), ('lowerarm_twist_02_', .36)): j = N(n + x); s.neu_ab(j, qm(qa(ach, r * k), qm(s.q('lowerarm_' + x), REF[j, 3:])))
        s.finger(x)
    def neu_ab(s, j, q): s.welt(NAMEN[j], q)
    def finger(s, x, F=None):
        for i, q in (F or FAUST)[x].items(): s.L[i, 3:] = q
        s.neu()
    def waffe(s, g, k, sn, zwei=False, pol=None, polL=None, ab=-13.):
        """g Griff relativ zur Brust, k Klingenrichtung, sn Schneide"""
        br = s.p('spine_05'); W = rahmen(C(k), C(sn)); q = qm(W, qk(GR[1])); G = br + C(g); p = G - qv(q, GR[0]); s.hand('r', p, q, pol)
        if zwei: G2, W2 = s.waffenlage(); q2 = qm(W2, qk(GL[1])); s.hand('l', G2 + qv(W2, [ab, 0, 0]) - qv(q2, GL[0]), q2, polL)
    def waffenlage(s): q = s.q('hand_r'); return s.p('hand_r') + qv(q, GR[0]), qm(q, s.griff)
    def schild(s, g, aus, ob, pol=None):
        """Schildgriff relativ zur Brust, Flaechennormale und Oben-Richtung"""
        n = GL[2] / np.linalg.norm(GL[2]); X = qv(GL[1], [1., 0, 0]); a = -n; X = X - (X @ a) * a; lok = rahmen(a, X); w = rahmen(C(aus), C(ob)); q = qm(w, qk(lok)); s.hand('l', s.p('spine_05') + C(g) - qv(q, GL[0]), q, pol)
    def fertig(s, x=(0, 0, 0), waffe=True):
        """traegt Wurzelweg und Waffenlage ein"""
        L = s.L.copy(); G, Q = s.waffenlage(); i = N('interaction'); L[i, :3] = G; L[i, 3:] = Q; i = N('weapon_r'); L[i, :3] = GR[0]; L[i, 3:] = s.griff; return L
# ---------- Standhaltungen ----------
FL0, FR0 = (14., -11., 8.24), (-17., 15., 8.24)
RIT = dict(bo=(0, 0, -5.5), bd=(14, 2, 0), rd=(10, 5, 0), kd=(0, 0, 0), fl=FL0, fr=FR0, flw=(-6, 0, 0), frw=(38, 0, 0), g=(20, 30, -36), k=(.86, -.18, -.22), s=(-.25, 0, -1), sg=(27, -17, -20), sn=(.80, -.60, .02), so=(.12, .05, 1), pr=None)
KOE = dict(bo=(0, 0, -5), bd=(16, 3, 0), rd=(12, 8, 0), kd=(0, 4, 0), fl=(17, -14, 8.24), fr=(-19, 18, 8.24), flw=(-10, 0, 0), frw=(40, 0, 0), g=(27, 16, -34), k=(.62, .30, -.66), s=(-.6, 0, -.7), pr=None)
KAN = ('bo', 'bd', 'rd', 'kd', 'fl', 'fr', 'flw', 'frw', 'g', 'k', 's', 'sg', 'sn', 'so', 'x')
def mat(q): q = np.asarray(q, float); x, y, z, w = np.moveaxis(q, -1, 0); return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)
ein = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def glatt_zeit(X, s, ring=False):
    k = np.arange(-6, 7); w = np.exp(-.5 * (k / s) ** 2); w /= w.sum(); n = len(X); i = np.arange(n)[:, None] + k; i = i % n if ring else np.clip(i, 0, n - 1); return (X[i] * w.reshape((1, -1) + (1,) * (X.ndim - 1))).sum(1)
MITTE = dict(Unterarm=(-4, 74), Hand_beuge=(-12, 46), Hand_seite=(-6, 24), Schulter_dreh=(0, 78), Huefte_beuge=(40, 66), Huefte_dreh=(8, 40), Huefte_seite=(8, 34), Knoechel=(5, 27), Knoechel_dreh=(0, 24), Knie=(65, 66))
def mueh(name, w): m, b = MITTE[name]; z = np.abs(w - m) / b; return np.where(z < 1.15, z ** 4, 1.749 + (z - 1.15) * 14)  # im Bereich fast umsonst, ausserhalb steil
sk_ = lambda a, b: (a * b).sum(-1); atg = lambda a, b: np.degrees(np.arctan2(a, b))
def weg_suchen(ko, S, ring):
    """kuerzester Weg durch alle Bilder: ko (T,m) Aufwand, S (T,m,k) Lage je Zustand"""
    T, m = ko.shape; ko = ko.astype(np.float32); S = S.astype(np.float32)
    B = min(m, 360); wahl = np.argpartition(ko, B - 1, 1)[:, :B] if B < m else np.tile(np.arange(m), (T, 1)); Z_ = np.arange(T)[:, None]; ko = ko[Z_, wahl]; S = S[Z_, wahl]; m = B  # nur die besten Lagen je Bild
    if ring: ko = np.tile(ko, (3, 1)); S = np.tile(S, (3, 1, 1))
    Q2 = (S * S).sum(-1); w = ko[0]; zur = np.zeros((len(ko), m), np.int32); I = np.arange(m)
    for t in range(1, len(ko)): c = (Q2[t][:, None] + Q2[t - 1][None] - 2 * (S[t] @ S[t - 1].T)) + w[None]; zur[t] = c.argmin(1); w = c[I, zur[t]] + ko[t]
    j = int(w.argmin()); weg = [j]
    for t in range(len(ko) - 1, 0, -1): j = zur[t, j]; weg.append(j)
    weg = np.array(weg[::-1]); weg = weg[T:2 * T] if ring else weg; return wahl[np.arange(T), weg]
RUNTER = C((0, 0, -1.))
def aufwand(x, A, Pol, Br, mi, G, W, g0, lage, ro_, ki_, rk, voll, schild=False, gerade=0.):
    """Wie unbequem ist jede Armlage? Alles auf einmal: Bilder x Griff in der Faust x Ellbogenlage"""
    v = 1 if x == 'r' else -1; g = ARM[x]
    q = qm(W[:, None], lage[None]); Z = G[:, None] - qv(q, g0); d = Z - A[:, None]; L = np.linalg.norm(d, axis=-1, keepdims=True); zuweit = np.maximum(L[..., 0] - (g.l1 + g.l2) * .985, 0); u_ = d / L; L = np.clip(L, abs(g.l1 - g.l2) + 9, (g.l1 + g.l2) * .994)
    p = ein(Pol[:, None] - sk_(Pol[:, None], u_)[..., None] * u_); b = np.cross(u_, p); wi = np.radians(np.arange(-90, 91, 15.)); p = p[:, :, None] * np.cos(wi)[:, None] + b[:, :, None] * np.sin(wi)[:, None]; a = (g.l1 ** 2 - g.l2 ** 2 + L * L) / (2 * L); hh = np.sqrt(np.maximum(g.l1 ** 2 - a * a, 0)); eb_ = (u_ * a)[:, :, None] + p * hh[:, :, None]; E = (u_ * L)[:, :, None]
    o = ein(eb_); u = ein(E - eb_); n = ein(np.cross(o, u)); vz = np.sign(np.cross(RUNTER, C((1., 0, 0))) @ C((0, v, 0.))); lat = n * vz; q = q[:, :, None]
    hq = lambda w_: qv(q, qv(qk(RW[N('hand_' + x), 3:]), w_)); X = hq(pos('index_01_' + x) - pos('pinky_01_' + x)); h_ = hq(ein(pos('middle_01_' + x) - pos('hand_' + x))); r = ein(X - sk_(X, u)[..., None] * u); tw = atg(-sk_(r, lat), sk_(r, np.cross(n, u)))
    r = ein(X - sk_(X, h_)[..., None] * h_); pa = qv(q, (GR if x == 'r' else GL)[2]); pa = ein(pa - sk_(pa, h_)[..., None] * h_ - sk_(pa, r)[..., None] * r); be = atg(-sk_(u, pa), sk_(u, h_)); se = np.degrees(np.arcsin(np.clip(-sk_(u, r), -1, 1)))
    ib = qk(Br)[:, None, None]; ob = qv(ib, o); lb = qv(ib, lat); l0 = qv(qzw(np.broadcast_to(RUNTER, ob.shape), ob), C((0, v, 0.))); sd = atg(sk_(np.cross(l0, lb), ob), sk_(l0, lb)) * v; sd_w = np.clip((ob[..., 2] - .55) / .35, 0, 1)  # fast senkrecht nach oben ist diese Drehung nicht mehr eindeutig
    ell = qv(ib, eb_ + (A[:, None, None] - mi[:, None, None])); innen = np.maximum(17 - np.sqrt((ell[..., 0] * .8) ** 2 + ell[..., 1] ** 2), 0) * (ell[..., 2] < 22)  # Ellbogen nicht in den Brustkorb
    rs = np.minimum(np.abs(ro_), 180 - np.abs(ro_)) / rk if voll and x == 'r' else ro_ / rk
    ko = mueh('Unterarm', tw) + mueh('Hand_beuge', be) + mueh('Hand_seite', se) + mueh('Schulter_dreh', sd) * (1 - sd_w) + (np.degrees(wi) / 75) ** 2 + (rs ** 2 + (ki_ / 60) ** 2)[:, None] + (zuweit / 4)[:, :, None] ** 2 + (innen / 4) ** 2
    if gerade: ko = ko + gerade * ((np.maximum(np.abs(be + 6) - 8, 0) / 16) ** 2 + (np.maximum(np.abs(se) - 14, 0) / 12) ** 2)  # im Stehen und Laufen knickt kein Handgelenk
    if schild: vorne = sk_(-u, qv(W, [1., 0, 0])[:, None, None]); ko = ko + (np.maximum(vorne + .14, 0) / .16) ** 2
    return ko, eb_, tw, u_, a
WI = np.radians(np.arange(-90, 91, 15.))
def arm(x, hs, G, W, g0, q0, rollen, rk, pole=None, ring=False, kipp=(0,), schild=False, gerade=0.):
    """Fuehrt die Hand x ueber alle Bilder: Griffmitte G, Rahmen W (T,4). Sucht je Bild Ellbogenlage, Drehung und Schraeglage des Griffs in der Faust so,
    dass Unterarm, Handgelenk und Schulter im menschlichen Bereich bleiben (GRENZE) und nichts springt."""
    v = 1 if x == 'r' else -1; g = ARM[x]; T = len(hs); W = np.asarray(W, float); G = np.asarray(G, float); g0 = np.asarray(g0, float); rk_ = [(float(r), float(k)) for r in rollen for k in kipp]; ro_, ki_ = np.array(rk_).T; lage = np.array([qm(qk(qm(qa([0, 0, 1], k), qa([1, 0, 0], r))), qk(q0)) for r, k in rk_])
    A = []; Pol = []; Br = []; mi = np.array([h.p('spine_03') for h in hs])
    for t, h in enumerate(hs):
        q = qm(W[t], qk(q0)); h.hand(x, G[t] - qv(q, g0), q); A.append(h.p('upperarm_' + x).copy()); br = qm(h.q('spine_05'), qk(RW[N('spine_05'), 3:])); Br.append(br); Pol.append(C(pole[t]) if pole is not None and pole[t] is not None else qv(br, C((-.35, .55 * v, -.80))))
    A = np.array(A); Pol = np.array(Pol); Br = np.array(Br); ko, eb_, tw, u_, a = aufwand(x, A, Pol, Br, mi, G, W, g0, lage, ro_, ki_, rk, len(rollen) > 17, schild, gerade)
    if len(rollen) > 17 and x == 'r': e_ = ((ro_ / 60) ** 2)[None, :, None]; ko[:1] += e_; ko[-1:] += e_; ko = ko + (e_ if ring or T < 3 else 0)
    wi = WI; f_ = lambda y, s_: np.broadcast_to((y * s_)[:, None], tw.shape)[..., None]; rr = np.radians(ro_)
    weg = weg_suchen(ko.reshape(T, -1), np.concatenate([eb_ / 5.2, tw[..., None] / 16, f_(np.cos(rr), 4.6), f_(np.sin(rr), 4.6), f_(ki_, 1 / 12)], -1).reshape(T, -1, 7), ring); ri, wi_ = np.divmod(weg, len(wi)); I = np.arange(T); eb = eb_[I, ri, wi_] - u_[I, ri] * a[I, ri]; ro = np.degrees(np.unwrap(np.radians(ro_[ri]))); ki = ki_[ri]
    if T > 3: eb = glatt_zeit(eb, 1.6, ring); ro = glatt_zeit(ro, 2., ring); ki = glatt_zeit(ki, 2., ring)
    iC = lambda v_: np.array([v_[1], -v_[0], v_[2]])
    for t, h in enumerate(hs):
        gr = qm(q0, qm(qa([0, 0, 1], ki[t]), qa([1, 0, 0], ro[t]))); q = qm(W[t], qk(gr)); h.hand(x, G[t] - qv(q, g0), q, iC(eb[t]), ob=eb_[t, ri[t], wi_[t]])
        if x == 'r': h.griff = gr
def beine(hs, ps, ring=False):
    """Beine: der Fuss steht auf dem Ballen fest. Ferse, Fussdrehung und Knie weichen aus, bevor Huefte oder Sprunggelenk ueber ihren Bereich muessten"""
    T = len(hs); st = np.array([(h, y, k) for h in range(0, 61, 10) for y in range(-45, 31, 15) for k in (-40, -20, 0, 20, 40)], float)
    for x in 'lr':
        v = 1 if x == 'r' else -1; g = BEIN[x]; pf = np.array([C(p['f' + x]) for p in ps]); fw = np.array([p['f' + x + 'w'] for p in ps], float); A = np.array([h.p('thigh_' + x) for h in hs]); Be = np.array([qm(h.q('pelvis'), qk(RW[N('pelvis'), 3:])) for h in hs]); bo = pos('ball_' + x) - pos('foot_' + x); DR = lambda y, n_: qm(qa([0, 0, 1.], y), qa([-1., 0, 0], n_))
        D0 = DR(fw[:, 0], fw[:, 1]); ball = pf + qv(D0, bo); y = fw[:, :1] + st[:, 1] * v; D_ = DR(y, fw[:, 1:2] + st[:, 0]); Z = ball[:, None] - qv(D_, bo); d = Z - A[:, None]; L = np.linalg.norm(d, axis=-1, keepdims=True); m = (g.l1 + g.l2) * .994; weit = np.maximum(L[..., 0] - m, 0); u_ = d / L; L = np.clip(L, abs(g.l1 - g.l2) + 2, m); po = np.radians(y + v * 6 + st[:, 2] * v); P_ = C(np.stack([np.cos(po), np.sin(po), np.full_like(po, .12)], -1)); p = ein(P_ - sk_(P_, u_)[..., None] * u_)
        a = (g.l1 ** 2 - g.l2 ** 2 + L * L) / (2 * L); K = u_ * a + p * np.sqrt(np.maximum(g.l1 ** 2 - a * a, 0)); o = ein(K); u = ein(u_ * L - K); n = ein(np.cross(o, u)); n0 = np.cross(pos('calf_' + x) - pos('thigh_' + x), pos('foot_' + x) - pos('calf_' + x)); kn = n * np.sign(n0 @ C((0, 1., 0))); ib = qk(Be)[:, None]; ob = qv(ib, o)
        hb = atg(sk_(ob, C((1., 0, 0))), -ob[..., 2]); hs_ = np.degrees(np.arcsin(np.clip(sk_(ob, C((0, v, 0.))), -1, 1))); l0 = qv(qzw(np.broadcast_to(RUNTER, ob.shape), ob), C((0, 1., 0))); lb = qv(ib, kn); hd = -v * atg(sk_(np.cross(l0, lb), ob), sk_(l0, lb)); knie = atg(np.linalg.norm(np.cross(o, u), axis=-1), sk_(o, u)); vo = qv(D_, C((1., 0, 0))); kb = np.degrees(np.arcsin(np.clip(-sk_(vo, u), -1, 1)))
        la = ein(kn - sk_(kn, u)[..., None] * u); fr = qv(D_, C((0, 1., 0))); fr = ein(fr - sk_(fr, u)[..., None] * u); kd = -v * atg(sk_(np.cross(la, fr), u), sk_(la, fr)); kd_w = np.clip(1.6 - np.abs(kb) / 45, .15, 1)
        ko = mueh('Huefte_beuge', hb) + mueh('Huefte_dreh', hd) + mueh('Huefte_seite', hs_) + mueh('Knoechel', kb) + mueh('Knoechel_dreh', kd) * kd_w + mueh('Knie', knie) * .5 + (st[:, 0] / 38) ** 2 + (st[:, 1] / 28) ** 2 + (st[:, 2] / 35) ** 2 + (weit / 2) ** 2
        w = weg_suchen(ko, np.broadcast_to(np.stack([st[:, 0] / 14, st[:, 1] / 14, st[:, 2] / 20], -1), (T, len(st), 3)), ring); s_ = st[w]
        if T > 3: s_ = glatt_zeit(s_, 1.8, ring)
        for t, h in enumerate(hs): h_, dy, k = s_[t]; y = fw[t, 0] + dy * v; q = DR(y, fw[t, 1] + h_); f = ball[t] - qv(q, bo); po = np.radians(y + v * 6 + k * v); h.bein(x, (f[1], -f[0], f[2]), y, fw[t, 1] + h_, fw[t, 2] + h_, (np.cos(po), np.sin(po), .12))
_n = GL[2] / np.linalg.norm(GL[2]); _x = qv(GL[1], [1., 0, 0]); SCHILDQ = rahmen(-_n, _x + (_x @ _n) * -_n)
def am_rumpf(h, p):
    """Vorgaben im Raum des Brustkorbs (p['fest']) in den Figurenraum drehen: ein geschultertes Schwert folgt der Schulter"""
    b = qm(h.q('spine_05'), qk(RW[N('spine_05'), 3:])); iC = lambda v_: np.array([v_[1], -v_[0], v_[2]]); p = dict(p, **{c: iC(qv(b, C(p[c]))) for c in 'gks'}); p.pop('fest'); return p
def haengt(h, p):
    """linker Arm haengt frei, Handgelenk gerade, Finger locker"""
    A_ = h.p('spine_05') + C(p.get('hl', (3, -27, -47)))
    for _ in range(3): b = ARM['l'].loese(h.p('upperarm_l'), A_, qv(qm(h.q('spine_05'), qk(RW[N('spine_05'), 3:])), C((-.75, -.55, -.3))))[1]; h.hand('l', A_, qm(b, REF[N('hand_l'), 3:]), (-.75, -.55, -.3))
    h.finger('l', LOCKER)
def arme(hs, ps, zwei, ring=False, links=None, gerade=0.):
    """links: None haelt den Schild (oder den Griff bei zwei), 'haengt' laesst den Arm haengen, 'frei' laesst ihn, wie er ist"""
    if ps[0].get('fest'): ps = [am_rumpf(h, p) for h, p in zip(hs, ps)]
    br = [h.p('spine_05').copy() for h in hs]; w = arm('r', hs, [b + C(p['g']) for b, p in zip(br, ps)], np.array([rahmen(C(p['k']), C(p['s'])) for p in ps]), GR[0], GR[1], np.arange(-160, 181, 20), 60, [p.get('pr') for p in ps], ring, (0, 12, 24, 36, 48), False, gerade)
    if links: [haengt(h, p) if links == 'haengt' else h.finger('l', LOCKER) for h, p in zip(hs, ps)]
    elif zwei: L = [h.waffenlage() for h in hs]; W = np.array([l[1] for l in L]); arm('l', hs, [l[0] + qv(l[1], [p.get('ab', -13.), 0, 0]) for l, p in zip(L, ps)], W, GL[0], GL[1], np.arange(-180, 161, 20), 160, [p.get('pl') for p in ps], ring, (-15, 0, 15, 30, 45), False, gerade)
    elif ps[0].get('dolch'): arm('l', hs, [b + C(p['sg']) for b, p in zip(br, ps)], np.array([rahmen(C(p['so']), C(p['sn'])) for p in ps]), GL[0], GL[1], np.arange(-180, 161, 20), 160, None, ring, (-15, 0, 15, 30, 45), False, gerade)  # zweite Klinge links, frei um ihre Achse drehbar
    else: arm('l', hs, [b + C(p['sg']) for b, p in zip(br, ps)], np.array([rahmen(C(p['sn']), C(p['so'])) for p in ps]), GL[0], SCHILDQ, np.arange(-30, 31, 10), 22, None, ring, (0,), True)
    if ps[0].get('kralle'):  # offene Klauen statt Faust
        for h in hs: h.finger('r', KRALLE); h.finger('l', KRALLE)
    return hs
def setze_rumpf(ps, atem=None, ring=False):
    hs = []; kipp = np.zeros(len(ps))
    for i, p in enumerate(ps):  # im weiten Ausfallschritt kippt das Becken nach vorn und die Lende holt es zurueck
        H = np.array(REF[N('pelvis'), :3]) + C(p['bo']); H = np.array([H[1], -H[0], H[2]]) ; gi = np.radians(p['bd'][0]); 
        for x in 'lr': d = np.array(p['f' + x], float) - H; hint = -(d[0] * np.cos(gi) + d[1] * np.sin(gi)); w = np.degrees(np.arctan2(hint, max(-d[2], 5))) + p['bd'][1]*-1; kipp[i] = max(kipp[i], np.clip((w - 14) * .7, 0, 18))
    if len(ps) > 3: kipp = glatt_zeit(kipp, 2., ring)
    for i, p in enumerate(ps):
        at = 0. if atem is None else atem[i]; h = Haltung(); bd = np.array(p['bd'], float) + [0, kipp[i], 0]; rd = np.array(p['rd'], float) + [0, -at * 1.6 - kipp[i], 0]; h.koerper(np.array(p['bo'], float) + [0, 0, at * .5], bd, rd, p['kd']); hs.append(h)
    return hs
def setze_alle(ps, zwei, atem=None, ring=False, links=None, gerade=0.):
    hs = setze_rumpf(ps, atem, ring); beine(hs, ps, ring); return arme(hs, ps, zwei, ring, links, gerade)
def setze(p, zwei, atem=0.): return setze_alle([p], zwei, [atem])[0]
ROL_R = [(float(r_), float(k_)) for r_ in range(-160, 181, 20) for k_ in (0, 12, 24, 36, 48)]; ROL_L = [(float(r_), float(k_)) for r_ in range(-180, 161, 20) for k_ in (-15, 0, 15, 30, 45)]
def locker(p, zwei, streng=False):
    """Rueckt Griff und Klinge einer Schluesselhaltung so wenig wie moeglich, bis die Arme sie bequem erreichen. streng: im Treffer kaum"""
    h = setze_rumpf([dict(p)])[0]; br = h.p('spine_05').copy(); mi = h.p('spine_03')[None]; brq = qm(h.q('spine_05'), qk(RW[N('spine_05'), 3:])); Kl = 118 if zwei else 88; z = np.random.default_rng(7); W0 = rahmen(C(p['k']), C(p['s'])); g = np.array(p['g'], float); dq = np.array([0, 0, 0, 1.]); wg, ww = (4., 8.) if streng else (9., 20.); best = None; weite = 1.
    unten0 = min(br[2] + g[2] + Kl * qv(W0, [1., 0, 0])[2], 4.)
    for runde in range(5):
        n = 40; dg = z.normal(0, 7 * weite, (n, 3)) * (.5 if streng else 1); dw = z.normal(0, 16 * weite, (n, 3)) * (.5 if streng else 1); dg[0] = 0; dw[0] = 0; GG = g + dg; w_ = np.linalg.norm(dw, axis=1); QQ = np.array([qm(qa(a_, l_) if l_ > 1e-6 else np.array([0, 0, 0, 1.]), dq) for a_, l_ in zip(dw, w_)]); W = qm(QQ, W0); G = br + C(GG); ges = ((GG - np.array(p['g'], float)) ** 2).sum(1) / wg ** 2 + (np.degrees(2 * np.arccos(np.clip(np.abs(QQ[:, 3]), 0, 1))) / ww) ** 2; X = qv(W, [1., 0, 0]); ges = ges + (np.maximum(unten0 - (G[:, 2] + Kl * X[:, 2]), 0) / 3) ** 2
        for x in 'rl' if zwei else 'r':
            v = 1 if x == 'r' else -1; q0 = (GR if x == 'r' else GL); A = np.repeat(h.p('upperarm_' + x)[None], n, 0); pl = p.get('pr' if x == 'r' else 'pl'); Pol = np.repeat((C(pl) if pl is not None else qv(brq, C((-.35, .55 * v, -.80))))[None], n, 0); rk_ = ROL_R if x == 'r' else ROL_L; ro_, ki_ = np.array(rk_).T
            ko = aufwand(x, A, Pol, np.repeat(brq[None], n, 0), np.repeat(mi, n, 0), G if x == 'r' else G + X * p.get('ab', -13.), W, np.asarray(q0[0]), LAGE[x], ro_, ki_, 60 if x == 'r' else 160, True)[0]; ges = ges + ko.reshape(n, -1).min(1)
        i = int(ges.argmin()); g = GG[i]; dq = QQ[i]; weite *= .6
    W = qm(dq, W0); a, b = qv(W, [1., 0, 0]), qv(W, [0, 1., 0]); iC = lambda v_: np.array([v_[1], -v_[0], v_[2]]); return dict(p, g=g, k=iC(a), s=iC(b)), float(ges[i])
LAGE = {x: np.array([qm(qk(qm(qa([0, 0, 1], k), qa([1, 0, 0], r))), qk(q0)) for r, k in l]) for x, l, q0 in (('r', ROL_R, GR[1]), ('l', ROL_L, GL[1]))}
class Auftrag:
    """Bewegung, die erst am Ende auf mehreren Kernen gerechnet wird"""
    def __init__(s, f, *a): s.f, s.a = f, a
    def rechne(s): return s.f(*s.a)
def _rechne(x): return x[0], x[1].rechne()
def folge(*a, treffer=()): return Auftrag(folge_, *a)
folge0 = folge
def rueckwaerts(A): return A.rechne()[::-1].copy()
def folge_(dauer, keys, zwei, basis_, frei=None):
    """keys: Liste (t, dict). Jeder Kanal hat eigene Stuetzstellen; Anfang und Ende = Standhaltung, falls nicht anders gesagt. Fuesse und x gelten im Raum des Startpunkts"""
    n = int(round(dauer * FPS)) + 1; T = np.linspace(0, dauer, n); K = {}
    basis_ = dict(basis_, x=(0, 0, 0))
    for c in KAN:
        if c not in basis_: continue
        st = [(t, k[c]) for t, k in keys if c in k]; 
        if not st or st[0][0] > 1e-6: st = [(0., basis_[c])] + st
        if st[-1][0] < dauer - 1e-6 and not any(k.get('halt') for _, k in keys):
            e = np.array(basis_[c], float); xe = np.array([k['x'] for _, k in keys if 'x' in k][-1:] or [(0, 0, 0)], float)[0]
            if c in ('fl', 'fr'): e = e + xe
            if c == 'x': e = xe
            st.append((dauer, e))
        t = [a for a, _ in st]; y = np.array([v for _, v in st], float)
        if c in ('k', 's', 'sn', 'so'): y = y / np.linalg.norm(y, axis=1, keepdims=True)
        K[c] = (t, y)
    # Schluesselhaltungen der Waffe in den bequemen Bereich ruecken
    def bei(c, t):
        y = pchip(*K[c], [t])[0]; return y / np.linalg.norm(y) if c in ('k', 's') else y
    tt = sorted({round(float(t), 4) for c in ('g', 'k', 's') for t in K[c][0]}); neu_ = []
    for t in tt:
        p = {c: bei(c, t) for c in K if c not in ('sn', 'so')}; gleich = all(np.allclose(p[c], np.array(basis_[c], float) / (np.linalg.norm(basis_[c]) if c in ('k', 's') else 1), atol=1e-3) for c in ('g', 'k', 's', 'bd', 'rd'))
        for t0, k in keys:
            if t >= t0 - 1e-6:
                for c in ('pr', 'pl', 'ab'):
                    if c in k: p[c] = k[c]
        hieb = frei is not None and any(a_ - .02 <= t <= b_ + .02 for a_, b_ in frei); neu_.append(p if gleich or (not zwei and frei == 'fest') else locker(p, zwei, hieb)[0])
    for c in ('g', 'k', 's'): K[c] = (tt, np.array([p[c] for p in neu_]))
    # Waffe als Drehung interpolieren
    def lage(a, b):
        tt = sorted(set(K[a][0]) | set(K[b][0])); A = pchip(*K[a], tt); B_ = pchip(*K[b], tt); Q = np.array([rahmen(C(x), C(y)) for x, y in zip(A, B_)])
        for i in range(1, len(Q)):
            if Q[i] @ Q[i - 1] < 0: Q[i] = -Q[i]
        return qn(pchip(tt, Q, T))
    W = lage('k', 's'); Sch = lage('sn', 'so') if not zwei else None; vor = (.07 if zwei else .045) * np.clip(T / .15, 0, 1); V = {c: pchip(*K[c], T + vor if c == 'bd' else T) for c in K if c not in ('k', 's', 'sn', 'so')}; aus = []  # das Becken fuehrt, Brustkorb, Arm und Klinge folgen
    iC = lambda v: np.array([v[1], -v[0], v[2]])
    P_ = []
    for i, t in enumerate(T):
        x = V['x'][i]; p = dict(basis_); p.update({c: V[c][i] for c in V}); p['fl'] = V['fl'][i] - x; p['fr'] = V['fr'][i] - x; p['k'] = iC(qv(W[i], [1., 0, 0])); p['s'] = iC(qv(W[i], [0, 1., 0]))
        if not zwei: p['sn'] = iC(qv(Sch[i], [1., 0, 0])); p['so'] = iC(qv(Sch[i], [0, 1., 0]))
        for tt, k in keys:
            if t >= tt - 1e-6:
                for c in ('pr', 'pl', 'ab'):
                    if c in k: p[c] = k[c]
        P_.append(p)
    aus = np.array([h.fertig() for h in setze_alle(P_, zwei)]); aus[:, 0, :3] = C(V['x']); return aus
# ---------- Kimodo ----------
SOMA = 'Hips Spine1 Spine2 Chest Neck1 Neck2 Head Jaw LEye REye LShoulder LArm LForeArm LHand LThumb LMid RShoulder RArm RForeArm RHand RThumb RMid LLeg LShin LFoot LToe RLeg RShin RFoot RToe'.split()
SELT = [-1, 0, 1, 2, 3, 4, 5, 6, 6, 6, 3, 10, 11, 12, 13, 13, 3, 16, 17, 18, 19, 19, 0, 22, 23, 24, 0, 26, 27, 28]
def kimodo(name):
    d = KM + name + '/'; Q = np.fromfile(d + 'local_rotations_xyzw.f32', np.float32).reshape(-1, 30, 4).astype(float); R0 = np.fromfile(d + 'root_positions.f32', np.float32).reshape(-1, 3).astype(float); n = len(Q); W = np.zeros_like(Q)
    for j, p in enumerate(SELT): W[:, j] = Q[:, j] if p < 0 else qm(W[:, p], Q[:, j])
    U = np.stack([-W[..., 0], -W[..., 2], -W[..., 1], W[..., 3]], -1); I = {n_: i for i, n_ in enumerate(SOMA)}; ziel = {'pelvis': 'Hips', 'spine_01': 'Hips', 'spine_02': 'Spine1', 'spine_03': 'Spine2', 'spine_04': 'Spine2', 'spine_05': 'Chest', 'neck_01': 'Neck1', 'neck_02': 'Neck2', 'head': 'Head'}
    aus = {}
    for s, S_ in (('l', 'L'), ('r', 'R')):
        v = 1 if s == 'l' else -1; ziel.update({f'clavicle_{s}': S_ + 'Shoulder', f'upperarm_{s}': S_ + 'Arm', f'lowerarm_{s}': S_ + 'ForeArm', f'hand_{s}': S_ + 'Hand', f'thigh_{s}': S_ + 'Leg', f'calf_{s}': S_ + 'Shin', f'foot_{s}': S_ + 'Foot', f'ball_{s}': S_ + 'Toe'})
        for a, b, d_ in ((f'upperarm_{s}', f'lowerarm_{s}', (v, 0, 0)), (f'lowerarm_{s}', f'hand_{s}', (v, 0, 0)), (f'hand_{s}', f'middle_01_{s}', (v, 0, 0)), (f'thigh_{s}', f'calf_{s}', (0, -.02, -1)), (f'calf_{s}', f'foot_{s}', (0, -.08, -1))): aus[a] = qzw(pos(b) - pos(a), np.array(d_, float))
    sk = 95.9 / (np.median(R0[:, 1]) * (100 if R0[:, 1].max() < 3 else 1)) if False else 1.; f = 100. if abs(R0[:, 1]).max() < 5 else 1.; p = np.stack([R0[:, 0], R0[:, 2], R0[:, 1]], -1) * f; L = []
    for t in range(n):
        h = Haltung(); i = N('pelvis'); h.L[i, :3] = p[t]; h.neu()
        for b in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'neck_01', 'neck_02', 'head', 'clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r', 'thigh_l', 'calf_l', 'foot_l', 'ball_l', 'thigh_r', 'calf_r', 'foot_r', 'ball_r'): h.welt(b, qm(U[t, I[ziel[b]]], qm(aus.get(b, np.array([0, 0, 0, 1.])), RW[N(b), 3:])))
        h.finger('l'); h.finger('r'); L.append(h.L.copy())
    return np.array(L)
def zeit(A, t):
    """tastet Bildfolge an Bildnummern t ab"""
    t = np.clip(np.asarray(t, float), 0, len(A) - 1.0001); i = t.astype(int); f = (t - i)[:, None]; L = np.zeros((len(t),) + A.shape[1:]); a, b = A[i], A[i + 1]; L[..., :3] = a[..., :3] + (b[..., :3] - a[..., :3]) * f[..., None]; L[..., 3:] = slerp(a[..., 3:], b[..., 3:], np.repeat(f, A.shape[1], 1)); return L
def misch(A, B_, w):
    w = np.asarray(w, float).reshape(-1, 1, 1) if np.ndim(w) else w; L = A.copy(); L[..., :3] = A[..., :3] + (B_[..., :3] - A[..., :3]) * w; L[..., 3:] = slerp(A[..., 3:], B_[..., 3:], np.broadcast_to(w, A[..., 3:4].shape)[..., 0]); return L
def klemme(A):
    """fremde Aufnahme: Fuss, Zehen, Hand und Hals nie weiter gegen den Nachbarknochen gedreht, als ein Mensch kann; Drehung der Huefte begrenzt"""
    aus = []
    for L in A:
        h = Haltung(L)
        for x, v in (('l', -1), ('r', 1)):
            i = N('thigh_' + x); ohne = qm(h.W[ELTERN[i], 3:], REF[i, 3:]); d0 = qv(ohne, REF[N('calf_' + x), :3]); d1 = h.p('calf_' + x) - h.p('thigh_' + x); t = float(dreh_um(qm(h.q('thigh_' + x), qk(qm(qzw(d0, d1), ohne))), ein(d1))); h.welt('thigh_' + x, qm(qa(d1, np.clip(t, -42, 42) - t), h.q('thigh_' + x)))
        for x in 'lr':  # Knie wieder als reines Scharnier
            H, K, F = (h.p(b + x).copy() for b in ('thigh_', 'calf_', 'foot_')); fw = h.q('foot_' + x).copy(); vorn = qv(h.q('thigh_' + x), qv(qk(RW[N('thigh_' + x), 3:]), C((1., 0, 0)))); a, b, _, _ = BEIN[x].loese(H, F, (K - (H + F) / 2) + vorn * 3); h.welt('thigh_' + x, a); h.welt('calf_' + x, b); h.welt('foot_' + x, fw)
        for n, g in (('foot', 34), ('ball', 45), ('hand', 48)):
            for x in 'lr': i = N(f'{n}_{x}'); a, b = REF[i, 3:], h.L[i, 3:]; w = np.degrees(2 * np.arccos(np.clip(abs(a @ b), 0, 1))); h.L[i, 3:] = slerp(a, b, min(1., g / max(w, 1e-6))); h.neu()
        aus.append(h.L.copy())
    return np.array(aus)
# ---------- Laufen ----------
ST = {}
def lende(h):
    """verteilt die Drehung zwischen Becken und Brustkorb auf die Wirbel wie beim Menschen, der Brustkorb bleibt wo er ist"""
    hoch = C((0, 0, 1.)); B0 = qm(h.q('pelvis'), qk(RW[N('pelvis'), 3:])); ziel = {n: h.q(n).copy() for n in WIRBEL}; w5 = float(dreh_um(qm(qk(B0), qm(ziel['spine_05'], qk(RW[N('spine_05'), 3:]))), hoch)); zu = np.clip(w5, -45, 45) - w5; ziel['spine_05'] = qm(qa(qv(B0, hoch), zu), ziel['spine_05']); c = [float(dreh_um(qm(qk(B0), qm(ziel[n], qk(RW[N(n), 3:]))), hoch)) for n in WIRBEL]; ges = 0.
    for i, n in enumerate(WIRBEL): ges += WANTEIL[i, 0]; h.welt(n, qm(qa(qv(B0, hoch), c[-1] * ges - c[i]), ziel[n]))
def zyklus(name, stand, zwei, lauf, n=32, neig=0., links=None, gerade=0., schwung=5., wippe=0.):
    """aus einer mitgelieferten Laufbewegung: ein Doppelschritt, Phase am linken Fuss ausgerichtet, Arme durch die Kampfhaltung ersetzt"""
    a = D['anims'][name]; A = np.array(a['bilder']); d = a['dauer']; r = A[:, 0, :3]; weg = r[-1] - r[0]; v = np.linalg.norm(weg[:2]) / d; A = A[:-1].copy(); m = len(A); rz = A[:, 0, 3:].copy(); A[:, 0, :3] = 0
    fz = np.array([fk(x)[N('foot_l'), 2] for x in A]); F = np.fft.rfft(fz - fz.mean()); k = int(np.argmax(np.abs(F[1:6])) + 1); ph = np.angle(F[k]); st = (-ph / (2 * pi)) * m / k; X = None
    for j in range(k):
        t = (st + (np.arange(n) / n + j) * m / k) % m; E = np.concatenate([A, A[:1]]); q = zeit(E, t); X = q if X is None else misch(X, q, 1 / (j + 1))
    hs = []; ps = []
    for i in range(n):
        w = 2 * pi * i / n; h = Haltung(X[i])
        if neig:
            for b in ('spine_02', 'spine_03', 'spine_04'): h.welt(b, qm(dreh(0, neig / 3, 0), h.q(b)))
        lende(h); h.kopf((0, 0, 0), .75); hs.append(h); p = dict(stand); p['g'] = np.array(stand['g'], float) + lauf * np.array([np.sin(w) * schwung, 0, np.cos(2 * w) * 1.6]); ps.append(p)
        if wippe: q_ = qa([-1., 0, 0], -wippe * np.sin(w - .5) + wippe * .35 * np.cos(2 * w)); iC = lambda v_: np.array([v_[1], -v_[0], v_[2]]); p['k'], p['s'] = (iC(qv(q_, C(stand[c]))) for c in 'ks')  # die Klinge wippt mit dem Arm
        if not zwei: p['sg'] = np.array(stand['sg'], float) + lauf * np.array([-np.sin(w) * 3.5, 0, np.cos(2 * w + .5) * 1.4])
    aus = [h.fertig() for h in arme(hs, ps, zwei, True, links, gerade)]
    aus.append(aus[0].copy()); return np.array(aus)
def schritt(name):
    a = D['anims'][name]; A = np.array(a['bilder']); weg = A[-1, 0, :2] - A[0, 0, :2]; A = A[:-1].copy(); A[:, 0, :3] = 0; fz = np.array([fk(x)[N('foot_l'), 2] for x in A]); k = int(np.argmax(np.abs(np.fft.rfft(fz - fz.mean())[1:6])) + 1); return np.linalg.norm(weg) / k
from math import pi
AKT = {}; WEG = {}; TREFFER = {}; SCHLEIFE = set()
def neu(name, A, dauer=None, treffer=(), schleife=False):
    if isinstance(A, Auftrag) and A.f is folge_: A.a = tuple(A.a[:4]) + (treffer or None,)
    AKT[name] = (A if isinstance(A, Auftrag) else np.asarray(A), dauer); TREFFER[name] = treffer; SCHLEIFE.add(name) if schleife else None
RICHT = ('Fwd', 'Fwd_Right', 'Right', 'Bwd_Right', 'Bwd', 'Bwd_Left', 'Left', 'Fwd_Left')
def ruhe(stand, zwei, dauer=4., links=None, gerade=0.):
    n = int(dauer * FPS); A = []; at = []
    for i in range(n): w = 2 * pi * i / n; p = dict(stand); p['bo'] = np.array(p['bo'], float) + [np.sin(w) * .5, np.cos(w) * .7, -.4 + .4 * np.cos(2 * w)]; p['g'] = np.array(p['g'], float) + [np.sin(w + 1) * .5, 0, np.sin(2 * w + .4) * .7]; p['kd'] = np.array(p['kd'], float) + [np.sin(w) * 1.5, np.cos(2 * w) * .8, 0]; A.append(p); at.append(np.sin(2 * w))
    L = [h.fertig() for h in setze_alle(A, zwei, at, True, links, gerade)]; return np.array(L + L[:1])

def hiebe(v, zwei, R):
    """Schlaege und Treffer, die von der Trageart abhaengen. Zweihaendig fuehrt der Rueckweg aufrecht vor dem Koerper hoch auf die Schulter, nicht durch ihn hindurch"""
    auf = dict(g=(34, 9, -7), k=(.22, .10, .97), s=(.97, 0, -.22), bd=(6, 3, 0), rd=(2, 4, 0), pr=None)
    nr = ['']  # Abweichungen fuer das Grossschwert: Griff weiter vor dem Koerper, Spitze bleibt ueber dem Boden
    Zs = {('Leicht1', .43): dict(g=(27, -24, -14)), ('Leicht1', .55): dict(g=(36, 0, -12), k=(.50, -.55, .65), s=(.8, .2, -.5)), ('Leicht2', .56): dict(g=(33, 16, -12), k=(.45, .55, .70), s=(.8, -.2, -.5)), ('Leicht3', .65): dict(g=(36, 4, -22), k=(.80, .0, .45), s=(.45, 0, -.8), rd=(0, 12, 0), bd=(2, 8, 0)),
        ('Schwer', .68): dict(g=(40, -4, -36), k=(.88, -.16, -.40), s=(-.40, 0, -.88)), ('Schwer', .86): dict(g=(39, -4, -36), k=(.87, -.18, -.40), s=(-.4, 0, -.87)), ('Schwer', 1.0): dict(g=(37, 2, -26), k=(.95, -.1, .15), rd=(-10, 18, -1), bd=(-6, 12, 0)),
        ('Kritisch', .35): dict(g=(30, 17, -12), bd=(8, 6, 0), rd=(4, 10, 0), bo=(-10, 1, -15)), ('Kritisch', 1.45): dict(g=(30, 16, -16), k=(.92, .05, .30), s=(.3, 0, -.92), bd=(12, 6, 0), rd=(10, 8, 0)),
        ('Taumeln', .10): dict(pl=(-.1, -1, -.3), g=(36, 15, -8), k=(.10, .35, .93), s=(.93, 0, -.1), rd=(-12, -16, -5), bd=(0, -6, -2)), ('Taumeln', .32): dict(g=(37, 14, -14), k=(.35, .40, .85), s=(.85, 0, -.35), rd=(-10, -6, -6)), ('Taumeln', .62): dict(g=(37, 12, -28), k=(.88, .25, -.10), s=(-.1, 0, -.9)), ('Taumeln', 1.12): dict(g=(37, 11, -26), k=(.85, .20, .15), s=(.15, 0, -.85))}
    def folge(d, keys, zwei, R): return folge0(d + .22, ([(.16, dict(auf, g=(33, 14, -4)))] if nr[0] == 'Kritisch' else []) + [(t_, dict(k, **Zs.get((nr[0], t_), {}))) for t_, k in keys if t_ < d] + [(d + .02, auf)], zwei, R) if zwei else folge0(d, keys, zwei, R)
    nr[0] = 'Leicht1'; neu(v + '_Leicht1', folge(.65, [(.15, dict(g=(-6, 40, 6), k=(-.62, .55, .55), s=(-.55, -.8, .1), bd=(30, 0, 3), rd=(34, 0, 4), bo=(-4, 2, -8), sg=(24, -22, -14), x=(4, 0, 0))), (.21, dict(g=(16, 42, 2), k=(.0, .95, .25), s=(.95, -.2, .1), bd=(18, 5, 0), rd=(16, 8, 0), fl=(42, -10, 13), flw=(-6, -12, 0))),
        (.27, dict(g=(47, 12, -10), k=(.98, .12, .02), s=(.1, -1, -.1), bd=(-2, 9, -2), rd=(-12, 12, -3), bo=(5, -2, -11), x=(30, 0, 0), fl=(56, -11, 8.24), flw=(-6, 0, 0))), (.34, dict(g=(30, -24, -18), k=(.12, -1, -.1), s=(-1, -.15, -.1), bd=(-16, 8, -3), rd=(-30, 11, -4), sg=(6, -34, -20), sn=(.2, -1, .1), x=(40, 0, 0), fr=(-14, 15, 8.24))), (.43, dict(g=(20, -28, -14), k=(-.35, -.9, .05), s=(-.9, .3, -.1), bd=(-18, 7, -3), rd=(-32, 9, -4), x=(42, 0, 0), bo=(4, -2, -10), fr=(-6, 15, 12))), (.55, dict(fr=(24, 15, 9)))], zwei, R), treffer=((.20, .35),))
    nr[0] = 'Leicht2'; neu(v + '_Leicht2', folge(.65, [(0, dict(g=(18, -26, -10), k=(-.4, -.88, .1), s=(-.9, .3, -.1), bd=(-14, 6, -2), rd=(-26, 8, -3), sg=(6, -34, -20), sn=(.2, -1, .1))), (.14, dict(g=(10, -28, 0), k=(-.6, -.7, .35), s=(-.7, .7, .1), bd=(-22, 4, -3), rd=(-36, 6, -5), bo=(-2, -1, -8), x=(4, 0, 0))), (.20, dict(g=(34, -18, -6), k=(.3, -.95, .1), s=(.95, .3, 0), fr=(26, 13, 13), frw=(20, -12, 0))),
        (.26, dict(g=(50, 12, -10), k=(1, .05, .0), s=(-.05, 1, -.1), bd=(4, 9, 2), rd=(6, 11, 3), bo=(6, 1, -11), x=(30, 0, 0), fr=(44, 13, 8.24), frw=(20, 0, 0), sg=(10, -32, -22))), (.33, dict(g=(26, 48, -8), k=(.0, 1, .05), s=(-1, .0, -.1), bd=(20, 7, 3), rd=(30, 8, 4), x=(38, 0, 0), sg=(16, -28, -20))), (.43, dict(g=(8, 48, -10), k=(-.55, .85, .0), s=(-.85, -.5, -.1), bd=(24, 5, 3), rd=(34, 6, 4), x=(40, 0, 0), fl=(14, -11, 10), fr=(42, 13, 8.24))), (.56, dict(fl=(46, -11, 10), fr=(36, 14, 9)))], zwei, R), treffer=((.19, .34),))
    nr[0] = 'Leicht3'; neu(v + '_Leicht3', folge(.75, [(0, dict(g=(10, 46, -10), k=(-.5, .85, .0), s=(-.85, -.5, -.1), bd=(20, 5, 2), rd=(30, 6, 3))), (.20, dict(g=(-4, 22, 38), k=(-.80, .10, .58), s=(.55, -.05, .8), bd=(20, -4, 0), rd=(24, -12, 0), bo=(-5, 1, -4), x=(6, 0, 0), sg=(34, -20, -6), pr=(-.2, .8, .3))), (.27, dict(g=(26, 14, 34), k=(.25, .02, .97), s=(.97, 0, -.25), fl=(46, -11, 17), flw=(-6, -14, 0), x=(20, 0, 0))),
        (.33, dict(g=(50, 6, 4), k=(.95, -.02, .25), s=(.25, 0, -.97), bd=(0, 10, 0), rd=(-8, 20, 0), bo=(8, 0, -14), x=(44, 0, 0), fl=(70, -11, 8.24), flw=(-6, 0, 0), sg=(14, -30, -20))), (.40, dict(g=(38, -4, -38), k=(.80, -.12, -.58), s=(-.58, 0, -.8), bd=(-8, 16, 0), rd=(-16, 30, 0), bo=(10, 0, -20), x=(52, 0, 0), sg=(4, -34, -18), fr=(-12, 15, 9))), (.52, dict(g=(34, -6, -40), k=(.78, -.15, -.6), s=(-.6, 0, -.78), bd=(-8, 15, 0), rd=(-16, 28, 0), bo=(9, 0, -19), x=(54, 0, 0), fr=(0, 15, 11))), (.65, dict(fr=(36, 15, 10)))], zwei, R), treffer=((.27, .42),))
    schwer = [(.34, dict(g=(-8, 26, 40), k=(-.88, .22, .35), s=(.35, .0, .9), bd=(34, -6, 2), rd=(40, -14, 3), bo=(-10, 3, -7), x=(-4, 0, 0), sg=(36, -14, -4), fl=(18, -11, 8.24), pr=(-.3, .8, .3))), (.46, dict(g=(-10, 26, 41), k=(-.90, .20, .30), s=(.3, 0, .92), bd=(37, -7, 2), rd=(43, -15, 3), bo=(-12, 3, -8), fl=(30, -11, 15), flw=(-6, -10, 0))), (.53, dict(g=(24, 18, 36), k=(.15, .05, .98), s=(.98, 0, -.15), bd=(14, 2, 0), rd=(12, 2, 0), x=(30, 0, 0))),
        (.60, dict(g=(52, 6, 2), k=(.96, -.03, .2), s=(.2, 0, -.98), bd=(-6, 13, -1), rd=(-14, 22, -2), bo=(12, 0, -18), x=(66, 0, 0), fl=(94, -12, 8.24), flw=(-6, 0, 0), sg=(8, -34, -18))), (.68, dict(g=(36, -8, -42), k=(.74, -.18, -.64), s=(-.64, 0, -.76), bd=(-16, 20, -2), rd=(-26, 36, -3), bo=(14, 0, -27), x=(76, 0, 0), sg=(-2, -36, -16), sn=(.1, -1, .2), fr=(-10, 17, 11), frw=(40, 25, 20))), (.86, dict(g=(33, -9, -43), k=(.72, -.2, -.66), s=(-.66, 0, -.74), bd=(-16, 19, -2), rd=(-26, 34, -3), bo=(13, 0, -26), x=(78, 0, 0), fr=(-4, 17, 10), frw=(40, 20, 15))), (1.0, dict(fr=(42, 16, 14), frw=(38, 0, 0)))]
    nr[0] = 'Schwer'; neu(v + '_Schwer', folge(1.15, schwer, zwei, R), treffer=((.52, .70),))
    nr[0] = 'Kritisch'; neu(v + '_Kritisch', folge(2.2, [(.35, dict(g=(-12, 30, -4), k=(1, -.12, .12), s=(.1, 0, -1), bd=(36, 6, 0), rd=(38, 8, 0), bo=(-8, 2, -14), x=(6, 0, 0), sg=(34, -20, -10), fl=(26, -11, 8.24))), (.52, dict(g=(56, 6, 4), k=(1, -.04, .20), s=(.2, 0, -1), bd=(-10, 16, 0), rd=(-22, 16, 0), bo=(16, 0, -20), x=(62, 0, 0), fl=(88, -12, 8.24), sg=(4, -34, -16), fr=(-8, 16, 11), frw=(40, 25, 20))), (.95, dict(g=(50, 5, 8), k=(1, -.02, .24), s=(.24, 0, -1), bd=(-10, 15, 0), rd=(-20, 14, 0), bo=(15, 0, -18), x=(62, 0, 0), sg=(30, -8, -6), sn=(.9, -.3, .2))), (1.15, dict(g=(54, 4, 2), k=(1, .0, .2), s=(.9, 0, -.2), x=(64, 0, 0), bd=(-14, 18, 0), rd=(-26, 18, 0))), (1.45, dict(g=(-4, 34, -8), k=(.85, .1, -.3), s=(-.3, 0, -.9), bd=(30, 2, 0), rd=(32, 2, 0), bo=(-6, 2, -10), x=(50, 0, 0), fl=(74, -12, 8.24), fr=(20, 16, 8.24), frw=(38, 0, 0)))], zwei, R), treffer=((.46, .56),))
    if zwei: neu(v + '_Treffer', folge0(.5, [(.07, dict(rd=(-4, -11, -5), bd=(7, -5, -3), bo=(-9, 0, -9), kd=(8, -14, -5), g=(27, 20, -2), k=(-.78, .10, .62), x=(-14, 0, 0))), (.2, dict(rd=(-2, -6, -4), bo=(-10, 0, -12), g=(26, 20, -2), x=(-26, 0, 0), fr=(-46, 16, 9), fl=(-8, -12, 8.24)))], zwei, R))
    else: neu(v + '_Treffer', folge0(.5, [(.07, dict(rd=(-14, -22, -8), bd=(4, -8, -4), bo=(-9, 0, -10), kd=(10, -18, -6), g=(6, 40, -26), sg=(18, -34, -24), x=(-14, 0, 0))), (.2, dict(rd=(-10, -14, -6), bo=(-10, 0, -13), x=(-26, 0, 0), fr=(-46, 16, 9), fl=(-8, -12, 8.24)))], zwei, R))
    nr[0] = 'Taumeln'; neu(v + '_Taumeln', folge(1.5, [(.10, dict(sg=(8, -48, 6), sn=(.1, -1, .4), rd=(-34, -26, -8), bd=(-6, -10, -4), bo=(-12, 0, -8), kd=(-16, -22, 0), g=(-2, 46, -16), k=(.5, .8, .1), x=(-18, 0, 0))), (.32, dict(rd=(-30, -12, -10), bo=(-14, -4, -16), x=(-52, 0, 0), fr=(-74, 18, 8.24), fl=(-22, -13, 11), sg=(4, -46, -14))), (.62, dict(rd=(-6, 30, -8), bd=(0, 18, -4), bo=(-2, -2, -26), kd=(0, 16, 0), g=(22, 30, -44), k=(.5, .3, -.8), sg=(16, -30, -40), sn=(.4, -.8, -.4), x=(-64, 0, 0), fl=(-44, -13, 8.24))), (1.12, dict(rd=(0, 26, -4), bd=(4, 14, -2), bo=(0, 0, -22), kd=(0, 10, 0), g=(22, 30, -42), sg=(18, -28, -36), x=(-66, 0, 0)))], zwei, R))
    neu(v + '_Schritt', folge0(.5, [(.09, dict(bo=(-6, 0, -20), rd=(8, 18, 0), x=(-8, 0, 0))), (.24, dict(bo=(-6, 0, -2), rd=(8, 14, 0), x=(-95, 0, 0), fl=(-86, -11, 20), fr=(-116, 15, 17), flw=(-6, 20, 0), frw=(38, 15, 0))), (.36, dict(bo=(4, 0, -17), rd=(10, 18, 0), x=(-150, 0, 0), fl=(-138, -11, 8.24), fr=(-170, 15, 8.24), flw=(-6, 0, 0), frw=(38, 0, 0)))], zwei, R))
# Drei Arten, das Schwert zu tragen: R mit Schild, E einhaendig mit freiem linken Arm, Z Grossschwert ueber der rechten Schulter
TRAG = dict(RIT, g=(12, 33, -43), k=(.70, .26, -.64), s=(-.62, 0, -.74), sg=(22, -22, -20), sn=(.62, -.78, .02))
# Schwertarm beim Gehen, Laufen und Rennen: fast gestreckt neben der Huefte, der Ellbogen zeigt nach hinten, die Klinge schraeg nach vorn unten
LANG = dict(pr=(-.92, .30, -.25)); GANG = dict(LANG, g=(4, 31, -52), k=(.78, .20, -.59), s=(-.59, 0, -.78))
JOG = dict(LANG, g=(-2, 32, -53), k=(.76, .22, -.61), s=(-.61, 0, -.76), sg=(16, -27, -20), sn=(.40, -.91, .04)); RENN = dict(LANG, g=(-8, 33, -52), k=(.74, .24, -.63), s=(-.63, 0, -.74), sg=(17, -26, -15), sn=(.45, -.88, .10))
SCHULTER = dict(RIT, fest=1, ab=-15., g=(27, 14, 0), k=(-.86, .17, .42), s=(.12, .97, -.15), bd=(8, 2, 0), rd=(4, 3, 0), pl=(-.2, -.6, -.8))
def gang(v, stand, jog, renn, zwei, links):
    """Stehen, Gehen, Laufen in acht Richtungen und Rennen fuer eine Trageart"""
    neu(v + '_Ruhe', Auftrag(ruhe, stand, zwei, 4., 'haengt' if links else None, 1.), schleife=True)
    for i, r in enumerate(RICHT):
        for kurz, lang, l, st, sw, wi in (('Geh', 'M2M_Geh_', .6, stand if zwei else dict(stand, **GANG), 8., 3.), ('Lauf', 'M2M_Lauf_', 1., jog, 10., 6.)):
            if not zwei:  # seitwaerts schwingt der Schenkel weiter aus: Hand und Schild weichen ihm aus
                a = {1: 3., 2: 7., 5: 2.}.get(i, 0); q = np.array(st['g'], float) + (0, a, a * .3); st = dict(st, g=tuple(q)); st = dict(st, sg=tuple(np.array(st['sg'], float) + ((3, -6, 1) if i == 7 and kurz == 'Lauf' else (0, 0, 0))))
            neu(f'{v}_{kurz}{i}', Auftrag(zyklus, lang + r, st, zwei, 0. if zwei else l, 32, 0., links, 1., sw, 0. if zwei else wi), 1., schleife=True); WEG[f'{v}_{kurz}{i}'] = schritt(lang + r)
    neu(v + '_Sprint', Auftrag(zyklus, 'M2M_Sprint', renn, zwei, 0. if zwei else 1.6, 32, 0, links, 1., 6., 0. if zwei else 7.), 1., schleife=True); WEG[v + '_Sprint'] = schritt('M2M_Sprint')
def geschultert():
    """Stand mit dem Schwert auf der Schulter: einmal am Brustkorb fest, einmal im Figurenraum als Anfang und Ende der Hiebe"""
    Z = SCHULTER; h = setze_rumpf([Z])[0]; return Z, am_rumpf(h, Z)
def getragen():
    """Der Drache haelt den Ritter an beiden Unterarmen: Arme fast gestreckt nach oben, Koerper und Beine haengen und pendeln nach"""
    A = []; n = 72
    for i in range(n):
        w = 2 * pi * i / n; s, c = np.sin(w), np.cos(w); h = Haltung(); h.koerper((0, 0, 0), (0, 4 + 3 * s, 2 * c), (3 * c, -7 + 3 * s, 2 * c), (8 * c, 20 + 4 * np.sin(2 * w), 3 * s))
        for x, v in (('l', -1), ('r', 1)): u = w + v * .7; h.bein(x, (-14 + 9 * np.sin(u - .8) + v * 5, v * (11 + 2 * np.cos(u)), 14 + 3 * np.sin(u)), v * 8, 42 + 8 * np.sin(u - 1.2), 0., (.95, v * .22, .1))
        for x, v in (('l', -1), ('r', 1)):
            b = h.p('spine_05'); z = b + C((4 + 2 * s, v * 27, 66)); pol = C((-.35, v * .9, -.1)); u = ARM[x].loese(h.p('upperarm_' + x), z, pol)[1]
            for _ in range(3): h.hand(x, z, qm(u, REF[N('hand_' + x), 3:]), pol); u = ARM[x].loese(h.p('upperarm_' + x), z, pol)[1]
            h.finger(x, LOCKER)
        A.append(h.fertig())
    return np.array(A + A[:1])
def laufarten():
    """Bewegungen ohne Schild (E) und mit dem Grossschwert (Z)"""
    R = locker(TRAG, False, True)[0]; gang('E', R, dict(R, **JOG), dict(R, **RENN), False, 'frei')
    Z, W = geschultert(); gang('Z', Z, dict(Z, g=(27, 14, 5), k=(-.92, .16, .27)), dict(Z, g=(27, 14, 8), k=(-.95, .16, .17)), True, None); print('Schulter', np.round(W['g'], 1), np.round(W['k'], 2)); hiebe('Z', True, W); neu('R_Getragen', getragen(), schleife=True)
    dashes('R', False, R); dashes('Z', True, W); seil(R)
def traum(R):
    """Uebergang in den Traum des Jaegers: geblendet vor der Uhr (nicht zurueck in den Stand) und langsam aus dem Liegen erwachen, die Klinge bleibt in der Rechten"""
    arm = dict(sg=(28, 9, 23), sn=(.35, -.25, .9), so=(.15, .97, .2))
    neu('R_Blendung', frei(3.4, [(0, {}), (.35, dict(kd=(0, -4, 0), bo=(-1, 0, -6))), (.85, dict(arm, kd=(14, 12, 4), rd=(18, -6, 0), bd=(18, -3, 0), bo=(-6, 0, -9))), (1.25, dict(arm, sg=(27, 10, 24), kd=(20, 18, 6), rd=(22, -8, -2), bd=(20, -4, 0), bo=(-9, 0, -12), fr=(-34, 17, 9), frw=(44, 8, 0))), (1.7, dict(arm, fr=(-30, 17, 8.24), frw=(44, 0, 0), sg=(26, 10, 25), kd=(22, 20, 6))), (2.5, dict(arm, sg=(25, 11, 24), kd=(24, 24, 7), rd=(24, -4, -2), bo=(-10, 0, -15))), (3.4, dict(arm, sg=(24, 11, 24), kd=(26, 28, 8), rd=(25, -2, -2), bo=(-11, 0, -17)))], R))
    o = (0., -.15, 1.); u = (.1, .25, 1.); lieg = dict(bo=(-46, 0, -83), bd=(0, -84, 0), rd=(0, 2, 0), kd=(14, -74, 0), fl=(38, -12, 11), flw=(-14, -62, 0), fr=(32, 15, 11), frw=(20, -60, 0), kl=o, kr=u, g=(26, 38, -4), k=(.96, .28, .02), s=(-.28, .96, 0), sg=(30, -8, 16), sn=(.1, -.2, 1), so=(-.25, .95, .1))
    sitzt = dict(bo=(-44, 0, -81), bd=(0, -24, 0), rd=(0, 34, 0), kd=(0, 26, 0), fl=(14, -13, 8.24), flw=(-8, 0, 0), fr=(24, 15, 8.24), frw=(14, -6, 0), kl=(.5, -.3, 1), kr=(.5, .35, 1), g=(14, 38, -38), k=(.97, .22, -.04), s=(-.22, .97, 0), sg=(8, -38, -40), sn=(-.1, -.3, 1), so=(-.9, -.3, -.1))
    kniet = dict(bo=(-10, 0, -43), bd=(8, 10, 0), rd=(4, 26, 0), kd=(0, 22, 0), fl=(16, -12, 8.24), flw=(-6, 0, 0), fr=(-46, 14, 13), frw=(12, 58, 45), kl=(1, -.15, .25), kr=(1, .2, -.1), g=(16, 34, -36), k=(.80, .15, -.58), s=(-.58, 0, -.80), sg=(28, -16, -36), sn=(.1, -.3, 1), so=(.9, .3, 0))
    neu('R_Traum', frei(11.4, [(0, lieg), (1.4, dict(lieg, kd=(10, -75, 0))), (2.2, dict(lieg, kd=(-20, -72, 0), sg=(30, -10, 15))), (3.2, dict(lieg, kd=(4, -70, 0), sg=(-6, -6, 25), sn=(.2, -.3, .9), so=(-.1, .98, .2), fl=(28, -12, 11), rd=(0, 5, 0))), (3.9, dict(lieg, kd=(0, -66, 0), sg=(-7, -4, 25), sn=(.2, -.3, .9), so=(-.1, .98, .2), fl=(20, -13, 10), flw=(-10, -30, 0), rd=(0, 8, 0))), (4.7, dict(sitzt, bd=(0, -58, 0), rd=(0, 36, 0), kd=(0, -14, 0), bo=(-45, 0, -82), sg=(-14, -36, -22), g=(20, 40, -16))), (5.5, sitzt), (6.3, dict(sitzt, sg=(21, 3, 31), sn=(.3, -.3, .9), so=(.1, .97, .2), kd=(4, 34, 2))), (7.2, dict(sitzt, sg=(21, 2, 31), sn=(.3, -.3, .9), so=(.1, .97, .2), kd=(-4, 30, 0))), (7.9, dict(sitzt, kd=(0, -8, 0), rd=(0, 26, 0), sg=(20, -30, -36), so=(.9, -.3, -.1))),
        (8.5, dict(kniet, bo=(-26, 0, -62), bd=(6, -2, 0), fr=(-8, 17, 16), frw=(20, 30, 20), kr=(.8, .6, .3), sg=(26, -26, -32))), (9.2, kniet), (9.9, dict(kniet, bo=(-2, 0, -24), rd=(4, 22, 0), kd=(0, 8, 0), fr=(-36, 14, 11), frw=(20, 45, 30), sg=(20, -28, -34), sn=(.3, -.95, 0), so=(.8, 0, -.5))), (10.6, dict(R, fl=(14, -11, 8.24), fr=(-19, 15, 8.24), kd=(-16, -6, 0), kl=(1, -.12, .12), kr=(.85, .5, .12))), (11.4, dict(R, kd=(0, 0, 0)))], R))
def spieler():
    R = locker(TRAG, False, True)[0]; print('Stand', np.round(R['g'], 1), np.round(R['k'], 2)); gang('R', R, dict(R, **JOG), dict(R, **RENN), False, None)
    blk = dict(R, bo=(0, 0, -9), sg=(33, -7, -5), sn=(1, -.10, .05), so=(0, .12, 1), g=(8, 32, -34), rd=(4, 9, 0)); blk = locker(blk, False)[0]; neu('R_Block', np.repeat(setze(blk, False).fertig()[None], 2, 0))
    neu('R_Blocktreffer', folge(.4, [(0, dict(sg=blk['sg'], sn=blk['sn'], so=blk['so'], g=blk['g'], bo=(-2, 0, -10))), (.06, dict(sg=(19, -8, -8), sn=(.95, -.1, .3), rd=(-6, -8, 0), bo=(-9, 0, -13), g=(4, 34, -30))), (.4, dict(sg=blk['sg'], sn=blk['sn'], so=blk['so'], g=blk['g'], bo=blk['bo'], rd=blk['rd'], bd=blk['bd'], halt=1))], False, blk))
    hiebe('R', False, R)
    neu('R_Parade', folge(.75, [(.08, dict(sg=(14, -34, -20), sn=(.35, -.95, .1), rd=(-8, 4, 0), g=(12, 34, -34))), (.18, dict(sg=(44, -14, 4), sn=(.95, -.1, .3), rd=(12, 8, 0), bd=(18, 6, 0), bo=(6, 0, -9))), (.30, dict(sg=(34, 22, 8), sn=(.75, .65, .2), rd=(34, 6, 0), bd=(24, 5, 0), g=(4, 38, -34))), (.45, dict(sg=(30, 18, 0), sn=(.8, .55, .1), rd=(30, 6, 0)))], False, R))
    def trink(h, t, p):  # Linke Hand haelt weiter den Schild, die rechte fuehrt die Flasche
        pass
    kopfr = (14, -24, 0); neu('R_Trank', folge(1.5, [(.22, dict(g=(-10, 34, -46), k=(.3, .3, -.9), s=(.9, 0, .3), rd=(16, 8, 4), kd=(10, 14, 0))), (.52, dict(g=(29, 9, 11), k=(-.25, -.25, .93), s=(-.9, -.35, -.3), rd=(4, -4, 0), kd=(0, -12, 0), sg=(20, -30, -26), pr=(.2, .8, -.6))), (.72, dict(g=(27, 6, 18), k=(-.72, -.18, .55), s=(-.6, -.3, -.75), rd=(2, -10, 0), kd=(0, -24, 0))), (1.05, dict(g=(27, 6, 19), k=(-.8, -.18, .45), s=(-.5, -.3, -.8), rd=(2, -11, 0), kd=(0, -26, 0))), (1.25, dict(g=(20, 30, -20), k=(.5, .1, .3), s=(.3, 0, -.9), kd=(0, 0, 0), pr=None))], False, R))
    knie = dict(bo=(-4, 0, -45), bd=(8, 10, 0), rd=(4, 16, 0), kd=(0, 22, 0), fl=(30, -12, 8.24), fr=(-46, 13, 13), frw=(8, 58, 45), g=(30, 14, -18), k=(.12, -.05, -1), s=(1, 0, .1), sg=(12, -30, -34), sn=(.2, -1, .1))
    traum(R)
    neu('R_Rast', folge(1.2, [(.7, knie), (1.2, dict(knie, halt=1))], False, R)); neu('R_Aufstehen', Auftrag(rueckwaerts, AKT['R_Rast'][0]), 1.6)
    neu('R_Nebel', folge(3.2, [(.5, dict(g=(10, 32, -44), k=(.55, .25, -.8), s=(-.8, 0, -.55), rd=(16, 4, 0))), (.95, dict(sg=(48, -10, 8), sn=(-.2, -1, .1), so=(.9, -.1, .45), rd=(26, 8, 0), kd=(-4, 0, 0), bo=(3, 0, -6), x=(0, 0, 0))), (1.5, dict(sg=(50, -9, 9), sn=(-.2, -1, .1), so=(.9, -.1, .45), rd=(26, 8, 0), x=(8, 0, 0), fr=(-17, 15, 8.24))), (1.75, dict(fr=(26, 13, 14), x=(34, 0, 0))), (2.0, dict(fr=(62, 13, 8.24), frw=(10, 0, 0), x=(64, 0, 0), fl=(14, -11, 8.24))), (2.25, dict(fl=(74, -11, 14), x=(98, 0, 0))), (2.5, dict(fl=(128, -11, 8.24), x=(130, 0, 0), fr=(62, 13, 9), sg=(44, -12, 0))), (2.8, dict(fr=(130, 14, 13), x=(156, 0, 0))), (3.2, dict(x=(170, 0, 0)))], False, R))
    # Rolle und Tod aus Kimodo
    if not os.path.exists(KM + 'wr_rolle/root_positions.f32'): print('Aufnahmen fehlen: R_Rolle und R_Tod bleiben, wie sie sind'); return
    K = klemme(kimodo('wr_rolle')); z = np.array([fk(x)[N('head'), 2] for x in K]); m = int(np.argmin(z)); a_ = max(0, m - 14); b_ = min(len(K) - 1, m + 26); print('Rolle Bilder', a_, m, b_, z.round()[::5]); n = 23; u = np.linspace(0, 1, n); q = zeit(K, a_ + (b_ - a_) * (u ** .95)); q[:, N('pelvis'), :2] -= q[:1, N('pelvis'), :2]; ri = q[-1, N('pelvis'), :2]; wi = np.degrees(np.arctan2(ri[0], ri[1])); dq = qa([0, 0, 1], wi)
    q[:, N('pelvis'), :3] = qv(dq, q[:, N('pelvis'), :3]); q[:, N('pelvis'), 3:] = qm(dq, q[:, N('pelvis'), 3:]); bod = np.array([fk(x)[:, 2].min() for x in q]); q[:, N('pelvis'), 2] -= np.minimum(bod, 0) + np.maximum(bod - 1, 0); st = setze(R, False).fertig(); stn = np.repeat(st[None], n, 0); vor = q[:, N('pelvis'), 1].copy(); stv = stn.copy(); 
    q[:, N('pelvis'), 1] = 0; q[:, N('pelvis'), 0] *= .3; w = np.clip((u - .78) / .22, 0, 1); q = misch(q, stn, w * w * (3 - 2 * w)); w = 1 - np.clip(u / .10, 0, 1); q = misch(q, stn, w); 
    hs = [Haltung(x) for x in q]; s_ = np.sin(np.clip(u / .85, 0, 1) * pi) ** .6; brs = np.array([qm(h.q('spine_05'), qk(RW[N('spine_05'), 3:])) for h in hs]); L0 = [h.L.copy() for h in hs]
    arm('r', hs, np.array([h.p('spine_05') + qv(b, C((24, 20, -34))) for h, b in zip(hs, brs)]), qm(brs, rahmen(C((.62, .30, -.72)), C((.75, 0, .4)))), GR[0], GR[1], np.arange(-160, 181, 20), 60, None, False, (0, 12, 24, 36, 48))  # Schwertarm eng am Koerper
    for i, h in enumerate(hs): h.L = misch(L0[i], h.L, float(s_[i])); h.neu(); q[i] = h.fertig(); q[i, 0, 1] = 350 * (u[i] * .55 + .45 * (1 - (1 - u[i]) ** 2.2))
    neu('R_Rolle', q, .68)
    if os.path.exists(KM + 'wr_tod/root_positions.f32'):
        K = klemme(kimodo('wr_tod')); q = zeit(K, np.linspace(0, len(K) - 1, 76)); p0 = q[0, N('pelvis')].copy(); q[:, N('pelvis'), :2] -= p0[:2]; bod = np.array([fk(x)[:, 2].min() for x in q]); q[:, N('pelvis'), 2] -= np.minimum(bod - 1, 0); stn = np.repeat(st[None], 76, 0); q = misch(q, stn, 1 - np.clip(np.arange(76) / 8, 0, 1)); q = np.array([Haltung(x).fertig() for x in q]); neu('R_Tod', q, 2.5)
KNIE = dict(bo=(-6, 0, -46), bd=(6, 14, 0), rd=(4, 30, 0), kd=(0, 38, 0), fl=(32, -16, 8.24), flw=(-10, 0, 0), fr=(-48, 15, 13), frw=(8, 58, 45), g=(37, -2, -8), k=(.10, .0, -1), s=(1, 0, .1))
def koenig():
    KOE.update(locker(KOE, True)[0]); KNIE.update(locker(KNIE, True)[0]); R = KOE; print('Stand', np.round(R['g'], 1), np.round(R['k'], 2)); neu('K_Ruhe', Auftrag(ruhe, R, True, 5.), schleife=True)
    gs = dict(R, g=(24, 18, -36))
    for i, r in enumerate(RICHT): A, s = Auftrag(zyklus, 'M2M_GehK_' + r, gs, True, .8, 40), schritt('M2M_GehK_' + r); neu(f'K_Geh{i}', A, 1., schleife=True); WEG[f'K_Geh{i}'] = s
    rn = dict(R, g=(16, 30, -34), k=(-.45, .72, -.45), s=(-.5, -.3, -.8), pr=None); rn = locker(rn, True)[0]; A, s = Auftrag(zyklus, 'M2M_Lauf_Fwd', rn, True, 1.4, 32, 6), schritt('M2M_Lauf_Fwd'); neu('K_Renn', A, 1., schleife=True); WEG['K_Renn'] = s
    neu('K_Knien', np.array([h.fertig() for h in setze_alle([dict(KNIE, bo=(-6, 0, -46 + .5 * np.sin(2 * pi * i / 120))) for i in range(121)], True, [.5 * np.sin(2 * pi * i / 120) for i in range(121)])]), schleife=True)
    neu('K_Erwachen', folge(4.2, [(0, KNIE), (.8, dict(KNIE, kd=(0, 6, 0))), (1.7, dict(bo=(0, 0, -20), bd=(6, 12, 0), rd=(4, 20, 0), kd=(0, 0, 0), g=(37, -2, -14), k=(.06, 0, -1), s=(1, 0, .06), fr=(-40, 16, 12), frw=(14, 45, 35))), (2.1, dict(fr=(-10, 17, 13), frw=(20, 0, 0), fl=(28, -15, 8.24))), (2.35, dict(bo=(0, 0, -6), rd=(4, 6, 0), bd=(4, 2, 0), fr=(-6, 18, 8.24), g=(36, 0, 2), k=(.05, 0, -1), kd=(0, 6, 0))), (2.9, dict(g=(30, 8, 34), k=(.18, .0, -.98), s=(.98, 0, .18), rd=(10, -8, 0), kd=(0, 0, 0))), (3.3, dict(g=(36, 10, 0), k=(.9, .1, .35), s=(.35, 0, -.9), rd=(4, 2, 0))), (3.7, dict(g=(34, 14, -20), k=(.75, .35, -.4), s=(-.4, 0, -.8)))], True, R))
    # weiter Hieb von rechts nach links
    aus1 = dict(g=(2, 36, 4), k=(-.70, .62, .30), s=(-.6, -.75, .1), bd=(42, 0, 3), rd=(50, 2, 4), bo=(-10, 5, -12)); mit1 = dict(g=(44, 14, -29), k=(.88, .23, -.42), s=(.25, -.95, -.1), bd=(0, 12, -2), rd=(-6, 14, -2), bo=(8, 0, -17)); end1 = dict(g=(26, -26, -22), k=(-.10, -.95, -.24), s=(-.98, .12, -.1), bd=(-28, 10, -4), rd=(-42, 10, -5), bo=(6, -4, -14)); aus2 = dict(g=(10, -30, 2), k=(-.72, -.62, .28), s=(-.62, .75, 0), bd=(-36, 2, -4), rd=(-52, 4, -5), bo=(-4, -4, -11)); mit2 = dict(g=(46, 4, -28), k=(.89, -.18, -.42), s=(.2, .97, -.1), bd=(0, 11, 2), rd=(6, 13, 2), bo=(8, 0, -17)); end2 = dict(g=(20, 36, -20), k=(-.15, .95, -.22), s=(-.97, -.15, -.1), bd=(30, 8, 4), rd=(42, 8, 5), bo=(4, 4, -13)); hoch = dict(g=(8, 10, 40), k=(-.80, .05, .55), s=(.55, 0, .82), bd=(12, -8, 0), rd=(10, -18, 0), bo=(-8, 0, -4), kd=(0, 6, 0)); tief = dict(g=(42, 2, -42), k=(.90, .0, -.40), s=(-.40, 0, -.90), bd=(-2, 24, 0), rd=(-4, 42, 0), bo=(8, 0, -34), kd=(0, 0, 0))
    F = lambda f, r, u=8.24: (f, r, u)
    neu('K_Hieb', folge(2.0, [(.55, dict(aus1, x=(-6, 0, 0))), (.78, dict(aus1, g=(-1, 38, 6), rd=(54, 2, 4), fl=F(30, -14, 15), x=(0, 0, 0))), (.86, dict(g=(24, 34, -16), k=(.20, .93, -.24), s=(.95, -.2, -.1))), (.92, dict(mit1, x=(40, 0, 0), fl=F(64, -15))), (1.03, dict(end1, x=(56, 0, 0))), (1.35, dict(end1, g=(20, -28, -18), k=(-.3, -.92, -.1), x=(58, 0, 0), fr=F(-19, 18, 9))), (1.65, dict(fr=F(26, 18, 13)))], True, R), treffer=((.84, 1.05),))
    neu('K_Vernichtung', folge(2.9, [(.6, dict(hoch, g=(12, 12, 26), k=(-.3, .1, .95), s=(.95, 0, .3))), (.95, hoch), (1.35, dict(hoch, g=(4, 10, 43), k=(-.86, .05, .45), bo=(-12, 0, -3), rd=(10, -22, 0), fl=F(28, -14, 17), x=(0, 0, 0))), (1.43, dict(g=(30, 6, 34), k=(.35, .0, .94), s=(.94, 0, -.35), x=(26, 0, 0))), (1.52, dict(tief, x=(52, 0, 0), fl=F(78, -16))), (2.1, dict(tief, bo=(7, 0, -32), x=(54, 0, 0), fr=F(-14, 18, 9))), (2.55, dict(fr=F(24, 18, 13)))], True, R), treffer=((1.41, 1.56),))
    neu('K_Dreifach', folge(3.7, [(.48, dict(aus1, x=(0, 0, 0))), (.64, dict(aus1, fl=F(28, -14, 14))), (.72, dict(g=(24, 34, -16), k=(.2, .93, -.24), s=(.95, -.2, -.1))), (.78, dict(mit1, x=(34, 0, 0), fl=F(56, -15))), (.88, dict(end1, x=(46, 0, 0))), (1.2, dict(aus2, x=(50, 0, 0), fr=F(-14, 18, 9))), (1.36, dict(fr=F(48, 18, 14), g=(28, -26, -14), k=(.2, -.94, -.25), s=(.96, .2, -.1))), (1.42, dict(mit2, x=(84, 0, 0), fr=F(94, 18), frw=(24, 0, 0))), (1.53, dict(end2, x=(98, 0, 0))), (2.0, dict(hoch, x=(104, 0, 0), fl=F(30, -14, 9))), (2.32, dict(hoch, g=(5, 10, 42), fl=F(120, -14, 17), x=(108, 0, 0))), (2.40, dict(g=(30, 6, 34), k=(.35, 0, .94), s=(.94, 0, -.35), x=(134, 0, 0))), (2.49, dict(tief, x=(158, 0, 0), fl=F(184, -16))), (3.0, dict(tief, bo=(7, 0, -32), x=(160, 0, 0), fr=F(94, 18, 9))), (3.4, dict(fr=F(136, 18, 13), frw=(40, 0, 0)))], True, R), treffer=((.70, .90), (1.34, 1.55), (2.38, 2.53)))
    zur = dict(g=(-6, 28, -4), k=(1, -.10, .06), s=(.06, 0, -1), bd=(46, 4, 0), rd=(44, 6, 0), bo=(-14, 3, -18)); sto = dict(g=(52, 4, -14), k=(.93, -.02, -.36), s=(0, 0, -1), bd=(-14, 18, 0), rd=(-26, 16, 0), bo=(18, 0, -26))
    neu('K_Stoss', folge(1.9, [(.55, zur), (.74, dict(zur, g=(-9, 29, -3), x=(-8, 0, 0), fl=F(24, -14, 12))), (.90, dict(sto, x=(110, 0, 0), fl=F(150, -15), fr=F(30, 18, 14), frw=(40, 30, 25))), (1.15, dict(sto, x=(128, 0, 0), fr=F(66, 18, 12))), (1.5, dict(fr=F(108, 18, 10), frw=(40, 0, 0)))], True, R), treffer=((.76, 1.0),))
    neu('K_Sturm', folge(1.9, [(0, dict(aus1, bo=(0, 0, -8))), (.26, dict(aus1, g=(0, 34, 14), k=(-.65, .5, .58), fl=F(40, -14, 16), x=(30, 0, 0))), (.36, dict(g=(28, 28, 8), k=(.4, .75, .5), s=(.8, -.5, -.3), x=(70, 0, 0))), (.44, dict(mit1, g=(44, 8, -26), k=(.92, -.05, -.32), s=(-.2, -.8, -.5), bd=(-4, 20, -2), rd=(-10, 26, -2), bo=(8, 0, -26), x=(108, 0, 0), fl=F(132, -15))), (.56, dict(end1, g=(18, -28, -34), k=(-.05, -.9, -.4), s=(-.9, .1, -.3), bo=(6, 0, -26), x=(124, 0, 0), rd=(-40, 24, -5), fr=F(40, 18, 10))), (1.1, dict(end1, g=(18, -28, -34), k=(-.05, -.9, -.4), bo=(6, 0, -24), x=(128, 0, 0), rd=(-38, 22, -5))), (1.5, dict(fr=F(100, 18, 12)))], True, R), treffer=((.34, .58),))
    tr = dict(g=(8, 28, -20), k=(-.2, .7, .65), s=(-.7, -.5, .3)); neu('K_Tritt', folge(1.4, [(.36, dict(tr, bd=(16, -4, 0), rd=(14, 4, 0), bo=(0, -12, -8), fr=F(28, 14, 40), frw=(4, 25, 0))), (.48, dict(tr, bd=(4, -14, 0), rd=(8, 8, 0), bo=(6, -12, -5), fr=F(34, 8, 76), frw=(0, -40, 0))), (.56, dict(tr, bd=(-6, -20, 0), rd=(4, 10, 0), bo=(18, -12, -8), fr=F(92, 2, 82), frw=(0, -60, 0), x=(12, 0, 0))), (.72, dict(tr, fr=F(78, 6, 50), frw=(0, -20, 0), bd=(0, -8, 0), bo=(14, -8, -10), x=(24, 0, 0))), (.92, dict(fr=F(64, 14), frw=(14, 0, 0), bo=(10, 0, -14), bd=(6, 8, 0), x=(38, 0, 0), g=(24, 22, -28))), (1.2, dict(fl=F(50, -14, 11), x=(36, 0, 0)))], True, R), treffer=((.50, .64),))
    # Phase 2
    sch = dict(g=(6, 34, -32), k=(-.62, .62, -.42), s=(-.5, -.3, -.85), bd=(44, 12, 3), rd=(46, 18, 4), bo=(-8, 4, -24)); neu('K_Welle', folge(2.5, [(.6, sch), (1.0, dict(sch, g=(3, 35, -30), fl=F(30, -14, 13), x=(-4, 0, 0))), (1.10, dict(g=(34, 22, -42), k=(.70, .35, -.55), s=(.5, -.1, .85), bd=(8, 20, 0), rd=(4, 26, 0), bo=(8, 0, -30), x=(36, 0, 0), fl=F(62, -15))), (1.20, dict(g=(48, 2, 2), k=(.80, -.05, .60), s=(-.60, 0, .80), bd=(-8, 4, 0), rd=(-14, 0, 0), bo=(8, 0, -12), x=(50, 0, 0))), (1.34, dict(g=(26, -6, 36), k=(-.10, -.25, .97), s=(-.95, -.1, -.1), bd=(-16, -4, 0), rd=(-24, -12, 0), x=(54, 0, 0))), (1.8, dict(g=(26, -4, 30), k=(.0, -.2, .97), s=(-.95, -.1, 0), x=(54, 0, 0), fr=F(-19, 18, 9))), (2.15, dict(fr=F(28, 18, 13)))], True, R), treffer=((1.06, 1.24),))
    neu('K_Sprung', folge(3.0, [(.5, dict(sch, bo=(-6, 0, -36), bd=(20, 22, 0), rd=(16, 26, 0), g=(14, 28, -30), k=(-.5, .5, -.6))), (.72, dict(bo=(4, 0, 6), bd=(6, 6, 0), rd=(6, -6, 0), g=(20, 16, 22), k=(-.1, .3, .95), s=(.95, 0, .1), x=(40, 0, 60), fl=F(34, -14, 52), fr=F(8, 16, 38), frw=(30, 40, 20), flw=(-10, 30, 0))), (1.05, dict(hoch, bd=(4, 10, 0), rd=(6, -26, 0), bo=(0, 0, 0), x=(170, 0, 178), fl=F(186, -16, 212), fr=F(136, 18, 206), frw=(30, 60, 20), flw=(-10, 20, 0))), (1.32, dict(hoch, g=(10, 8, 42), x=(280, 0, 96), bd=(0, 14, 0), rd=(2, -14, 0), fl=F(306, -16, 104), fr=F(250, 18, 118))), (1.45, dict(tief, x=(320, 0, 0), fl=F(350, -17), fr=F(280, 20, 10), frw=(40, 30, 25), flw=(-10, 0, 0), bo=(4, 0, -44), rd=(-4, 40, 0))), (2.2, dict(tief, x=(322, 0, 0), bo=(4, 0, -42), fr=F(282, 20, 10))), (2.65, dict(fr=F(300, 18, 13), frw=(40, 0, 0), bo=(4, 0, -18)))], True, R), treffer=((1.36, 1.50),))
    st = dict(g=(34, 0, -14), k=(.10, 0, -1), s=(1, 0, .1), bd=(4, 14, 0), rd=(2, 22, 0), bo=(-2, 0, -26), fl=F(28, -20), fr=F(-24, 22), kd=(0, 16, 0)); neu('K_Aschensturm', folge(4.3, [(.45, dict(g=(28, 4, 38), k=(.15, 0, -.98), s=(.98, 0, .15), rd=(4, -12, 0))), (.66, st), (1.6, dict(st, bo=(-2, 0, -29), rd=(2, 26, 0))), (2.7, dict(st, bo=(-2, 0, -33), rd=(2, 31, 0), kd=(0, 26, 0))), (3.05, dict(st, bo=(-2, 0, -36), rd=(2, 34, 0))), (3.18, dict(st, bo=(0, 0, -4), rd=(0, -20, 0), bd=(4, -6, 0), kd=(0, -26, 0), g=(34, 0, -2))), (3.6, dict(st, bo=(0, 0, -8), rd=(0, -10, 0), bd=(4, 0, 0), kd=(0, -10, 0), g=(34, 0, -4))), (3.95, dict(g=(34, 5, -8), k=(.55, .1, -.83), s=(.83, 0, .55)))], True, R), treffer=((3.12, 3.3),))
    neu('K_Hinrichtung', folge(5.0, [(.42, dict(aus1, x=(0, 0, 0), fl=F(26, -14, 12))), (.55, dict(g=(24, 34, -16), k=(.2, .93, -.24), s=(.95, -.2, -.1))), (.61, dict(mit1, x=(30, 0, 0), fl=F(52, -15))), (.71, dict(end1, x=(42, 0, 0))), (.94, dict(aus2, x=(46, 0, 0), fr=F(-10, 18, 10))), (1.08, dict(fr=F(48, 18, 14), g=(28, -26, -14), k=(.2, -.94, -.25), s=(.96, .2, -.1))), (1.14, dict(mit2, x=(76, 0, 0), fr=F(88, 18), frw=(24, 0, 0))), (1.25, dict(end2, x=(90, 0, 0))), (1.7, dict(aus1, x=(94, 0, 0), fl=F(60, -14, 9))), (2.18, dict(aus1, g=(-2, 38, 8), rd=(56, 2, 4), fl=F(116, -14, 14), x=(98, 0, 0))), (2.27, dict(g=(24, 34, -16), k=(.2, .93, -.24), s=(.95, -.2, -.1))), (2.33, dict(mit1, x=(132, 0, 0), fl=F(156, -15))), (2.44, dict(end1, x=(146, 0, 0), fr=F(100, 18, 9))), (2.95, dict(hoch, x=(150, 0, 0), fr=F(126, 18), frw=(40, 0, 0))), (3.40, dict(hoch, g=(4, 10, 43), fl=F(172, -14, 18), x=(152, 0, 0))), (3.48, dict(g=(30, 6, 34), k=(.35, 0, .94), s=(.94, 0, -.35), x=(180, 0, 0))), (3.57, dict(tief, x=(206, 0, 0), fl=F(232, -16))), (4.2, dict(tief, bo=(7, 0, -32), x=(208, 0, 0), fr=F(136, 18, 9))), (4.65, dict(fr=F(180, 18, 13)))], True, R), treffer=((.53, .73), (1.06, 1.27), (2.25, 2.46), (3.46, 3.61)))
    neu('K_Zurueck', folge(1.7, [(.12, dict(g=(6, 34, 26), k=(-.2, .75, .62), s=(-.8, -.3, .3), bd=(20, -14, 4), rd=(34, -24, 6), bo=(-14, 2, -6), kd=(10, -18, 0), x=(-20, 0, 0))), (.38, dict(x=(-52, 0, 0), fr=F(-78, 20), fl=F(-20, -14, 11), bo=(-14, 2, -18), rd=(28, -8, 4))), (.75, dict(g=(28, 22, -38), k=(.5, .4, -.7), bd=(14, 14, 0), rd=(10, 26, 0), bo=(-2, 0, -24), x=(-62, 0, 0), fl=F(-44, -14))), (1.25, dict(bd=(14, 10, 0), rd=(10, 20, 0), bo=(-1, 0, -18), x=(-62, 0, 0)))], True, R))
    br = dict(KNIE, rd=(8, 22, 6), bd=(8, 10, 0), kd=(6, 26, 8), g=(34, 14, -14), k=(.25, .25, -.93), s=(.95, 0, .25)); neu('K_Bruch', folge(5.0, [(.14, dict(bd=(8, -10, 4), rd=(20, -24, 8), bo=(-10, 0, -10), kd=(0, -24, 0), g=(14, 30, -4), k=(.1, .6, .75), s=(.8, 0, -.1))), (.55, br), (2.2, dict(br, bo=(-6, 0, -47), rd=(8, 28, 6))), (3.9, dict(br, rd=(8, 24, 6))), (4.4, dict(bo=(0, 0, -22), bd=(10, 14, 0), rd=(8, 16, 0), kd=(0, 0, 0), fr=F(-38, 16, 12), frw=(14, 40, 30), g=(34, 14, -14)))], True, R))
    neu('K_Kritgetroffen', folge(2.4, [(0, br), (.12, dict(br, rd=(-6, -10, -4), kd=(0, -30, 0), bo=(-9, 0, -42))), (.6, dict(br, rd=(2, 4, 0), kd=(0, -12, 0), bo=(-8, 0, -44))), (.72, dict(br, rd=(-4, -8, 0), kd=(0, -26, 0))), (1.2, dict(br, rd=(8, 34, 6), kd=(6, 34, 8), bo=(-6, 0, -48))), (1.8, dict(br, bo=(-2, 0, -28), fr=F(-40, 16, 12), frw=(14, 45, 35)))], True, R))
    ph = dict(KNIE, g=(36, 0, -12), rd=(4, 34, 0)); neu('K_Phase', folge(5.0, [(.25, dict(g=(28, 4, 32), k=(.15, 0, -.98), s=(.98, 0, .15), rd=(6, -6, 0), bo=(0, 0, -8))), (.6, ph), (2.6, dict(ph, bo=(-6, 0, -48), rd=(4, 38, 0), kd=(0, 44, 0))), (3.1, dict(ph, kd=(0, 0, 0), rd=(4, 20, 0))), (3.7, dict(bo=(0, 0, -4), bd=(4, -6, 0), rd=(4, -26, 0), kd=(0, -34, 0), fr=F(-14, 20), frw=(30, 0, 0), fl=F(24, -18), g=(30, 16, 14), k=(.45, .55, .72), s=(.7, 0, -.5))), (4.3, dict(bo=(0, 0, -5), bd=(4, -5, 0), rd=(6, -22, 0), kd=(0, -28, 0), g=(30, 18, 16), k=(.42, .6, .7), s=(.7, 0, -.5)))], True, R))
    fall = dict(KNIE, g=(30, 22, -40), k=(.5, .5, -.65), s=(.7, 0, .5)); neu('K_Tod', folge(5.0, [(.2, dict(bd=(8, -12, 4), rd=(10, -28, 8), kd=(0, -34, 0), bo=(-10, 0, -8), g=(16, 34, -4), k=(.2, .7, .65), s=(.8, 0, -.2))), (.9, dict(fall, rd=(10, 6, 6), kd=(0, 0, 8))), (1.5, dict(KNIE, rd=(4, 20, 4), kd=(0, 20, 6), g=(26, 26, -44), k=(.6, .5, -.6))), (3.0, dict(KNIE, rd=(4, 40, 4), kd=(0, 54, 6), g=(24, 26, -44), k=(.6, .5, -.6), bo=(-6, 0, -48))), (5.0, dict(KNIE, rd=(4, 44, 4), kd=(0, 58, 6), g=(24, 26, -44), k=(.6, .5, -.6), bo=(-6, 0, -49), halt=1))], True, R))
def offen(A, a, b, x='r'):
    """oeffnet zwischen den Zeiten a und b die Faust"""
    L = A.rechne() if isinstance(A, Auftrag) else A; t = np.arange(len(L)) / FPS; w = np.clip((t - a) / .25, 0, 1) * np.clip((b - t) / .25, 0, 1); F = [N(n) for n in NAMEN if n.endswith('_' + x) and n.split('_')[0] in ('thumb', 'index', 'middle', 'ring', 'pinky')]; L = L.copy()
    for f in F: L[:, f, 3:] = slerp(L[:, f, 3:], np.repeat(REF[f, 3:][None], len(L), 0), w * .85)
    return L
def mauer():
    """Bewegungen der ersten Karte: Beten, Aufwachen, Tuer, Soldaten, Speertraeger, Schuetzen, Hellebarde. Braucht keine fremden Aufnahmen"""
    RIT.update(locker(RIT, False)[0]); R = RIT; F = lambda f, r, u=8.24: (f, r, u)
    SEITE = dict(sg=(22, -37, -24), sn=(.22, -.97, .08), so=(.15, .05, 1))  # Schild aufrecht neben dem linken Knie, weg vom Leib
    knie = dict(bo=(-4, 0, -45), bd=(6, 10, 0), rd=(2, 14, 0), kd=(0, 6, 0), fl=(30, -12, 8.24), fr=(-46, 13, 13), frw=(8, 58, 45), g=(24, 30, -28), k=(.80, .10, -.58), s=(-.58, 0, -.80), **SEITE); bet = dict(knie, rd=(0, 24, 0), kd=(0, 34, 0))
    neu('M_Beten', folge(4.6, [(.7, dict(bd=(6, 6, 0), rd=(4, 10, 0), kd=(0, 12, 0), g=(25, 30, -32), k=(.84, .08, -.50), s=(-.50, 0, -.84), **SEITE)), (2.2, knie), (3.4, bet), (4.6, dict(bet, bo=(-4, 0, -46), rd=(0, 26, 0), kd=(0, 38, 0), halt=1))], False, R))
    neu('M_Erwachen', folge(5.4, [(0, dict(bet, bo=(-4, 0, -46), rd=(0, 26, 0), kd=(0, 38, 0))), (.9, dict(bet, bo=(-4, 0, -45), rd=(0, 22, 0), kd=(0, 36, 0))), (1.7, dict(bet, rd=(0, 14, 0), kd=(-8, -4, 0))), (2.5, dict(bet, rd=(2, 13, 0), kd=(14, -6, 0))), (3.1, dict(knie, rd=(2, 24, 0), kd=(0, 6, 0), bo=(0, 0, -42))), (3.9, dict(bo=(2, 0, -20), bd=(8, 14, 0), rd=(4, 22, 0), fr=(-40, 14, 11), frw=(14, 45, 30), g=(24, 30, -32), k=(.84, .06, -.50), **SEITE)), (4.5, dict(bo=(0, 0, -8), fr=(-18, 15, 11), kd=(0, 0, 0)))], False, R))
    hal = dict(k=(0, -1, .05), s=(.15, 0, 1), sn=(-1, 0, .1), so=(.1, 1, 0), bd=(0, 10, 0), rd=(0, 12, 0)); gurt = dict(g=(4, 30, -44), k=(.4, .1, -.9), s=(-.9, 0, -.4))
    A = folge(5.0, [(.45, gurt), (1.05, dict(hal, g=(46, 17, -4), sg=(44, -17, -6), bo=(2, 0, -9), kd=(0, 6, 0), x=(0, 0, 0))), (1.6, dict(hal, g=(43, 17, -5), sg=(41, -17, -7), bd=(0, 17, 0), rd=(0, 20, 0), bo=(8, 0, -17), kd=(0, 14, 0), x=(2, 0, 0), fr=F(-24, 15, 9), frw=(20, 30, 20))), (2.2, dict(hal, g=(46, 18, -4), sg=(44, -18, -6), bd=(0, 17, 0), rd=(0, 19, 0), bo=(8, 0, -16), x=(26, 0, 0), fr=F(30, 14, 13), fl=F(24, -11))), (2.6, dict(fr=F(62, 14), frw=(14, 0, 0), x=(52, 0, 0), fl=F(28, -11, 9))), (3.05, dict(hal, g=(45, 25, -3), sg=(43, -25, -5), bo=(5, 0, -12), x=(84, 0, 0), fl=F(110, -12), fr=F(66, 14, 9))), (3.5, dict(hal, g=(40, 34, -5), sg=(38, -34, -7), bd=(0, 8, 0), rd=(0, 6, 0), kd=(0, -4, 0), x=(112, 0, 0), fr=F(112, 15, 12))), (4.0, dict(sg=(27, -20, -20), sn=(.7, -.7, 0), so=(.12, 0, 1), rd=(4, 4, 0), x=(124, 0, 0), g=(8, 32, -40), k=(.4, .1, -.9), s=(-.9, 0, -.4)))], False, R); neu('M_Tuer', Auftrag(offen, A, .55, 3.7))
    # Soldat: gebeugt, schleppend, holt weit aus
    So = dict(RIT, bo=(0, 0, -9), bd=(14, 9, 0), rd=(12, 16, 2), kd=(0, 8, 6), g=(18, 32, -38), k=(.62, .10, -.72), s=(-.7, 0, -.6), sg=(26, -16, -14)); So = locker(So, False)[0]; neu('M_SRuhe', Auftrag(ruhe, So, False, 3.), schleife=True)
    for n, kl, l in (('M_SGeh', 'M2M_GehS', .9), ('M_SLauf', 'M2M_Lauf_Fwd', 1.4)): neu(n, Auftrag(zyklus, kl, So, False, l, 32, 9), 1., schleife=True); WEG[n] = schritt(kl)
    aus = dict(g=(-8, 38, 14), k=(-.66, .45, .6), s=(-.5, -.8, .1), bd=(34, 2, 3), rd=(40, 4, 4), bo=(-8, 3, -10), sg=(34, -18, -8)); mit = dict(g=(47, 10, -12), k=(.97, .1, -.1), s=(.1, -1, -.1), bd=(-4, 13, -2), rd=(-14, 16, -3), bo=(7, -2, -15)); end = dict(g=(26, -26, -24), k=(.05, -.95, -.3), s=(-1, -.1, -.1), bd=(-18, 14, -3), rd=(-32, 18, -4), bo=(6, -2, -15), sg=(4, -34, -20), sn=(.2, -1, .1))
    neu('M_SHieb', folge(1.75, [(.45, dict(aus, x=(0, 0, 0))), (.72, dict(aus, g=(-10, 39, 16), rd=(44, 3, 4), fl=F(34, -11, 13), x=(4, 0, 0))), (.80, dict(g=(18, 40, 4), k=(.1, .93, .2), s=(.95, -.2, .1), x=(24, 0, 0))), (.86, dict(mit, x=(48, 0, 0), fl=F(74, -12))), (.96, dict(end, x=(62, 0, 0))), (1.25, dict(end, x=(64, 0, 0), fr=F(0, 15, 10))), (1.5, dict(fr=F(44, 15, 12)))], False, So), treffer=((.78, .98),))
    hoch = dict(g=(-4, 22, 40), k=(-.82, .1, .5), s=(.5, 0, .85), bd=(20, -4, 0), rd=(24, -12, 0), bo=(-6, 1, -5), pr=(-.2, .8, .3)); tief = dict(g=(38, -4, -40), k=(.8, -.12, -.58), s=(-.58, 0, -.8), bd=(-8, 18, 0), rd=(-16, 34, 0), bo=(10, 0, -23), sg=(4, -34, -18), sn=(.2, -1, .1))
    neu('M_SDoppel', folge(2.5, [(.42, dict(aus, x=(0, 0, 0))), (.62, dict(aus, fl=F(34, -11, 13), x=(4, 0, 0))), (.70, dict(g=(18, 40, 4), k=(.1, .93, .2), s=(.95, -.2, .1), x=(20, 0, 0))), (.76, dict(mit, x=(42, 0, 0), fl=F(68, -12))), (.86, dict(end, x=(54, 0, 0))), (1.22, dict(hoch, x=(60, 0, 0), fr=F(34, 15, 9))), (1.40, dict(hoch, g=(-6, 22, 42), fl=F(84, -11, 15), x=(66, 0, 0))), (1.47, dict(g=(28, 14, 32), k=(.3, 0, .95), s=(.95, 0, -.3), x=(86, 0, 0))), (1.55, dict(tief, x=(106, 0, 0), fl=F(134, -12), pr=None)), (1.95, dict(tief, x=(108, 0, 0), fr=F(50, 15, 10))), (2.25, dict(fr=F(90, 15, 12)))], False, So), treffer=((.68, .88), (1.45, 1.6)))
    # Speer: zwei Haende, die linke fuehrt vorn
    Sp = dict(RIT, ab=44., bo=(0, 0, -10), bd=(30, 8, 0), rd=(38, 10, 0), kd=(0, 4, 0), g=(4, 24, -30), k=(.97, -.18, .10), s=(.1, 0, -1), fl=F(24, -11), fr=F(-24, 16)); Sp = locker(Sp, True)[0]; neu('M_PRuhe', Auftrag(ruhe, Sp, True, 3.), schleife=True)
    for n, kl, l in (('M_PGeh', 'M2M_GehB', .5), ('M_PLauf', 'M2M_LaufP', .8)): neu(n, Auftrag(zyklus, kl, Sp, True, l, 32, 6), 1., schleife=True); WEG[n] = schritt(kl)
    zur = dict(g=(-14, 25, -20), k=(.99, -.14, .02), s=(0, 0, -1), bd=(44, 4, 0), rd=(50, 4, 0), bo=(-12, 2, -14)); sto = dict(g=(34, 12, -14), k=(.99, -.10, -.08), s=(0, 0, -1), bd=(6, 16, 0), rd=(4, 18, 0), bo=(14, 0, -20))
    neu('M_PStich', folge(1.7, [(.5, dict(zur, x=(-4, 0, 0))), (.68, dict(zur, g=(-17, 25, -19), x=(-6, 0, 0), fl=F(32, -11, 13))), (.80, dict(sto, x=(58, 0, 0), fl=F(94, -12), fr=F(-4, 16, 11), frw=(38, 25, 20))), (1.02, dict(sto, x=(62, 0, 0))), (1.4, dict(fr=F(36, 16, 11), frw=(38, 0, 0)))], True, Sp), treffer=((.70, .88),))
    neu('M_PDoppel', folge(2.3, [(.42, dict(zur, x=(-4, 0, 0))), (.58, dict(zur, fl=F(30, -11, 12), x=(-4, 0, 0))), (.68, dict(sto, x=(34, 0, 0), fl=F(66, -12))), (.82, dict(sto, x=(38, 0, 0))), (1.12, dict(zur, x=(40, 0, 0), fr=F(12, 16, 9))), (1.26, dict(zur, g=(-17, 25, -19), x=(42, 0, 0), fl=F(76, -11, 13))), (1.37, dict(sto, x=(100, 0, 0), fl=F(136, -12), fr=F(42, 16, 11), frw=(38, 25, 20))), (1.65, dict(sto, x=(104, 0, 0))), (2.05, dict(fr=F(80, 16, 11), frw=(38, 0, 0)))], True, Sp), treffer=((.60, .76), (1.28, 1.46)))
    # Schuetze
    Bo = dict(RIT, bo=(0, 0, -6), bd=(24, 5, 0), rd=(24, 9, 0), g=(12, 28, -36), k=(.3, -.2, .9), s=(.9, 0, -.3), sg=(28, -20, -28), sn=(.05, -1, .1), so=(.45, 0, .9)); Bo = locker(Bo, False)[0]; neu('M_BRuhe', Auftrag(ruhe, Bo, False, 3.5), schleife=True); neu('M_BGeh', Auftrag(zyklus, 'M2M_GehB', Bo, False, .6, 32, 4), 1., schleife=True); WEG['M_BGeh'] = schritt('M2M_GehB')
    zie = dict(bd=(48, 2, 0), rd=(58, 0, 0), bo=(-2, 0, -8), sg=(66, -8, 9), sn=(-.1, -1, 0), so=(0, 0, 1), fr=F(-22, 18), fl=F(22, -10)); neu('M_Bogen', folge(3.2, [(.45, dict(g=(-10, 24, 22), k=(-.3, .2, .9), s=(-.4, .3, -.3), bd=(30, 2, 0), rd=(34, 0, 0), pr=(-.2, .9, .3))), (.95, dict(zie, g=(40, 2, 12), k=(0, .1, 1), s=(1, -.1, 0), pr=(-.1, 1, .1))), (1.7, dict(zie, g=(4, 16, 17), k=(0, .1, 1), s=(1, -.1, 0))), (2.2, dict(zie, g=(2, 17, 17), k=(0, .1, 1), s=(1, -.1, 0))), (2.27, dict(zie, g=(-8, 24, 18), k=(0, .3, 1), s=(1, -.2, 0))), (2.7, dict(zie, g=(-4, 26, 6), k=(.2, .1, .9), s=(.9, 0, -.2), pr=None))], False, Bo), treffer=((2.2, 2.24),))
    # Hellebarde der Waechter: weiter Rundschlag, Stich, Schlag von oben
    H = dict(KOE, ab=38., bd=(24, 5, 0), rd=(28, 8, 0), g=(6, 26, -30), k=(.75, -.30, .60), s=(.6, 0, -.75)); H = locker(H, True)[0]; neu('M_HRuhe', Auftrag(ruhe, H, True, 4.), schleife=True); neu('M_HGeh', Auftrag(zyklus, 'M2M_GehK_Fwd', H, True, .7, 40, 0), 1., schleife=True); WEG['M_HGeh'] = schritt('M2M_GehK_Fwd')
    a1 = dict(g=(-8, 32, -10), k=(-.35, .92, .12), s=(.9, .35, 0), bd=(46, 4, 3), rd=(60, 6, 3), bo=(-10, 4, -14)); a2 = dict(g=(30, 14, -24), k=(.97, .10, -.2), s=(.1, -1, 0), bd=(2, 13, 0), rd=(0, 16, 0), bo=(8, 0, -20)); a3 = dict(g=(18, -10, -22), k=(.10, -.98, -.12), s=(-1, -.1, 0), bd=(-30, 11, -3), rd=(-42, 14, -3), bo=(6, -3, -18))
    neu('M_HRund', folge(2.6, [(.7, dict(a1, x=(-6, 0, 0))), (1.02, dict(a1, rd=(64, 5, 3), fl=F(30, -14, 15), x=(-4, 0, 0))), (1.12, dict(g=(10, 30, -18), k=(.45, .88, -.1), s=(.88, -.45, 0), x=(22, 0, 0))), (1.20, dict(a2, x=(48, 0, 0), fl=F(76, -15))), (1.33, dict(a3, x=(62, 0, 0))), (1.75, dict(a3, x=(64, 0, 0), fr=F(0, 18, 10))), (2.2, dict(fr=F(44, 18, 13)))], True, H), treffer=((1.08, 1.36),))
    neu('M_HStich', folge(2.1, [(.6, dict(g=(-14, 27, -18), k=(.99, -.12, .05), s=(0, 0, -1), bd=(48, 4, 0), rd=(54, 4, 0), bo=(-14, 3, -18), x=(-8, 0, 0))), (.86, dict(g=(-17, 27, -17), k=(.99, -.12, .05), s=(0, 0, -1), fl=F(28, -14, 14), x=(-10, 0, 0))), (1.0, dict(g=(34, 13, -16), k=(.99, -.08, -.1), s=(0, 0, -1), bd=(4, 18, 0), rd=(0, 18, 0), bo=(18, 0, -26), x=(110, 0, 0), fl=F(148, -15), fr=F(30, 18, 13), frw=(40, 30, 25))), (1.3, dict(x=(118, 0, 0), g=(33, 13, -17), bo=(18, 0, -26))), (1.75, dict(fr=F(94, 18, 11), frw=(40, 0, 0)))], True, H), treffer=((.88, 1.1),))
    neu('M_HOben', folge(2.9, [(.7, dict(g=(2, 20, 24), k=(-.45, .15, .88), s=(.88, 0, .45), bd=(22, -6, 0), rd=(26, -14, 0), bo=(-8, 0, -4))), (1.15, dict(g=(-2, 20, 28), k=(-.72, .15, .68), s=(.68, 0, .72), bd=(24, -8, 0), rd=(28, -18, 0), bo=(-10, 0, -4), fl=F(32, -14, 18), x=(0, 0, 0))), (1.25, dict(g=(20, 16, 20), k=(.35, 0, .93), s=(.93, 0, -.35), x=(34, 0, 0))), (1.34, dict(g=(34, 8, -28), k=(.93, -.03, -.36), s=(-.36, 0, -.93), bd=(0, 20, 0), rd=(-4, 32, 0), bo=(10, 0, -30), x=(66, 0, 0), fl=F(96, -15))), (1.95, dict(g=(33, 8, -29), k=(.93, -.03, -.36), s=(-.36, 0, -.93), bd=(0, 20, 0), rd=(-4, 31, 0), bo=(10, 0, -29), x=(68, 0, 0), fr=F(4, 18, 10))), (2.5, dict(fr=F(48, 18, 13)))], True, H), treffer=((1.22, 1.40),))
# ---------- Dash, Greifhaken und Lady Gwen ----------
def stossdash(i, R):
    """Kurzer Ruck in eine von acht Richtungen, der Koerper bleibt auf der Stelle; den Weg legt das Spiel zurueck und mischt zwei Nachbarn zu jedem Winkel"""
    w = 2 * pi * i / 8; x, y = np.cos(w), np.sin(w); l = i in (0, 5, 6, 7); a = np.array; d = a([x, y]); bd0, rd0, bo0 = a(R['bd'], float), a(R['rd'], float), a(R['bo'], float)
    def fuss(v, tr, zv, zt):  # v: wie weit das vordere, tr: das hintere Bein vom Becken weg steht
        q = -d * .12; L = d * v if l else -d * tr; Rr_ = -d * tr if l else d * v; sl, sr = a([3, -10.]), a([-4, 12.]); L = L + sl + q; Rr_ = Rr_ + sr + q; return dict(fl=(*L, zv if l else zt), fr=(*Rr_, zt if l else zv))
    k = lambda bo, bd, rd, **m: dict(dict(bo=bo0 + a(bo), bd=bd0 + a(bd), rd=rd0 + a(rd)), **m); hinten = dict(flw=(-6, 34, 26)) if not l else dict(frw=(24, 34, 26)); flach = dict(flw=(-6, 0, 0)) if not l else dict(frw=(30, 6, 4))
    return [(.05, k((x * 7, y * 7, -9), (0, 5 + 5 * x, 5 * y), (-4 * y, 6 + 8 * x, 9 * y), kd=(0, -6, 0), **fuss(20, 20, 10, 8.6))), (.13, k((x * 9, y * 9, -7), (0, 4 + 9 * x, 8 * y), (-8 * y, 4 + 18 * x, 18 * y), kd=(0, -6 - 5 * x, 0), **fuss(41, 43, 15, 17), **hinten)),
        (.23, k((-x * 1, -y * 1, -11), (0, 5 + 1 * x, 2 * y), (-4 * y, 6 + 3 * x, 3 * y), kd=(0, -4, 0), **fuss(43, 33, 8.24, 13), **hinten)), (.33, k((-x * 4, -y * 4, -12), (0, 6 - 4 * x, -4 * y), (2 * y, 7 - 5 * x, -6 * y), kd=(0, 0, 0), **fuss(30, 20, 8.24, 9), **flach)), (.44, k((-x * 2, -y * 2, -5), (0, 2, -1 * y), (0, 3, -2 * y)))]
def dashes(v, zwei, R):
    arm_ = dict(g=(-2, 37, -37), k=(.36, .46, -.72), s=(-.75, .1, -.55), sg=(20, -24, -16), sn=(.50, -.86, .06))
    for i in range(8):
        K = stossdash(i, R)
        if not zwei: K = [(t, dict(k, **arm_) if .04 < t < .3 else k) for t, k in K]
        neu(f'{v}_Dash{i}', folge0(.56, K, zwei, R))
KNIEPOL = dict(kl=(1, -.12, .12), kr=(.85, .5, .12))
def frei_(dauer, keys, stand, zwei=False, ring=False):
    """wie folge, aber mit freien Knierichtungen (kl, kr) und ohne Rueckkehr in den Stand: Sitzen, Aufstehen, Springen, Haengen"""
    n = int(round(dauer * FPS)) + 1; T = np.linspace(0, dauer, n); B = dict(stand, **KNIEPOL); B['x'] = (0, 0, 0); K = {}
    for c in KAN + ('kl', 'kr'):
        if c in B: st = [(t, k[c]) for t, k in keys if c in k]; st = st if st and st[0][0] < 1e-6 else [(0., B[c])] + st; y = np.array([v for _, v in st], float); K[c] = pchip([t for t, _ in st] + ([dauer + 1e-3] if st[-1][0] < dauer else []), np.vstack([y] + ([y[-1:]] if st[-1][0] < dauer else [])), T)
    ps = [dict(B, **{c: K[c][i] for c in K}) for i in range(n)]; [p.update(pr=None) for p in ps]; hs = setze_rumpf(ps)
    for h, p in zip(hs, ps):
        for x in 'lr': h.bein(x, p['f' + x], *p['f' + x + 'w'], pol=p['k' + x])
    A = np.array([h.fertig() for h in arme(hs, ps, zwei, ring)]); A[:, 0, :3] = C(K['x'])
    if ring: A[-1] = A[0]
    return A
def frei(*a): return Auftrag(frei_, *a)
def seil(R):
    """Greifhaken des Ritters: werfen, am Seil fliegen, landen, von oben zustossen"""
    zeig = dict(sg=(40, -20, 30), sn=(-.3, -.8, -.5), so=(-.5, -.4, .8)); zieh = dict(sg=(8, -14, 60), sn=(-.2, -.9, -.2), so=(-.1, -.1, 1))
    neu('R_Hakenwurf', frei(.55, [(.14, dict(sg=(-4, -38, -10), bd=(-10, 4, 0), rd=(-26, 4, 0), bo=(-5, 0, -13))), (.27, dict(zeig, bd=(18, -6, 0), rd=(30, -10, 0), kd=(0, -22, 0), bo=(5, 0, -5))), (.42, dict(zeig, sg=(36, -18, 34), bo=(0, 0, -20), bd=(18, 6, 0), rd=(26, 2, 0), kd=(0, -26, 0))), (.55, dict(zieh, bo=(3, 0, -2), bd=(10, 6, 0), rd=(14, 4, 0), kd=(0, -24, 0), fl=(12, -11, 9), fr=(-22, 13, 14), frw=(16, 40, 25)))], R))
    hang = dict(zieh, bo=(0, 0, 0), bd=(6, 16, 0), rd=(10, 10, 0), kd=(0, -30, 0), g=(-12, 40, -34), k=(.1, .35, -.92), s=(-.9, .1, -.3), kl=(1, -.15, .3), kr=(1, .2, .1))
    neu('R_Seilflug', Auftrag(frei_, 1., [(t, dict(hang, fl=(4 + 7 * np.sin(2 * pi * t), -9, 30 + 3 * np.sin(2 * pi * t)), flw=(-4, 40, 10), fr=(-34 - 6 * np.sin(2 * pi * t), 11, 22), frw=(8, 62, 10))) for t in (0, .25, .5, .75, 1.)], R, False, True), schleife=True)
    neu('R_Landung', folge0(.62, [(0, dict(bo=(2, 0, -10), bd=(8, 10, 0), rd=(10, 8, 0), sg=(26, -22, 10), g=(2, 40, -26))), (.10, dict(bo=(2, 0, -36), bd=(10, 16, 0), rd=(8, 20, 0), fl=(26, -13, 8.24), fr=(-32, 15, 12), frw=(20, 40, 30), g=(6, 40, -24), sg=(24, -28, -14))), (.26, dict(bo=(1, 0, -30), rd=(8, 18, 0)))], False, R))
    hoch = dict(g=(0, 20, 42), k=(-.80, .08, .6), s=(.6, 0, .8), bd=(12, -10, 0), rd=(14, -20, 0), bo=(0, 0, 0), kd=(0, 18, 0), sg=(30, -24, 0), sn=(.5, -.86, .06))
    neu('R_Sprunghieb', frei(1.75, [(.16, dict(bo=(-2, 0, -34), bd=(12, 18, 0), rd=(8, 22, 0), g=(-6, 38, -20), k=(-.2, .5, -.8), kd=(0, -6, 0))), (.34, dict(hoch, bo=(4, 0, 4), fl=(24, -10, 34), fr=(-26, 13, 22), frw=(14, 60, 10), flw=(-4, 20, 0), kl=(1, -.1, .5))), (.78, dict(hoch, fl=(30, -11, 40), fr=(-34, 14, 28), frw=(14, 66, 10), flw=(-4, 10, 0), kl=(1, -.1, .6), rd=(16, -26, 0), bo=(2, 0, 0))), (.88, dict(g=(46, 4, 2), k=(.72, 0, -.69), s=(-.69, 0, -.72), rd=(-4, 26, 0), bd=(-2, 18, 0), bo=(8, 0, -26), fl=(38, -13, 10), flw=(-6, 0, 0), fr=(-34, 16, 13), frw=(34, 45, 32), kl=(1, -.12, .12), kd=(0, 20, 0))),
        (.95, dict(g=(38, 0, -36), k=(.62, -.05, -.78), s=(-.78, 0, -.62), rd=(-10, 38, 0), bd=(-8, 22, 0), bo=(8, 0, -40), sg=(4, -36, -10), kd=(0, 6, 0))), (1.28, dict(g=(37, 0, -36), k=(.62, -.05, -.78), s=(-.78, 0, -.62), rd=(-10, 36, 0), bd=(-8, 20, 0), bo=(7, 0, -39), sg=(4, -36, -12), sn=(.3, -.95, .1), kd=(0, 0, 0), fl=(38, -13, 8.24), fr=(-34, 16, 13), frw=(34, 45, 32))), (1.75, dict(R, fl=(22, -11, 8.24), fr=(-17, 15, 8.24), kd=(0, 0, 0)))], R), treffer=((.80, .97),))
GWE = dict(RIT, dolch=1, bo=(0, 0, -4), bd=(22, 1, 0), rd=(14, 3, 0), kd=(0, 2, 0), fl=(15, -6, 8.24), fr=(-16, 10, 8.24), flw=(-4, 0, 0), frw=(44, 0, 0), g=(15, 32, -42), k=(.72, .22, -.64), s=(-.64, 0, -.72), sg=(14, -31, -42), sn=(.2, -.98, 0), so=(.72, .12, -.66))
def gwen():
    """Lady Gwen: Saebel rechts, Dolch links (Griff wie beim Schild: so zeigt die Klinge, sn der Handruecken)"""
    GWE.update(locker(GWE, False)[0]); R = GWE; F = lambda f, r, u=8.24: (f, r, u); neu('G_Ruhe', Auftrag(ruhe, R, False, 4.5), schleife=True)
    lauf = dict(R, g=(-4, 38, -40), k=(.10, .42, -.90), s=(-.9, .1, -.4), sg=(-2, -37, -40), sn=(-.1, -.98, .1), so=(.0, -.3, -.95))
    for i, r in enumerate(RICHT): neu(f'G_Geh{i}', Auftrag(zyklus, 'M2M_GehG_' + r, R, False, .7, 32, 2, None, 0., 4.), 1., schleife=True); WEG[f'G_Geh{i}'] = schritt('M2M_GehG_' + r)
    neu('G_Lauf', Auftrag(zyklus, 'M2M_LaufF', lauf, False, .8, 32, 12, None, 0., 5.), 1., schleife=True); WEG['G_Lauf'] = schritt('M2M_LaufF') * 1.1
    # Sessel: Beine uebereinander, Haende im Schoss, Hut im Gesicht. Der Sitz liegt 42 cm hinter ihrem Standpunkt
    sitz = dict(bo=(-44, 0, -41), bd=(0, -12, 0), rd=(0, 8, 2), kd=(-4, 40, 5), fl=(3, -7, 8.24), flw=(-8, 0, 0), fr=(17, -9, 33), frw=(-6, -24, 0), kl=(1, -.1, .4), kr=(.55, .12, 1), g=(23, 5, -31), k=(.14, -.88, .46), s=(.9, .1, .2), sg=(27, -5, -27), sn=(.88, -.42, .2), so=(.2, .55, .5))
    neu('G_Sitzen', Auftrag(frei_, 5., [(5. * i / 8, dict(sitz, rd=(0, 8 + 1.3 * np.sin(2 * pi * i / 8), 2), kd=(-4, 40 + 1.2 * np.sin(2 * pi * i / 8 - .6), 5))) for i in range(9)], R, False, True), schleife=True)
    neu('G_Aufstehen', frei(9.6, [(0, sitz), (1.1, sitz), (2.5, dict(sitz, kd=(2, 4, 0), rd=(0, 6, 0))), (3.2, dict(sitz, kd=(2, -2, 0), rd=(0, 8, 0), fr=(24, 0, 30), frw=(4, -10, 0), kr=(.8, .25, .8))), (4.0, dict(sitz, kd=(0, -2, 0), rd=(0, 18, 0), bo=(-41, 0, -41), fr=(-8, 11, 8.24), frw=(26, 0, 0), kr=(.9, .4, .2), kl=(1, -.12, .15), fl=(9, -7, 8.24), g=(26, 10, -29), k=(.22, -.80, .52), sg=(24, -14, -36), sn=(.6, -.78, .1), so=(.4, .3, -.6))),
        (5.0, dict(bo=(-30, 0, -34), bd=(4, 14, 0), rd=(4, 24, 0), kd=(0, -10, 0), g=(26, 20, -33), k=(.62, -.42, .40), sg=(16, -26, -40), sn=(.3, -.95, 0), so=(.6, .15, -.7))), (6.6, dict(bo=(-6, 0, -13), bd=(10, 10, 0), rd=(8, 14, 0), kd=(0, 0, 0), kr=(.85, .5, .12), kl=(1, -.12, .12), fl=(12, -6, 8.24), flw=(-4, 0, 0), g=(20, 28, -38), k=(.80, .05, -.25))), (7.5, dict(bo=(0, 0, -4), bd=(16, 0, 0), rd=(10, 2, 0), kd=(0, 14, 0), g=(27, 8, -20), k=(.35, -.72, .50), s=(.8, .4, 0), sg=(25, -10, -10), sn=(.90, -.2, .1), so=(.1, .75, -.5))), (8.0, dict(kd=(0, 6, 0), rd=(12, 0, 0), g=(29, 12, -19), k=(.55, -.62, .50), sg=(26, -14, -10))), (8.35, dict(bd=(20, 0, 0), rd=(16, -2, 0), g=(16, 44, -22), k=(.45, .75, -.35), s=(-.3, 0, -.9), sg=(14, -44, -22), sn=(-.3, -.8, .5), so=(.4, -.75, -.45), kd=(0, -4, 0))), (9.6, dict(R, fr=(-16, 10, 8.24), frw=(44, 0, 0)))], R))
    a1 = dict(g=(0, 41, 3), k=(-.52, .78, .35), s=(-.7, -.6, .1), bd=(38, 2, 3), rd=(40, 2, 4), bo=(-5, 2, -9), sg=(26, -22, -18)); m1 = dict(g=(48, 13, -12), k=(.98, .14, -.05), s=(.1, -1, -.1), bd=(-2, 9, -2), rd=(-12, 11, -3), bo=(7, -2, -13)); e1 = dict(g=(26, -25, -20), k=(.10, -.97, -.12), s=(-1, -.1, -.1), bd=(-18, 8, -3), rd=(-32, 9, -4), bo=(5, -2, -12), sg=(2, -45, -6), sn=(-.95, .25, 0), so=(-.25, -.93, .25))
    ml = dict(sg=(46, -16, -8), sn=(0, -1, 0), so=(1, .02, .05), bd=(4, 9, 2), rd=(8, 11, 3), g=(8, 14, -34), k=(.45, .4, -.75), s=(-.8, 0, -.5), bo=(7, 1, -13)); el = dict(sg=(32, 20, -12), sn=(.90, -.42, 0), so=(.42, .90, .05), bd=(24, 7, 3), rd=(34, 8, 4), g=(-6, 40, -26), k=(-.3, .75, -.55), s=(-.6, -.5, -.5), bo=(4, 2, -11))
    zur = dict(g=(-12, 30, -8), k=(1, -.12, .06), s=(0, 0, -1), bd=(48, 3, 0), rd=(48, 4, 0), bo=(-10, 2, -15), sg=(34, -16, -10), sn=(.3, -.95, 0), so=(.9, .3, .2)); sto = dict(g=(56, 6, -6), k=(1, -.04, .0), s=(0, 0, -1), bd=(-14, 15, 0), rd=(-26, 15, 0), bo=(18, 0, -23), sg=(-8, -38, -20), sn=(-.4, -.9, 0), so=(-.8, -.4, -.3))
    neu('G_Trio', folge(1.95, [(.34, dict(a1, x=(0, 0, 0), fl=F(28, -8, 12))), (.42, dict(m1, x=(38, 0, 0), fl=F(60, -9))), (.51, dict(e1, x=(52, 0, 0), fr=F(8, 12, 11))), (.66, dict(e1, x=(58, 0, 0), fr=F(56, 13, 13))), (.75, dict(ml, x=(92, 0, 0), fr=F(106, 11), frw=(30, 0, 0))), (.85, dict(el, x=(104, 0, 0), fl=F(70, -8, 10))), (1.10, dict(zur, x=(106, 0, 0), fl=F(122, -8, 12))), (1.20, dict(sto, x=(168, 0, 0), fl=F(208, -9), fr=F(112, 13, 13), frw=(40, 34, 26))), (1.42, dict(sto, x=(172, 0, 0))), (1.72, dict(fr=F(150, 11, 11), frw=(44, 0, 0)))], False, R), treffer=((.36, .50), (.68, .84), (1.12, 1.28)))
    hk = dict(g=(44, 8, -4), k=(.86, .1, .48), s=(-.48, 0, .86), bd=(6, 4, 0), rd=(8, 2, 0), bo=(8, 0, -9)); hr = dict(g=(14, 40, 26), k=(-.25, .70, .66), s=(-.8, -.4, .1), bd=(26, -2, 2), rd=(34, -8, 3), bo=(3, 1, -6))
    hoch = dict(g=(0, 20, 41), k=(-.72, .10, .68), s=(.68, 0, .72), sg=(4, -20, 40), sn=(-.2, -.97, 0), so=(-.66, .1, .74), bd=(6, -8, 0), rd=(6, -18, 0), bo=(-4, 0, -4), kd=(0, 6, 0)); tief = dict(g=(44, 8, -34), k=(.86, -.05, -.5), s=(-.5, 0, -.86), sg=(43, -10, -34), sn=(0, -1, 0), so=(.84, .08, -.54), bd=(0, 18, 0), rd=(0, 32, 0), bo=(10, 0, -27))
    neu('G_Reigen', folge(3.0, [(.30, dict(a1, x=(0, 0, 0), fl=F(26, -8, 12))), (.38, dict(m1, x=(34, 0, 0), fl=F(56, -9))), (.47, dict(e1, x=(46, 0, 0), fr=F(6, 12, 11))), (.60, dict(e1, x=(52, 0, 0), fr=F(50, 13, 13))), (.68, dict(ml, x=(82, 0, 0), fr=F(98, 11), frw=(30, 0, 0))), (.78, dict(el, x=(94, 0, 0), fl=F(62, -8, 10))), (.98, dict(e1, sg=(10, -40, -20), so=(.5, -.5, -.6), sn=(-.2, -.9, .3), x=(98, 0, 0), fl=F(110, -8, 12))), (1.07, dict(hk, x=(132, 0, 0), fl=F(152, -9))), (1.17, dict(hr, x=(142, 0, 0), fr=F(100, 12, 10))), (1.40, dict(a1, x=(146, 0, 0), fr=F(134, 13, 11))), (1.48, dict(m1, x=(172, 0, 0), fr=F(188, 11), frw=(30, 0, 0))), (1.57, dict(e1, x=(182, 0, 0), fl=F(150, -8, 10))), (1.86, dict(hoch, x=(188, 0, 0), fl=F(200, -8, 16))), (2.02, dict(hoch, x=(196, 0, 0), fl=F(214, -8, 18))), (2.12, dict(tief, x=(240, 0, 0), fl=F(272, -9), fr=F(186, 13, 12), frw=(40, 30, 24))), (2.45, dict(tief, x=(242, 0, 0))), (2.76, dict(fr=F(222, 11, 11), frw=(44, 0, 0)))], False, R), treffer=((.32, .46), (.61, .77), (1.0, 1.16), (1.42, 1.56), (2.04, 2.18)))
    neu('G_Stich', folge(1.55, [(.40, dict(zur, x=(-14, 0, 0), fr=F(-44, 12, 9))), (.55, dict(zur, g=(-14, 31, -7), bo=(-12, 2, -19), x=(-16, 0, 0), fl=F(10, -8, 12))), (.68, dict(sto, x=(250, 0, 0), fl=F(292, -9), fr=F(196, 13, 13), frw=(40, 36, 28))), (.92, dict(sto, x=(286, 0, 0), fl=F(326, -9), fr=F(230, 13, 12))), (1.28, dict(fr=F(268, 11, 11), frw=(44, 0, 0)))], False, R), treffer=((.56, .78),))
    weit = dict(g=(30, 42, -10), k=(.35, .93, .0), s=(-.93, .35, 0), sg=(18, -46, -8), sn=(-.55, .1, .8), so=(-.1, -.98, .1), bo=(0, 0, -15), bd=(0, 4, 0), rd=(8, 8, 0)); neu('G_Wirbel', folge(1.7, [(.36, dict(weit, g=(-2, 42, -4), k=(-.45, .88, .1), bd=(34, 4, 0), rd=(38, 5, 0), bo=(-4, 0, -17))), (.50, dict(weit, fl=F(14, -16, 9), fr=F(-14, 18, 9), x=(20, 0, 0))), (1.02, dict(weit, x=(150, 0, 0), fl=F(164, -16, 9), fr=F(136, 18, 9))), (1.18, dict(e1, x=(166, 0, 0))), (1.42, dict(x=(168, 0, 0)))], False, R), treffer=((.46, .74), (.80, 1.08)))
    neu('G_Sprung', folge(1.85, [(.34, dict(bo=(-4, 0, -34), bd=(16, 18, 0), rd=(10, 22, 0), g=(-6, 38, -30), k=(-.2, .5, -.8), sg=(-4, -38, -30), so=(-.2, -.4, -.9), x=(0, 0, 0))), (.50, dict(hoch, bo=(2, 0, 4), x=(50, 0, 90), fl=F(66, -9, 120), fr=F(24, 12, 104), frw=(30, 50, 20), flw=(-4, 20, 0))), (.74, dict(hoch, x=(170, 0, 150), fl=F(192, -9, 188), fr=F(140, 12, 172), frw=(30, 60, 20), flw=(-4, 10, 0))), (.92, dict(hoch, rd=(6, -8, 0), x=(262, 0, 60), fl=F(294, -9, 72), fr=F(232, 12, 78))), (1.0, dict(tief, bo=(8, 0, -38), x=(292, 0, 0), fl=F(326, -9), flw=(-4, 0, 0), fr=F(254, 14, 12), frw=(40, 40, 30))), (1.32, dict(tief, bo=(8, 0, -36), x=(294, 0, 0))), (1.6, dict(fr=F(276, 11, 11), frw=(44, 0, 0)))], False, R), treffer=((.90, 1.06),))
    neu('G_Rueck', folge(1.15, [(.16, dict(a1, bo=(2, 0, -22), x=(6, 0, 0))), (.28, dict(m1, x=(-30, 0, 16), fl=F(-8, -9, 34), fr=F(-52, 12, 26), frw=(40, 30, 20))), (.40, dict(e1, x=(-150, 0, 22), fl=F(-132, -9, 40), fr=F(-178, 12, 34))), (.58, dict(bo=(4, 0, -26), rd=(4, 16, 0), x=(-250, 0, 0), fl=F(-226, -8), fr=F(-276, 12), frw=(44, 0, 0))), (.85, dict(bo=(0, 0, -12), x=(-262, 0, 0), fl=F(-246, -6, 8.24)))], False, R), treffer=((.20, .38),))
    neu('G_Schatten', folge(.5, [(.10, dict(bo=(0, 0, -30), bd=(10, 14, 0), rd=(20, 24, 0), kd=(0, 10, 0), g=(4, 34, -36), sg=(20, 6, -8), sn=(.95, .1, .2), so=(.1, .9, .3))), (.24, dict(bo=(0, 0, -34), rd=(24, 28, 0), kd=(0, 20, 0))), (.36, dict(bo=(2, 0, -16)))], False, R))
    neu('G_Treffer', folge(.42, [(.06, dict(rd=(-12, -18, -7), bd=(8, -6, -3), bo=(-8, 0, -9), kd=(10, -16, -5), x=(-10, 0, 0))), (.18, dict(rd=(-4, -8, -4), x=(-20, 0, 0), bo=(-8, 0, -11), fr=F(-38, 12, 9)))], False, R))
    kn = dict(bo=(-4, 0, -45), bd=(8, 12, 0), rd=(6, 26, 4), kd=(4, 28, 4), fl=F(30, -10), fr=F(-46, 12, 13), frw=(10, 58, 45), g=(28, 30, -30), k=(.35, .25, -.9), s=(-.8, 0, -.3), sg=(26, -10, -26), sn=(.6, -.75, .1), so=(.4, .35, -.8))
    neu('G_Bruch', folge(4.2, [(.12, dict(bd=(10, -10, 4), rd=(-24, -24, -8), bo=(-10, 0, -9), kd=(-10, -26, 0), g=(-2, 46, -10), k=(.3, .9, .2), sg=(-4, -46, -8), so=(.2, -.9, .3), sn=(-.6, .1, .7), x=(-14, 0, 0), fr=F(-52, 14, 9))), (.52, dict(kn, x=(-16, 0, 0), fl=F(14, -10), fr=F(-62, 12, 13))), (2.0, dict(kn, rd=(6, 30, 4), bo=(-4, 0, -46), x=(-16, 0, 0))), (3.4, dict(kn, rd=(6, 24, 2), kd=(2, 6, 0), x=(-16, 0, 0)))], False, R))
    neu('G_Kritgetroffen', folge(2.3, [(0, kn), (.12, dict(kn, rd=(-6, -12, -4), kd=(0, -30, 0), bo=(-8, 0, -41))), (.6, dict(kn, rd=(2, 4, 0), kd=(0, -14, 0))), (1.15, dict(kn, rd=(10, 36, 6), kd=(6, 34, 8), bo=(-6, 0, -47))), (1.75, dict(kn, bo=(-2, 0, -26), fr=F(-36, 12, 12), frw=(14, 45, 35), kd=(0, 0, 0)))], False, R))
    neu('G_Phase', folge(3.4, [(.5, dict(bo=(-2, 0, -20), rd=(4, 24, 0), bd=(14, 8, 0), kd=(0, 20, 0))), (1.3, dict(bo=(0, 0, -5), bd=(8, -2, 0), rd=(6, -4, 0), kd=(0, 8, 0), sg=(30, -6, 20), sn=(.8, -.5, .3), so=(-.2, .2, .95), g=(6, 42, -34), k=(.2, .55, -.8))), (2.2, dict(kd=(0, 26, 0), rd=(6, 6, 0), sg=(26, -4, 14))), (2.7, dict(bo=(0, 0, -22), rd=(16, 20, 0), kd=(0, 26, 0), sg=(20, 6, -8)))], False, R))
    neu('G_Tod', frei(6.0, [(.18, dict(rd=(-14, -26, -8), bd=(14, -8, 0), bo=(-10, 0, -8), kd=(0, -34, 0), g=(-2, 44, -14), k=(.3, .85, .1), sg=(-2, -44, -14), fr=(-40, 13, 9))), (1.0, dict(kn, kd=(0, 6, 6), rd=(4, 10, 4))), (2.2, dict(kn, rd=(2, 0, 0), kd=(0, -26, 0), sg=(24, -16, -14))), (3.4, dict(kn, rd=(2, 2, 0), kd=(0, -30, 0))), (5.0, dict(kn, rd=(4, 38, 4), kd=(0, 52, 6), bo=(-6, 0, -47))), (6.0, dict(kn, rd=(4, 42, 4), kd=(0, 56, 6), bo=(-6, 0, -48)))], R))
# ---------- Osric: erst Bestie mit Klauen, dann beidhaendig mit dem Mondlichtschwert ----------
BST = dict(RIT, dolch=1, kralle=1, bo=(-10, 0, -27), bd=(10, 30, 0), rd=(6, 34, 0), kd=(0, 2, 0), fl=(20, -15, 14), fr=(-20, 17, 14), flw=(-10, 30, 24), frw=(28, 34, 26), g=(30, 27, -36), k=(.30, -.92, .25), s=(.50, -.05, -.86), sg=(36, -25, -33), so=(.30, .92, .25), sn=(.50, .05, -.86))
OSS = dict(KOE, bo=(-6, 0, -20), bd=(14, 18, 0), rd=(10, 24, 0), kd=(0, 4, 0), fl=(20, -16, 13), fr=(-22, 19, 14), flw=(-10, 26, 20), frw=(34, 34, 26), g=(30, 15, -26), k=(.66, .28, -.60), s=(-.6, 0, -.7), ab=-15.)
def klaue(v, g, k, s):
    """Klaue: g Hand ab Brust, k Daumenseite, s wohin die Finger zeigen. (vorn, aussen, oben); v 1 rechts, -1 links"""
    m = lambda a: (a[0], a[1] * v, a[2]); return dict(g=m(g), k=m(k), s=m(s)) if v > 0 else dict(sg=m(g), so=m(k), sn=m(s))
def beide(*a): return dict(klaue(1, *a), **klaue(-1, *a))
def osric():
    BST.update(locker(BST, False)[0]); OSS.update(locker(OSS, True)[0]); B = BST; R = OSS; F = lambda f, r, u=14: (f, r, u); hoch0 = lambda f, r, u=8.24: (f, r, u)
    # ---- Bestie
    neu('O_Ruhe', Auftrag(ruhe, B, False, 3.2), schleife=True)
    for i, r in enumerate(RICHT): neu(f'O_Geh{i}', Auftrag(zyklus, 'M2M_GehK_' + r, dict(B, g=(26, 26, -40), sg=(28, -26, -40)), False, 1., 36, 44, None, 0., 7.), 1., schleife=True); WEG[f'O_Geh{i}'] = schritt('M2M_GehK_' + r)
    # Hetzen auf allen vieren: Hinterlaeufe stossen ab, Streckung, Klauen greifen, Hinterlaeufe ziehen unter den Leib
    vor = beide((40, 15, -18), (.1, -.97, .1), (.90, 0, -.35)); unter = beide((10, 17, -50), (.1, -.97, .1), (.4, 0, -.9)); hin_ = beide((-8, 20, -44), (.1, -.95, .1), (-.4, 0, -.9)); kn_ = dict(kl=(1, -.35, .15), kr=(1, .35, .15))
    lauf = [(0, dict(vor, **kn_, bo=(0, 0, -36), bd=(0, 64, 0), rd=(0, 12, 0), kd=(0, 8, 0), fl=(-48, -13, 20), fr=(-58, 14, 17), flw=(-4, 62, 30), frw=(4, 66, 30))), (.14, dict(vor, **kn_, bo=(0, 0, -24), bd=(0, 72, 0), rd=(0, 6, 0), kd=(0, 4, 0), fl=(-62, -13, 42), fr=(-70, 14, 46), flw=(-4, 88, 30), frw=(4, 92, 30))), (.28, dict(unter, **kn_, bo=(0, 0, -34), bd=(0, 84, 0), rd=(0, 16, 0), kd=(0, 14, 0), fl=(-26, -16, 50), fr=(-34, 17, 52), flw=(-4, 70, 20), frw=(4, 74, 20))), (.42, dict(hin_, **kn_, bo=(0, 0, -40), bd=(0, 74, 0), rd=(0, 38, 0), kd=(0, 20, 0), fl=(30, -20, 24), fr=(22, 21, 28), flw=(-6, 24, 10), frw=(6, 28, 10))), (.52, dict(beide((16, 20, -30), (.1, -.97, .1), (.7, 0, -.7)), **kn_, bo=(0, 0, -44), bd=(0, 62, 0), rd=(0, 30, 0), kd=(0, 10, 0), fl=(14, -18, 14), fr=(6, 19, 14), flw=(-6, 30, 24), frw=(6, 34, 24)))]
    neu('O_Lauf', Auftrag(frei_, .66, lauf + [(.66, lauf[0][1])], B, False, True), schleife=True); WEG['O_Lauf'] = 290
    kau = dict(beide((26, 15, -38), (.3, -.9, .1), (.5, -.1, -.85)), bo=(-12, 0, -50), bd=(0, 46, 0), rd=(0, 34, 0), kd=(0, 52, 0), fl=(16, -18, 14), fr=(-12, 20, 15), flw=(-14, 34, 26), frw=(20, 46, 34), kl=(1, -.5, .2), kr=(1, .6, .2))
    neu('O_Kauern', Auftrag(frei_, 3., [(t, dict(kau, kd=(6 * np.sin(2 * pi * t / 3), 52 + 9 * np.sin(4 * pi * t / 3), 5 * np.sin(2 * pi * t / 3 + 1)), rd=(0, 34 + 4 * np.sin(4 * pi * t / 3), 0), g=(26 + 4 * np.sin(4 * pi * t / 3), 15, -38 + 4 * np.sin(4 * pi * t / 3)))) for t in np.linspace(0, 3, 13)], B, False, True), schleife=True)
    bru = dict(beide((8, 50, -14), (.55, -.2, .8), (.3, .8, -.35)), bo=(-2, 0, -12), bd=(0, 8, 0), rd=(0, -6, 0), kd=(0, -34, 0)); gel = dict(beide((22, 36, -36), (.4, -.8, .4), (.6, .1, -.8)), bd=(0, 34, 0), rd=(0, 38, 0), bo=(-10, 0, -34), kd=(0, 14, 0))
    neu('O_Erwachen', frei(6.2, [(0, kau), (.7, dict(kau, kd=(0, 30, 0), rd=(0, 30, 0))), (1.3, dict(kau, kd=(34, -2, -10), rd=(10, 26, 0))), (2.2, dict(kau, kd=(38, -6, -14), rd=(12, 24, 0))), (3.0, dict(B, kl=(1, -.3, .15), kr=(1, .5, .15), kd=(0, 8, 0))), (3.5, dict(gel, kl=(1, -.3, .15), kr=(1, .5, .15))), (3.85, bru), (4.5, dict(bru, kd=(-8, -38, 4), rd=(-5, -9, 0))), (5.1, dict(bru, kd=(8, -36, -4), rd=(5, -7, 0))), (6.2, B)], B))
    neu('O_Bruell', folge(2.3, [(.38, gel), (.62, bru), (1.1, dict(bru, kd=(-8, -38, 4), rd=(-5, -9, 0))), (1.6, dict(bru, kd=(8, -35, -4), rd=(5, -7, 0)))], False, B))
    W = lambda v, **q: dict(klaue(v, (-4, 50, 8), (.25, -.1, .95), (.1, .97, .15)), bd=(30 * v, 18, 3 * v), rd=(44 * v, 24, 4 * v), bo=(-12, 3 * v, -26), kd=(0, 4, 0), **q); M_ = lambda v, **q: dict(klaue(v, (50, 12, -16), (.1, .0, 1), (1, -.05, -.1)), bd=(0, 28, -2 * v), rd=(-6 * v, 32, -3 * v), bo=(6, 0, -28), **q); E_ = lambda v, **q: dict(klaue(v, (26, -26, -30), (.1, .1, .98), (.1, -.98, -.2)), bd=(-22 * v, 26, -3 * v), rd=(-42 * v, 30, -5 * v), bo=(4, -3 * v, -27), **q)
    sl = beide((6, 24, 42), (.15, -.95, .2), (-.35, .1, .93)); nie = beide((44, 14, -44), (.1, -.97, .1), (.8, .05, -.6))
    neu('O_Pranken', folge(2.55, [(.40, dict(W(1), x=(0, 0, 0))), (.52, dict(W(1), fl=F(30, -15, 20), x=(6, 0, 0))), (.61, dict(M_(1), x=(44, 0, 0), fl=F(66, -16))), (.72, dict(E_(1), x=(58, 0, 0))), (.94, dict(W(-1), x=(62, 0, 0), fr=F(18, 18, 20))), (1.04, dict(M_(-1), x=(98, 0, 0), fr=F(118, 17), frw=(10, 30, 24))), (1.15, dict(E_(-1), x=(112, 0, 0))), (1.52, dict(sl, bd=(0, 6, 0), rd=(0, -8, 0), bo=(-8, 0, -14), kd=(0, 0, 0), x=(116, 0, 0), fl=F(122, -16, 20))), (1.66, dict(nie, bd=(0, 40, 0), rd=(0, 46, 0), bo=(10, 0, -46), kd=(0, 10, 0), x=(150, 0, 0), fl=F(176, -18))), (2.05, dict(nie, bd=(0, 38, 0), rd=(0, 44, 0), bo=(8, 0, -44), x=(152, 0, 0), fr=F(118, 18)))], False, B), treffer=((.54, .70), (.97, 1.13), (1.57, 1.72)))
    rw = dict(klaue(1, (-10, 42, 38), (-.3, -.3, .9), (-.5, .6, .6)), bd=(34, 20, 4), rd=(44, 16, 6), bo=(-14, 3, -38), kd=(0, -4, 0)); rm = dict(klaue(1, (48, 14, 0), (-.1, -.45, .9), (.95, .1, .2)), bd=(4, 30, 0), rd=(2, 30, 0), bo=(10, 0, -30)); re = dict(klaue(1, (22, -22, -46), (.3, -.5, .7), (.1, -.7, -.7)), bd=(-20, 36, -4), rd=(-36, 42, -6), bo=(8, 0, -42))
    neu('O_Reisser', folge(1.85, [(.50, dict(rw, x=(-10, 0, 0))), (.60, dict(rw, x=(0, 0, 0), fl=F(40, -15, 26))), (.74, dict(rm, x=(190, 0, 0), fl=F(222, -17), fr=F(140, 18, 20), frw=(20, 50, 36))), (.86, dict(re, x=(224, 0, 0), fr=F(176, 18))), (1.25, dict(re, x=(230, 0, 0))), (1.6, dict(fr=F(212, 17)))], False, B), treffer=((.66, .84),))
    zu = dict(beide((-6, 34, -30), (.5, -.7, .4), (-.3, .2, -.9)), bd=(0, 26, 0), rd=(0, 24, 0), bo=(-20, 0, -38), kd=(0, -16, 0)); bi = dict(beide((-4, 42, -24), (.5, -.6, .5), (-.5, .5, -.7)), bd=(0, 58, 0), rd=(0, 26, 0), bo=(22, 0, -34), kd=(0, 2, 0))
    neu('O_Biss', folge(1.45, [(.38, dict(zu, x=(-8, 0, 0))), (.46, dict(zu, fl=F(34, -15, 24), x=(0, 0, 0))), (.58, dict(bi, x=(150, 0, 0), fl=F(176, -17), fr=F(96, 18, 20), frw=(20, 56, 36))), (.70, dict(bi, kd=(0, 20, 0), x=(168, 0, 0))), (1.0, dict(bi, kd=(-14, 16, 10), bo=(10, 0, -32), x=(168, 0, 0), fr=F(140, 18)))], False, B), treffer=((.50, .68),))
    spr = [(.42, dict(beide((0, 34, -40), (.4, -.8, .3), (-.2, .1, -.95)), bd=(0, 34, 0), rd=(0, 34, 0), bo=(-14, 0, -52), kd=(0, -8, 0), kl=(1, -.3, .2), kr=(1, .4, .2))), (.58, dict(sl, bo=(6, 0, 4), bd=(0, 26, 0), rd=(0, -4, 0), x=(70, 0, 70), fl=(36, -14, 92), fr=(4, 15, 84), flw=(-4, 70, 20), frw=(6, 76, 20), kd=(0, 0, 0))), (.86, dict(sl, bd=(0, 20, 0), rd=(0, -14, 0), kd=(0, 14, 0), x=(235, 0, 130), fl=(250, -18, 168), fr=(226, 19, 160), flw=(-6, 40, 10), frw=(8, 46, 10), kl=(1, -.4, .5), kr=(1, .5, .5))), (1.04, dict(sl, bd=(0, 36, 0), rd=(0, 10, 0), x=(330, 0, 46), fl=(356, -18, 62), fr=(330, 19, 58), flw=(-6, 10, 10), frw=(8, 20, 10))), (1.13, dict(nie, bd=(0, 46, 0), rd=(0, 44, 0), bo=(6, 0, -52), kd=(0, 6, 0), x=(360, 0, 0), fl=(386, -20, 14), fr=(344, 21, 14), flw=(-12, 30, 24), frw=(20, 36, 26), kl=(1, -.4, .15), kr=(1, .5, .15))), (1.55, dict(nie, bd=(0, 44, 0), rd=(0, 42, 0), bo=(4, 0, -50), x=(362, 0, 0))), (2.1, dict(B, fl=(382, -15, 14), fr=(342, 17, 14), kl=KNIEPOL['kl'], kr=KNIEPOL['kr']))]
    for _, k in spr:  # frei rechnet die Fuesse ab der Wurzel
        if 'x' in k: xx = k['x']
        else: xx = (362, 0, 0) if k.get('fl', (0,))[0] > 300 else (0, 0, 0)
        for c in ('fl', 'fr'):
            if c in k and k[c][0] + (c == 'fr') * 1e-3 != B[c][0]: k[c] = tuple(np.array(k[c], float) - xx)
    neu('O_Sprung', frei(2.1, spr, B), treffer=((1.02, 1.18),))
    wei = dict(beide((16, 54, -14), (.5, -.1, .85), (.25, .96, -.1)), bd=(0, 22, 0), rd=(0, 22, 0), bo=(0, 0, -34))
    neu('O_Kreisel', folge(1.75, [(.42, dict(W(1), bd=(40, 24, 0), bo=(-6, 0, -40))), (.56, dict(wei, fl=F(18, -22), fr=F(-18, 24), x=(16, 0, 0))), (1.0, dict(wei, x=(110, 0, 0), fl=F(128, -22), fr=F(92, 24))), (1.18, dict(E_(1), x=(120, 0, 0)))], False, B), treffer=((.50, .74), (.78, 1.04)))
    k_ = [(.34, dict(W(1), x=(0, 0, 0)))]; tr_ = []; x = 0
    for i in range(5):
        v = 1 if i % 2 == 0 else -1; t = .50 + i * .27; x += 34; fu = dict(fl=F(x + 20, -16)) if v > 0 else dict(fr=F(x + 18, 17), frw=(10, 32, 24)); k_ += [(t, dict(M_(v), x=(x, 0, 0), **fu)), (t + .09, dict(E_(v), x=(x + 8, 0, 0)))] + ([(t + .17, dict(W(-v), x=(x + 12, 0, 0)))] if i < 4 else []); tr_.append((t - .05, t + .08))
    neu('O_Raserei', folge(2.45, k_, False, B), treffer=tuple(tr_))
    neu('O_Treffer', folge(.46, [(.07, dict(rd=(-16, 10, -9), bd=(8, 14, -4), bo=(-16, 0, -24), kd=(16, -22, -8), x=(-12, 0, 0))), (.2, dict(rd=(-6, 22, -4), x=(-22, 0, 0), bo=(-14, 0, -28), fr=F(-44, 17, 18)))], False, B))
    kn = dict(beide((32, 26, -40), (.3, -.9, .2), (.7, 0, -.7)), bo=(-6, 0, -50), bd=(6, 30, 0), rd=(6, 40, 4), kd=(4, 40, 6), fl=F(30, -16), fr=F(-48, 18, 15), frw=(12, 58, 45))
    neu('O_Bruch', folge(4.4, [(.14, dict(beide((-4, 48, 4), (.6, -.3, .7), (.1, .9, .3)), bd=(10, 0, 4), rd=(-20, -18, -8), bo=(-14, 0, -12), kd=(-10, -40, 0), x=(-18, 0, 0), fr=F(-60, 19, 16))), (.58, dict(kn, x=(-22, 0, 0), fl=F(10, -16), fr=F(-70, 18, 15))), (2.1, dict(kn, rd=(6, 44, 4), x=(-22, 0, 0))), (3.6, dict(kn, kd=(2, 14, 0), x=(-22, 0, 0)))], False, B))
    neu('O_Krit', folge(2.4, [(0, kn), (.12, dict(kn, rd=(-6, 4, -4), kd=(0, -34, 0), bo=(-10, 0, -44))), (.6, dict(kn, rd=(2, 16, 0), kd=(0, -14, 0))), (1.2, dict(kn, rd=(10, 46, 6), kd=(6, 44, 8), bo=(-8, 0, -51))), (1.8, dict(kn, bo=(-6, 0, -36), fr=F(-38, 17), frw=(20, 44, 35), kd=(0, 0, 0)))], False, B))
    # ---- Uebergang: er stuerzt, das Schwert faellt ihm vors Gesicht, er erkennt es
    lie = dict(bo=(-40, 0, -76), bd=(0, 76, 0), rd=(4, -14, 0), kd=(0, 20, 0), fl=(-118, -14, 14), fr=(-112, 20, 16), flw=(-8, 86, 10), frw=(14, 84, 10), kl=(.1, -.5, -1), kr=(.1, .9, -.6), **dict(klaue(1, (34, 24, -10), (.1, -.97, .1), (.96, .05, -.15)), **klaue(-1, (14, 34, -10), (.55, -.8, .1), (.8, .5, -.15))))
    neu('O_Sturz', frei(2.9, [(.16, dict(beide((-4, 48, 6), (.6, -.3, .7), (.1, .9, .3)), bd=(8, 0, 4), rd=(-18, -18, -8), bo=(-14, 0, -12), kd=(-10, -40, 0))), (.62, dict(bo=(-8, 0, -30), bd=(-8, 30, -4), rd=(-10, 34, -4), kd=(-10, 30, 0), fl=(34, -18, 14), **klaue(1, (12, 26, -34), (.3, -.9, .2), (.5, -.5, -.7)))), (1.15, dict(kn, kl=(1, -.3, .15), kr=(1, .4, .1), bo=(-6, 0, -50))), (1.45, dict(kn, kl=(1, -.3, .15), kr=(1, .4, .1), bo=(-4, 0, -49), kd=(0, 50, 0))), (1.95, dict(lie, bo=(-16, 0, -70), bd=(0, 72, 0), fl=(-60, -16, 14), fr=(-84, 19, 16), flw=(-8, 66, 20), kl=(.6, -.5, -.3))), (2.25, dict(lie, kd=(6, 44, 10), bo=(-36, 0, -76))), (2.9, dict(lie, kd=(6, 46, 12)))], B))
    neu('O_Liegen', Auftrag(frei_, 4., [(t, dict(lie, kd=(6, 46 + 2 * np.sin(pi * t), 12), rd=(4, -14 - 2 * np.sin(pi * t), 0))) for t in np.linspace(0, 4, 17)], B, False, True), schleife=True)
    grei = dict(lie, **klaue(1, (46, 12, -8), (.05, -.99, .05), (.98, .0, -.2))); neu('O_Erkennen', frei(5.2, [(0, dict(lie, kd=(6, 46, 12))), (.9, dict(lie, kd=(6, 40, 10))), (2.0, dict(lie, kd=(4, 4, 4), rd=(4, -22, 0))), (3.6, dict(lie, kd=(2, 0, 0), rd=(2, -24, 0))), (4.5, dict(grei, kd=(4, 10, 0), rd=(4, -20, 0))), (5.2, dict(grei, kd=(4, 10, 0), rd=(4, -20, 0)))], B))
    stu = dict(KNIE, bo=(-6, 0, -46), rd=(4, 30, 0), g=(36, 0, -14), k=(.06, 0, -1), s=(1, 0, .06), fl=(30, -16, 13), flw=(-10, 20, 16))
    neu('O_Aufstehen', folge(5.4, [(0, dict(stu, kd=(0, 40, 0))), (1.0, dict(stu, kd=(0, 30, 0))), (1.9, dict(bo=(0, 0, -28), bd=(6, 20, 0), rd=(4, 26, 0), kd=(0, 20, 0), g=(38, 0, -14), k=(.06, 0, -1), s=(1, 0, .06), fr=F(-34, 18), frw=(14, 45, 35))), (2.6, dict(bo=(-2, 0, -12), bd=(4, 6, 0), rd=(4, 10, 0), kd=(0, 6, 0), fr=F(-8, 19), g=(36, 0, -2), k=(.05, 0, -1), s=(1, 0, .05))), (3.3, dict(g=(32, 4, 4), k=(.05, .0, 1), s=(1, 0, -.05), bd=(4, 2, 0), rd=(4, 0, 0), bo=(-2, 0, -8), kd=(0, -4, 0))), (4.4, dict(g=(32, 4, 6), k=(.05, .0, 1), s=(1, 0, -.05), bd=(4, 2, 0), rd=(4, -2, 0), bo=(-2, 0, -8), kd=(0, -10, 0)))], True, R))
    # ---- Jaeger: das Mondlichtschwert, beidhaendig
    neu('O_SRuhe', Auftrag(ruhe, R, True, 4.6), schleife=True)
    for i, r in enumerate(RICHT): neu(f'O_SGeh{i}', Auftrag(zyklus, 'M2M_GehK_' + r, dict(R, g=(26, 16, -30)), True, .8, 40, 22), 1., schleife=True); WEG[f'O_SGeh{i}'] = schritt('M2M_GehK_' + r)
    rn = locker(dict(R, g=(16, 30, -32), k=(-.45, .72, -.45), s=(-.5, -.3, -.8)), True)[0]; neu('O_SLauf', Auftrag(zyklus, 'M2M_Lauf_Fwd', rn, True, 1.4, 32, 26), 1., schleife=True); WEG['O_SLauf'] = schritt('M2M_Lauf_Fwd')
    a1 = dict(g=(2, 36, 4), k=(-.70, .62, .30), s=(-.6, -.75, .1), bd=(38, 10, 3), rd=(46, 12, 4), bo=(-10, 5, -22)); m1 = dict(g=(44, 14, -27), k=(.90, .23, -.36), s=(.25, -.95, -.1), bd=(0, 20, -2), rd=(-6, 22, -2), bo=(8, 0, -26)); e1 = dict(g=(26, -26, -20), k=(-.10, -.95, -.20), s=(-.98, .12, -.1), bd=(-28, 16, -4), rd=(-42, 16, -5), bo=(6, -4, -23)); a2 = dict(g=(10, -30, 2), k=(-.72, -.62, .28), s=(-.62, .75, 0), bd=(-34, 8, -4), rd=(-50, 10, -5), bo=(-4, -4, -20)); m2 = dict(g=(46, 4, -26), k=(.91, -.18, -.36), s=(.2, .97, -.1), bd=(0, 18, 2), rd=(6, 20, 2), bo=(8, 0, -26)); e2 = dict(g=(20, 36, -18), k=(-.15, .95, -.2), s=(-.97, -.15, -.1), bd=(30, 14, 4), rd=(42, 14, 5), bo=(4, 4, -22)); ho = dict(g=(8, 10, 40), k=(-.80, .05, .55), s=(.55, 0, .82), bd=(12, 0, 0), rd=(10, -12, 0), bo=(-8, 0, -12), kd=(0, 6, 0)); ti = dict(g=(42, 2, -38), k=(.93, .0, -.34), s=(-.34, 0, -.93), bd=(-2, 30, 0), rd=(-4, 42, 0), bo=(8, 0, -38), kd=(0, 6, 0)); ab_ = dict(g=(30, 6, 34), k=(.35, .0, .94), s=(.94, 0, -.35)); se1 = dict(g=(24, 34, -14), k=(.2, .93, -.22), s=(.95, -.2, -.1)); se2 = dict(g=(28, -26, -12), k=(.2, -.94, -.22), s=(.96, .2, -.1))
    neu('O_SDreiklang', folge(3.35, [(.42, dict(a1, x=(0, 0, 0))), (.56, dict(a1, fl=F(30, -15, 20))), (.64, se1), (.70, dict(m1, x=(40, 0, 0), fl=F(64, -16))), (.80, dict(e1, x=(54, 0, 0))), (1.06, dict(a2, x=(58, 0, 0), fr=F(-10, 19, 18))), (1.20, dict(se2, fr=F(58, 19, 20))), (1.26, dict(m2, x=(96, 0, 0), fr=F(106, 19), frw=(24, 30, 24))), (1.37, dict(e2, x=(110, 0, 0))), (1.78, dict(ho, x=(116, 0, 0), fl=F(40, -15))), (2.04, dict(ho, g=(5, 10, 42), fl=F(132, -15, 22), x=(120, 0, 0))), (2.12, dict(ab_, x=(150, 0, 0))), (2.21, dict(ti, x=(176, 0, 0), fl=F(202, -17))), (2.65, dict(ti, x=(178, 0, 0), fr=F(112, 19))), (3.05, dict(fr=F(152, 19, 18)))], True, R), treffer=((.62, .82), (1.18, 1.39), (2.10, 2.25)))
    zur = dict(g=(-6, 28, -4), k=(1, -.10, .06), s=(.06, 0, -1), bd=(46, 10, 0), rd=(44, 12, 0), bo=(-14, 3, -26)); sto = dict(g=(52, 4, -12), k=(.95, -.02, -.28), s=(0, 0, -1), bd=(-14, 26, 0), rd=(-26, 22, 0), bo=(18, 0, -32))
    neu('O_SStich', folge(1.95, [(.50, zur), (.70, dict(zur, g=(-9, 29, -3), x=(-10, 0, 0), fl=F(26, -15, 20))), (.84, dict(sto, x=(190, 0, 0), fl=F(226, -16), fr=F(100, 19, 20), frw=(40, 44, 30))), (1.08, dict(sto, x=(214, 0, 0), fr=F(146, 19, 18))), (1.5, dict(fr=F(190, 19)))], True, R), treffer=((.72, .94),))
    zi = dict(g=(6, 34, -28), k=(-.62, .62, -.42), s=(-.5, -.3, -.85), bd=(44, 20, 3), rd=(46, 24, 4), bo=(-8, 4, -32))
    neu('O_SSpalt', folge(2.6, [(.46, dict(zi, bo=(-8, 0, -44), bd=(20, 30, 0), rd=(16, 32, 0), g=(14, 28, -28), k=(-.5, .5, -.6))), (.66, dict(bo=(4, 0, 2), bd=(6, 12, 0), rd=(6, -2, 0), g=(20, 16, 22), k=(-.1, .3, .95), s=(.95, 0, .1), x=(44, 0, 60), fl=F(38, -15, 58), fr=F(10, 17, 46), frw=(30, 50, 26), flw=(-10, 40, 20))), (.94, dict(ho, bd=(4, 16, 0), rd=(6, -20, 0), bo=(0, 0, 0), x=(170, 0, 150), fl=F(188, -17, 190), fr=F(136, 19, 184), frw=(30, 64, 24), flw=(-10, 30, 10))), (1.18, dict(ho, g=(10, 8, 42), x=(270, 0, 80), bd=(0, 20, 0), rd=(2, -10, 0), fl=F(298, -17, 92), fr=F(240, 19, 108))), (1.29, dict(ti, x=(306, 0, 0), fl=F(338, -18), fr=F(266, 21), frw=(40, 40, 30), flw=(-10, 26, 20), bo=(4, 0, -48), rd=(-4, 42, 0))), (1.85, dict(ti, x=(308, 0, 0), bo=(4, 0, -46), fr=F(268, 21))), (2.25, dict(fr=F(288, 19, 18), bo=(2, 0, -26)))], True, R), treffer=((1.20, 1.34),))
    neu('O_SMond', folge(2.7, [(.55, dict(zur, k=(.2, .1, .97), s=(.9, -.3, 0), g=(18, 26, 6), bd=(24, 6, 0), rd=(26, 4, 0), bo=(-8, 2, -14), kd=(0, -6, 0))), (1.15, dict(zi, g=(2, 36, -8), k=(-.80, .58, .05), s=(-.55, -.8, .05), fl=F(28, -15, 18), x=(-6, 0, 0))), (1.27, dict(se1, x=(20, 0, 0))), (1.33, dict(m1, x=(48, 0, 0), fl=F(76, -16))), (1.43, dict(e1, x=(62, 0, 0))), (1.9, dict(e1, g=(20, -28, -18), x=(64, 0, 0), fr=F(-12, 19))), (2.3, dict(fr=F(40, 19, 18)))], True, R), treffer=((1.25, 1.45),))
    dre = dict(g=(44, 12, -22), k=(.80, .60, -.10), s=(.6, -.8, 0), bd=(0, 18, 0), rd=(0, 18, 0), bo=(2, 0, -28))
    neu('O_SKreis', folge(2.1, [(.50, dict(a1, bo=(-6, 2, -32))), (.62, dict(dre, x=(20, 0, 0), fl=F(40, -22), fr=F(2, 24))), (1.22, dict(dre, x=(130, 0, 0), fl=F(150, -22), fr=F(112, 24))), (1.36, dict(e1, x=(146, 0, 0)))], True, R), treffer=((.56, .86), (.90, 1.24)))
    neu('O_STreffer', folge(.46, [(.07, dict(rd=(-12, 0, -7), bd=(8, 4, -3), bo=(-12, 0, -18), kd=(10, -20, -5), x=(-10, 0, 0))), (.2, dict(rd=(-4, 12, -4), x=(-20, 0, 0), bo=(-10, 0, -21), fr=F(-44, 19, 18)))], True, R))
    br = dict(KNIE, rd=(8, 30, 6), bd=(8, 14, 0), kd=(6, 30, 8), g=(36, 8, -14), k=(.15, .12, -.98), s=(.98, 0, .15)); neu('O_SBruch', folge(4.4, [(.14, dict(bd=(8, 0, 4), rd=(20, -14, 8), bo=(-12, 0, -16), kd=(0, -30, 0), g=(14, 30, -2), k=(.1, .6, .75), s=(.8, 0, -.1))), (.58, br), (2.1, dict(br, bo=(-6, 0, -47), rd=(8, 34, 6))), (3.4, dict(br, rd=(8, 28, 6))), (3.9, dict(bo=(0, 0, -30), bd=(10, 20, 0), rd=(8, 24, 0), kd=(0, 0, 0), fr=F(-38, 17), frw=(14, 44, 34)))], True, R))
    neu('O_SKrit', folge(2.4, [(0, br), (.12, dict(br, rd=(-6, -4, -4), kd=(0, -32, 0), bo=(-9, 0, -42))), (.6, dict(br, rd=(2, 10, 0), kd=(0, -12, 0), bo=(-8, 0, -44))), (1.2, dict(br, rd=(8, 40, 6), kd=(6, 38, 8), bo=(-6, 0, -48))), (1.8, dict(br, bo=(-2, 0, -34), fr=F(-40, 17), frw=(14, 45, 35)))], True, R))
    neu('O_Tod', folge(9., [(.2, dict(bd=(8, -4, 4), rd=(10, -22, 8), kd=(0, -38, 0), bo=(-12, 0, -14), g=(16, 34, -2), k=(.2, .7, .65), s=(.8, 0, -.2))), (1.0, dict(br, rd=(6, 26, 4), kd=(0, 16, 4))), (2.2, dict(br, rd=(6, 22, 2), kd=(0, -8, 0))), (5.6, dict(br, rd=(6, 24, 2), kd=(0, -6, 0))), (7.0, dict(br, rd=(6, 42, 4), kd=(0, 52, 6), bo=(-6, 0, -49))), (9., dict(br, rd=(6, 46, 4), kd=(0, 58, 6), bo=(-6, 0, -50), halt=1))], True, R))
def pruefe():
    """Sprungweite der Gelenke je Bild als Warnung"""
    for n, (A, d) in AKT.items():
        q = A[..., 3:]; w = 2 * np.degrees(np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(-1)), 0, 1))); i = np.unravel_index(w.argmax(), w.shape) if len(w) else None
        g = [k for k in range(w.shape[1]) if w[:, k].max() > 60 and NAMEN[k] != 'interaction']
        if g: print('  Sprung', n, [(NAMEN[k], int(w[:, k].argmax()), int(w[:, k].max())) for k in g[:5]])
if __name__ == '__main__':
    wer = sys.argv[1]; dict(R=spieler, L=laufarten, K=koenig, M=mauer, G=gwen, O=osric)[wer]()
    nur = [x for x in os.environ.get('WR_NUR', '').split(',') if x]; AKT = {n: a for n, a in AKT.items() if not nur or n in nur}
    from multiprocessing import Pool
    with Pool(int(os.environ.get('WR_KERNE', 5))) as P: AKT.update({n: (A, AKT[n][1]) for n, A in P.imap_unordered(_rechne, [(n, a[0]) for n, a in AKT.items() if isinstance(a[0], Auftrag)])})
    AKT = {n: (A, d or (len(A) - 1) / FPS) for n, (A, d) in AKT.items()}; pruefe(); print('Clips', len(AKT), {k: round(v) for k, v in WEG.items() if k[-1] in '0t' or k.endswith('nn')})
    json.dump(dict(namen=NAMEN, clips={n: dict(dauer=d, schleife=n in SCHLEIFE, bilder=np.round(A, 5).tolist()) for n, (A, d) in AKT.items()}), open('D:/WeldenRing_Cache/bau/anim_' + wer + ('_probe' if nur else '') + '.json', 'w'))
    if nur and not os.environ.get('WR_MISCH'): sys.exit()  # nur ansehen; mit WR_MISCH ersetzen diese Clips die alten, alle anderen bleiben Bild fuer Bild, wie sie sind
    if nur: p_ = 'D:/WeldenRing_Cache/bau/anim_' + wer; alt_ = json.load(open(p_ + '.json')) if os.path.exists(p_ + '.json') else dict(namen=NAMEN, clips={}); alt_['clips'].update(json.load(open(p_ + '_probe.json'))['clips']); json.dump(alt_, open(p_ + '.json', 'w'))
    ziel = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../Source/WeldenRing/WRAktionen' + wer + '.inc'); Z = {n: 'WR_AKTION(%s, %.3ff, %d.f, { %s })' % (n, d, round(WEG.get(n, 0)), ', '.join('{ %.2ff, %.2ff }' % t for t in TREFFER[n])) for n, (A, d) in AKT.items()}
    alt = [x.strip() for x in open(ziel)] if os.path.exists(ziel) else []; alt = {x[10:x.index(',')]: x for x in alt if x.startswith('WR_AKTION(')}
    if nur: Z = {**alt, **Z}
    Z.update({n: x for n, x in alt.items() if n not in Z and n in ('R_Rolle', 'R_Tod')}); z = '\n'.join(Z.values()); open(ziel, 'w', newline='\n').write('// Von Werkzeuge/bau/anim.py erzeugt: Name, Dauer, Schrittweite je Doppelschritt, Trefferfenster\n' + z + '\n')
