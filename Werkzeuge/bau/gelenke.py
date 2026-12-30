"""Menschliche Gelenke: Bereiche und Messung. gelenke.py [R|K] [Ordner] zeigt je Gelenk, wie oft und wo eine Bewegung den Bereich verlaesst.
Quellen: CDC Normal Joint Study (Maenner 20-44): Huefte 130/17, Knie 138, Sprunggelenk 13/55, Schulter 169, Ellbogen 145, Unterarm 77 einwaerts / 85 auswaerts.
DVA Tab. 3.5.1: Handgelenk 60 gestreckt / 70 gebeugt. Aktiv belastet beugt das Sprunggelenk weiter als frei gemessen, daher 35; ebenso streckt die Huefte gegen das Becken in Epics Laufaufnahmen bis 35, daher 30.
Schulterblatt: 2,3 Teile Oberarm auf 1 Teil Schulterguertel (Knochenstift-Messung, PMC2841046). Ohne eigene Quelle, uebliche Lehrbuchwerte: Hand seitlich 20/35, Drehung von Schulter und Huefte."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import numpy as np, json; from skelett import *
C = lambda v: np.stack([-np.asarray(v, float)[..., 1], np.asarray(v, float)[..., 0], np.asarray(v, float)[..., 2]], -1)
GRENZE = dict(Ellbogen=(3, 145), Unterarm=(-85, 77), Hand_beuge=(-60, 70), Hand_seite=(-35, 20), Schulter=(0, 169), Schulter_dreh=(-90, 80), Knie=(2, 138), Huefte_beuge=(-30, 130), Huefte_seite=(-30, 45), Huefte_dreh=(-45, 45), Knoechel=(-55, 35), Knoechel_dreh=(-25, 25), Zehen=(-20, 70), Lende_dreh=(-15, 15), Rumpf_dreh=(-50, 50), Hals_dreh=(-75, 75))
ein = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9); G = lambda a: np.degrees(a); I = lambda n: NR[n]
punkt = lambda a, b: (a * b).sum(-1)
def lokal(k, v): return qv(qk(RW[I(k), 3:]), np.asarray(v, float))
def dreh_um(q, ach):  # Drehanteil von q um die Achse
    return (G(2 * np.arctan2(punkt(q[..., :3], ach), q[..., 3])) + 180) % 360 - 180
def miss(A):
    """A (T,n,7) lokal -> dict Gelenk -> (T,)"""
    W = np.array([fk(x) for x in A]); P = lambda n: W[:, I(n), :3]; Q = lambda n: W[:, I(n), 3:]; M = {}
    rel = lambda a, b: qm(qm(qk(qm(Q(a), qk(RW[I(a), 3:]))), qm(Q(b), qk(RW[I(b), 3:]))), [0, 0, 0, 1.])
    hoch = C((0, 0, 1.)); M['Lende_dreh'] = dreh_um(rel('pelvis', 'spine_03'), hoch); M['Rumpf_dreh'] = dreh_um(rel('pelvis', 'spine_05'), hoch); M['Hals_dreh'] = dreh_um(rel('spine_05', 'head'), hoch)
    for s, v in (('l', -1), ('r', 1)):
        br = qm(Q('spine_05'), qk(RW[I('spine_05'), 3:])); o = ein(P('lowerarm_' + s) - P('upperarm_' + s)); u = ein(P('hand_' + s) - P('lowerarm_' + s)); vz = np.sign(np.cross(C((0, 0, -1.)), C((1., 0, 0))) @ C((0, v, 0.)))
        q0 = RW[I('lowerarm_' + s), :3] - RW[I('upperarm_' + s), :3]; n0 = ein(np.cross(q0, RW[I('hand_' + s), :3] - RW[I('lowerarm_' + s), :3])); lat = ein(qv(Q('upperarm_' + s), lokal('upperarm_' + s, n0))) * vz
        M['Ellbogen_' + s] = G(np.arctan2(punkt(np.cross(o, u), lat * vz), punkt(o, u))); M['Schief_' + s] = np.abs(G(np.arcsin(np.clip(punkt(u, lat), -1, 1))))
        b = np.cross(lat * vz, u); X = P('index_01_' + s) - P('pinky_01_' + s); r = ein(X - punkt(X, u)[:, None] * u); M['Unterarm_' + s] = G(np.arctan2(-punkt(r, lat), punkt(r, b)))
        h = ein(P('middle_01_' + s) - P('hand_' + s)); r = ein(X - punkt(X, h)[:, None] * h); g = GR if s == 'r' else GL; p = qv(Q('hand_' + s), g[2]); p = ein(p - punkt(p, h)[:, None] * h - punkt(p, r)[:, None] * r); M['Hand_beuge_' + s] = G(np.arctan2(-punkt(u, p), punkt(u, h))); M['Hand_seite_' + s] = G(np.arcsin(np.clip(-punkt(u, r), -1, 1)))
        ob = qv(qk(br), o); M['Schulter_' + s] = G(np.arccos(np.clip(-ob[:, 1 + 1], -1, 1))); sw = qzw(np.repeat(C((0, 0, -1.))[None], len(ob), 0), ob); l0 = qv(sw, C((0, v, 0.))); la = qv(qk(br), lat); M['Schulter_dreh_' + s] = G(np.arctan2(punkt(np.cross(l0, la), ob), punkt(l0, la))) * v
        sc = qm(qk(qm(Q('spine_05'), REF[I('clavicle_' + s), 3:])), Q('clavicle_' + s)); M['Guertel_' + s] = G(2 * np.arccos(np.clip(np.abs(sc[:, 3]), 0, 1)))
        be = qm(Q('pelvis'), qk(RW[I('pelvis'), 3:])); o = ein(P('calf_' + s) - P('thigh_' + s)); u = ein(P('foot_' + s) - P('calf_' + s)); q0 = RW[I('calf_' + s), :3] - RW[I('thigh_' + s), :3]; n0 = ein(np.cross(q0, RW[I('foot_' + s), :3] - RW[I('calf_' + s), :3])); n = qv(Q('thigh_' + s), lokal('thigh_' + s, n0)); M['Knie_' + s] = G(np.arctan2(punkt(np.cross(o, u), n), punkt(o, u)))
        ob = qv(qk(be), o); M['Huefte_beuge_' + s] = G(np.arctan2(punkt(ob, C((1., 0, 0))), -ob[:, 2])); M['Huefte_seite_' + s] = G(np.arcsin(np.clip(punkt(ob, C((0, v, 0.))), -1, 1)))
        kn = n * np.sign(n0 @ C((0, 1., 0))); sw = qzw(np.repeat(C((0, 0, -1.))[None], len(ob), 0), ob); l0 = qv(sw, C((0, 1., 0))); la = qv(qk(be), kn); M['Huefte_dreh_' + s] = G(np.arctan2(punkt(np.cross(l0, la), ob), punkt(l0, la))) * -v
        fu = qm(Q('foot_' + s), qk(RW[I('foot_' + s), 3:])); vo = qv(fu, C((1., 0, 0))); M['Knoechel_' + s] = G(np.arcsin(np.clip(-punkt(vo, u), -1, 1))); la = ein(kn - punkt(kn, u)[:, None] * u); fr = qv(fu, C((0, 1., 0))); fr = ein(fr - punkt(fr, u)[:, None] * u); M['Knoechel_dreh_' + s] = G(np.arctan2(punkt(np.cross(la, fr), u), punkt(la, fr))) * -v
        ze = qv(qm(Q('ball_' + s), qk(RW[I('ball_' + s), 3:])), C((1., 0, 0))); ho = qv(fu, C((0, 0, 1.))); M['Zehen_' + s] = G(np.arctan2(punkt(ze, ho), punkt(ze, vo)))
    return M
def bericht(pfad, viel=True):
    D_ = json.load(open(pfad))['clips']; S = {}; ges = 0
    for n, c in D_.items():
        A = np.array(c['bilder']); M = miss(A)
        for k, w in M.items():
            g = k[:-2] if k[-2:] in ('_l', '_r') else k; lo, hi = GRENZE.get(g, (-999, 999)); u = np.maximum(lo - w, w - hi); S.setdefault(k, []).append((float(u.max()), n, int(u.argmax()), float(w.min()), float(w.max()), int((u > 1).sum()), len(w)))
    for k in sorted(S): l = S[k]; m = sum(x[5] for x in l); t = sum(x[6] for x in l); print(f'{k:16s} Bereich {min(x[3] for x in l):6.0f} bis {max(x[4] for x in l):5.0f} | draussen {100 * m / t:5.1f}% | ' + ', '.join(f'{x[1]}@{x[2]}:+{x[0]:.0f}' for x in sorted(l, reverse=True)[:5] if x[0] > 1))
if __name__ == '__main__': bericht((sys.argv[2] if len(sys.argv) > 2 else 'D:/WeldenRing_Cache/bau') + f'/anim_{sys.argv[1]}.json')
