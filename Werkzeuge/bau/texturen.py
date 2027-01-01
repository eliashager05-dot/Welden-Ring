"""Erzeugt alle kachelbaren Texturen: _D Farbe, _N Normale (DirectX), _M (R Verdeckung, G Rauheit, B Metall). Aufruf: python texturen.py [namen]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import numpy as np; from netz import png, glatt; from math import pi
Z = 'D:/WeldenRing_Cache/bau/tex/'; os.makedirs(Z, exist_ok=True); n = 2048
fx = np.fft.fftfreq(n)[:, None] * n; fy = np.fft.rfftfreq(n)[None] * n; FQ = np.sqrt(fx * fx + fy * fy)
def norm(a): return (a - a.mean()) / (a.std() + 1e-9)
def nz(seed, lo, hi, e=1.0, stretch=(1, 1)):
    """kachelbares Bandrauschen, Frequenzen lo..hi je Kachel, Abfall 1/f^e, Mittel 0 Streuung 1"""
    q = np.sqrt((fx * stretch[0]) ** 2 + (fy * stretch[1]) ** 2); H = np.where(q > 0, 1 / np.maximum(q, 1e-6) ** e, 0) * glatt(lo * .6, lo, q) * (1 - glatt(hi, hi * 1.5, q))
    r = np.random.default_rng(seed); return norm(np.fft.irfft2(np.fft.rfft2(r.standard_normal((n, n)).astype(np.float32)) * H, s=(n, n)))
def weich(a, s): return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (pi * FQ / n * s) ** 2), s=(n, n))
def zellen(seed, k, verz=None):
    """Voronoi: Abstand zum Rand, Zellnummer (0..1)"""
    r = np.random.default_rng(seed); pts = r.random((k, k, 2)) * .9 + .05; idn = r.random((k, k)); y, x = np.meshgrid(np.arange(n) / n * k, np.arange(n) / n * k, indexing='ij')
    if verz is not None: x = x + verz[0]; y = y + verz[1]
    iy = np.floor(y).astype(int); ix = np.floor(x).astype(int); d1 = np.full((n, n), 9., np.float32); d2 = d1.copy(); wer = np.zeros((n, n), np.float32)
    for a in range(-1, 2):
        for b in range(-1, 2):
            p = pts[(iy + a) % k, (ix + b) % k]; d = np.sqrt((iy + a + p[..., 0] - y) ** 2 + (ix + b + p[..., 1] - x) ** 2); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); wer = np.where(m, idn[(iy + a) % k, (ix + b) % k], wer); d1 = np.where(m, d, d1)
    return d2 - d1, wer
def normale(h, st):
    """h in Pixeln Hoehe"""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * st; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * st; L = np.sqrt(gx * gx + gy * gy + 1); return np.stack([-gx / L, -gy / L, 1 / L], -1) * .5 + .5
def verdeckt(h, s=12, k=.12): return np.clip(1 - np.maximum(0, weich(h, s) - h) * k, 0, 1)
def lin(*c): return np.array(c, float) / 255
def misch(a, b, t): return a + (b - a) * t[..., None]
def raus(name, D, h, st, ao, ra, me=0.):
    png(Z + f'T_{name}_D.png', D); png(Z + f'T_{name}_N.png', normale(h, st)); png(Z + f'T_{name}_M.png', np.stack([ao, np.clip(ra, .03, 1), np.zeros((n, n)) + me], -1)); print('WRI', name, 'D', D.mean((0, 1)).round(2), 'R', ra.mean().round(2), flush=True)

def stein():
    v = (nz(1, 2, 40, 1.4) * .12, nz(2, 2, 40, 1.4) * .12); riss, wer = zellen(3, 5, v); riss2, _ = zellen(4, 13, (v[0] * 2, v[1] * 2)); da = glatt(.1, .9, nz(5, 1, 6, 1.2)); da2 = glatt(.5, 1.4, nz(6, 1, 9, 1.2))
    R1 = (1 - glatt(0, .035, riss)) * da; R2 = (1 - glatt(0, .05, riss2)) * da2
    gro = nz(7, 2, 24, 1.3); mit = nz(8, 12, 160, 1.1); fein = nz(9, 90, 900, .5); loch = glatt(1.5, 2.4, nz(10, 40, 260, .7)); meissel = nz(11, 6, 300, .6, (1, 7)) * glatt(-.3, 1, nz(12, 1, 5, 1))
    ab = glatt(.9, 1.15, gro + mit * .35)  # abgeplatzte Schicht
    h = gro * 3 + mit * 1.9 + fein * .5 + meissel * .8 - loch * 6 - R1 * 16 - R2 * 8 - ab * 5; ao = verdeckt(h, 14, .075)
    t = glatt(-1.6, 1.6, nz(13, 1, 30, 1.3) + mit * .35); D = misch(lin(92, 90, 88), lin(140, 135, 126), t); D = misch(D, lin(78, 74, 66), glatt(.4, 1.8, nz(14, 2, 60, 1.2)) * .6); D = misch(D, lin(152, 148, 141), ab * .45)
    lauf = glatt(.4, 1.9, nz(15, 3, 300, 1.0, (5, 1))); D = misch(D, lin(58, 56, 54), lauf * .45); D = misch(D, lin(98, 100, 82), glatt(1.0, 2.2, nz(16, 5, 120, 1.0)) * .4)
    D *= (1 + fein * .045)[..., None]; D *= (.42 + .58 * ao)[..., None]; D *= (1 - .55 * np.maximum(R1, R2))[..., None]; raus('Stein', D, h, .55, ao, .80 + mit * .035 + fein * .025 - lauf * .08 + ab * .06)
def metall():
    beule = nz(21, 2, 14, 1.4); ham = nz(22, 14, 60, 1.0); kr = np.zeros((n, n))
    for i, (s, f) in enumerate(((1, 26), (14, 1), (3, 30), (22, 2))): k = nz(30 + i, 8, 900, .25, (s, f)); kr = np.maximum(kr, glatt(2.5, 3.5, k) * glatt(-.2, 1, nz(40 + i, 2, 12, 1)))
    rost = glatt(.55, 1.6, nz(23, 2, 90, 1.05) + .25 * nz(24, 60, 500, .6)); gr = glatt(1.6, 2.3, nz(25, 60, 500, .5)); fein = nz(26, 100, 900, .4)
    h = beule * 2.2 + ham * .75 + fein * .12 - kr * 1.6 - gr * 1.5 + rost * (1.2 + nz(27, 60, 700, .5) * .9); ao = verdeckt(h, 8, .1)
    D = misch(lin(128, 130, 134), lin(158, 158, 158), glatt(-1.5, 1.5, nz(28, 2, 50, 1.1))); D = misch(D, lin(196, 195, 190), kr * .6); D = misch(D, lin(80, 76, 72), glatt(.3, 1.8, nz(29, 2, 40, 1.2)) * .55); D = misch(D, misch(lin(74, 44, 28), lin(112, 66, 38), glatt(-1, 1.5, fein)), rost * .85); D *= (.6 + .4 * ao)[..., None]
    raus('Metall', D, h, .5, ao, .36 + .06 * ham * .5 + .10 * glatt(-.5, 1.5, nz(28, 2, 50, 1.1)) + rost * .42 + kr * .06 + fein * .02, np.clip(1 - rost * .85, 0, 1))
def leder():
    v = (nz(51, 6, 60, 1) * .2, nz(52, 6, 60, 1) * .2); a, w = zellen(53, 80, v); falt = nz(54, 4, 60, 1.2, (1, 2.5)); h = glatt(0, .3, a) * 2.4 + falt * 1.4 + w * .7; ab = glatt(.4, 1.8, nz(55, 2, 40, 1.2)); ao = verdeckt(h, 6, .2)
    D = misch(lin(54, 38, 27), lin(84, 60, 42), glatt(-1.4, 1.4, nz(56, 2, 60, 1.1))); D = misch(D, lin(128, 98, 70), ab * .4 * glatt(.1, .4, a)); D *= (.45 + .55 * ao)[..., None]; raus('Leder', D, h, .6, ao, .62 - ab * .08 + falt * .03)
def kette():
    k = 44; y, x = np.meshgrid((np.arange(n) + .5) / n * k, (np.arange(n) + .5) / n * k, indexing='ij'); H = np.zeros((n, n))
    for vers in (0, 1):
        # versetzte Reihen ineinandergreifender Ringe
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                cy = np.floor(y - vers * .5) + .5 + vers * .5 + dy; cx = np.floor(x - vers * .5) + .5 + vers * .5 + dx; ry, rx = y - cy, x - cx; r = np.sqrt((ry * 1.02) ** 2 + (rx * .92) ** 2); q = 1 - ((r - .54) / .10) ** 2; ne = (1 if vers else -1) * ry * .55 + rx * .25
                H = np.maximum(H, np.where(q > 0, np.sqrt(np.maximum(q, 0)) * .4 + .3 + ne * .5, 0))
    h = H * 17; ao = np.clip(H * 1.25, 0, 1) ** 2; rost = glatt(.6, 1.7, nz(61, 2, 60, 1.1)); fl = nz(62, 60, 900, .4)
    D = misch(lin(110, 110, 112), lin(150, 150, 150), np.clip(H, 0, 1)); D = misch(D, lin(92, 58, 38), rost * .5); D *= (.05 + .95 * ao)[..., None]; raus('Kette', D, h, .5, ao, .42 + rost * .22 + fl * .03 + (1 - np.clip(H * 2, 0, 1)) * .4, np.clip(H * 2.5, 0, 1) * (1 - rost * .4))
def stoff():
    k = 220; y, x = np.meshgrid((np.arange(n) + .5) / n * k, (np.arange(n) + .5) / n * k, indexing='ij'); a = np.abs(np.sin(pi * y)); b = np.abs(np.sin(pi * x)); w = ((np.floor(x) + np.floor(y)) % 2) < 1; web = np.where(w, a * (1 - .35 * b), b * (1 - .35 * a)); web = web * (1 + .18 * nz(71, 3, 700, .4, (1, 8)) + .18 * nz(72, 3, 700, .4, (8, 1)))
    falt = nz(73, 2, 20, 1.4); h = web * 2.2 + falt * 3; ao = np.clip(.45 + .55 * web, 0, 1); dreck = glatt(.2, 1.7, nz(74, 1, 60, 1.2)); D = misch(lin(150, 150, 150), lin(190, 190, 190), glatt(-1.5, 1.5, nz(75, 2, 90, 1.0))); D = misch(D, lin(92, 86, 78), dreck * .7); D *= (.5 + .5 * ao)[..., None]; raus('Stoff', D, h, .5, ao, .9 - dreck * .05 + nz(76, 50, 500, .5) * .02)
def boden():
    """Erde, Asche und Moos"""
    a, w = zellen(81, 46, (nz(82, 4, 40, 1) * .3, nz(83, 4, 40, 1) * .3)); ki = glatt(.55, .8, w) * glatt(.02, .35, a); gro = nz(84, 2, 40, 1.3); fein = nz(85, 60, 900, .6); mo = glatt(.3, 1.2, nz(86, 2, 50, 1.1)); pol = nz(87, 40, 400, .4); h = gro * 4 + ki * 9 + fein * 1.2 + mo * (3 + pol * 1.8); ao = verdeckt(h, 10, .07)
    D = misch(lin(62, 56, 50), lin(96, 90, 82), glatt(-1.4, 1.4, gro * .6 + fein * .5)); D = misch(D, lin(118, 114, 108), ki * .7); D = misch(D, misch(lin(40, 46, 22), lin(82, 88, 42), glatt(-1.2, 1.6, pol)), mo * .85); D *= (.4 + .6 * ao)[..., None]; raus('Boden', D, h, .5, ao, .92 - ki * .1 + fein * .02)
def _verband(seed, reihen, je, fuge, schief=.0):
    """kachelbarer Laeuferverband: Abstand zur Fuge in Kacheln*n, Zufall je Stein, Hoehe im Stein 0..1"""
    r = np.random.default_rng(seed); z = np.cumsum(np.r_[0, r.uniform(.75, 1.25, reihen)]); z = z / z[-1] * n; y, x = np.meshgrid(np.arange(n) + .5, np.arange(n) + .5, indexing='ij'); w = nz(seed + 1, 2, 30, 1.2) * n * .0016; y = (y + w) % n; x = (x + nz(seed + 2, 2, 30, 1.2) * n * .0016) % n; D = np.zeros((n, n), np.float32); W = D.copy(); H = D.copy()
    for k in range(reihen):
        m = (y >= z[k]) & (y < z[k + 1]); u = np.cumsum(np.r_[0, r.uniform(.65, 1.35, je)]); u = u / u[-1] * n; o = r.uniform(0, n); xx = (x[m] + o) % n; j = np.clip(np.searchsorted(u, xx, 'right') - 1, 0, je - 1); q = r.random(je); D[m] = np.minimum(np.minimum(xx - u[j], u[j + 1] - xx), np.minimum(y[m] - z[k], z[k + 1] - y[m])) - fuge; W[m] = q[j]; H[m] = (y[m] - z[k]) / (z[k + 1] - z[k])
    return D, W, H
def quader():
    """Kalksteinquader fuer ferne Mauern, 8 x 8 m je Kachel. Farbe waehlt das Material, die Maske B traegt den Zufall je Stein"""
    D, W, H = _verband(401, 16, 9, 5); st = glatt(0, 9, D + nz(405, 20, 200, .9) * 2.4); fein = nz(406, 30, 700, .6); ris = (1 - glatt(0, .03, zellen(407, 7, (nz(408, 2, 40, 1.3) * .15, nz(409, 2, 40, 1.3) * .15))[0])) * glatt(.5, 1.2, nz(410, 1, 8, 1.1)); h = st * (11 + W * 7) + fein * 1.1 * st + nz(411, 6, 60, 1.1) * 1.5 - ris * 7; ao = np.clip(.25 + .75 * st, 0, 1) * verdeckt(h, 10, .06); C = np.stack([(.62 + .05 * fein) * (.45 + .55 * ao) * (1 - .4 * ris)] * 3, -1)
    png(Z + 'T_Quader_D.png', C); png(Z + 'T_Quader_N.png', normale(h, .5)); png(Z + 'T_Quader_M.png', np.stack([ao, .86 + fein * .03, W], -1)); print('WRI Quader')
def schindel():
    """Dachziegel fuer ferne Daecher, 8 x 8 m je Kachel"""
    D, W, H = _verband(421, 20, 22, 2); fein = nz(425, 30, 700, .6); H = 1 - H; st = glatt(0, 6, D); h = st * 5 + (1 - H) * 16 + W * 5 + fein * .8; ao = np.clip(.35 + .65 * st, 0, 1) * (1 - .55 * glatt(.72, 1, H)); C = np.stack([(.62 + .05 * fein) * (.4 + .6 * ao)] * 3, -1)
    png(Z + 'T_Schindel_D.png', C); png(Z + 'T_Schindel_N.png', normale(h, .5)); png(Z + 'T_Schindel_M.png', np.stack([ao, .8 + fein * .03, W], -1)); print('WRI Schindel')
def rauschen():
    png(Z + 'T_Rausch_M.png', np.stack([glatt(-2.2, 2.2, nz(91, 2, 60, 1.25)), glatt(-2.2, 2.2, nz(92, 3, 200, 1.0)), glatt(-2.2, 2.2, nz(93, 1, 12, 1.3))], -1)); print('WRI Rausch')
def brokat():
    """Damast fuer Lady Gwens Mantel: matter Grund, gewebte Ranken und Blueten, die nur im Streiflicht heller stehen"""
    k = 4; y, x = np.meshgrid((np.arange(n) + .5) / n * k, (np.arange(n) + .5) / n * k, indexing='ij'); H = np.zeros((n, n))
    for ox, oy in ((0, 0), (.5, .5)):
        u = (x + ox) % 1 - .5; v = (y + oy) % 1 - .5; au = np.abs(u); r = np.hypot(au, v); w = np.arctan2(v, au)
        H = np.maximum(H, glatt(.012, .0, np.abs(r - .10 * (1 + .45 * np.cos(5 * np.arctan2(v, u) + pi / 2)))) + glatt(.055, .035, r) * .8)  # Bluete
        for s_, r0, m0 in ((1, .115, (.17, .20)), (-1, .105, (.19, -.17)), (1, .06, (.33, .04))):
            du, dv = au - m0[0], v - m0[1]; rr = np.hypot(du, dv); ww = np.arctan2(dv, du) * s_; sp = r0 * (.25 + .75 * ((ww + pi) / (2 * pi))); H = np.maximum(H, glatt(.013, .004, np.abs(rr - sp))); H = np.maximum(H, glatt(.018, .008, rr) * .9)
            for b in range(5): a = -pi + (b + .7) * 2 * pi / 5; q = r0 * (.25 + .75 * ((a + pi) / (2 * pi))); lu, lv = m0[0] + np.cos(a * s_) * q * 1.22, m0[1] + np.sin(a * s_) * q * 1.22; H = np.maximum(H, glatt(1.2, .7, np.hypot((au - lu) / .024, (v - lv) / .036)))
        H = np.maximum(H, glatt(.010, .003, np.abs(au - .30 * np.cos(v * pi) ** 2)) * .8)
    H = np.clip(H, 0, 1); web = nz(301, 200, 900, .2, (1, 5)); alt = glatt(.2, 1.8, nz(302, 1, 40, 1.2)); h = H * 3 + web * .35; ao = np.clip(.75 + .25 * H, 0, 1); D = misch(lin(66, 70, 86), lin(142, 146, 158), H * (.75 - .4 * alt)); D *= (1 + web * .05)[..., None]; D = misch(D, lin(84, 78, 72), alt * .35); raus('Brokat', D, h, .6, ao, .82 - H * .30 + alt * .08)
def borte():
    """Goldborte, laeuft in U; V ist die Breite: Randlitzen, dazwischen Wellenranke mit Blaettern und Knoten"""
    y, x = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n * 2, indexing='ij'); v = y - .5; H = np.zeros((n, n)); u = x % 1; m = .22 * np.sin(2 * pi * u); H = np.maximum(H, glatt(.045, .015, np.abs(v - m) * .8))
    for c, sg in ((.25, -1), (.75, 1)):
        du = u - c; dv = v - sg * .06; rr = np.hypot(du, dv); w = np.arctan2(dv, du * sg); sp = .055 + .075 * (w + pi) / (2 * pi); H = np.maximum(H, glatt(.024, .008, np.abs(rr - sp))); H = np.maximum(H, glatt(.036, .018, rr))
        for a in (.3, 1.2, 2.1, 3.0): lu, lv = c + np.cos(a) * .19, sg * (.06 - np.sin(a) * .20); H = np.maximum(H, glatt(1.15, .75, np.hypot((u - lu) / .045, (v - lv) / .055)))
    for a, b in ((.44, .022), (.385, .012)): H = np.maximum(H, glatt(b, b * .4, np.abs(np.abs(v) - a)) * (.75 + .25 * np.abs(np.sin(x * 60 * pi))))
    H = np.where(np.abs(v) > .475, .6, H); fa = nz(311, 120, 900, .2, (4, 1)); ab = glatt(.3, 1.7, nz(312, 2, 60, 1.1)); h = H * 7 + fa * .5; ao = np.clip(.35 + .65 * H, 0, 1); D = misch(lin(38, 34, 34), lin(196, 160, 92), H * (1 - .45 * ab)); D *= (1 + fa * .06)[..., None]; raus('Borte', D, h, .55, ao, .72 - H * .30 + ab * .12, np.clip(H * 1.1 - .15 - ab * .35, 0, 1))
alle = [stein, metall, leder, kette, stoff, boden, rauschen, brokat, borte, quader, schindel]
for f in alle:
    if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]: f()
