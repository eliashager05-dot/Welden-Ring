"""Zeichen fuer Leuchtfeuer und Aufleveln: getriebene Bronze auf durchsichtigem Grund. python menue_bilder.py [uebersicht.png]
Jedes Zeichen ist ein Abstandsfeld in [-1, 1]; daraus kommen Rand, Woelbung und Licht."""
import sys, os, zlib, struct, numpy as np; sys.dont_write_bytecode = True
Z = 'D:/WeldenRing_Cache/bau/tex/'; os.makedirs(Z, exist_ok=True); G = 128; S = 4; n = G * S
y, x = np.mgrid[0:n, 0:n]; x = (x + .5) / n * 2 - 1; y = 1 - (y + .5) / n * 2
kreis = lambda a, b, r: np.hypot(x - a, y - b) - r
def strich(a, b, r, r2=None): a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0, 1); return np.hypot(x - a[0] - d[0] * t, y - a[1] - d[1] * t) - (r + ((r if r2 is None else r2) - r) * t)
def vieleck(P):
    P = np.array(P, float); d = np.full(x.shape, 9.); innen = np.zeros(x.shape, bool)
    for a, b in zip(P, np.roll(P, -1, 0)): d = np.minimum(d, strich(a, b, 0)); c = (a[1] > y) != (b[1] > y); innen ^= c & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return np.where(innen, -d, d)
def bogen(P, m=14):
    """glatte geschlossene Linie durch die Punkte"""
    P = np.array(P, float); t = np.linspace(0, 1, m, endpoint=False)[:, None]; L = []
    for i in range(len(P)): a, b, c, d = P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)]; L.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return vieleck(np.concatenate(L))
und = np.maximum; oder = lambda *a: np.minimum.reduce(a); ohne = lambda a, b: np.maximum(a, -b); ring = lambda a, b, r, d: np.abs(kreis(a, b, r)) - d
def drehe(P, w, m=(0, 0)): w = np.radians(w); P = np.array(P, float) - m; return P @ np.array([[np.cos(w), np.sin(w)], [-np.sin(w), np.cos(w)]]) + m
flamme = lambda k=1., dy=0.: bogen([(0 * k, .92 * k + dy), (.16 * k, .52 * k + dy), (.46 * k, .18 * k + dy), (.52 * k, -.34 * k + dy), (.24 * k, -.76 * k + dy), (-.24 * k, -.78 * k + dy), (-.54 * k, -.36 * k + dy), (-.40 * k, .08 * k + dy), (-.22 * k, -.02 * k + dy), (-.14 * k, .42 * k + dy)])
def klinge(w, l=.92, b=.13, q=.36): M = lambda P: drehe(P, w); return oder(vieleck(M([(0, l), (b, l - .22), (b * .8, -.40), (-b * .8, -.40), (-b, l - .22)])), strich(*M([(-q, -.44), (q, -.44)]), .055), strich(*M([(0, -.44), (0, -.80)]), .05), kreis(*M([(0, -.86)])[0], .09))
def winkel(dy, r=.075, b=.52, h=.34): return oder(strich((-b, dy), (0, dy + h), r), strich((b, dy), (0, dy + h), r))
seele = oder(ohne(bogen([(.06, .92), (.10, .50), (.44, .10), (.46, -.36), (.10, -.74), (-.32, -.60), (-.48, -.16), (-.26, .22), (-.10, .10), (-.12, .52)]), kreis(.02, -.24, .20)), kreis(.02, -.24, .09))
BILDER = dict(
    Feuer=oder(ohne(flamme(.98, -.02), oder(klinge(0, .62, .10, .24) - .06)), klinge(0, .62, .10, .24)),
    Aufstieg=oder(ring(0, 0, .86, .05), vieleck([(0, .62), (.42, .10), (.17, .10), (.17, -.30), (-.17, -.30), (-.17, .10), (-.42, .10)]), strich((-.30, -.52), (.30, -.52), .06)),
    Stufe=oder(ohne(bogen([(-.62, .68), (0, .80), (.62, .68), (.60, .04), (.34, -.52), (0, -.86), (-.34, -.52), (-.60, .04)]), oder(winkel(-.02, .05, .40, .30), winkel(-.32, .05, .34, .26)))),
    Seelen=seele, Bedarf=oder(ohne(np.abs(bogen([(.06, .92), (.10, .50), (.44, .10), (.46, -.36), (.10, -.74), (-.32, -.60), (-.48, -.16), (-.26, .22), (-.10, .10), (-.12, .52)])) - .05, kreis(.62, -.62, .30)), strich((.62, -.40), (.62, -.84), .055), strich((.40, -.62), (.84, -.62), .055)),
    Attribute=oder(*[strich((-.62, h), (.62, h), .045) for h in (.55, 0, -.55)], kreis(-.24, .55, .16), kreis(.34, 0, .16), kreis(-.02, -.55, .16)),
    Attr0=bogen([(0, .42), (.30, .70), (.68, .58), (.74, .16), (.44, -.32), (0, -.80), (-.44, -.32), (-.74, .16), (-.68, .58), (-.30, .70)]),
    Attr1=oder(winkel(.22), winkel(-.18), winkel(-.58)),
    Attr2=klinge(0, .94, .19, .44), Attr3=oder(klinge(38, .86, .085, .22), klinge(-38, .86, .085, .22)),
    Attr4=oder(vieleck([(np.sin(k * np.pi / 4) * (.90 if k % 2 == 0 else .22), np.cos(k * np.pi / 4) * (.90 if k % 2 == 0 else .22)) for k in range(8)]), *[kreis(a * .52, b * .52, .075) for a in (-1, 1) for b in (-1, 1)]),
    Attr5=oder(kreis(0, 0, .30), *[strich((np.sin(w) * .46, np.cos(w) * .46), (np.sin(w) * (.88 if k % 2 == 0 else .68), np.cos(w) * (.88 if k % 2 == 0 else .68)), .07, .02) for k, w in enumerate(np.linspace(0, 2 * np.pi, 12, endpoint=False))]),
    Attr6=oder(ohne(np.maximum(kreis(0, -.62, 1.0), kreis(0, .62, 1.0)), kreis(0, 0, .29)), kreis(0, 0, .15), strich((0, .56), (0, .82), .05, .02), strich((-.40, .46), (-.54, .68), .05, .02), strich((.40, .46), (.54, .68), .05, .02)))
def male(d):
    h = np.sqrt(np.clip(-d / .13, 0, 1)); gy, gx = np.gradient(h * .10 * n / 2); N = np.stack([-gx, gy, np.ones_like(gx)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); L = np.array([-.45, .65, .62]); L /= np.linalg.norm(L); l = np.clip(N @ L, 0, 1); r = np.random.default_rng(3).standard_normal((24, 24)); r = np.kron(r, np.ones((n // 24 + 1,) * 2))[:n, :n]
    for _ in range(3): r = (r + np.roll(r, 9, 0) + np.roll(r, 9, 1) + np.roll(r, -9, 0) + np.roll(r, -9, 1)) / 5
    f = np.array([.86, .68, .40]) * (.30 + .75 * l + .55 * l ** 14)[..., None] * (1 + .10 * r)[..., None]; da = np.clip(-d * n / 2 / S + .5, 0, 1); sch = np.clip(1 - np.clip(d, 0, 1) / .07, 0, 1) ** 2 * .75; a = da + sch * (1 - da); f = f * (da / np.maximum(a, 1e-4))[..., None]
    b = np.concatenate([np.clip(f, 0, 1) * a[..., None], a[..., None]], -1).reshape(G, S, G, S, 4).mean((1, 3)); b[..., :3] /= np.maximum(b[..., 3:], 1e-4); return (np.clip(b, 0, 1) * 255 + .5).astype(np.uint8)
def png(p, b): h, w, k = b.shape; c = lambda t, q: struct.pack('>I', len(q)) + t + q + struct.pack('>I', zlib.crc32(t + q)); open(p, 'wb').write(b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6 if k == 4 else 2, 0, 0, 0)) + c(b'IDAT', zlib.compress(b''.join(b'\0' + z.tobytes() for z in b), 9)) + c(b'IEND', b''))
alle = []
for k, d in BILDER.items(): b = male(d); png(Z + f'T_Sym_{k}.png', b); alle.append(b)
print('Zeichen', len(alle))
if len(sys.argv) > 1: alle += [np.zeros_like(alle[0])] * (-len(alle) % 7); q = np.concatenate([np.concatenate(alle[i:i + 7], 1) for i in range(0, len(alle), 7)], 0).astype(float); a = q[..., 3:] / 255; png(sys.argv[1], (q[..., :3] * a + 14 * (1 - a)).astype(np.uint8))
