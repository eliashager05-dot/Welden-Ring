"""Ruestung und Waffen der Gegner auf der Hohen Mauer. blender -b -P feinde.py -- [namen]. Raum und Aufhaengung wie in ruestung.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import ruestung as RR; from ruestung import *
HOLZ = 7; MATS = RR.MATS + ('Holz',); TEILE = {}; ORT = {}; HANDRAUM = {'G_Rundschild', 'G_Bogen'}
def teil(b):
    def d(f): TEILE[f.__name__] = f; ORT[f.__name__] = b; return f
    return d
C0 = KM + [0, .004, .012]
@teil('head')
def G_Eisenhut():
    """verbeulter Eisenhut ueber einer Kettenhaube, das Gesicht liegt im Dunkeln"""
    c = C0; f = lambda Q: vereine(ellipsoid(Q, c + [0, .012, 0], (.112, .132, .148)), kapsel(Q, c + [0, .02, -.12], c + [0, .03, -.19], .118, .150), .05); d = lambda Q: np.maximum(f(Q), -ellipsoid(Q, c + [0, -.13, -.045], (.066, .075, .088)))
    N = huelle(d, c - [.2, .22, .3], c + [.2, .22, .2], 110).mat(KETTE); a = np.linspace(0, 1, 26); p = [(.128 * np.cos(t * pi / 2) + .012, .02 + .165 * np.sin(t * pi / 2)) for t in a]; p = [(.205, -.032), (.212, -.028), (.17, .004), (.135, .018)] + p[:-1] + [(.004, .18)]; H = drehteil(p, 64, m=METALL); I = H.kopie().dreh_um(); I.V[:, 2] -= .006
    H = summe([H, I]); H.V[:, 1] *= 1.14; H.V += c + [0, .008, .018]; H.rauh(.007, 13, 3, 4); H.C[:, 1] = glatt(.17, .205, np.hypot(H.V[:, 0] - c[0], (H.V[:, 1] - c[1]) / 1.14)) * .9; g = zug([c + [0, np.cos(t) * -.155 + .01, np.sin(t) * .175 + .02] for t in np.linspace(.05, pi - .05, 30)], [(-.012, -.003), (.012, -.003), (.005, .008), (-.005, .008)], oben=np.array([[0, -np.cos(t), np.sin(t)] for t in np.linspace(.05, pi - .05, 30)]), m=METALL); return summe([N, H, g])
@teil('head')
def G_Kapuze():
    """Schuetzenkapuze mit Schulterkragen"""
    c = C0
    def f(Q):
        x, y, z = (Q - c).T; w = np.arctan2(x, -y); fa = .006 * np.sin(w * 9 + z * 20); a = vereine(ellipsoid(Q, c + [0, .02, .005], (.122, .150, .162)), kapsel(Q, c + [0, .10, .07], c + [0, .19, -.01], .05, .02), .06); a = vereine(a, ellipsoid(Q, c + [0, .03, -.245], (.205, .165, .10)), .09) + fa; a = np.maximum(a, -ellipsoid(Q, c + [0, -.15, -.035], (.076, .105, .108))); return np.maximum(a, c[2] - .30 + .02 * np.sin(w * 7) - Q[:, 2])
    N = huelle(f, c - [.25, .25, .34], c + [.25, .28, .2], 120).mat(STOFF); return N.rauh(.002, 30, 3, 3)
def rock(lang, seed, vorn=True, w=.145):
    """zerrissener Waffenrock: vorn und hinten je eine Bahn, dazu kurze Schuerzen, Guertel"""
    L = []; H = Achse((0, -.012, 1.08), (0, -.012, .80), MV[(np.abs(MV[:, 0]) < .185) & (MV[:, 2] > .80) & (MV[:, 2] < 1.12)])
    def bahn(w0, w1, l, sd):
        n, m = 34, 40; T, W = np.meshgrid(np.linspace(0, 1, m), np.radians(np.linspace(w0, w1, n)), indexing='ij'); r = H.radius(np.clip(T * l / .28, 0, .8), W) + .020 + .05 * T + .010 * np.sin(W * 14 + sd) * T; ende = 1 - .30 * np.abs(rausch(np.c_[W[0] * 6, W[0] * 0, W[0] * 0], 1, sd)) - .22 * np.abs(rausch(np.c_[W[0] * 19, W[0] * 0, W[0] * 0], 1, sd + 1)); Q = H.punkt(T * l / .28 * ende[None], W, r); N = flaeche(Q, M=STOFF); I = N.kopie().dreh_um(); I.V += N.normalen() * .002; return summe([N, I])
    L += [bahn(-32, 32, lang, seed), bahn(148, 212, lang * 1.05, seed + 2)] + [bahn(a, b, lang * .55, seed + a) for a, b in ((36, 88), (92, 146), (214, 268), (272, 324))]; g = platte(H, .02, .17, ab=.028, rand=.003, n=10, m=LEDER); L.append(g); L.append(quader(.06, .014, .05, .006, n=4).mat(METALL).schieb(0, g.gitter[0][8, 0, 1] - .006, g.gitter[0][8, 0, 2])); return summe(L)
@teil('pelvis')
def G_Rock(): return rock(.58, 3)
@teil('pelvis')
def G_Rock_Gross(): return rock(.66, 8)
@teil('spine_05')
def G_Wams():
    """gestepptes Wams ohne Platten"""
    a = platte(RUMPF, -.04, .98, ab=.014, rand=.004, n=40, m=LEDER, form=lambda T, W: .006 * np.abs(np.sin(W * 13)) + .004 * np.sin(np.clip(T, 0, 1) * pi), kontur=lambda W: (0 * W - .04, .95 - .20 * np.abs(np.sin(W)) ** 3)); G, _ = a.gitter; t = np.linspace(.02, .98, 40); k = [rohr([G[int(6 + q * 38), int((.88 + .26 * q) * G.shape[1]) % G.shape[1]] + [0, -.006 if .5 else 0, 0] for q in t], .010, 6, LEDER, oben=(0, -1, 0))]; return summe([a] + k)
@teil('head')
def G_Fluegelhelm():
    """Topfhelm der Mauerwaechter mit Fluegeln aus Klingen"""
    N = helm(0); c = C0; ok = N.M != STOFF; N.F = N.F[ok]; N.M = N.M[ok]; L = [N]
    for v in (-1, 1):
        for i in range(6): t = np.linspace(0, 1, 12); l = .34 - .038 * i; w = np.radians(66 - 17 * i); d = np.c_[v * (.02 + .10 * t ** 1.4), .03 + np.cos(w) * l * t, .01 - .012 * i + np.sin(w) * l * t - .03 * t ** 2]; L.append(zug(c + [v * .118, 0, .02] + d, [(-.021, 0), (0, -.003), (.021, 0), (0, .003)], oben=(v, 0, 0), skal=np.r_[np.linspace(.6, 1, 5), np.linspace(.98, .1, 7)], m=GOLD if i == 0 else METALL))
    return summe(L)
def schaft(a, b, r=.0145): x = np.linspace(a, b, 40); N = rohr(np.c_[x, .004 * np.sin(x * 5), .003 * np.sin(x * 7 + 1)], r, 12, HOLZ, oben=(0, 0, 1)); return N
@teil('hand_r')
def Speer_frei(): return summe([schaft(-.85, 1.10), klinge(.34, 1.10, .066, .016, .62, scharte=.06, seed=5), drehteil([(.012, 0), (.024, .02), (.018, .06), (.020, .14), (.024, .15), (.012, .16)], 16, m=METALL).rot('y', 90).schieb(.97, 0, 0), rohr([(-.85, 0, 0), (-.97, 0, 0)], .017, 10, METALL, skal=[1, .1])] + [rohr([(.9, 0, 0), (.93, 0, 0)], .021, 10, LEDER)])
@teil('hand_r')
def Hellebarde_frei():
    t = np.linspace(-.9, .9, 40); innen = np.c_[1.12 + .10 * t, .02 + 0 * t]; aus = np.c_[1.12 + .27 * t + .02 * np.abs(t), .30 - .10 * t ** 2 + .02 * np.sin(t * 9)]; m = 8; U = np.linspace(0, 1, m); P = np.stack([np.stack([innen[:, 0] + (aus[:, 0] - innen[:, 0]) * u, innen[:, 1] + (aus[:, 1] - innen[:, 1]) * u, np.full(40, .011 * (1 - u ** 3))], -1) for u in U]); Q = P * [1, 1, -1]; K = flaeche(P, M=METALL); K = K if K.normalen()[100, 2] > 0 else K.dreh_um(); K2 = flaeche(Q, M=METALL); K2 = K2 if K2.normalen()[100, 2] < 0 else K2.dreh_um()
    for k in (K, K2): k.C[:, 1] = np.repeat(U ** 6, 40)
    x = np.linspace(0, 1, 10); H = zug(np.c_[1.12 + .05 * np.sin(x * 2), -.02 - .22 * x, 0 * x], [(-.035, 0), (0, -.009), (.035, 0), (0, .009)], oben=(0, 0, 1), skal=np.linspace(1, .08, 10), m=METALL); return summe([schaft(-.75, 1.28, .0175), klinge(.46, 1.26, .07, .02, .5, seed=6), K, K2, H, drehteil([(.016, 0), (.03, .02), (.026, .3), (.03, .32), (.016, .34)], 16, m=GOLD).rot('y', 90).schieb(.95, 0, 0)] + [griffwickel(.3, .0205)])
@teil('hand_r')
def Pfeil_frei(): x = np.linspace(-.42, .36, 8); return summe([rohr(np.c_[x, 0 * x, 0 * x], .0045, 7, HOLZ), klinge(.055, .355, .02, .008, .8), *[quader(.13, .045, .0016, .0005, n=2).mat(STOFF).schieb(-.35, .024, 0).rot('x', 120 * i) for i in range(3)]])
def schild_in_hand(N):
    p, q, n = S.GL; X = S.qv(q, [1, 0, 0]); aus = -n / np.linalg.norm(n); X = X - (X @ aus) * aus; X /= np.linalg.norm(X); V = N.V * [1, -1, 1] * 100; r = np.cross(aus, X); M = np.c_[r, -aus, X]
    if np.linalg.det(M) < 0: M[:, 0] *= -1
    N.V = (p + V @ M.T) * [1, -1, 1] / 100; return N
def rundschild():
    """Holzschild mit Eisenbuckel: Z nach oben, vorn +Y"""
    L = []; q = np.random.default_rng(4); R0 = .31
    for i in range(7): x = -.27 + .09 * i; h = 2 * np.sqrt(max(.01, R0 ** 2 - x * x)); L.append(quader(.086, .02, h, .005, zufall=q.random(), masch=.05).mat(HOLZ).schieb(x, .07, 0))
    w = np.linspace(0, 2 * pi, 49)[:-1]; L.append(zug(np.c_[np.cos(w) * R0, np.full(48, .07), np.sin(w) * R0], [(-.018, -.014), (.018, -.014), (.018, .014), (-.018, .014)], zu_pfad=True, oben=(0, 1, 0), m=METALL)); b = kugel(.085, 24, METALL).skal(1, .75, 1).schieb(0, .08, 0); b.C[:, 1] = .3; L += [b, quader(.6, .01, .045, .003, masch=.05).mat(METALL).schieb(0, .084, 0), rohr([(0, .06, -.07), (0, 0, -.05), (0, 0, .05), (0, .06, .07)], .012, 8, LEDER)]
    for a in w[::4]: L.append(kugel(.009, 8, METALL).schieb(np.cos(a) * R0, .087, np.sin(a) * R0))
    return summe(L).rauh(.003, 14, 3, 2)
@teil('hand_l')
def G_Rundschild(): return schild_in_hand(rundschild())
@teil('hand_l')
def G_Bogen():
    """Langbogen, 1.5 m, in der linken Faust; Pfeilrichtung nach vorn, die Sehne zieht WRFigur.cpp"""
    t = np.linspace(-1, 1, 41); p = np.c_[0 * t, .0 - .27 * np.abs(t) ** 1.8 + .07 * np.maximum(0, np.abs(t) - .86) ** 1 * 5, t * .76]; return schild_in_hand(summe([rohr(p, .015, 10, HOLZ, oben=(0, 1, 0), skal=1.15 - .75 * np.abs(t) ** 1.5), rohr([(0, 0, -.06), (0, 0, .06)], .019, 10, LEDER, oben=(0, 1, 0))]).rot('z', -90))
@teil('spine_05')
def G_Koecher():
    L = [drehteil([(.05, 0), (.058, .02), (.062, .42), (.066, .43), (.066, .46), (.05, .46), (.045, .1)], 24, m=LEDER)]; q = np.random.default_rng(6)
    for i in range(9): a = q.uniform(0, 6.3); d = q.uniform(0, .035); L.append(Pfeil_frei().rot('y', 90).schieb(cos(a) * d, sin(a) * d, .36 + q.uniform(-.02, .02)))
    return summe(L).rot('y', -24).schieb(.10, .185, 1.08)
@teil('hand_l')
def Prothese_Hand():
    """Schlichte eiserne Hand: Stangen mit Kugelgelenken, Platte auf dem Ruecken. Platzhalter, bis die Prothese aus dem Ringhort kommt"""
    h = P('hand_l'); K = lambda f, i: P(f'{f}_0{i}_l'); L = []; m = K('middle', 1); f = (m - h) / np.linalg.norm(m - h); q = K('index', 1) - K('pinky', 1); q /= np.linalg.norm(q); n = np.cross(f, q); n /= np.linalg.norm(n); n = -n if n @ (K('middle', 3) - m) > 0 else n
    for g, r in (('index', .0085), ('middle', .009), ('ring', .0085), ('pinky', .0075), ('thumb', .0095)):
        a, b, c = K(g, 1), K(g, 2), K(g, 3); d = c + (c - b) * .95
        if g != 'thumb': L.append(rohr([h + f * .012 + (a - h - f * (f @ (a - h))) * .45, a], r * .75, 8, METALL))
        else: L.append(rohr([h + f * .015, a], r * .8, 8, METALL))
        L += [rohr([a, b], r, 9, METALL, skal=[1.05, .85]), rohr([b, c], r * .9, 9, METALL, skal=[1.05, .85]), rohr([c, c + (d - c) * .8, d], r * .85, 9, METALL, skal=[1.05, .8, .25])] + [kugel(r * 1.32, 12, GOLD if i else METALL).schieb(*p) for i, p in enumerate((a, b, c))]
    M = np.array([q, f, n]); X = quader(.066, .062, .007, .003, masch=.01).mat(METALL); X.V = X.V @ M + h + f * .052 + n * .013; X.C[:, 1] = .5; L.append(X); X = quader(.050, .030, .006, .002, masch=.01).mat(LEDER); X.V = X.V @ M + h + f * .045 - n * .010; L.append(X); L.append(kugel(.021, 16, GOLD).schieb(*h)); return summe(L)
@teil('lowerarm_l')
def Prothese_Arm():
    """Eisenmanschette mit Riemen ueber dem Stumpf, zwei Streben zum Handgelenk"""
    e, h = P('lowerarm_l'), P('hand_l'); f = (h - e) / np.linalg.norm(h - e); u = np.cross(f, [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(f, u); M = np.array([u, v, f]); L = []
    p = [(.046, -.150), (.054, -.148), (.056, -.140), (.051, -.132), (.050, -.060), (.047, -.030), (.050, -.026), (.050, -.018), (.036, -.012), (.020, -.004), (.004, -.002)]; L.append(drehteil(p, 32, m=METALL)); L[0].C[:, 1] = .35
    for z in (-.118, -.082): L.append(drehteil([(.050, z - .009), (.0555, z - .009), (.0555, z + .009), (.050, z + .009)], 32, m=LEDER)); L.append(quader(.022, .008, .022, .002, masch=.01).mat(GOLD).schieb(0, -.057, z))
    for s in (-1, 1): L.append(rohr([(s * .052, 0, -.10), (s * .046, 0, -.02), (s * .024, 0, .004)], .0055, 8, METALL))
    N = summe(L); N.V = N.V @ M + h; return N if np.linalg.det(M) > 0 else N.dreh_um()
def figur(teile):
    L = [koerper()]
    for n in teile:
        T, O, Hh = (TEILE, ORT, HANDRAUM) if n in TEILE else (RR.TEILE, RR.ORT, RR.HANDRAUM)
        N = T[n](); L.append(aus_knochen(N, O[n]) if n in Hh else handlage_aus(N) if n.endswith('_frei') else N)
    return summe(L)
def handlage_aus(N): return aus_knochen(RR.handlage(N, 'r'), 'hand_r')
SATZ = dict(Schwert=['G_Eisenhut', 'R_Brust', 'G_Rock', 'R_Unterarm_l', 'R_Unterarm_r', 'R_Unterschenkel_l', 'R_Unterschenkel_r', 'R_Schuh_l', 'R_Schuh_r', 'G_Rundschild'], Speer=['G_Eisenhut', 'G_Wams', 'G_Rock', 'R_Unterarm_l', 'R_Unterarm_r', 'Speer_frei'], Bogen=['G_Kapuze', 'G_Wams', 'G_Rock', 'G_Bogen', 'G_Koecher'], Gross=['G_Fluegelhelm', 'G_Rock_Gross', 'Hellebarde_frei'] + [k for k in RR.ORT if k.startswith('K_') and k not in ('K_Helm', 'K_Schwert')])
SATZ['Prothese'] = ['Prothese_Hand', 'Prothese_Arm']
for _k, _v in SATZ.items(): TEILE['Figur_' + _k] = lambda v=_v: figur(v)
if __name__ == '__main__':
    import bpy, traceback; bpy.ops.wm.read_factory_settings(use_empty=True); nur = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in TEILE.items():
        if n.startswith('Figur') or (nur and n not in nur): continue
        try:
            N = f(); N.UV = kasten_uv(N, 1.2)
            if n not in HANDRAUM and not n.endswith('_frei'): N = in_knochen(N, ORT[n])
            o = nach_blender(N, 'SM_' + n, MATS); fbx(o, Z + 'SM_' + n + '.fbx'); print('WRI', n, len(N.V), N.V.min(0).round(2), N.V.max(0).round(2), flush=True); bpy.data.objects.remove(o)
        except Exception as e: print('WRI FEHLER', n, repr(e), traceback.format_exc().splitlines()[-5:], flush=True)
