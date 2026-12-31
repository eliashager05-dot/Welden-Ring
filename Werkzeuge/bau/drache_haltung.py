"""Sunfyre, Haltung: dieselbe Rechnung wie AWRDrache::Zeige (WRDrache.cpp), damit Verformung und Griff ohne Unreal geprueft werden koennen.
Rechnet im Raum von Unreal (X vorn, Y rechts, Z oben, cm). Aendert sich hier etwas, muss es dort auch geaendert werden."""
import numpy as np; from drache import B, K, NR, eins, SOHLE, KNO
from math import pi, sin, cos, radians
UE = np.array([100., -100., 100.]); EL = [NR[B[n][0]] if B[n][0] else -1 for n in K]; RUHE = np.array([B[n][1] * UE for n in K]); ENDE = np.array([B[n][2] * UE for n in K])
ARM = 7.; ZEHR = (7.0, 6.2, 5.2); MITTE = (SOHLE - KNO) * UE - np.array([0, 0, ARM])   # Achse des gepackten Arms, vom Knoechel aus
lerp = lambda a, b, t: a + (b - a) * t
def glatt(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def Rx(g): c, s = cos(radians(g)), sin(radians(g)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(g): c, s = cos(radians(g)), sin(radians(g)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(g): c, s = cos(radians(g)), sin(radians(g)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def Q(roll=0, nick=0, gier=0): return Rx(roll) @ Ry(nick) @ Rz(gier)
def um(achse, g): a = eins(np.asarray(achse, float)); k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + sin(radians(g)) * k + (1 - cos(radians(g))) * k @ k
def aus_xz(x, z): x = eins(x); y = eins(np.cross(z, x)); return np.stack([x, y, np.cross(x, y)], 1)
def slerp(A_, B_, t):
    D = A_.T @ B_; w = np.degrees(np.arccos(np.clip((np.trace(D) - 1) / 2, -1, 1)))
    if w < 1e-4: return A_
    a = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]); return A_ @ um(a, w * t)
def beuge(s):
    """Beugung der Zehen (Grad je Glied), bis jedes Glied am Arm anliegt: von offen her drehen, bis es ihn beruehrt"""
    w = {}; Z_ = RUHE[NR[f'fuss_{s}']] + MITTE; Z_ = Z_[[0, 2]]
    for z in [[f'zehe{i}{c}_{s}' for c in 'abc'] for i in (1, 2, 3)] + [[f'daumen{c}_{s}' for c in 'ab']]:
        vz = 1 if z[0][:4] == 'zehe' else -1; p = RUHE[NR[z[0]]][[0, 2]].copy(); summe = 0.
        for k, n in enumerate(z):
            d = (ENDE[NR[n]] - RUHE[NR[n]])[[0, 2]]; r = ARM + ZEHR[k if vz > 0 else k + 1]; g = -20.
            while g < 105:
                a = radians((summe + g) * vz); e = np.array([d[0] * cos(a) + d[1] * sin(a), -d[0] * sin(a) + d[1] * cos(a)]); t = np.clip((Z_ - p) @ e / (e @ e), 0, 1)
                if np.linalg.norm(p + e * t - Z_) < r and (Z_ - p) @ e > 0 or (k and np.linalg.norm(p + e - Z_) < r): break
                g += 1
            w[n] = g * vz; summe += g; a = radians(summe * vz); p = p + np.array([d[0] * cos(a) + d[1] * sin(a), -d[0] * sin(a) + d[1] * cos(a)])
    return w
BEUGE = {**beuge('l'), **beuge('r')}
def zeige(p=0., Kraft=1., Krallen=0., Beine=0., Maul=0., Biegung=0., Blick=0., Falten=0., Greifen=0., GreifZiel=None, GreifAchse=None, t=0.):
    """p = Lage im Schlag 0..1; Ziele im Raum des Drachen. Gibt Drehungen, Orte und die Fussmitten (frei, gefuehrt)"""
    Ab = .42; Hub = cos(pi * p / Ab) if p < Ab else -cos(pi * (p - Ab) / (1 - Ab)); Falt = 0 if p < Ab else sin(pi * (p - Ab) / (1 - Ab)); Zug = sin(pi * p / Ab) if p < Ab else 0; G = [None] * len(K); O = [None] * len(K); Kr = Kraft * (1 - Falten); frei = [None, None]
    for i, n in enumerate(K):
        E = np.eye(3); s = -1. if n.endswith('_l') else 1.; e = EL[i]; k = 0
        if n == 'becken': E = Q(0, -Hub * 1.5 * Kr, 0)
        elif n == 'lende': E = Q(0, Hub * 1.5 * Kr, Biegung * .06)
        elif n == 'brust': E = Q(0, Hub * 2.5 * Kr, Biegung * .08)
        elif n[:4] == 'hals': k = int(n[4]) - 1; E = Q(0, -Hub * 1.3 * Kr + (-5, -2, 0, 1.5, 2.5, 3)[k] + Blick * .12 + 1. * sin(t * 1.3 - k * .6), Biegung * .13 + 1.3 * sin(t * .9 - k * .5))
        elif n == 'kopf': E = Q(0, 4 + Blick * .30 + Hub * 2 * Kr, Biegung * .12)
        elif n == 'kiefer': E = Q(0, Maul * 33, 0)
        elif n == 'zunge': E = Q(0, Maul * -9, 0)
        elif n == 'kamm': E = Q(0, 10 - 10 * Maul + 3 * sin(t * 2.1), 0)
        elif n[:7] == 'schwanz': k = int(n[7]) - 1; E = Q(0, 2. * sin(2 * pi * (p - .10 * k)) * Kr + 1.2, -Biegung * .14 + (1.5 + .5 * k) * sin(t * 1.6 - k * .6))
        elif n[:4] == 'arm_': E = Q(s * lerp(Hub * 33 * Kr + 7, -28, Falten), lerp(-Zug * 7 * Kr, 0, Falten), s * lerp(Falt * 9 * Kr, 40, Falten))
        elif n[:8] == 'unterarm': E = Q(s * lerp(Hub * 11 * Kr - Falt * 24 * Kr, -6, Falten), 0, -s * lerp(Falt * 15 * Kr, 92, Falten))
        elif n[:5] == 'hand_': E = Q(s * -Falt * 10 * Kr, 0, s * lerp(Falt * 12 * Kr, 62, Falten))
        elif n[:6] == 'finger':
            j = int(n[6]) - 1; g = 'abc'.index(n[7]); nach = sin(2 * pi * (p - .16 - .07 * g)); E = Q(-s * nach * (7, 9, 11)[g] * Kr * (1 - .06 * j), 0, s * ((lerp(Falt * (11 - 3.5 * j) * Kr, 72 - 18.5 * j, Falten)) if g == 0 else lerp(Falt * 3 * Kr, (0, 4, 3)[g], Falten)))
        elif n[:8] == 'schenkel': E = Q(0, lerp(58., -8., Beine), 0)
        elif n[:5] == 'wade_': E = Q(0, lerp(-14., -4., Beine), 0)
        elif n[:5] == 'fuss_': E = Q(0, lerp(38., 8., Beine), 0)
        elif n in BEUGE: zu = Krallen + (1 - Krallen) * Greifen; E = Q(0, lerp((-10. if n[5] == 'a' else 12.) if n[:4] == 'zehe' else (6. if n[6] == 'a' else -10.), BEUGE[n], zu), 0)
        G[i] = G[e] @ E if e >= 0 else E; O[i] = O[e] + G[e] @ (RUHE[i] - RUHE[e]) if e >= 0 else RUHE[i]
        if n[:5] == 'fuss_': # freie Fussmitte merken, dann Schenkel, Wade und Fuss zum Ziel fuehren
            m = 0 if s < 0 else 1; w = e; h = EL[w]; frei[m] = O[i] + G[i] @ MITTE
            if Greifen > 0:
                Al = eins(np.asarray(GreifAchse[m], float)); auf = np.array([-.35, .60 * s, 1.]); auf = eins(auf - Al * (auf @ Al)); X = np.cross(Al, auf); X = X if X @ np.array([1, .25 * s, 0]) >= 0 else -X; Gf = aus_xz(X, auf); T = lerp(O[i], np.asarray(GreifZiel[m]) - Gf @ MITTE, Greifen)
                a1, a2 = RUHE[w] - RUHE[h], RUHE[i] - RUHE[w]; l1, l2 = np.linalg.norm(a1), np.linalg.norm(a2); d = T - O[h]; L = np.clip(np.linalg.norm(d), abs(l1 - l2) + 5, l1 + l2 - .5); d = eins(d); pol = np.array([1, .30 * s, .15]); pol = eins(pol - d * (pol @ d)); c = (l1 * l1 + L * L - l2 * l2) / (2 * L); kn = O[h] + d * c + pol * np.sqrt(max(0, l1 * l1 - c * c)); fu = O[h] + d * L
                M0 = lambda a, n_: aus_xz(a, n_); n0 = np.cross(a1, a2); n1 = np.cross(kn - O[h], fu - kn); G[h] = M0(kn - O[h], n1) @ M0(a1, n0).T; G[w] = M0(fu - kn, n1) @ M0(a2, n0).T; O[w] = kn; O[i] = fu; G[i] = slerp(G[i], Gf, Greifen)
    G = np.array(G); O = np.array(O); fm = [O[NR[f'fuss_{s}']] + G[NR[f'fuss_{s}']] @ MITTE for s in 'lr']; return G, O, frei, fm
def verforme(V, W, G, O, nur_drehen=False):
    """lineare Haut; V in Metern im Blender-Raum"""
    P = V * UE; X = np.zeros_like(P)
    for i in np.flatnonzero(W.any(0)): j = np.flatnonzero(W[:, i]); X[j] += W[j, i, None] * ((P[j] - RUHE[i]) @ G[i].T + O[i])
    return X / UE
if __name__ == '__main__':
    for n, w in BEUGE.items(): print('WRI', n, round(w))
    print('WRI Mitte', MITTE.round(1)); 
    for z in (60, 75, 90):
        for x in (0, 60):
            G, O, f, m = zeige(Beine=1, Greifen=1, GreifZiel=[(x, -z / 2, -275), (x, z / 2, -275)], GreifAchse=[(0, -.3, 1), (0, .3, 1)]); print('WRI', z, x, 'frei', np.round(f[0]), 'Fehler', [round(float(np.linalg.norm(m[k] - np.array((x, (k * 2 - 1) * z / 2, -275)))), 2) for k in (0, 1)])
