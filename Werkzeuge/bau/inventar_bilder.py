"""Bilder fuer das Inventar: blender -b -P inventar_bilder.py -- [namen...]   schreibt T_Inv_*.png nach D:/WeldenRing_Cache/bau/inventar"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import bpy, numpy as np; from netz import *; import ruestung as R_, inventar_modelle as M; from mathutils import Vector
Z = 'D:/WeldenRing_Cache/bau/inventar/'; os.makedirs(Z, exist_ok=True); NUR = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('PROBEN', 72)); sc.cycles.use_denoising = True; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.render.threads_mode = 'FIXED'; sc.render.threads = 6
try:
    p = bpy.context.preferences.addons['cycles'].preferences
    for art in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: p.compute_device_type = art
        except Exception: continue
        p.get_devices(); g = [d for d in p.devices if d.type == art]
        if g:
            for d in p.devices: d.use = d.type == art
            sc.cycles.device = 'GPU'; print('WRI Karte', g[0].name); break
except Exception as e: print('WRI nur Prozessor', e)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.42, .47, .55, 1); bg.inputs[1].default_value = .22
def mat(n, farbe, me, ro, dunkel=.35, f=30, glut=0, gl=None, durch=0, buckel=.12):
    """Grundfarbe mit Flecken, abgegriffene helle Kanten aus der Netzfarbe, Kratzer im Glanz"""
    m = bpy.data.materials.new(n); m.use_nodes = True; T = m.node_tree; N, K = T.nodes, T.links; b = N['Principled BSDF']; b.inputs['Metallic'].default_value = me
    ko = N.new('ShaderNodeTexCoord'); r1 = N.new('ShaderNodeTexNoise'); r1.inputs['Scale'].default_value = f; r1.inputs['Detail'].default_value = 8; r1.inputs['Roughness'].default_value = .65; K.new(ko.outputs['Object'], r1.inputs['Vector'])
    ra = N.new('ShaderNodeValToRGB'); ra.color_ramp.elements[0].position = .34; ra.color_ramp.elements[1].position = .66; ra.color_ramp.elements[0].color = (*[c * dunkel for c in farbe], 1); ra.color_ramp.elements[1].color = (*farbe, 1); K.new(r1.outputs['Fac'], ra.inputs['Fac'])
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'; se = N.new('ShaderNodeSeparateColor'); K.new(vc.outputs['Color'], se.inputs['Color']); mi = N.new('ShaderNodeMix'); mi.data_type = 'RGBA'; K.new(se.outputs['Green'], mi.inputs['Factor']); K.new(ra.outputs['Color'], mi.inputs[6]); mi.inputs[7].default_value = (*[min(1, c * 1.35 + .02) for c in farbe], 1); K.new(mi.outputs[2], b.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = min(1, ro + .22); rr.inputs['To Max'].default_value = max(.08, ro - .08); K.new(r1.outputs['Fac'], rr.inputs['Value']); K.new(rr.outputs['Result'], b.inputs['Roughness'])
    if buckel: bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = buckel; bu.inputs['Distance'].default_value = .004; K.new(r1.outputs['Fac'], bu.inputs['Height']); K.new(bu.outputs['Normal'], b.inputs['Normal'])
    if glut: # innen hell, zum Rand hin dunkler, dazu Schlieren: sonst sieht Leuchtendes wie eine Farbflaeche aus
        b.inputs['Emission Color'].default_value = (*(gl or farbe), 1); lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; e1 = N.new('ShaderNodeMapRange'); e1.inputs['From Max'].default_value = .85; e1.inputs['To Min'].default_value = glut * 2.2; e1.inputs['To Max'].default_value = glut * .06; K.new(lw.outputs['Facing'], e1.inputs['Value']); e2 = N.new('ShaderNodeMath'); e2.operation = 'POWER'; e2.inputs[1].default_value = 1.8; K.new(r1.outputs['Fac'], e2.inputs[0]); e3 = N.new('ShaderNodeMath'); e3.operation = 'MULTIPLY'; K.new(e1.outputs['Result'], e3.inputs[0]); K.new(e2.outputs[0], e3.inputs[1]); e4 = N.new('ShaderNodeMath'); e4.operation = 'MULTIPLY'; e4.inputs[1].default_value = 2.4; K.new(e3.outputs[0], e4.inputs[0]); K.new(e4.outputs[0], b.inputs['Emission Strength'])
    if durch: b.inputs['Transmission Weight'].default_value = durch; b.inputs['IOR'].default_value = 1.35
for a in (('Metall', (.37, .375, .39), 1, .36, .30), ('Gold', (.50, .32, .125), 1, .38, .30), ('Glut', (.42, .07, .01), 0, .5, .4, 14, .62, (1, .22, .015)), ('Leder', (.10, .050, .026), 0, .60, .3), ('Kette', (.30, .30, .32), 1, .45), ('Stoff', (.26, .035, .030), 0, .9, .5, 60), ('Stein', (.17, .175, .20), .55, .42, .4, 24), ('Holz', (.17, .085, .040), 0, .6, .3, 18), ('Knochen', (.62, .53, .37), 0, .48, .45, 18),
          ('Kraut', (.24, .28, .19), 0, .7, .45), ('Seele', (.08, .20, .42), 0, .25, .35, 12, .30, (.10, .36, 1)), ('Eisen', (.17, .165, .17), 1, .42, .4), ('Glas', (.90, .92, .92), 0, .10, .9, 10, 0, None, .92, 0), ('Rubin', (.42, .012, .02), .2, .12, .5, 20, .25, (.6, .01, .02), 0, 0), ('Pergament', (.55, .43, .27), 0, .8), ('Bluete', (.62, .58, .52), 0, .7, .6)): mat(*a)
for a in (('FlascheGold', (.66, .40, .11), 1, .30, .45, 30), ('FlascheHals', (.30, .345, .38), 1, .17, .7, 14, 0, None, 0, .03), ('FlascheKork', (.34, .135, .075), 0, .55, .7, 40)): mat(*a)
def flaschenglut():
    """Geschliffenes Glas mit rotem Inhalt: jede Flaeche ein eigener Ton, unten satt gefuellt, oben fast leer, helle Schliffkanten"""
    m = bpy.data.materials.new('FlascheGlut'); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'; se = N.new('ShaderNodeSeparateColor'); K.new(vc.outputs['Color'], se.inputs['Color'])
    def rampe(aus, *p):
        r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        for i, (x, f) in enumerate(p): q = e[i] if i < 2 else e.new(x); q.position = x; q.color = (*f, 1)
        K.new(aus, r.inputs['Fac']); return r.outputs['Color']
    def misch(art, f, a, c): x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = art; x.inputs['Factor'].default_value = 1; x.clamp_result = False; (K.new(f, x.inputs['Factor']) if f else None); K.new(a, x.inputs[6]); (K.new(c, x.inputs[7]) if hasattr(c, 'links') else setattr(x.inputs[7], 'default_value', (*c, 1))); return x.outputs[2]
    ton = rampe(se.outputs['Blue'], (0, (.55, .012, .018)), (.45, (.80, .035, .035)), (.84, (1, .11, .08)), (.88, (1, .16, .012)), (1, (1, .22, .02))); lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .45
    h = rampe(se.outputs['Red'], (0, (1.0, 1.0, 1.0)), (.40, (.80, .50, .50)), (.74, (.34, .16, .18)), (.84, (.10, .07, .09))); f = misch('MULTIPLY', None, misch('MULTIPLY', None, ton, h), rampe(lw.outputs['Facing'], (0, (1, 1, 1)), (1, (.22, .16, .18)))); g = N.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; g.inputs[1].default_value = .38; K.new(se.outputs['Green'], g.inputs[0]); f = misch('MIX', g.outputs[0], f, (1, .34, .28)); f = misch('ADD', None, f, (.05, .004, .004))
    K.new(f, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .85; b.inputs['Base Color'].default_value = (.16, .012, .016, 1); b.inputs['Roughness'].default_value = .07; b.inputs['Coat Weight'].default_value = .6
flaschenglut()
def flaechenlicht(ort, gr, kraft, f):
    l = bpy.data.lights.new('l', 'AREA'); l.size = gr; l.energy = kraft; l.color = f; o = bpy.data.objects.new('l', l); o.location = ort; o.rotation_euler = (-Vector(ort)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
# Alles wird auf Groesse 1 gebracht, deshalb passt ein Licht fuer alle: warm von links oben, kalter Saum von rechts hinten
flaechenlicht((-1.6, -2.0, 2.2), 1.1, 120, (1, .87, .70)); flaechenlicht((2.1, 1.1, 1.3), .9, 130, (.62, .78, 1)); flaechenlicht((-1.9, 1.5, .4), .7, 55, (1, .72, .45)); flaechenlicht((.6, -2.6, -1.2), 2.2, 22, (.8, .85, 1))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; sc.collection.objects.link(cam); sc.camera = cam
def rel(n): return R_.TEILE[n]
def waffe(f, grad):
    N = f(); g = np.ptp(N.V, axis=0); la = int(g.argmax()); qu = int(np.argsort(g)[1]); du = 3 - la - qu; A = np.zeros((3, 3)); A[2, la] = 1 if abs(N.V[:, la].max()) > abs(N.V[:, la].min()) else -1; A[0, qu] = 1; A[1, du] = 1
    if np.linalg.det(A) < 0: A[1] *= -1
    return N.matr(A).rot('y', grad)
def vom_knochen(n, bei): N = rel(n)(); return N
def beine():
    L = [rel('R_Oberschenkel_l')(), rel('R_Unterschenkel_l')(), rel('R_Schuh_l')(), rel('R_Schuhspitze_l')()]; L += [rel('R_Oberschenkel_r')(), rel('R_Unterschenkel_r')(), rel('R_Schuh_r')(), rel('R_Schuhspitze_r')()]; return summe(L)
# Name: Netz, Drehung um z, Blick von oben (Grad), Bildgroesse
BILDER = {'Ritterschwert': (lambda: waffe(R_.TEILE['Schwert_frei'], 42), 12, 4), 'GrossschwertDesEidlosen': (lambda: waffe(R_.TEILE['Grossschwert_frei'], 42), 12, 4), 'Ritterschild': (R_.TEILE['Schild_frei'], 200, 6), 'Krone': (R_.TEILE['Krone'], 20, 20),
    'Ritterhelm': (rel('R_Helm'), 28, 6), 'Ritterbrust': (lambda: summe([rel('R_Brust')(), rel('R_Schulter_l')(), rel('R_Schulter_r')(), rel('R_Schoss')()]), 20, 5), 'Ritterbeine': (beine, 24, 5)}
for n, f in M.DINGE.items(): BILDER[n] = (f, {'BandDerWaechterin': 0, 'RingDesTraegers': 0, 'Fassung': 0, 'Schloss': 0}.get(n, 12), {'BandDerWaechterin': 24, 'RingDesTraegers': 24, 'Fassung': 0, 'Schloss': 4, 'Zauber': 6, 'Ritterhandschuhe': 4, 'Prothese': 8}.get(n, 8))
import jaeger as J
for a in (('Mantel', (.025, .055, .150), 0, .80, .6, 50), ('Messing', (.58, .60, .64), 1, .35, .5), ('Hose', (.040, .037, .042), 0, .85, .5, 60), ('Hut', (.10, .07, .05), 0, .75, .4, 40), ('Weste', (.33, .31, .27), 0, .75, .5, 60), ('Spitze', (.48, .43, .35), 0, .85, .6, 50), ('Juwel', (.35, .02, .03), .2, .2, .5), ('Haut', (.47, .33, .26), 0, .6, .8)): mat(*a)
TJ = lambda *n: lambda: summe([J.TEILE['J_' + x]() for x in n])
def jhand(): import koerper as KO; L = TJ('Unterarm_l', 'Unterarm_r')(); H = KO.leib(); m = (np.abs(H.V[H.F[:, 0], 0]) > .44) & (H.V[H.F[:, 0], 2] < 1.15); H.F = H.F[m]; H.M = np.full(m.sum(), J.LEDER); k = np.unique(H.F[H.F >= 0]); nr = np.zeros(len(H.V), int); nr[k] = np.arange(len(k)); H.F = np.where(H.F >= 0, nr[np.maximum(H.F, 0)], -1); H.V = H.V[k]; H.C = H.C[k]; N = summe([L, H]); N.UV = None; l = N.V[:, 0] > 0; N.V[l, 0] -= .22; N.V[~l, 0] += .22; return N
JAEGER = {'Stundenhaube': (TJ('Helm'), 32, 8), 'Stundengewand': (TJ('Brust', 'Schoss', 'Flanke_l', 'Flanke_r', 'Oberarm_l', 'Oberarm_r'), 20, 5), 'Stundenbinden': (jhand, 14, 6), 'Stundenstiefel': (TJ('Oberschenkel_l', 'Oberschenkel_r', 'Unterschenkel_l', 'Unterschenkel_r', 'Schuh_l', 'Schuh_r', 'Schuhspitze_l', 'Schuhspitze_r'), 24, 5)}; BILDER.update(JAEGER)
ZEICHEN = {'Waffen': 'Ritterschwert', 'Ruestung': 'Ritterhelm', 'Schilde': 'Ritterschild', 'Talismane': 'SiegelDerAsche', 'Verbrauch': 'Flasche', 'Werkstoffe': 'GrosseScherbe', 'Schluessel': 'Schluessel', 'Zauber': 'Zauber', 'Module': 'Dornenbolzen', 'Brust': 'Ritterbrust', 'Haende': 'Ritterhandschuhe', 'Beine': 'Ritterbeine'}
def lies(p): b = bpy.data.images.load(p); b.colorspace_settings.name = 'Non-Color'; h, br = b.size[1], b.size[0]; q = np.array(b.pixels[:], np.float32).reshape(h, br, 4)[::-1].copy(); bpy.data.images.remove(b); return q
def weichz(a, r):
    k = np.exp(-(np.arange(-3 * r, 3 * r + 1) / r) ** 2 / 2); k /= k.sum()
    for x in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * r, mode='edge'), k, 'valid'), x, a)
    return a
for n, (f, dreh, hoch) in BILDER.items():
    if NUR and n not in NUR: continue
    N = f(); mats = J.MATS if n in JAEGER else M.MATS; N.rot('z', dreh); mi, ma = N.V.min(0), N.V.max(0); N.schieb(*(-(mi + ma) / 2)); e = np.radians(hoch); d = np.array([0, -cos(e), sin(e)]); auf = np.array([0, sin(e), cos(e)]); x, y = N.V[:, 0], N.V @ auf; gb, gh = np.ptp(x), np.ptp(y); N.schieb(-(x.max() + x.min()) / 2, 0, 0); N.schieb(*(-auf * (y.max() + y.min()) / 2))
    breit = n == 'Prothese'; sc.render.resolution_x, sc.render.resolution_y = (1280, 512) if breit else (512, 512); mass = max(gb / 2.5, gh) if breit else max(gb, gh); N.skal(1 / mass); o = nach_blender(N, n, mats)
    mo = o.modifiers.new('kante', 'EDGE_SPLIT'); mo.split_angle = np.radians(38); cam.location = Vector(d * 6); cam.rotation_euler = (-Vector(d)).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = 1.10 * (2.5 if breit else 1); p = f'{Z}T_Inv_{n}.png'; sc.render.filepath = p; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o); print('WRI', n, flush=True)
    if n == 'Flasche': b = lies(p); png('D:/WeldenRing_Cache/bau/tex/T_Sym_Flasche.png', (b[::2, ::2] + b[1::2, ::2] + b[::2, 1::2] + b[1::2, 1::2]) / 4)  # dieselbe Flasche im Kreuz der Anzeige
    for z, q in ZEICHEN.items(): # einfarbige Zeichen fuer Reiter und leere Plaetze
        if q != n: continue
        b = lies(p); b = (b[::2, ::2] + b[1::2, ::2] + b[::2, 1::2] + b[1::2, 1::2]) / 4; h = b[..., :3] @ [.3, .59, .11]; a = b[..., 3]; g = h[a > .5]; lo, hi = np.percentile(g, 4), np.percentile(g, 96); h = np.clip((h - lo) / (hi - lo + 1e-5), 0, 1); h = .30 + .70 * h ** .75; aus = np.dstack([h, h, h, a]); png(f'{Z}T_Inv_Z_{z}.png', aus)
