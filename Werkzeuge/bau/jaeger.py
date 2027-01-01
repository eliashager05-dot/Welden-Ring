"""Nachtblaues Kapuzengewand vom Uhrmacher und der blosse Kopf des Ritters. blender -b -P jaeger.py -- [namen]. Raum und Aufhaengung wie in ruestung.py und gwen.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import gwen as GW, ruestung as RR, ringvolk as RV; from gwen import *
MATS = GW.MATS + ('Mantel', 'Messing', 'Hose'); MANTEL, MESSING, HOSE = range(len(GW.MATS), len(MATS)); TEILE = {}; ORT = {}
def teil(b):
    def d(f): TEILE[f.__name__] = f; ORT[f.__name__] = b; return f
    return d
def beide(name, b, f):
    TEILE[name + '_l'] = lambda: f(); ORT[name + '_l'] = b + '_l'; TEILE[name + '_r'] = lambda: spiegel(f()); ORT[name + '_r'] = b + '_r'
def riemen(P0, br, oben, m=LEDER, zu=False, d=.003): return zug(P0, [(-br / 2, -.001), (br / 2, -.001), (br / 2, d), (-br / 2, d)], zu_pfad=zu, oben=oben, m=m)
def schnalle(p, n, hoch, b=.034, h=.026, d=.0035):
    """rechteckige Messingschnalle bei p, n nach aussen"""
    n = np.array(n, float); n /= np.linalg.norm(n); hoch = np.array(hoch, float); hoch -= n * (hoch @ n); hoch /= np.linalg.norm(hoch); q = np.cross(n, hoch); e = np.array([(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]) * [b / 2, h / 2]; P0 = p + n * .004 + e[:, :1] * q + e[:, 1:] * hoch; return [rohr(np.vstack([P0[i], P0[(i + 1) % 8]]), d, 6, MESSING, oben=n) for i in range(8)] + [kugel(d * 1.15, 8, MESSING).schieb(*P0[i]) for i in (0, 2, 4, 6)] + [rohr([p - hoch * h / 2 + n * .005, p + hoch * h * .45 + n * .007], d * .7, 6, MESSING, oben=q)]
def aussen(P0, c=(0, -.012)): r = (np.asarray(P0) - [c[0], c[1], 0]) * [1, 1, 0]; return r / (np.linalg.norm(r, axis=-1, keepdims=True) + 1e-9)

@teil('head')
def J_Kopf():
    """Der Ritter ohne Helm: muede, unrasiert, dunkles halblanges Haar"""
    o = np.array([0., .004, 1.518]); K = huelle(lambda P: RV.gesicht(P, .45) - .0003 * rausch(P, 90, 3), (-.10, -.14, -.05), (.10, .12, .26), 200).mat(HAUT); q = K.V; ax = np.abs(q[:, 0]); lippe = np.exp(-((ax / .0210) ** 4 + ((q[:, 2] - .0790) / .0085) ** 2)) * (q[:, 1] < -.07); auge = np.exp(-(((ax - .0285) / .0170) ** 2 + ((q[:, 2] - .1380) / .0130) ** 2)) * (q[:, 1] < -.05); bart = glatt(.085, .06, q[:, 2]) * glatt(.02, -.04, q[:, 1]) * glatt(.0, .03, q[:, 2]); K.C[:, 1] = np.clip(lippe * .8 + auge * .5, 0, 1); K.C[:, 0] = np.clip(1 - .4 * auge - .30 * bart, 0, 1); L = [K]; r = np.random.default_rng(4)
    for v in (-1, 1):
        c = np.array([v * .0285, -.0722, .1385]); L += [kugel(.0129, 18, SPITZE).schieb(*c), kugel(.0072, 16, AUGE).skal(1, .5, 1).schieb(*(c + [0, -.0104, -.0004])), kugel(.0056, 16, WESTE).skal(1, .5, 1).schieb(*(c + [0, -.0118, -.0004])), kugel(.0027, 12, AUGE).skal(1, .5, 1).schieb(*(c + [0, -.0139, -.0004]))]; lid = kugel(.0142, 40, HAUT); k = lid.V[lid.F[:, 0], 2] > .0026; lid.F = lid.F[k]; lid.M = lid.M[:len(lid.F)] * 0 + HAUT; lid.C[:, 0] = .65; L.append(lid.schieb(*c)); a = np.linspace(-1.2, 1.2, 16); L.append(rohr(c + np.c_[np.sin(a) * .0150, -np.cos(a) * .0138, .0004 + .0026 * np.cos(a)], .0010, 6, AUGE, oben=(0, 0, 1)))
        for i in range(44): x = r.uniform(.010, .046); y = -.0985 + 7.5 * max(x - .012, 0) ** 2; L.append(rohr([(v * x, y + .003, .1535 + r.uniform(0, .006)), (v * (x + .005), y - .0035, .1565 + r.uniform(-.001, .004)), (v * (x + .011), y + .002, .1560)], .0008, 4, HAAR))
    L.append(huelle(lambda P: np.maximum(ellipsoid(P, (0, .016, .154), (.081, .097, .096)), .075 + .135 * glatt(-.005, -.062, P[:, 1]) - P[:, 2]), (-.1, -.11, .05), (.1, .13, .26), 90).mat(HAAR)); L.append(RV.haare(620, 5, .055, HAAR, .020, False, .0070))
    for i in range(150):   # Stirnhaar, nach den Seiten fallend
        v = 1 if r.random() < .62 else -1; t = np.linspace(0, 1, 14); a = r.uniform(0, 1); th = .25 + 1.35 * t; l = r.uniform(.5, 1.); x = v * (.006 + np.sin(th * l) * (.070 + .010 * a)); y = -.030 - .062 * np.sin(np.clip(t * 1.5, 0, 1) * pi / 2) * (1 - .55 * a) + .035 * t ** 2; z = .150 + .100 * np.cos(th * l * .92) - .018 * t ** 2; O = np.c_[x, y - .01, z - .14]; L.append(zug(np.c_[x, y, z], [(-.0050, 0), (0, .0016), (.0050, 0), (0, -.0012)], oben=O, skal=np.r_[np.linspace(.5, 1, 4), np.linspace(1, .12, 10)], m=HAAR).zufall(r.random()))
    return fertig(L).schieb(*o)
@teil('head')
def J_Helm():
    """Weite Kapuze mit Silbersaum und Mondsichel an der Stirn, Gesicht frei"""
    o = np.array([0., .004, 1.518]); w = np.linspace(-2.35, 2.35, 91); u = np.linspace(0, 1, 34); W, U = np.meshgrid(w, u, indexing='ij')
    # W laeuft ueber den Kopf von Wange zu Wange, U vom Gesicht nach hinten
    th = U * pi * .497; k = np.maximum(np.cos(W / 2.35 * pi / 2), 0); rx = .114 + .012 * np.sin(U * pi); rz = .134 + .026 * np.sin(U * pi); x = np.sin(W) * rx * np.maximum(np.cos(th), 1e-4) ** .55; z = .135 + np.cos(W) * rz * np.maximum(np.cos(th), 1e-4) ** .55 - .012 * U - .060 * U * (1 - k); y = -.078 - .022 * k + .226 * np.sin(th) + .030 * U * k
    x += .004 * np.sin(U * 15 + W * 2) * U; z += .004 * np.sin(U * 12 - W * 3) * U; Q = np.stack([x, y, z], -1); N = flaeche(Q, M=MANTEL); n0 = N.normalen(); c = N.V - [0, .02, .13]
    if (n0 * c).sum() < 0: N.dreh_um(); n0 = -n0
    I = N.kopie().dreh_um(); I.V = N.V - n0 * .005; I.C[:, 0] = .3; L = [N, I, rohr(Q[:, 0], .0048, 8, MESSING), rohr(Q[:, 2] * [1.02, 1, 1.006], .0018, 6, MESSING)]
    w = np.linspace(0, 2 * pi, 90)[:-1]; u = np.linspace(0, 1, 16); W, U = np.meshgrid(w, u, indexing='ij'); h = (1 - np.cos(W)) / 2   # Nackentuch, faellt auf die Schultern
    Q = np.stack([np.sin(W) * (.088 + .050 * U + .020 * h), .016 - np.cos(W) * (.080 + .030 * U + .040 * h), .010 + .115 * h * (1 - U) - .060 * U + .005 * np.sin(W * 7) * U], -1); T_ = flaeche(Q, zu_u=True, M=MANTEL); n0 = T_.normalen()
    if (n0 * (T_.V * [1, 1, 0])).sum() < 0: T_.dreh_um(); n0 = -n0
    J_ = T_.kopie().dreh_um(); J_.V = T_.V - n0 * .005; L += [T_, J_, rohr(Q[:, -1], .0038, 7, MESSING, zu_pfad=True)]
    return fertig(L).schieb(*o)

@teil('spine_05')
def J_Brust():
    """Gewickelte Tunika, weicher Schalkragen, ein Schultertuch links, Schaerpe mit Sonnenuhr-Spange"""
    L = [bahn(1.47, 1.13, 0, 359.9, lambda T, W: .018 + .003 * T + .0025 * np.sin(W * 9 + T * 5), MANTEL, n=110)]
    z = np.linspace(1.47, 1.13, 40); w = g2(np.linspace(-26, 46, 40)); P0 = leib(z, w, .025); L.append(riemen(P0, .030, aussen(P0), MESSING, d=.002)); P1 = leib(z, w + .10, .024); L.append(rohr(P1, .0018, 5, MESSING))
    w = np.linspace(0, 2 * pi, 80)[:-1]
    for i, (r_, h, d) in enumerate(((.082, 1.492, .024), (.094, 1.470, .022), (.076, 1.520, .020))): L.append(zug(np.c_[np.sin(w) * r_, .010 - np.cos(w) * r_ * .95, h - .016 * np.cos(w) + .004 * np.sin(w * 3 + i)], kreis(d, 14), zu_pfad=True, oben=(0, 0, 1), m=WESTE).rauh(.005, 15, 3, i))
    # Schultertuch nur links, in drei Stufen mit Silbersaum
    for i, (a, b_) in enumerate(((.95, .0), (.72, .012), (.48, .024))):
        W_ = g2(np.linspace(18, 168, 70)); u = np.linspace(0, 1, 22); W, U = np.meshgrid(W_, u, indexing='ij'); Q = kragenpunkt(W, U * a); Q[..., :2] *= 1.02 + .08 * U[..., None]; Q[..., 2] += b_ * .7 - .03 * U ** 2; N = flaeche(Q, M=(MANTEL, WESTE, MANTEL)[i]); N = N if N.normalen()[70 * 11, 2] > 0 else N.dreh_um(); n0 = N.normalen(); N.V += n0 * (.003 + b_); I = N.kopie().dreh_um(); I.V = N.V - n0 * .005; L += [N, I, rohr(N.V.reshape(70, 22, 3)[:, -1], .0034, 7, MESSING)]
    W_ = g2(-np.linspace(18, 192, 80)); u = np.linspace(0, 1, 22); W, U = np.meshgrid(W_, u, indexing='ij'); Q = kragenpunkt(W, U * .80); Q[..., :2] *= 1.01 + .05 * U[..., None]; N = flaeche(Q, M=MANTEL); N = N if N.normalen()[80 * 11, 2] > 0 else N.dreh_um(); n0 = N.normalen(); N.V += n0 * .003; I = N.kopie().dreh_um(); I.V = N.V - n0 * .005; L += [N, I, rohr(N.V.reshape(80, 22, 3)[:, -1], .0034, 7, MESSING)]
    # Schaerpe ueber die rechte Schulter mit Spange
    w = g2(np.linspace(-58, 70, 50)); z = np.linspace(1.38, 1.15, 50); P0 = leib(z, w, .034)
    for k in (-.022, 0, .022): L.append(riemen(P0 + [0, 0, k], .030, aussen(P0), WESTE, d=.004))
    j = 21; p = P0[j]; n = aussen(P0)[j]; A_ = np.degrees(np.arctan2(n[0], -n[1])); S_ = [drehteil([(.001, .010), (.030, .009), (.036, .006), (.040, 0), (.001, 0)], 40, m=MESSING).rot('x', 90)]
    S_ += [quader(.0030, .004, .008, .001, n=3).mat(MANTEL).schieb(0, -.011, .030).rot('y', i * 30) for i in range(12)]; S_.append(rohr([(0, -.010, 0), (.012, -.020, .020)], .0022, 6, MESSING)); L.append(summe(S_).rot('z', A_).schieb(*(p + n * .008))); return fertig(L)
@teil('pelvis')
def J_Schoss():
    """Breite Wickelschaerpe, knielange Rueckenbahn mit glattem Silbersaum, lange Enden der Schaerpe rechts"""
    L = [bahn(1.19, .95, 0, 359.9, lambda T, W: .020 + .012 * T, MANTEL, n=110, k=20)]; w = np.linspace(-pi, pi, 100)[:-1]
    for i in range(5): P0 = leib(1.095 - .024 * i + .006 * np.sin(w * 2 + i), w, .034 + .003 * np.sin(i * 2)); L.append(riemen(P0, .030, aussen(P0), WESTE, True, .006))
    h = bahn(1.00, .48, 100, 260, lambda T, W: .030 + .120 * T ** 1.1 + FALT(T, W) * 1.6, MANTEL, n=120); G = h.gitter; L += [h, rohr(G[-1] * [1.004, 1.004, 1], .0044, 7, MESSING), rohr(G[-4] * [1.012, 1.012, 1], .0018, 5, MESSING)]
    for v, l in ((-38, .46), (-52, .36)):
        t = np.linspace(0, 1, 24); s = np.linspace(-1, 1, 12); T, S_ = np.meshgrid(t, s, indexing='ij'); P0 = leib(1.03 - l * T, g2(v) + S_ * .16 * (.5 + .7 * T), .050 + .075 * T + .006 * np.sin(S_ * 5 + T * 6)); L.append(RV.tuchbahn(P0, .004, WESTE)); L.append(rohr(P0[-1], .0036, 6, MESSING))
    return fertig(L)
def flanke():
    h = bahn(.985, .54, 14, 112, lambda T, W: .034 + (.030 + .070 * glatt(.35, 1.5, W)) * T ** 1.1 + FALT(T, W) * 1.3, MANTEL, n=80, saum=lambda W: .10 * np.exp(-((W - g2(14)) / .5) ** 2)); G = h.gitter
    return fertig([h, rohr(G[:, 0] * [1.008, 1.008, 1], .0040, 7, MESSING), rohr(G[-1] * [1.004, 1.004, 1], .0044, 7, MESSING), rohr(G[-4] * [1.012, 1.012, 1], .0018, 5, MESSING)])
def oberarm():
    a = platte(OARM, -.04, 1.06, ab=.015, rand=0, n=34, m=MANTEL, form=lambda T, W: .0045 * np.sin(T * 30 + np.sin(W * 2) * 2.4) * (T > .1) + .007 * (1 - T) + .004 * T); return fertig([a])
def unterarm():
    """Weiter Aermel endet in gewickelten Binden, darueber eine schmale Silberspange"""
    L = [platte(UARM, -.10, .42, ab=.016, rand=.003, n=24, m=MANTEL, form=lambda T, W: .020 * T + .004 * np.sin(W * 6 + T * 4)), platte(UARM, .20, 1.08, ab=.009, rand=0, n=60, m=WESTE, form=lambda T, W: .0035 * np.abs(np.sin(T * 26 + W * .5)))]
    L.append(platte(UARM, .78, .92, ab=.018, rand=.0035, n=12, m=MESSING)); return fertig(L)
def oberschenkel(): return fertig([platte(OSCH, .02, 1.10, ab=.010, rand=0, n=40, m=HOSE, form=lambda T, W: .004 * np.sin(T * 30 + np.sin(W * 2) * 2) * glatt(.2, .5, T) + .026 * np.exp(-((T - .90) / .12) ** 2) * (1 + .25 * np.sin(W * 9)))])
def unterschenkel():
    """Hose in weichem Schaftstiefel mit umgeschlagenem Rand und Kreuzbinde"""
    b = platte(USCH, -.13, .14, ab=.010, rand=0, n=18, m=HOSE, form=lambda T, W: .018 * np.sin(np.clip(T, 0, 1) * pi)); a = platte(USCH, .08, 1.05, ab=.021, rand=.003, n=40, m=LEDER, form=lambda T, W: .0035 * np.sin(T * 40 + np.sin(W * 2 + 1) * 2) * glatt(.5, .85, T) + .022 * np.exp(-((T - .18) / .25) ** 2) * np.maximum(-np.cos(W), 0)); c = platte(USCH, .07, .24, ab=.030, rand=.0035, n=14, m=WESTE, form=lambda T, W: .006 * (1 - T)); L = [b, a, c]
    for v in (-1, 1): t = np.linspace(.28, .96, 90); w = v * (t - .28) * 21; P0 = USCH.punkt(t, w, USCH.radius(t, w) + .0245); L.append(riemen(P0, .013, P0 - USCH.punkt(t, w, 0 * w), HUT))
    return fertig(L)
def schuh(vorn):
    def f(P):
        d = vereine(vereine(kapsel(P, (.139, .038, .052), (.158, -.145, .050), .047, .050), kapsel(P, (.158, -.145, .050), (.170, -.245, .040), .050, .038), .03), kapsel(P, (.141, .012, .08), (.140, .012, .145), .052, .054), .04); d = d - .0030 * np.sin(P[:, 1] * 95 + 3 * np.sin(P[:, 0] * 40)) * glatt(-.06, -.10, P[:, 1]) * glatt(-.20, -.17, P[:, 1]) * glatt(.05, .08, P[:, 2]) - .0012 * rausch(P, 40, 2); return np.maximum(d, .010 - P[:, 2])
    def sohle(P): x, y, z = P.T; m = np.interp(y, (-.28, -.15, .05), (.172, .158, .139)); b = np.interp(y, (-.285, -.25, -.15, -.05, .05, .088), (.012, .036, .052, .044, .047, .018)); return np.maximum(np.maximum(np.abs(x - m) - b, np.abs(y + .099) - .186), np.abs(z - .010) - .012 - .008 * (y > -.02))
    s = -.140; k = (lambda P: P[:, 1] - s - .006) if vorn else (lambda P: s - .006 - P[:, 1]); L = [huelle(lambda P: np.maximum(f(P), k(P)), (.07, -.30, -.002), (.24, .11, .21), 150).mat(LEDER), huelle(lambda P: np.maximum(sohle(P), k(P)), (.07, -.30, -.015), (.24, .11, .04), 110).mat(HUT)]
    if not vorn: w = np.linspace(0, 2 * pi, 40)[:-1]; P0 = np.c_[.147 + np.cos(w) * .056, -.060 + np.sin(w) * .050, .058 + .045 * np.sin(w) * 1.0]; L.append(riemen(P0, .018, P0 - [.147, -.060, .058], HUT, True))
    return fertig(L)
beide('J_Flanke', 'thigh', flanke); beide('J_Oberarm', 'upperarm', oberarm); beide('J_Unterarm', 'lowerarm', unterarm); beide('J_Oberschenkel', 'thigh', oberschenkel); beide('J_Unterschenkel', 'calf', unterschenkel); beide('J_Schuh', 'foot', lambda: schuh(False)); beide('J_Schuhspitze', 'ball', lambda: schuh(True))
if __name__ == '__main__':
    import bpy, traceback; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in list(TEILE.items()):
        if nur and n not in nur: continue
        try: N = f(); U = N.UV; N = in_knochen(N, ORT[n]); N.UV = U; o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), N.V.min(0).round(2), N.V.max(0).round(2), flush=True); bpy.data.objects.remove(o)
        except Exception as e: print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-5:], flush=True)
def _haut(): import koerper as KO; N = KO.haut(); N.M[:] = HAUT; return N
def _leib(): import koerper as KO; N = KO.leib(); N.M[:] = STOFF; return N
def _figur(ohne=()): return summe([_leib()] + [f() for n, f in list(TEILE.items()) if n.startswith('J_') and n not in ohne])
TEILE['Figur'] = _figur; TEILE['Figur_Nackt'] = lambda: summe([_haut(), TEILE['J_Kopf']()]); TEILE['Figur_Kopf'] = lambda: summe([TEILE['J_Kopf'](), TEILE['J_Helm']()])
