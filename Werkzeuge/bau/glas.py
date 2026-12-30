"""Buntglas (Saal, Gruft, Rose) und Blutfleck: nur Farbe, leuchtet im Spiel von aussen"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import numpy as np; from netz import png, glatt; Z = 'D:/WeldenRing_Cache/bau/tex/'
def vor(x, y, P):
    d1 = np.full(x.shape, 9e9, np.float32); d2 = d1.copy(); w = np.zeros(x.shape, int)
    for i, (a, b) in enumerate(P): d = np.hypot(x - a, y - b).astype(np.float32); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1); w[m] = i
    return d2 - d1, w
PAL = np.array([[.10, .22, .62], [.16, .38, .78], [.07, .13, .42], [.45, .60, .85], [.55, .08, .07], [.75, .50, .14], [.20, .42, .40], [.32, .16, .46]])
def fenster(name, w, h, br, ho, seed, figur):
    """w,h Bildpunkte; br,ho Meter"""
    r = np.random.default_rng(seed); x, y = np.meshgrid((np.arange(w) + .5) / w * br, (np.arange(h) + .5) / h * ho); P = np.c_[r.random(int(br * ho * 5)) * br, r.random(int(br * ho * 5)) * ho]; e, i = vor(x, y, P); f = PAL[r.choice(8, len(P), p=[.25, .22, .2, .15, .04, .04, .06, .04])][i] * (.65 + .7 * r.random(len(P)))[i][..., None]; blei = 1 - glatt(.012, .030, e)
    if figur:  # Ritter mit Ring ueber dem Haupt
        cx = br / 2; q = ho * .56; k = np.hypot((x - cx), (y - q + 1.9)) < .36; koe = np.abs(x - cx) < .42 + .5 * np.clip((y - q + 1.45) / 4, 0, 1); koe &= (y > q - 1.5) & (y < q + 2.6); ring = np.abs(np.hypot(x - cx, y - q + 2.0) - .86); g = np.random.default_rng(seed + 1).random(len(P))[i]
        f = np.where(koe[..., None], np.array([.50, .07, .06]) * (.5 + g[..., None]), f); f = np.where(k[..., None], np.array([.78, .66, .46]) * (.7 + .5 * g[..., None]), f); f = np.where((ring < .10)[..., None], np.array([1.0, .66, .20]) * (.7 + .5 * g[..., None]), f); sw = (np.abs(x - cx) < .055) & (y > q - 1.0) & (y < q + 2.2); f = np.where(sw[..., None], [.85, .88, .95], f)
        for d in (np.abs(ring - .10), np.abs(np.hypot(x - cx, y - q + 1.9) - .36), np.where(sw, 0, np.maximum(np.abs(np.abs(x - cx) - .07), 0) + ((y < q - 1) | (y > q + 2.2)) * 9)): blei = np.maximum(blei, 1 - glatt(.012, .032, d))
    st = np.minimum(np.abs((y % .8) - .4), 9); blei = np.maximum(blei, (1 - glatt(.010, .022, np.abs((y % 1.1) - .55))) ); blei = np.maximum(blei, 1 - glatt(.010, .022, np.abs((x % (br / 4)) - br / 8)) * 1.0)
    fehlt = (np.random.default_rng(seed + 2).random(len(P)) < .05)[i]; schl = .55 + .45 * np.sin(x * 37 + np.sin(y * 23) * 2) * np.sin(y * 31 + np.sin(x * 19) * 2); f = f * (.8 + .25 * schl[..., None]); f = np.where(fehlt[..., None], [.55, .68, .95], f); f *= (1 - blei)[..., None]; png(Z + f'T_{name}_D.png', np.clip(f, 0, 1) ** (1 / 2.2)); print('WRI', name)
def rose():
    n = 1536; x, y = np.meshgrid((np.arange(n) + .5) / n * 7.8 - 3.9, (np.arange(n) + .5) / n * 7.8 - 3.9); r = np.random.default_rng(5); P = []
    for R_, k in ((.3, 6), (.85, 12), (1.45, 12), (2.0, 24), (2.6, 24), (3.05, 36), (3.6, 48)): P += [(np.cos(a) * R_, np.sin(a) * R_) for a in (np.arange(k) + .5) / k * 2 * np.pi]
    P = np.array(P); e, i = vor(x, y, P); R = np.hypot(*P.T); w = np.arctan2(P[:, 1], P[:, 0]); s = ((w / (2 * np.pi) * 12) % 1 > .5).astype(int); fa = np.where((R < .5)[:, None], [1, .62, .18], np.where((R < 1)[:, None], [.62, .08, .06], np.where((R < 2.2)[:, None], PAL[[0, 4]][s], np.where((R < 2.8)[:, None], PAL[[1, 5]][s], PAL[[2, 3]][s])))) * (.7 + .6 * r.random(len(P)))[:, None]; f = fa[i] * glatt(.012, .032, e)[..., None]; png(Z + 'T_Rose_D.png', np.clip(f, 0, 1) ** (1 / 2.2)); print('WRI Rose')
if __name__ == '__main__': fenster('Glas_Saal', 1024, 4096, 3.2, 12.8, 1, True); fenster('Glas_Gruft', 512, 2048, 1.4, 5.6, 3, False); rose()
