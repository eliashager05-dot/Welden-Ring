"""Tafeln, Rahmen, Striche und Tasten fuer das Inventar. Nur numpy: <blender>/5.3/python/bin/python inventar_rahmen.py   schreibt T_Inv_R_*.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from netz import *
Z = 'D:/WeldenRing_Cache/bau/inventar/'; os.makedirs(Z, exist_ok=True); GOLD = np.array([.74, .62, .40]); HELL = np.array([1., .93, .74])
def feld(b, h): y, x = np.mgrid[0:h, 0:b] + .5; return x, y
def ra(x, y, f, o=4, s=0): return fbm(np.c_[x.ravel(), y.ravel(), np.zeros(x.size)], f, o, s).reshape(x.shape)
def an(d, w=1.): return np.clip(.5 - d / w, 0, 1)          # weiche Kante eines Abstands in Punkten
def lege(u, c, a): # Schicht c mit Deckung a ueber u (h,w,4), nicht vormultipliziert
    a = np.clip(a, 0, 1)[..., None]; A = u[..., 3:]; n = a + A * (1 - a); return np.dstack([(np.asarray(c) * a + u[..., :3] * A * (1 - a)) / np.maximum(n, 1e-6), n])
def leer(b, h): return np.zeros((h, b, 4))
def aus(n, u): # Farbe laeuft unter durchsichtige Stellen weiter, damit Raender nicht dunkel saeumen
    g = u[..., 3:] > .004; m = u[..., :3][g[..., 0]].mean(0) if g.any() else 1; u = np.dstack([np.where(g, u[..., :3], m), u[..., 3]]); png(f'{Z}T_Inv_R_{n}.png', u); print('WRI', n, flush=True)
def raute(x, y, mx, my, r): return (np.abs(x - mx) + np.abs(y - my) - r) * .707

def tafel():
    """dunkle Platte mit ausgefranstem Rand, wird in neun Stuecken gestreckt"""
    b = 1024; x, y = feld(b, b); d = np.minimum(np.minimum(x, b - x), np.minimum(y, b - y)); fr = ra(x, y, 1 / 26, 5, 3) * 9 + ra(x, y, 1 / 90, 3, 8) * 7
    a = glatt(10, 27, d + fr); k = ra(x, y, 1 / 140, 6, 1); f = ra(x, y, 1 / 7, 3, 5); kr = np.exp(-(np.abs(ra(x + 30 * k, y * .25, 1 / 55, 4, 9)) / .012) ** 2) * glatt(.0, .5, ra(x, y, 1 / 120, 2, 12))
    h = .052 + .026 * k + .010 * f + .020 * kr + .018 * np.exp(-((d + fr - 26) / 7) ** 2); c = h[..., None] * np.array([1.05, 1., .93]); aus('Tafel', np.dstack([c, a * (.88 + .06 * k)]))
def rahmen():
    """feine Doppellinie mit geflochtenen Ecken"""
    b = 512; x, y = feld(b, b); px, py = np.minimum(x, b - x), np.minimum(y, b - y); u = leer(b, b); alt = .72 + .28 * ra(x, y, 1 / 30, 4, 2); d = np.minimum(px, py)
    def linie(D, w, s=1.): nonlocal u; u = lege(u, [0, 0, 0], an(D - w - 1.2, 1.6) * .55 * s); u = lege(u, GOLD * 1., an(D - w, 1.2) * alt * s)
    linie(np.where((px > 58) | (py > 58), np.abs(d - 14), 99), .8); linie(np.where((px > 74) | (py > 74), np.abs(d - 21), 99), .35, .7)
    # Ecke: zwei verschraenkte Quadrate und eine Raute
    e = lambda m, r: np.abs(np.maximum(np.abs(px - m), np.abs(py - m)) - r)
    linie(np.where((px < 60) & (py < 60), np.abs(np.maximum(np.abs(px - 34), np.abs(py - 34)) - 20), 99), .7); linie(e(22, 9), .8); linie(np.where((px < 80) & (py < 80), np.abs(np.abs(px - 34) + np.abs(py - 34) - 20) * .707, 99), .55, .85)
    u = lege(u, GOLD * 1.15, an(raute(px, py, 34, 34, 5)) * alt); aus('Rahmen', u)
def platz():
    b = 256; x, y = feld(b, b); d = np.minimum(np.minimum(x, b - x), np.minimum(y, b - y)); fr = ra(x, y, 1 / 9, 4, 4) * 2.6 + ra(x, y, 1 / 34, 3, 6) * 2.2; k = ra(x, y, 1 / 40, 5, 7); r = np.hypot(x - 128, y - 128) / 128; g = ra(x, y, 1 / 4, 2, 11)
    h = .060 + .055 * np.exp(-(r / .62) ** 2) + .022 * k + .010 * g; u = np.dstack([h * 1.04, h, h * .92, glatt(5, 11, d + fr) * .86]); s = np.abs(d + fr * .55 - 11); return lege(u, GOLD * .62, an(s - .5, 1.4) * (.50 + .30 * k))
def wahl():
    b = 256; x, y = feld(b, b); px, py = np.minimum(x, b - x), np.minimum(y, b - y); d = np.minimum(px, py); u = leer(b, b); in_ = np.maximum(0, d - 12)
    u = lege(u, [1., .70, .30], np.where(d > 12, .34 * np.exp(-in_ / 26) + .07, .42 * np.exp(-(12 - d) / 3.2) * glatt(0, 6, d))); u = lege(u, HELL, an(np.abs(d - 12) - .9, 1.3))
    for m, r in ((12, 7),): u = lege(u, [.05, .04, .03], an(raute(px, py, m, m, r + 2.5))); u = lege(u, HELL, an(raute(px, py, m, m, r)))
    aus('Wahl', u)
def strich():
    """Pinselstrich hinter Reitern und Ueberschriften, weiss, die Farbe kommt beim Zeichnen"""
    b, h = 1024, 192; x, y = feld(b, h); t = x / b; m = h / 2 + 7 * np.sin(t * 4.2 + .5) + 5 * ra(x, y * 0, 1 / 160, 2, 1); hb = 54 * glatt(-.02, .10, t + .02 * ra(x, y, 1 / 30, 3, 2)) * (1 - .55 * glatt(.72, 1.0, t)); q = (y - m) / np.maximum(hb, 1)
    haar = ra(x * .035, y, 1 / 5.5, 3, 5); fr = ra(x * .25, y, 1 / 9, 4, 3); a = glatt(1.05, .82, np.abs(q) + .12 * fr); tr = glatt(.45, 1.02, t + .10 * fr); a = a * np.clip(1 - tr * (1.0 + 1.1 * haar), 0, 1) * (1 - glatt(.93, .995, t)) * glatt(.012, .035, t + .012 * fr)
    c = np.clip(.80 + .26 * haar - .15 * q, 0, 1); aus('Strich', np.dstack([c, c, c, a]))
def linien():
    b, h = 1024, 16; x, y = feld(b, h); t = x / b; a = np.clip(1 - np.abs(t * 2 - 1) ** 3, 0, 1); u = np.dstack([np.ones((h, b))] * 3 + [an(np.abs(y - 8) - .55, 1.2) * a]); aus('Linie', u)          # zu beiden Seiten auslaufend
    u = np.dstack([np.ones((h, b))] * 3 + [an(np.abs(y - 8) - .55, 1.2) * (1 - t) ** 1.2]); aus('LinieLinks', u)
    b, h = 256, 64; x, y = feld(b, h); t = x / b; r = np.minimum(y, h - y); a = (.95 - .80 * glatt(0, 1, t)) * (.62 + .38 * np.exp(-(r / 4.) ** 2)) * glatt(0, 2, r); aus('Zeile', np.dstack([np.ones((h, b))] * 3 + [a]))
def grund():
    """Abdunkelung ueber der Spielwelt: links und rechts dicht, oben und in der Mitte bleibt die Welt sichtbar"""
    b, h = 1024, 576; x, y = feld(b, h); X, Y = x / b * 2 - 1, y / h * 2 - 1; r = np.sqrt(X ** 2 * .75 + Y ** 2 * .9); k = ra(x, y, 1 / 130, 5, 21); a = .60 + .30 * glatt(.45, 1.25, r) + .06 * k + ra(x, y, 1, 1, 3) * .004; c = np.array([.020, .019, .017]) * (1 + .5 * k)[..., None]; aus('Grund', np.dstack([c, a]))
def tasten():
    b = 96; x, y = feld(b, b); q = np.maximum(np.hypot(np.maximum(np.abs(x - 48) - 28, 0), np.maximum(np.abs(y - 48) - 28, 0)) - 12, 0 * x - 99); u = leer(b, b); u = lege(u, [.03, .03, .03], an(q) * .9); u = lege(u, [.72, .70, .64], an(np.abs(q + 2) - 1.4)); aus('Taste', u)
    r = np.hypot(x - 48, y - 48); u = leer(b, b); u = lege(u, [.06, .06, .06], an(r - 41, 1.4) * .95); u = lege(u, [1, 1, 1], an(np.abs(r - 39) - 2.2, 1.4)); aus('Knopf', u)
def schein():
    b = 256; x, y = feld(b, b); r = np.hypot(x - 128, y - 128) / 128; a = np.clip(np.exp(-(r / .42) ** 2) - np.exp(-(1 / .42) ** 2), 0, 1); aus('Schein', np.dstack([np.ones((b, b))] * 3 + [a]))
tafel(); rahmen(); aus('Platz', platz()); wahl(); strich(); linien(); grund(); tasten(); schein()
