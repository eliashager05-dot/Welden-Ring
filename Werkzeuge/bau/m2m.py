"""Gehen, Laufen und Sprinten aus Mesh2Motion (https://app.mesh2motion.org, Animationen CC0) auf das Skelett der Figur uebertragen.
Liest D:/WeldenRing_Cache/mesh2motion/roh/*.glb (static/assets/human/animations im Repo Mesh2Motion/mesh2motion-app) und schreibt bau/m2m.json.
anim.py haengt die Eintraege an skelett.json an, in derselben Form: bilder (Bild x Knochen x 7, lokal, cm, Unreal-Achsen), dauer. Die Aufnahmen treten
auf der Stelle; der Weg kommt aus der Geschwindigkeit der Fuesse am Boden. Schraege Richtungen entstehen aus vorwaerts und rueckwaerts: die Fuesse laufen
auf gedrehter Bahn, das Becken dreht zum Teil mit, der Brustkorb bleibt vorn. python -I -B geht nicht (braucht skelett.py), die Dateien werden nur als Zahlen gelesen."""
import sys, os, json, struct; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from skelett import *
ROH = 'D:/WeldenRing_Cache/mesh2motion/roh/'; FPS = 60; N = NR.get
TYP = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5122: np.int16, 5120: np.int8}; BREIT = dict(SCALAR=1, VEC3=3, VEC4=4, MAT4=16)
def entpacke(b, n, st, filt):
    """EXT_meshopt_compression, Art ATTRIBUTES Fassung 0: n Elemente zu je st Bytes"""
    assert b[0] == 0xa0, hex(b[0]); alt = np.frombuffer(b[-st:], np.uint8).astype(int); aus = np.zeros((n, st), np.uint8); p = 1; je = min((8192 // st) & ~15, 256)
    for a in range(0, n, je):
        m = min(je, n - a); gr = (m + 15) // 16
        for k in range(st):
            kopf = b[p:p + (gr + 3) // 4]; p += len(kopf); d = []
            for g in range(gr):
                art = kopf[g // 4] >> (g % 4 * 2) & 3
                if art == 0: d += [0] * 16
                elif art == 3: d += list(b[p:p + 16]); p += 16
                else:
                    bit = 2 * art; je_ = 8 // bit; q = b[p:p + 2 * bit]; p += 2 * bit; voll = (1 << bit) - 1
                    for i in range(16):
                        w = q[i // je_] >> (8 - bit - i % je_ * bit) & voll
                        if w == voll: w = b[p]; p += 1
                        d.append(w)
            d = np.array(d[:m]); w = (alt[k] + np.cumsum((d >> 1) ^ -(d & 1))) & 255; aus[a:a + m, k] = w; alt[k] = w[-1]
    if filt == 'QUATERNION':
        q = aus.reshape(-1).view(np.int16).reshape(n, 4).astype(float); w3 = aus.reshape(-1).view(np.int16).reshape(n, 4)[:, 3].astype(int); v = q[:, :3] / (w3 | 3)[:, None] * 2 ** -.5; o = np.zeros((n, 4)); z = np.arange(n); m = w3 & 3
        for i in range(3): o[z, (m + 1 + i) % 4] = v[:, i]
        o[z, m] = np.sqrt(np.maximum(0, 1 - (v ** 2).sum(1))); return np.round(o * 32767).astype(np.int16).tobytes()
    if filt == 'EXPONENTIAL': v = aus.reshape(-1).view(np.int32); return (((v << 8) >> 8) * 2. ** (v >> 24)).astype(np.float32).tobytes()
    assert filt in (None, 'NONE'), filt; return aus.tobytes()
def glb(f):
    b = open(ROH + f + '.glb', 'rb').read(); assert b[:4] == b'glTF'; n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); d = b[28 + n:]; Vw = {}
    def sicht(i):
        if i not in Vw:
            v = j['bufferViews'][i]; e = v.get('extensions', {}).get('EXT_meshopt_compression')
            if e: assert e['mode'] == 'ATTRIBUTES'; o = e.get('byteOffset', 0); Vw[i] = entpacke(d[o:o + e['byteLength']], e['count'], e['byteStride'], e.get('filter'))
            else: o = v.get('byteOffset', 0); Vw[i] = d[o:o + v['byteLength']]
        return Vw[i]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; w = BREIT[a['type']]; t = TYP[a['componentType']]; o = a.get('byteOffset', 0); s = v.get('byteStride') or v.get('extensions', {}).get('EXT_meshopt_compression', {}).get('byteStride') or w * np.dtype(t).itemsize
        x = np.stack([np.frombuffer(sicht(a['bufferView']), t, w, o + k * s) for k in range(a['count'])]).astype(float); return x / np.iinfo(t).max if a.get('normalized') else x
    return j, acc
def lade(f):
    """Weltlagen aller Knochen je Bild und in Ruhe, in Unreal-Achsen und cm: {Name: (ruhe7, bilder n x 7)}, Dauer"""
    j, acc = glb(f); K = j['nodes']; el = {c: i for i, x in enumerate(K) for c in x.get('children', [])}; an = j['animations'][0]
    T = max(acc(s['input'])[-1, 0] for s in an['samplers']); n = int(round(T * FPS)) + 1; t = np.linspace(0, T, n); kan = {}
    for c in an['channels']:
        s = an['samplers'][c['sampler']]; x, y = acc(s['input'])[:, 0], acc(s['output']); p = c['target']['path']
        if len(x) == 1: w = np.repeat(y, n, 0)
        else:
            i = np.clip(np.searchsorted(x, t, 'right') - 1, 0, len(x) - 2); u = np.clip((t - x[i]) / (x[i + 1] - x[i]), 0, 1)
            if s.get('interpolation') == 'STEP': w = y[np.where(u >= 1, i + 1, i)]
            else: w = slerp(y[i], y[i + 1], u) if p == 'rotation' else y[i] + (y[i + 1] - y[i]) * u[:, None]
        kan[c['target']['node'], p] = w
    R, B, G = {}, {}, {}
    def welt(i):
        if i in B: return
        x = K[i]; r0 = np.array(x.get('rotation', (0, 0, 0, 1)), float); t0 = np.array(x.get('translation', (0, 0, 0)), float); s0 = np.array(x.get('scale', (1, 1, 1)), float); r = kan.get((i, 'rotation'), np.repeat(r0[None], n, 0)); tr = kan.get((i, 'translation'), np.repeat(t0[None], n, 0))
        if i in el:
            e = el[i]; welt(e); (pr, qr), (pb, qb) = R[e], B[e]; g = G[e]; R[i] = (pr + qv(qr, t0 * g), qm(qr, r0)); B[i] = (pb + qv(qb, tr * g), qm(qb, r)); G[i] = g * s0
        else: R[i] = (t0, r0); B[i] = (tr, r); G[i] = s0
    for i in range(len(K)): welt(i)
    um = lambda p, q: np.concatenate([np.stack([p[..., 0], p[..., 2], p[..., 1]], -1) * 100, np.stack([-q[..., 0], -q[..., 2], -q[..., 1], q[..., 3]], -1)], -1)
    return {K[i]['name']: (um(*R[i]), um(*B[i])) for i in range(len(K)) if 'name' in K[i]}, T
PAAR = dict(pelvis='pelvis', spine_01='spine_01', spine_02='spine_01', spine_03='spine_02', spine_04='spine_02', spine_05='spine_03', neck_01='neck_01', neck_02='neck_01', head='head', **{f'{b}_{s}': f'{b}_{s}' for b in ('clavicle', 'upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot', 'ball') for s in 'lr'})
FOLGE_ = {'upperarm': 'lowerarm', 'lowerarm': 'hand', 'thigh': 'calf', 'calf': 'foot'}
BLATT = [b for b in range(len(NAMEN)) if NAMEN[b] in PAAR]
def setze(W, q):
    """Weltdrehungen q {Knochen: quat} von oben nach unten setzen; Rest bleibt in Ruhe"""
    L = REF.copy(); G = [None] * len(NAMEN)
    for i in range(len(NAMEN)):
        p = ELTERN[i]; n = NAMEN[i]; pq = np.array([0, 0, 0, 1.]) if p < 0 else G[p]
        if n in q: L[i, 3:] = qm(qk(pq), q[n])
        G[i] = qm(pq, L[i, 3:])
    L[N('pelvis'), :3] = W; return L
def uebertrage(f):
    K, T = lade(f); aus = {}
    for z, q in PAAR.items():  # Ruhelage der Glieder angleichen (beide stehen nicht genau gleich da)
        b, _, s = z.partition('_')
        if b in FOLGE_ and s in 'lr' and s: d = K[FOLGE_[b] + '_' + s][0][:3] - K[z][0][:3]; aus[z] = qzw(pos(FOLGE_[b] + '_' + s) - pos(z), d)
    hz = pos('pelvis')[2]; hq = K['pelvis'][0][2]; bl = lambda P: np.linalg.norm(P('thigh_l') - P('calf_l')) + np.linalg.norm(P('calf_l') - P('foot_l')); m = bl(pos) / bl(lambda x: K[x][0][:3])
    n = len(K['pelvis'][1]); BI = []
    for i in range(n):
        q = {z: qm(qm(K[a][1][i, 3:], qk(K[a][0][3:])), qm(aus.get(z, np.array([0, 0, 0, 1.])), RW[N(z), 3:])) for z, a in PAAR.items()}; p = (K['pelvis'][1][i, :3] - K['pelvis'][0][:3]) * m + pos('pelvis'); BI.append(setze(p, q))
    BI = np.array(BI); W = np.array([fk(x) for x in BI]); tief = min(W[:, N('ball_' + s), 2].min() for s in 'lr') - pos('ball_l')[2]; BI[:, N('pelvis'), 2] -= tief  # tiefster Ballen genau am Boden
    return BI, T, m
def boden(BI, T, r):
    """Tempo, mit dem der Boden unter den stehenden Fuessen wegzieht, in Richtung r (cm/s)"""
    W = np.array([fk(x) for x in BI[:-1]]); v = []
    for s in 'lr':
        for b in ('ball_', 'foot_'):
            P = W[:, N(b + s), :3]; V = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) * FPS * (len(BI) - 1) / round(T * FPS) / 2; u = -(V[:, :2] @ r); h = P[:, 2] - P[:, 2].min(); v += list(u[(h < 2.2) & (u > 20)])
    return float(np.median(v)) if v else 0.
def weg(BI, T, r, v): A = BI.copy(); A[:, N('root'), :2] += np.linspace(0, v * T, len(A))[:, None] * np.asarray(r)[None]; return dict(bilder=np.round(A, 5).tolist(), dauer=T)
def bahn(BI, wi=0., weit=1., hub=1., becken=.55, fuss=.75, gerade=0., hoch=0., ruck=False, seit=1.):
    """Fuesse auf einer um wi Grad nach rechts gedrehten Bahn, Schritte weit-mal so lang und hub-mal so hoch (seit: quer zum Blick); Becken und Fuesse drehen zum Teil mit.
    gerade: richtet den Rumpf um so viele Grad auf. hoch: hebt das Becken, falls die Aufnahme zu tief kniet (Anteil der Strecke bis zum Stand). ruck: rueckwaerts abgespielt"""
    import anim as An; aus = []; dz = lambda g: qa([0, 0, 1.], g); W = np.array([fk(x) for x in BI]); pz = W[:-1, N('pelvis'), 2]; mitte = {s: W[:-1, N('foot_' + s), :2].mean(0) for s in 'lr'}; W = W[::-1] if ruck else W; B0 = BI[::-1] if ruck else BI
    fz = {s: W[:, N('foot_' + s), 2].min() for s in 'lr'}; w_ = lambda a: wi * a
    for L, w in zip(B0, W):
        h = An.Haltung(L); p0 = np.array([pos('pelvis')[0], pos('pelvis')[1]]); by = dz(w_(becken)); h.L[N('pelvis'), 3:] = qm(by, h.L[N('pelvis'), 3:]); h.L[N('pelvis'), 2] += hoch * (pos('pelvis')[2] - pz.mean()); h.neu()
        for b in PAAR:  # Oberkoerper bleibt vorn
            if b.startswith(('spine', 'neck', 'head')): h.welt(b, qm(qa([1., 0, 0], gerade * dict(spine_01=.3, spine_02=.5, spine_03=.7, spine_04=.9).get(b, 1.)), w[N(b), 3:]))
        for s in 'lr':
            F = w[N('foot_' + s), :3].copy(); K_ = w[N('calf_' + s), :3]; A = w[N('thigh_' + s), :3]; d = F[:2] - mitte[s]; quer = (mitte[s] - p0); d = d * [seit, weit]; F[:2] = p0 + qv(dz(w_(1.)), np.r_[d, 0])[:2] + qv(dz(w_(.5)), np.r_[quer, 0])[:2]; F[2] = fz[s] + (F[2] - fz[s]) * hub
            pol = qv(dz(w_(fuss)), K_ - (A + w[N('foot_' + s), :3]) / 2 + np.array([0, 3., 0])); a, b, _, _ = An.BEIN[s].loese(h.p('thigh_' + s), F, pol); h.welt('thigh_' + s, a); h.welt('calf_' + s, b)
            for n in ('foot_', 'ball_'): h.welt(n + s, qm(dz(w_(fuss)), w[N(n + s), 3:]))
        aus.append(h.L.copy())
    return np.array(aus)
R_ = lambda wi: np.array([-np.sin(np.radians(wi)), np.cos(np.radians(wi))])  # Laufrichtung; rechts ist -x
def alle():
    """Die Bewegungen des Spiels: Name -> Aufnahme, Winkel, Einstellungen"""
    roh = {}; aus = {}
    def nimm(f): roh.setdefault(f, uebertrage(f)); return roh[f]
    def dazu(name, f, ziel, **k):
        """ziel: Laufrichtung in Grad nach rechts"""
        BI, T, _ = nimm(f); ruck = k.get('ruck', False); A = bahn(BI, **k); A = A - 0; A[-1] = A[0]; v = boden(A, T, R_(ziel)); aus[name] = weg(A, T, R_(ziel), v); print('%-18s %-15s Schritt %3.0f' % (name, f, v * T))
    for i, (n, wi) in enumerate(zip(('Fwd', 'Fwd_Right', 'Right', 'Bwd_Right', 'Bwd', 'Bwd_Left', 'Left', 'Fwd_Left'), (0, 45, 90, 135, 180, 225, 270, 315))):
        z = (wi + 180) % 360 - 180; r = (z - 180 + 180) % 360 - 180  # r: Abweichung von rueckwaerts
        for art, f, kw in (('Geh', 'walk', dict(weit=1.3)), ('GehG', 'walk-female', dict(weit=1.3)), ('GehK', 'walk-large', dict(weit=1.55))):
            if n in ('Left', 'Right'): dazu(f'M2M_{art}_{n}', dict(Right='strafe-left', Left='strafe-right')[n], z, seit=1.55)  # die Namen der Aufnahmen meinen die Seite des Betrachters
            elif 'Fwd' in n: dazu(f'M2M_{art}_{n}', f, z, wi=z, **kw)
            else: dazu(f'M2M_{art}_{n}', 'walk-backwards', z, wi=r, weit=1.45, hub=1.1)
        if abs(z) <= 90: dazu('M2M_Lauf_' + n, 'jog', z, wi=z, weit=.86 if abs(z) < 60 else .74, hub=.9, hoch=.25)
        else: dazu('M2M_Lauf_' + n, 'jog', z, wi=r, weit=.68, hub=.62, hoch=.35, gerade=12, ruck=True)
    dazu('M2M_Sprint', 'sprint', 0); dazu('M2M_GehS', 'walk-formal', 0, weit=1.3); dazu('M2M_GehB', 'walk-relaxed', 0, weit=1.15); dazu('M2M_LaufF', 'run-female', 0, weit=1.1); dazu('M2M_LaufP', 'polearm-run', 0, weit=1.05)
    return aus
if __name__ == '__main__':
    if sys.argv[1:] == ['alle']: json.dump(alle(), open('D:/WeldenRing_Cache/bau/m2m.json', 'w')); sys.exit()
    for f in sys.argv[1:]:
        BI, T, m = uebertrage(f); W = np.array([fk(x) for x in BI]); print(f, 'T %.2f Mass %.2f' % (T, m), 'Becken z %.0f-%.0f' % (W[:, N('pelvis'), 2].min(), W[:, N('pelvis'), 2].max()), 'xy', np.round(W[:, N('pelvis'), :2].std(0), 1), 'v', {k: round(boden(BI, T, np.array(r, float))) for k, r in dict(vorn=(0, 1), rueck=(0, -1), links=(1, 0), rechts=(-1, 0)).items()}, 'Hub Fuss', np.round([np.ptp(W[:, N('foot_l'), k]) for k in range(3)]), 'Naht %.1f' % np.abs(W[0, :, :3] - W[-1, :, :3]).max())
