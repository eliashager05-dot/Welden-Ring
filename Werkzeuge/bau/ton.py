"""Alle Klaenge und die Musik, komplett berechnet. Aufruf: python ton.py [klang|musik1|musik2|umgebung]"""
import sys, os; sys.dont_write_bytecode = True
import numpy as np, wave; from math import pi
SR = 44100; Z = 'D:/WeldenRing_Cache/bau/ton/'; os.makedirs(Z, exist_ok=True); rng = np.random.default_rng(7)
t_ = lambda s: np.arange(int(s * SR)) / SR
def spek(x, f): n = len(x); return np.fft.irfft(np.fft.rfft(x) * f(np.fft.rfftfreq(n, 1 / SR)), n)
tief = lambda x, g, o=4: spek(x, lambda f: 1 / np.sqrt(1 + (f / g) ** o)); hoch = lambda x, g, o=4: spek(x, lambda f: 1 / np.sqrt(1 + (g / np.maximum(f, 1e-3)) ** o))
band = lambda x, a, b: tief(hoch(x, a), b); rausch = lambda s: rng.standard_normal(int(s * SR)); huell = lambda n, an, ab: np.minimum(np.arange(n) / SR / max(an, 1e-4), 1) * np.exp(-np.maximum(np.arange(n) / SR - an, 0) / ab)
def lauf(f0, f1, s, k): t = t_(s); f = f1 + (f0 - f1) * np.exp(-t / k); return np.sin(2 * pi * np.cumsum(f) / SR)
def modal(s, fs, ab, amp=None):
    t = t_(s); return sum((amp[i] if amp else 1 / (1 + i * .4)) * np.sin(2 * pi * f * t + rng.random() * 6) * np.exp(-t / (ab / (1 + i * .35))) for i, f in enumerate(fs))
def hall(x, s=1.6, naess=.25, dunkel=3500, ring=False):
    n = len(x) if ring else len(x) + int(s * SR); L = int(min(s * 1.6, 5) * SR); out = []
    for k in range(2): ir = np.random.default_rng(100 + k).standard_normal(L) * np.exp(-np.arange(L) / SR / (s / 6.9)); ir = tief(ir, dunkel, 2); ir[:int(.012 * SR)] *= .2; ir /= np.sqrt((ir ** 2).sum()); m = n if ring else n + L; y = x if x.ndim == 1 else x[:, k]; out.append(np.fft.irfft(np.fft.rfft(y, m) * (np.fft.rfft(np.bincount(np.arange(L) % m, ir, m)) if ring else np.fft.rfft(ir, m)), m)[:n])
    y = x if x.ndim == 2 else np.c_[x, x]; y = y if ring else np.pad(y, ((0, n - len(y)), (0, 0))); return y * (1 - naess * .4) + np.stack(out, -1) * naess
def raus(name, x, pegel=.89, mono=True):
    x = np.asarray(x); x = x.mean(1) if mono and x.ndim == 2 else x; x = x - x.mean(0); x = np.tanh(x / np.abs(x).max() * 1.35); x = x / np.abs(x).max() * pegel
    if '_L_' not in name: e = min(400, len(x) // 8); r = np.linspace(1, 0, e); x[-e:] = (x[-e:].T * r).T
    x = (x * 32767).astype('<i2')
    with wave.open(Z + f'S_{name}.wav', 'wb') as w: w.setnchannels(1 if x.ndim == 1 else 2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes())
    print('WRI', name, round(len(x) / SR, 2), flush=True)
def lege(ziel, x, s, g=1.):
    i = int(s * SR); n = min(len(x), len(ziel) - i); ziel[i:i + n] += x[:n] * g; return ziel
def klang():
    leer = lambda s: np.zeros(int(s * SR)); metall = lambda s, ab, g=1.: modal(s, [g * f for f in (1187, 1893, 2711, 3540, 4977, 6310, 8123)], ab)
    for i in range(4): x = leer(.45); lege(x, band(rausch(.09), 90, 900) * huell(int(.09 * SR), .002, .022), 0, 2.4); lege(x, lauf(150, 62, .15, .02) * huell(int(.15 * SR), .001, .035), 0, .9); lege(x, hoch(rausch(.06), 2500) * huell(int(.06 * SR), .003, .012), .02, .20); lege(x, metall(.2, .035, .9 + i * .11), .03 + .01 * i, .06); lege(x, metall(.15, .02, 1.3 + i * .1), .085, .035); raus(f'Schritt{i + 1}', hall(x, .9, .22), .55)
    for i in range(3): x = leer(.9); lege(x, lauf(95, 34, .6, .05) * huell(int(.6 * SR), .003, .14), 0, 1.6); lege(x, band(rausch(.25), 60, 700) * huell(int(.25 * SR), .002, .05), 0, 1.6); lege(x, metall(.5, .09, .42 + i * .05), .03, .13); lege(x, metall(.4, .06, .7 + i * .07), .12, .08); raus(f'SchrittK{i + 1}', hall(x, 1.6, .3), .85)
    def wusch(s, a, b, m, br=1.6): t = np.linspace(0, 1, int(s * SR)); e = np.exp(-((t - m) / .16) ** 2); r = rausch(s); y = 0; 
    def wusch(s, a, b, m, w=.16):
        n = int(s * SR); t = np.linspace(0, 1, n); e = np.exp(-((t - m) / w) ** 2); r = rausch(s); y = np.zeros(n)
        for q in np.linspace(0, 1, 7): f = a + (b - a) * q; y += band(r, f * .8, f * 1.25) * np.exp(-((e - q) / .22) ** 2)
        return y * e
    for i in range(3): raus(f'Schwung{i + 1}', wusch(.38, 350 + i * 50, 2300 + i * 260, .42), .5)
    for i in range(2): x = wusch(.8, 90, 950 + i * 150, .45, .18); x += .7 * wusch(.8, 45, 220, .5, .2) ; raus(f'SchwungK{i + 1}', hall(x, 1.2, .2), .8)
    for i in range(3): x = leer(.7); lege(x, band(rausch(.12), 180, 2600) * huell(int(.12 * SR), .001, .028), 0, 2.6); lege(x, lauf(210, 58, .3, .025) * huell(int(.3 * SR), .001, .07), 0, 1.6); lege(x, metall(.6, .10, .62 + i * .08), 0, .30); lege(x, tief(rausch(.2), 600) * huell(int(.2 * SR), .02, .04), .03, 1.2); raus(f'Treffer{i + 1}', hall(x, 1.1, .2), .9)
    for i in range(2): x = leer(.9); lege(x, metall(.9, .17, .55 + i * .07), 0, .5); lege(x, lauf(180, 70, .3, .03) * huell(int(.3 * SR), .001, .07), 0, 1.5); lege(x, hoch(rausch(.05), 1500) * huell(int(.05 * SR), .0005, .012), 0, 1.0); raus(f'Block{i + 1}', hall(x, 1.2, .22), .85)
    x = leer(1.9); lege(x, modal(1.9, [2093, 3322, 4405, 5588, 7040, 9400], .75), 0, .55); lege(x, modal(1.9, [1046, 1567], .4), 0, .3); lege(x, hoch(rausch(.06), 3000) * huell(int(.06 * SR), .0005, .012), 0, 1.6); lege(x, lauf(260, 60, .4, .04) * huell(int(.4 * SR), .001, .1), 0, 1.2); raus('Parade', hall(x, 2.2, .35, 8000), .95)
    x = leer(2.4); lege(x, lauf(160, 28, 1.6, .1) * huell(int(1.6 * SR), .002, .45), 0, 2.2); lege(x, metall(1.6, .35, .33), 0, .4); lege(x, tief(rausch(1.), 1400) * huell(int(1. * SR), .003, .15), 0, 1.2); raus('Bruch', hall(x, 2.4, .35), .95)
    x = leer(1.6); lege(x, hoch(rausch(.35), 1800) * huell(int(.35 * SR), .05, .09), 0, .7); lege(x, lauf(140, 38, 1., .06) * huell(int(1. * SR), .002, .25), .06, 2.2); lege(x, metall(1.2, .25, .5), .06, .4); lege(x, tief(rausch(.6), 900) * huell(int(.6 * SR), .02, .13), .08, 1.5); raus('Kritisch', hall(x, 2., .3), .95)
    x = leer(.7); lege(x, wusch(.45, 160, 900, .4), 0, 1.); lege(x, band(rausch(.3), 100, 700) * huell(int(.3 * SR), .06, .07), .12, 1.4)
    for k in range(6): lege(x, metall(.12, .02, .8 + rng.random() * .6), .06 + rng.random() * .4, .07)
    raus('Rolle', hall(x, .9, .15), .6)
    x = leer(1.6)
    for k in range(3): g = lauf(300 + 60 * k, 640 + 50 * k, .09, .05) * huell(int(.09 * SR), .02, .03); lege(x, g, .35 + k * .24, .5)
    lege(x, modal(1.2, [880, 1108, 1318, 1760, 2637], .5) * np.minimum(t_(1.2) / .3, 1), .4, .16); lege(x, modal(.3, [3300, 4210, 6100], .05), .05, .15); raus('Trank', hall(x, 1.6, .35, 7000), .55)
    x = leer(2.6); lege(x, lauf(120, 24, 2.2, .1) * huell(int(2.2 * SR), .002, .55), 0, 2.6); lege(x, tief(rausch(1.4), 1100) * huell(int(1.4 * SR), .002, .18), 0, 1.9)
    for k in range(26): lege(x, band(rausch(.09), 300 + rng.random() * 900, 3500) * huell(int(.09 * SR), .001, .015), .08 + rng.exponential(.35), .5 * rng.random())
    raus('Boden', hall(x, 2.4, .3), .97)
    x = leer(3.6); lege(x, wusch(.7, 60, 700, .85, .3), 0, .8); lege(x, lauf(150, 22, 2.8, .14) * huell(int(2.8 * SR), .004, .8), .5, 2.8); lege(x, tief(rausch(2.8), 1600) * huell(int(2.8 * SR), .01, .5), .5, 2.); lege(x, hoch(rausch(2.2), 1200) * huell(int(2.2 * SR), .02, .35), .5, .35); raus('Explosion', hall(x, 3., .35), .98)
    x = leer(2.4); r = rausch(2.4); m = 1 + .6 * tief(rausch(2.4), 14) / .03 * .03; lege(x, tief(r, 1300) * huell(len(r), .12, .6) * (1 + .5 * np.sin(2 * pi * 17 * t_(2.4) + 3 * np.sin(2 * pi * 3 * t_(2.4)))), 0, 1.4); lege(x, wusch(1., 100, 1500, .3), 0, 1.); raus('Feuerwelle', hall(x, 1.6, .25), .9)
    def knurr(s, f0, f1, ab, seed):
        n = int(s * SR); t = t_(s); r = np.random.default_rng(seed); f = np.interp(t, [0, s * .25, s], [f0 * .8, f0, f1]) * (1 + .05 * tief(r.standard_normal(n), 9) * 40); ph = np.cumsum(f) / SR; q = 2 * (ph % 1) - 1; q += .8 * (2 * ((ph * .5) % 1) - 1) + .6 * (2 * ((ph * 1.013) % 1) - 1); q *= 1 + .8 * np.sin(2 * pi * 27 * t + 2 * np.sin(5 * t)); q += tief(r.standard_normal(n), 2500) * 1.3; y = sum(band(q, a * .82, a * 1.2) * g for a, g in ((330, 1.2), (690, 1.), (1250, .5), (2500, .25))); y += tief(q, 160) * 1.0; return y * np.minimum(t / .12, 1) * np.exp(-np.maximum(t - s * .5, 0) / ab)
    raus('Erwachen', hall(knurr(2.8, 88, 48, .5, 1), 3.2, .4), .95)
    for i in range(3): raus(f'Knurren{i + 1}', hall(knurr(.75 + .15 * i, 96 - i * 9, 62 - i * 4, .14, 5 + i), 1.8, .3), .75)
    raus('Koenigstod', hall(knurr(3.6, 80, 30, .7, 9), 4., .45), .95)
    x = leer(5.); lege(x, modal(5., [73.4, 146.8, 176, 220.5, 311, 440], 2.2), 0, 1.); lege(x, lauf(70, 30, 2.5, .4) * huell(int(2.5 * SR), .01, .9), 0, 1.5); raus('Erloschen', hall(x, 4., .45), .9)
    x = leer(3.4); lege(x, wusch(3.2, 120, 1100, .45, .24), 0, 1.); 
    for f in (293.7, 440, 587.3, 698.5): lege(x, np.sin(2 * pi * f * t_(3.2) + 2 * np.sin(2 * pi * 5 * t_(3.2)) * .4) * np.sin(pi * np.linspace(0, 1, int(3.2 * SR))) ** 2, 0, .035)
    raus('Nebel', hall(x, 3., .5), .7)
    x = leer(3.2); r = tief(rausch(2.4), 420); lege(x, r * (1 + .8 * np.sign(np.sin(2 * pi * 13 * t_(2.4) + 5 * np.sin(3 * t_(2.4))))) * np.minimum(t_(2.4) / .3, 1), 0, 4.); lege(x, lauf(110, 30, .9, .08) * huell(int(.9 * SR), .002, .25), 2.3, 2.4); lege(x, tief(rausch(.6), 1300) * huell(int(.6 * SR), .002, .1), 2.3, 1.8); raus('Tor', hall(x, 2.8, .35), .95)
    x = leer(3.2); lege(x, modal(3., [587.3, 880, 1174.7, 1760, 2349], 1.2) * np.minimum(t_(3.) / .06, 1), 0, .3); lege(x, wusch(1.6, 200, 1800, .3), 0, .35); raus('Rast', hall(x, 3.4, .5, 7000), .6)
    raus('Wahl', modal(.12, [1320, 1980], .03) * np.minimum(t_(.12) / .002, 1), .25); raus('Ok', hall(modal(.5, [660, 990, 1320], .14), 1., .3), .35)
    for i in range(3): f = 900 + i * 330; x = leer(.35); lege(x, lauf(f, f * 1.7, .06, .03) * huell(int(.06 * SR), .001, .016), 0, 1.); raus(f'Tropfen{i + 1}', hall(x, 2.4, .5, 6000), .4)
    for i in range(2): x = leer(1.6); [lege(x, metall(.2, .035, .8 + rng.random() * .8), rng.random() * 1., .3 * rng.random() + .08) for _ in range(12)]; raus(f'Kette{i + 1}', hall(x, 1.8, .35), .4)
    for i in range(2):
        s = 6.; r = rausch(s); x = tief(r, 130, 3) * (np.minimum(t_(s) / (.15 + i * .4), 1)) * np.exp(-t_(s) / 1.6) * (1 + .8 * np.interp(t_(s), np.linspace(0, s, 40), rng.standard_normal(40))); raus(f'Donner{i + 1}', hall(x, 4., .4, 600), .8)
    x = leer(.5); [lege(x, metall(.1, .012, 1.4 + rng.random()), rng.random() * .3, .4 * rng.random()) for _ in range(14)]; raus('Funken', x, .35)
    x = leer(4.); lege(x, hoch(tief(rausch(4.), 5000), 700) * np.sin(pi * np.linspace(0, 1, 4 * SR)) ** 1.5, 0, .5); [lege(x, metall(.3, .05, .5 + rng.random() * 1.2), .2 + rng.random() * 2.8, .25 * rng.random()) for _ in range(40)]; raus('Zerfall', hall(x, 3., .4), .8)
def ringrausch(s, f): n = int(s * SR); F = np.fft.rfftfreq(n, 1 / SR); return np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * f(F), n) * 30
def umgebung():
    s = 16.; t = t_(s); w = lambda k, p: np.sin(2 * pi * k * t / s + p); g = lambda a, b: lambda f: 1 / np.sqrt(1 + (f / b) ** 4) / np.sqrt(1 + (a / np.maximum(f, .01)) ** 4)
    L = []
    for k in range(2): L.append(ringrausch(s, g(60, 260)) * (1.2 + .5 * w(1, k) + .3 * w(3, 1 + k)) + ringrausch(s, g(420, 620)) * .35 * np.maximum(0, w(2, k * 2) + .3 * w(5, 1)) ** 2 + ringrausch(s, g(900, 1150)) * .10 * np.maximum(0, w(1, 3 + k) + .2 * w(7, k)) ** 2)
    raus('L_Wind', np.stack(L, -1), .6, False)
    s = 6.; n = int(s * SR); x = ringrausch(s, g(40, 420)) * .5 * (1 + .3 * np.sin(2 * pi * 18 * t_(s) + 2 * np.sin(2 * pi * 3 / s * t_(s)))); 
    for _ in range(170): i = rng.integers(n); m = int(rng.uniform(.002, .012) * SR); k = rng.standard_normal(m) * np.exp(-np.arange(m) / m * 5) * rng.exponential(.6); x[(i + np.arange(m)) % n] += k
    raus('L_Feuer', x, .6); s = 8.; x = ringrausch(s, g(35, 190)) + .6 * ringrausch(s, g(300, 700)) * (1 + .5 * np.sin(2 * pi * 11 * t_(s))) ; raus('L_Dunkelfeuer', x, .7)
    # Gruft: tiefer Klangteppich, leise Stimmen
    s = 48.; n = int(s * SR); t = t_(s); x = np.zeros((n, 2))
    for f, a in ((36.7, 1.), (55., .7), (73.4, .6), (110., .25), (146.8, .15)):
        for k in range(2): fr = round(f * (1 + .0015 * (k * 2 - 1)) * s) / s; x[:, k] += a * np.sin(2 * pi * fr * t) * (1 + .5 * np.sin(2 * pi * (2 + k) * t / s + f))
    for i, (f, st) in enumerate(((293.7, 4.), (349.2, 14.), (329.6, 25.), (277.2, 35.))): y = stimme(f, 7.) * .25; j = int(st * SR); x[(j + np.arange(len(y))) % n] += y
    raus('L_Gruft', hall(x, 5., .55, 2200, True), .55, False)
midi = lambda m: 440 * 2 ** ((m - 69) / 12)
def saege(f, n, det, seed, vib=0., an=0.):
    """bandbegrenzte Saege als Summe verstimmter Stimmen"""
    r = np.random.default_rng(seed); t = np.arange(n) / SR; y = np.zeros((n, 2)); K = int(min(5200 / f, 40))
    for v in range(len(det)):
        ph = 2 * pi * f * (1 + det[v]) * (t + (vib / f) * np.sin(2 * pi * (4.6 + v * .3) * t + v) * np.minimum(t / .5, 1) * .12) + r.random() * 6; g = np.array([.5 - .35 * np.sin(v * 2.1), .5 + .35 * np.sin(v * 2.1)])
        z = np.zeros(n); 
        for k in range(1, K + 1): z += np.sin(k * ph) / k * np.exp(-k * f / 2600)
        y += z[:, None] * g
    return y
def huelle2(n, an, ab): t = np.arange(n) / SR; T = n / SR; return (np.minimum(t / an, 1) ** 1.3 * np.minimum((T - t) / ab, 1).clip(0))[:, None]
SP = {}
def streicher(m, d, an=.35, hart=0.):
    k = ('s', m, round(d, 4), an, hart)
    if k not in SP: n = int((d + .25) * SR); y = saege(midi(m), n, (-.004, .0, .0045, .002), m, 1.); SP[k] = y * huelle2(n, an, .28) * ((1 + hart * np.exp(-np.arange(n) / SR / .05))[:, None])
    return SP[k]
def stimme(f, d, an=1.1, lage=0):
    n = int(d * SR); y = saege(f, n, (-.006, -.002, .003, .007), int(f), 2.2); F = np.fft.rfftfreq(n, 1 / SR); H = sum(a * np.exp(-((F - c) / b) ** 2) for c, b, a in ((620, 130, 1.), (1080, 160, .6), (2650, 300, .18), (300, 160, .5))); 
    return np.stack([np.fft.irfft(np.fft.rfft(y[:, k]) * H, n) for k in range(2)], -1) * huelle2(n, an, min(1.2, d * .4))
def chor(m, d, an=.8):
    k = ('c', m, round(d, 4), an)
    if k not in SP: SP[k] = stimme(midi(m), d + .4, an) * 1.6
    return SP[k]
def blech(m, d):
    k = ('b', m, round(d, 4))
    if k not in SP: n = int((d + .12) * SR); y = saege(midi(m), n, (-.003, .003), m + 5, .5); a = np.stack([tief(y[:, i], 700, 3) for i in range(2)], -1); e = np.minimum(np.arange(n) / SR / .07, 1)[:, None]; SP[k] = (a * (1 - e * .6) + y * e * .7) * huelle2(n, .04, .14)
    return SP[k]
def trommel(f, d=1.2, k=.05, sch=.5, seed=0):
    q = ('t', f, d, sch)
    if q not in SP: n = int(d * SR); y = lauf(f * 2.4, f, d, k) * huell(n, .002, d * .22) + tief(np.random.default_rng(seed).standard_normal(n), 900) * huell(n, .001, .035) * sch * 1.6 + band(np.random.default_rng(seed + 1).standard_normal(n), 1500, 6000) * huell(n, .001, .012) * sch * .5; SP[q] = np.c_[y, y]
    return SP[q]
class Lied:
    def __init__(s, bpm, takte): s.b = 60 / bpm; s.n = int(round(takte * 4 * s.b * SR)); s.x = np.zeros((s.n, 2)); s.h = np.zeros((s.n, 2))
    def spiel(s, y, schlag, g=1., pan=0., nass=True):
        i = int(round(schlag * s.b * SR)); j = (i + np.arange(len(y))) % s.n; p = np.array([1 - max(pan, 0), 1 + min(pan, 0)]); np.add.at(s.x, j, y * g * p) if len(y) > s.n else s._a(j, y * g * p)
    def _a(s, j, y): s.x[j] += y
    def raus(s, name, hs, naess): y = hall(s.x, hs, naess, 4200, True); y = np.stack([np.fft.irfft(np.fft.rfft(y[:, k]) * (np.fft.rfftfreq(s.n, 1 / SR) > 28), s.n) for k in range(2)], -1); raus(name, y, .85, False)
def musik1():
    L = Lied(72, 20); gr = [(38, (50, 57, 62, 65)), (38, (50, 57, 61, 64)), (34, (46, 53, 58, 62)), (36, (48, 55, 58, 64)), (38, (50, 57, 62, 65)), (31, (43, 50, 58, 62)), (33, (45, 52, 57, 61)), (33, (45, 52, 58, 61)), (38, (50, 53, 57, 62)), (39, (51, 55, 58, 63))]
    for z in range(2):
        for i, (b, ak) in enumerate(gr):
            s = (z * 10 + i) * 4; d = 4 * L.b; L.spiel(streicher(b, d, .25), s, .24); L.spiel(streicher(b - 12, d, .3), s, .22); [L.spiel(streicher(m, d, .7), s, .055, p) for m, p in zip(ak, (-.4, .3, -.2, .5))]
            [L.spiel(streicher(b + 12, L.b * .42, .03, .8), s + k * .5, .085 + .04 * (k in (0, 3, 6)), .25) for k in range(8)]  # nervoeser Puls
            if z or i >= 4: [L.spiel(chor(m, d, .9), s, .10, p) for m, p in zip(ak[1:], (-.5, .5, 0))]
            for k, f, g in ((0, 46, .85), (1.5, 58, .32), (2, 46, .55), (3.5, 58, .30), (3.75, 58, .38)): L.spiel(trommel(f, 1.6 if f < 50 else 1., .06, .55, int(k * 4)), s + k, g)
            if i % 5 == 4: [L.spiel(trommel(64, .7, .04, .6, 9), s + 3 + k / 6, .18 + .07 * k) for k in range(6)]
        mel = [(0, 4, 74), (4, 2, 77), (6, 2, 76), (8, 4, 74), (12, 3, 70), (15, 1, 72), (16, 4, 69), (20, 2, 70), (22, 2, 74), (24, 6, 73), (30, 2, 76), (32, 4, 77), (36, 4, 75)]
        for s, d, m in mel: L.spiel(streicher(m - 12, d * L.b, .3), z * 40 + s, .12, -.3); L.spiel(chor(m, d * L.b, .4), z * 40 + s, .09 + .05 * z) if z else None
    L.raus('L_Musik1', 3.2, .42)
def musik2():
    L = Lied(138, 32); gr = [(38, (62, 65, 69)), (38, (62, 65, 69)), (34, (62, 65, 70)), (36, (60, 64, 67)), (31, (58, 62, 67)), (31, (58, 62, 67)), (33, (57, 61, 64)), (33, (58, 61, 67))]
    for z in range(4):
        for i, (b, ak) in enumerate(gr):
            s = (z * 8 + i) * 4; d = 4 * L.b; fig = (0, 12, 7, 12, 3 if i not in (3, 6, 7) else 4, 12, 7, 12); L.spiel(streicher(b - 12, d, .05), s, .24); L.spiel(streicher(b, d, .05), s, .16)
            for k in range(16): m = b + 24 + fig[k % 8]; L.spiel(streicher(m, L.b * .2, .012, 1.4), s + k * .25, .12 if k % 4 == 0 else .075, -.35 if k % 2 else .1)
            for k in (0, 1.5, 3): L.spiel(blech(b + 12, L.b * (.9 if k else 1.3)), s + k, .22, .3); L.spiel(blech(b, L.b * .9), s + k, .20, .1)
            if z % 2 or i > 5: [L.spiel(blech(m, L.b * 1.4), s + k, .085, p) for m, p in zip(ak, (-.4, 0, .4)) for k in (0, 2)]
            if z: [L.spiel(chor(m, d, .12), s, .15, p) for m, p in zip(ak, (-.5, .5, 0))]; L.spiel(chor(ak[0] - 12, d, .1), s, .15)
            for k, f, g in ((0, 48, .85), (.75, 62, .4), (1.5, 48, .62), (2, 48, .75), (2.5, 62, .42), (3, 55, .55), (3.5, 62, .48), (3.75, 62, .35)): L.spiel(trommel(f, .9, .045, .8, int(k * 4) + 20), s + k, g)
            if i % 4 == 3: [L.spiel(trommel(72 + k, .4, .03, .9, 50 + k), s + 2 + k * .25, .22 + .05 * k) for k in range(8)]
            if i % 8 == 0: n = int(2.6 * SR); L.spiel(np.c_[hoch(rausch(2.6), 3000), hoch(rausch(2.6), 3000)] * huell(n, .003, .7)[:, None], s, .10)
        mel = [(0, 3, 74), (3, 1, 76), (4, 4, 77), (8, 2, 77), (10, 2, 74), (12, 3, 76), (15, 1, 72), (16, 3, 74), (19, 1, 70), (20, 4, 67), (24, 2, 69), (26, 2, 73), (28, 4, 76)]
        if z >= 1: [(L.spiel(chor(m, d * L.b, .08), z * 32 + s, .20), L.spiel(blech(m - 12, d * L.b * .95), z * 32 + s, .13, -.2)) for s, d, m in mel]
    L.raus('L_Musik2', 2.2, .32)
def sieg():
    s = 14.; x = np.zeros((int(s * SR), 2)); P = [(0., (50, 57, 62, 66)), (3.2, (43, 55, 59, 62)), (6.4, (50, 57, 62, 69))]
    for st, ak in P:
        for m in ak: y = chor(m, 4.4, 1.2) * .5 + 0; i = int(st * SR); x[i:i + len(y)] += y[:len(x) - i]; y = streicher(m, 4.2, .9) * .09; x[i:i + len(y)] += y[:len(x) - i]
    raus('Sieg', hall(x, 4.5, .5, 5000), .8, False)
def schmiede():
    """Hammer auf Eisen, Loeschwasser, Blasebalg, dazu Rabe und Aufwerten"""
    global rng; rng = np.random.default_rng(41); leer = lambda s: np.zeros(int(s * SR))
    for i in range(4): # Schlag aufs gluehende Eisen: dumpfer Kern, dann singt der Amboss
        g = .96 + .035 * i; x = leer(1.7); lege(x, modal(1.7, [f * g for f in (512, 1370, 2240, 3310, 4620, 5870, 7480)], .42, [.35, 1., .55, .6, .35, .25, .15]), 0, .30); lege(x, lauf(240, 85, .16, .02) * huell(int(.16 * SR), .0008, .035), 0, 1.3); lege(x, band(rausch(.05), 1200, 9000) * huell(int(.05 * SR), .0003, .007), 0, 1.5); raus(f'Amboss{i + 1}', hall(x, 1.1, .22, 5200), .8)
    for i in range(2): x = leer(.5); lege(x, modal(.45, [f * (1.1 + .1 * i) for f in (1370, 2240, 3310, 4620)], .14, [1, .6, .5, .3]), 0, .3); lege(x, band(rausch(.03), 1500, 9000) * huell(int(.03 * SR), .0003, .005), 0, .7); raus(f'AmbossLeicht{i + 1}', hall(x, 1., .2, 5200), .5)
    for i in range(2): # heisses Eisen ins Wasser
        s = 3.2; t = t_(s); r = rausch(s); e = np.minimum(t / .03, 1) * (np.exp(-t / .55) + .18 * np.exp(-t / 1.5)); x = hoch(r, 2600) * e * (1 + .35 * np.interp(t, np.linspace(0, s, 90), rng.standard_normal(90))); x += band(rausch(s), 250, 1100) * np.exp(-t / .28) * .9; x = np.r_[x]
        for _ in range(46): f = rng.uniform(280, 950); lege(x, lauf(f, f * 1.6, .07, .03) * huell(int(.07 * SR), .002, .02), rng.exponential(.55), .28 * rng.random())
        raus(f'Zischen{i + 1}', hall(x, 1.1, .18, 6000), .62)
    s = 1.9; t = t_(s); x = band(rausch(s), 140, 900) * np.sin(pi * np.clip(t / 1.2, 0, 1)) ** 1.5; x += band(rausch(s), 60, 260) * np.sin(pi * np.clip((t - .9) / 1., 0, 1)) ** 2 * .6; lege(x, modal(.3, [310, 420, 655], .05) * .05, 1.1); raus('Balg', hall(x, .9, .15, 2500), .5)
    def kraeh(d, f0, f1, seed): # rauher Rabenruf: Impulse mit Rauschen durch zwei Formanten
        n = int(d * SR); t = t_(d); r = np.random.default_rng(seed); f = np.interp(t, [0, d * .2, d], [f0 * .88, f0, f1]) * (1 + .03 * np.interp(t, np.linspace(0, d, 26), r.standard_normal(26))); ph = np.cumsum(f) / SR; q = (ph % 1 < .18) * 1. - .18 + .35 * ((ph * .5) % 1 < .12); q += r.standard_normal(n) * .22; y = band(q, 900, 1500) * 1.2 + band(q, 2100, 3100) * .7 + band(q, 350, 700) * .35; return y * np.minimum(t / .02, 1) * np.minimum((d - t) / .07, 1).clip(0) * (1 + .4 * np.sin(2 * pi * 62 * t))
    for i, (z, f) in enumerate(((3, 470), (2, 520), (1, 440))): x = leer(.52 * z + .2); [lege(x, kraeh(.30 + .04 * k, f * (1 - .03 * k), f * .80, 9 + i * 5 + k), .02 + .46 * k, 1 - .12 * k) for k in range(z)]; raus(f'Kraehen{i + 1}', hall(x, 1.8, .28, 4200), .7)
    x = leer(1.5); [lege(x, band(rausch(.16), 120, 1500) * np.sin(pi * np.linspace(0, 1, int(.16 * SR))) ** 2, .06 + .185 * k, 1 - .08 * k) for k in range(7)]; raus('Fluegel', hall(x, .8, .15), .55)
    x = leer(2.6); lege(x, modal(2.4, [523.3, 1370, 1568, 2093, 3136, 4186], .9) * .5, .05); lege(x, lauf(200, 60, .3, .03) * huell(int(.3 * SR), .001, .08), .04, 1.4); lege(x, hoch(rausch(1.2), 3000) * huell(int(1.2 * SR), .01, .22), .06, .3); raus('Aufwerten', hall(x, 2.4, .35, 7000), .75)
    x = leer(1.); [lege(x, modal(.5, [f, f * 2.01, f * 3.4], .13), .05 * k, .4) for k, f in enumerate((1175, 1480, 1760))]; lege(x, band(rausch(.5), 500, 3000) * huell(int(.5 * SR), .05, .1), 0, .2); raus('Handel', hall(x, 1.2, .3), .4)
def hiebe():
    """Treffer auf Fleisch und Knochen: harter Schlag, nasses Reissen, tiefer Druck. Bewusst ohne klingende Toene, sonst hoert es sich nach Ruestung an."""
    global rng; rng = np.random.default_rng(41); leer = lambda s: np.zeros(int(s * SR)); st = lambda s, an, ab: huell(int(s * SR), an, ab)
    def koerner(x, von, bis, zahl, f0, f1, g): # viele kurze nasse Risse
        for _ in range(zahl): f = rng.uniform(f0, f1); d = rng.uniform(.006, .022); s = von + (bis - von) * rng.random() ** 1.6; lege(x, band(rausch(.05), f * .7, f * 1.5) * st(.05, .001, d / 2), s, g * rng.uniform(.3, 1) * (1 - .6 * (s - von) / (bis - von)))
    def schlag(s, dr, k, f, nass, knochen):
        x = leer(s); lege(x, lauf(f * 3.2, f, .5, .018) * st(.5, .0015, dr), .004, 1.55 * k ** .6); lege(x, lauf(f * 1.5, f * .55, .6, .05) * st(.6, .004, dr * 1.7), .008, .62 * k); lege(x, band(rausch(.12), 140, 950) * st(.12, .001, .020 + .016 * k), 0, 2.7 + 1.9 * k); lege(x, lauf(420, 150, .2, .02) * st(.2, .001, .035 + .02 * k), .002, .9); lege(x, band(rausch(.03), 1800, 6500) * st(.03, .0003, .0035), 0, 1.7); lege(x, band(rausch(.10), 700, 2600) * st(.10, .004, .022), .006, (1.3 + .8 * k) * nass)
        koerner(x, .01, .13 + .10 * k, int(26 + 34 * k), 380, 2300, 1.25 * nass); koerner(x, .10, .30 + .16 * k, int(8 + 16 * k), 700, 3200, .34 * nass)
        for q in range(knochen): lege(x, band(rausch(.03), 900 + 500 * q, 3600) * st(.03, .0004, .005), .012 + .017 * q + .006 * rng.random(), 1.5)
        return np.tanh(x * .9)
    for i in range(4): raus(f'Hieb{i + 1}', hall(schlag(.55, .050, .55, 62 + 6 * i, 1. + .1 * i, i % 2), .5, .10, 2200), .92)
    for i in range(3): raus(f'Wucht{i + 1}', hall(schlag(.85, .095, 1., 47 + 4 * i, 1.15, 2 + i % 2), .7, .13, 2000), .97)
    x = leer(1.5); lege(x, band(rausch(.16), 500, 3000) * np.linspace(0, 1, int(.16 * SR)) ** 2 * st(.16, .1, .05), 0, .8); lege(x, schlag(1.2, .15, 1.15, 40, 1.3, 4), .09, 1.); koerner(x, .22, .85, 46, 320, 1500, .8); raus('HiebTief', hall(x, .9, .16, 2000), .98)
def gwen():
    """Dash, Seilhaken, Schattenschritt, Klingen von Lady Gwen, Uhrwerk und Turmglocke"""
    global rng; rng = np.random.default_rng(53); leer = lambda s: np.zeros(int(s * SR)); st = lambda s, an, ab: huell(int(s * SR), an, ab)
    def zug(s, f0, f1, m, w): # Luft, die an Stoff vorbeistreicht: Rauschband wandert von f0 nach f1
        t = np.linspace(0, 1, int(s * SR)); r = rausch(s); a, b = band(r, f0 * .6, f0 * 1.7), band(r, f1 * .6, f1 * 1.7); return (a * (1 - t) + b * t) * np.exp(-((t - m) / w) ** 2)
    x = leer(.5); lege(x, zug(.34, 1500, 420, .28, .20), 0, 1.5); lege(x, band(rausch(.08), 90, 700) * st(.08, .001, .022), 0, 2.0); lege(x, lauf(170, 70, .14, .02) * st(.14, .001, .035), 0, .8); lege(x, band(rausch(.12), 200, 1500) * st(.12, .02, .03), .27, .55); raus('Dash', hall(x, .7, .14), .62)
    for i in range(2): # Schattenschritt: angesaugte Luft, dann Stille; beim Erscheinen umgekehrt
        s = .75; t = t_(s); e = np.minimum(t / .30, 1) ** 2.4 * np.exp(-np.maximum(t - .30, 0) / .05); e = e if i == 0 else np.exp(-t / .16) * np.minimum(t / .004, 1); x = band(rausch(s), 300, 2600) * e * 1.2 + np.sin(2 * pi * np.cumsum(110 + (90 if i == 0 else -40) * t) / SR) * e * .9 + sum(np.sin(2 * pi * q * t) for q in (1244, 1318, 1865)) * e * .10; raus(f'Schatten{i + 1}', hall(x, 2.4, .42, 5200), .7)
    x = leer(1.8); [lege(x, band(rausch(.5), 1700 + 500 * k, 5200) * st(.5, .12, .10) * (1 + .7 * np.sin(2 * pi * 21 * t_(.5))), .16 * k, 1 - .15 * k) for k in range(5)]; raus('Fluestern', hall(x, 3., .5, 6000), .5)
    x = leer(1.6); lege(x, hoch(rausch(.5), 2600) * st(.5, .28, .05), 0, .5); lege(x, modal(1.3, [1480, 2210, 3390, 4720, 6100, 7900], .55, [.6, 1, .8, .6, .4, .3]), .28, .32); lege(x, modal(1.2, [1720, 2600, 3900, 5400], .42), .34, .18); raus('Klingen', hall(x, 1.8, .3, 7000), .72)
    x = leer(.9); lege(x, modal(.2, [640, 1370, 2600], .03), 0, .8); lege(x, zug(.5, 700, 2100, .4, .28), .02, 1.0); [lege(x, band(rausch(.02), 900, 4200) * st(.02, .0005, .004), .06 + .021 * k, .5) for k in range(18)]; raus('SeilWurf', hall(x, 1., .2), .6)
    x = leer(1.0); lege(x, modal(.9, [820, 1490, 2310, 3370, 4880], .20), 0, .55); lege(x, band(rausch(.04), 800, 6000) * st(.04, .0004, .007), 0, 1.3); lege(x, band(rausch(.35), 150, 700) * st(.35, .03, .09), .06, .8); raus('HakenGreift', hall(x, 1.4, .3), .75)
    x = leer(1.6); lege(x, zug(1.4, 380, 1100, .5, .30), 0, 1.3); lege(x, band(rausch(1.3), 60, 260) * np.sin(pi * np.linspace(0, 1, int(1.3 * SR))) ** 2, 0, .9); [lege(x, lauf(300 + 9 * k, 240, .05, .02) * st(.05, .002, .012), .05 + .045 * k, .22) for k in range(24)]; raus('Seilflug', hall(x, 1.2, .2), .55)
    s = 9.6; x = leer(s + 1); t = 0.  # Uhrwerk: Zahnraeder, die schneller werden, dazu mahlender Stein
    k = 0
    while t < 5.4: g = 1.05 * np.exp(-t / 2.2) + .055; lege(x, modal(.4, [f * (1 + .06 * (k % 2)) for f in (430, 905, 1610, 2480, 3900)], .05), t, .55); lege(x, lauf(140, 55, .2, .02) * st(.2, .001, .04), t, 1.); t += g; k += 1
    q = t_(5.2); lege(x, band(rausch(5.2), 45, 300) * np.minimum(q / .8, 1) * np.minimum((5.2 - q) / .5, 1).clip(0) * (1 + .3 * np.sin(2 * pi * 7 * q)), 3.9, 1.5); lege(x, lauf(90, 30, .9, .08) * st(.9, .002, .25), 9.05, 2.6); lege(x, band(rausch(.4), 60, 900) * st(.4, .002, .08), 9.05, 2.); raus('Uhrwerk', hall(x, 3., .35, 3200), .9)
    x = leer(7.); f = 98.; lege(x, modal(7., [f * v for v in (.5, 1, 1.19, 1.5, 2, 2.52, 2.66, 3.01, 4.02, 5.33)], 4.2, [.7, 1, .8, .45, .9, .35, .3, .3, .22, .12]), .0, .5); lege(x, band(rausch(.05), 300, 3000) * st(.05, .0006, .012), 0, 1.2); raus('Glocke', hall(x, 5., .42, 2600), .85)
def musik3():
    """Lady Gwen: schneller Dreivierteltakt in d-Moll, Glockenspiel ueber jagenden Streichern"""
    L = Lied(168, 36); gr = [(38, (62, 65, 69)), (38, (62, 65, 69)), (34, (62, 65, 70)), (34, (62, 65, 70)), (31, (58, 62, 67)), (31, (58, 62, 67)), (33, (57, 61, 64)), (33, (57, 61, 67)), (38, (62, 65, 69)), (36, (60, 64, 67)), (34, (58, 62, 65)), (33, (57, 61, 64))]  # 36 Takte 4/4 = 48 Takte 3/4 = 4 mal 12
    def glocke(m, d=1.6): n = int(d * SR); y = modal(d, [440 * 2 ** ((m - 69) / 12) * v for v in (1, 2.0, 3.01, 4.17, 5.43)], .55, [1, .45, .3, .18, .1]) * huell(n, .002, .6); return np.c_[y, y]
    for z in range(4):
        for i, (b, ak) in enumerate(gr):
            s = (z * 12 + i) * 3; d = 3 * L.b; L.spiel(streicher(b, d, .05), s, .20); L.spiel(streicher(b - 12, d, .08), s, .20)
            fig = (ak[0], ak[1], ak[2], ak[1] + 12, ak[2], ak[1]) if i % 2 else (ak[0], ak[2], ak[0] + 12, ak[2], ak[1], ak[2]); [L.spiel(streicher(m, L.b * .42, .012, 1.3), s + k * .5, .13 if k == 0 else .085, -.35 if k % 2 else .15) for k, m in enumerate(fig)]
            [L.spiel(streicher(m, L.b * .5, .02, .8), s + k, .055, p) for k in (1, 2) for m, p in zip(ak, (-.4, 0, .4))]
            for k, f, g in ((0, 46, .85), (1, 66, .22), (2, 66, .26), (2.5, 58, .34)) if z % 2 == 0 else ((0, 46, .9), (.5, 62, .3), (1, 58, .42), (1.5, 62, .3), (2, 50, .6), (2.5, 62, .42)): L.spiel(trommel(f, .9, .045, .75, int(k * 4) + 70), s + k, g)
            if z in (1, 3): [L.spiel(chor(m, d, .10), s, .13, p) for m, p in zip(ak, (-.5, .5, 0))]; L.spiel(blech(b + 12, L.b * 1.3), s, .16, .3)
            if z == 3 or i % 4 == 3: [L.spiel(blech(m - 12, L.b * .8), s + 2, .07, p) for m, p in zip(ak, (-.4, 0, .4))]
        mel = [(0, 2, 74), (2, 1, 77), (3, 2, 81), (5, 1, 79), (6, 2, 77), (8, 1, 74), (9, 3, 70), (12, 2, 74), (14, 1, 79), (15, 2, 82), (17, 1, 81), (18, 2, 76), (20, 1, 73), (21, 3, 69), (24, 2, 74), (26, 1, 81), (27, 2, 84), (29, 1, 79), (30, 2, 77), (32, 1, 74), (33, 1.5, 73), (34.5, 1.5, 76)]
        for s, d, m in mel: L.spiel(glocke(m), z * 36 + s, .10 + .03 * (z % 2), .3 if s % 2 else -.3); L.spiel(streicher(m, d * L.b, .06), z * 36 + s, .11, -.2) if z else None; L.spiel(chor(m, d * L.b, .08), z * 36 + s, .12) if z == 3 else None
        L.spiel(np.c_[(g := modal(5., [49 * v for v in (1, 2, 2.38, 3, 4, 5.04)], 2.6, [1, .9, .7, .4, .6, .2])), g], z * 36, .22)
    L.raus('L_Musik3', 2.8, .38)
F = dict(gwen=gwen, musik3=musik3, hiebe=hiebe, schmiede=schmiede, klang=klang, umgebung=umgebung, musik1=musik1, musik2=musik2, sieg=sieg)
for k in sys.argv[1:] or F: F[k]()
