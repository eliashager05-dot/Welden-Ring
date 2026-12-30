"""Skelett der Unreal-Figur (cm, Unreal-Achsen) fuer Ruestung und Animation"""
import numpy as np, json
D = json.load(open('D:/WeldenRing_Cache/bau/skelett.json')); NAMEN = D['namen']; NR = {n: i for i, n in enumerate(NAMEN)}; REF = np.array(D['ref'])
def qm(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); x1, y1, z1, w1 = np.moveaxis(a, -1, 0); x2, y2, z2, w2 = np.moveaxis(b, -1, 0)
    return np.stack([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2], -1)
def qk(a): return np.asarray(a, float) * [-1, -1, -1, 1]
def qv(q, v): q = np.asarray(q, float); v = np.asarray(v, float); t = 2 * np.cross(q[..., :3], v); return v + q[..., 3:4] * t + np.cross(q[..., :3], t)
def qn(q): q = np.asarray(q, float); return q / np.linalg.norm(q, axis=-1, keepdims=True)
def qa(achse, grad): a = np.asarray(achse, float); a = a / np.linalg.norm(a); g = np.radians(np.asarray(grad, float)) / 2; return np.concatenate([a * np.sin(g)[..., None], np.cos(g)[..., None]], -1)
def qzw(a, b):
    """kuerzeste Drehung von Richtung a nach b"""
    a = np.asarray(a, float) / np.linalg.norm(a, axis=-1, keepdims=True); b = np.asarray(b, float) / np.linalg.norm(b, axis=-1, keepdims=True); c = np.cross(a, b); w = 1 + (a * b).sum(-1, keepdims=True); return qn(np.concatenate([c, np.maximum(w, 1e-8)], -1))
def qmat(M):
    """Spaltenmatrix -> Quaternion"""
    M = np.asarray(M, float); t = np.trace(M)
    if t > 0: s = np.sqrt(t + 1) * 2; q = [(M[2, 1] - M[1, 2]) / s, (M[0, 2] - M[2, 0]) / s, (M[1, 0] - M[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(M))); j, k = (i + 1) % 3, (i + 2) % 3; s = np.sqrt(M[i, i] - M[j, j] - M[k, k] + 1) * 2; q = [0] * 4; q[i] = s / 4; q[j] = (M[j, i] + M[i, j]) / s; q[k] = (M[k, i] + M[i, k]) / s; q[3] = (M[k, j] - M[j, k]) / s
    return qn(q)
def slerp(a, b, t):
    a = np.asarray(a, float); b = np.asarray(b, float); d = (a * b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.abs(d); t = np.asarray(t, float)[..., None] if np.ndim(t) else t; th = np.arccos(np.clip(d, -1, 1)); s = np.sin(th); k = s < 1e-5; s = np.where(k, 1, s); return qn(np.where(k, a + (b - a) * t, (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / s))
# Elternliste: aus Ruhelage bestimmt
def _eltern():
    W = np.array(D['refwelt']); P = [-1]; 
    for i in range(1, len(NAMEN)):
        best = None
        for j in range(i - 1, -1, -1):
            q = qm(W[j, 3:], REF[i, 3:]); p = W[j, :3] + qv(W[j, 3:], REF[i, :3]); e = np.linalg.norm(p - W[i, :3]) + 5 * (1 - abs(q @ W[i, 3:]))
            if best is None or e < best[0] - 1e-3: best = (e, j)
        P.append(best[1])
    return P
ELTERN = _eltern()
def _kette(ids, W, L):
    """Weltlagen der Knochen ids (Eltern zuerst) aus lokalen Lagen; W, L Listen. Bewusst ohne numpy, das ist hier viel schneller"""
    for i in ids:
        p = ELTERN[i]
        if p < 0: W[i] = list(L[i]); continue
        px, py, pz, ax, ay, az, aw = W[p]; x, y, z, bx, by, bz, bw = L[i]
        tx = 2 * (ay * z - az * y); ty = 2 * (az * x - ax * z); tz = 2 * (ax * y - ay * x)
        W[i] = [px + x + aw * tx + ay * tz - az * ty, py + y + aw * ty + az * tx - ax * tz, pz + z + aw * tz + ax * ty - ay * tx, aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]
    return W
def fk(L):
    """L (n,7) lokal -> Welt"""
    return np.array(_kette(range(len(L)), [None] * len(L), np.asarray(L).tolist()))
def _nach(i):
    r = []; st = [j for j, p in enumerate(ELTERN) if p == i]
    while st: j = st.pop(0); r.append(j); st += [k for k, p in enumerate(ELTERN) if p == j]
    return r
NACH = [_nach(i) for i in range(len(NAMEN))]
RW = fk(REF)
def pos(n): return RW[NR[n], :3]
def griff(seite='r'):
    """Lage der Waffe in der Hand: Ursprung Griffmitte, X Klinge, Y Schneide (Fingerrichtung). Lokal zur Hand"""
    s = '_' + seite; X = pos('index_01' + s) - pos('pinky_01' + s); X /= np.linalg.norm(X); F = pos('middle_01' + s) - pos('hand' + s); F /= np.linalg.norm(F); F0 = F.copy(); Y = F - (F @ X) * X; Y /= np.linalg.norm(Y); N = np.cross(X, Y); N *= np.sign(N @ (pos('middle_03' + s) - pos('middle_01' + s))); Zz = np.cross(X, Y); p = (pos('index_01' + s) + pos('pinky_01' + s)) / 2 + N * 3.0 - F0 * .6; q = qmat(np.c_[X, Y, Zz]); h = RW[NR['hand' + s]]; return qv(qk(h[3:]), p - h[:3]), qm(qk(h[3:]), q), qv(qk(h[3:]), N)
GR, GL = griff('r'), griff('l')
if __name__ == '__main__': print([(NAMEN[i], NAMEN[p]) for i, p in enumerate(ELTERN) if p >= 0 and i < 40]); print(GR, GL)
