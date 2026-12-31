"""Abstand von Waffe, Unterarmen und Haenden zum uebrigen Koerper: abstand.py L|R [Endung]. Kapseln, Radien samt Ruestung; negativ heisst: steckt ineinander (cm)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import numpy as np, json; from skelett import *
def abst(a, b, c, d, n=24):
    s = np.linspace(0, 1, n)[:, None]; P = a + (b - a) * s; e = d - c; t = np.clip(((P - c) @ e) / max(e @ e, 1e-9), 0, 1)[:, None]; return np.linalg.norm(P - c - e * t, axis=1).min()
def lage(L):
    W = fk(L); p = lambda n: W[NR[n], :3]; q = lambda n: W[NR[n], 3:]; oben = lambda n, z: p(n) + qv(qm(q(n), qk(RW[NR[n], 3:])), np.array([0, 0, z], float)); G = W[NR['weapon_r']]; return p, oben, G
def pruefe(name, A):
    lang = 132 if name[0] == 'Z' else 101; ab = 17 if name[0] == 'Z' else 12; M = {}
    for t, L in enumerate(A):
        p, oben, G = lage(np.array(L)); X = qv(G[3:], np.array([1., 0, 0])); K = [('Rumpf', p('pelvis'), oben('spine_05', -4), 14.5), ('Brust', p('spine_03'), oben('spine_05', 2), 15.5), ('Kopf', oben('head', 4), oben('head', 13), 12.5)] + [(n + s, p(b + s), p(e + s), r) for s in 'lr' for n, b, e, r in (('Oberschenkel_', 'thigh_', 'calf_', 9.5), ('Wade_', 'calf_', 'foot_', 7.))]
        T = [('Klinge', G[:3] + X * ab, G[:3] + X * lang, 2.)] + [(f'Hand_{s}', p('hand_' + s), p('middle_01_' + s), 4.) for s in 'lr'] + [(f'Unterarm_{s}', p('lowerarm_' + s) * .4 + p('hand_' + s) * .6, p('hand_' + s), 4.5) for s in 'lr']
        for a, a0, a1, ra in T:
            for b, b0, b1, rb in K:
                d = abst(a0, a1, b0, b1) - ra - rb; k = (a, b)
                if d < M.get(k, (99,))[0]: M[k] = (d, t)
        z = (G[:3] + X * lang)[2]; M[('Klinge', 'Boden')] = min(M.get(('Klinge', 'Boden'), (999,)), (z, t))
    return M
if __name__ == '__main__':
    C = json.load(open(f'D:/WeldenRing_Cache/bau/anim_{sys.argv[1]}{sys.argv[2] if len(sys.argv) > 2 else ""}.json'))['clips']; s = 0
    for n, c in C.items():
        l = sorted((v[0], *k, v[1]) for k, v in pruefe(n, c['bilder']).items() if v[0] < (2 if k[1] == 'Boden' else 0)); s += bool(l); print(n, 'frei' if not l else ', '.join(f'{a}/{b} {d:.1f}@{t}' for d, a, b, t in l[:4]))
    print('Clips mit Beruehrung', s, 'von', len(C))
