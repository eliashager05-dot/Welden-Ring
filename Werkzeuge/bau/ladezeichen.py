"""Ladezeichen: Logo-Entwurf 04 in zwei Teilen. Die Schlange dreht sich in 64 Bildern unter festem Licht, das Schwert steht still.
blender -b --factory-startup -P ladezeichen.py -- [probe]   schreibt Quellen/T_Ladeschlange.png (8 x 8 Bilder) und Quellen/T_Ladeschwert.png"""
import sys, os; sys.dont_write_bytecode = True
LOGO = os.environ.get('WR_LOGO', 'D:/Claude games/Welden Ring Logo/quelle'); sys.path.insert(0, LOGO)
import bpy, numpy as np, math, tempfile; import engine, motive
F = np.float32; Q = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Quellen'); TMP = tempfile.mkdtemp(); PROBE = 'probe' in sys.argv
N, K, SICHT, SCHWERT = 64, 256, 1.9, 2.4  # Bilder je Umlauf, Kantenlaenge, Bildbreite in Logo-Einheiten (Schlange, Schwert)

def objektraum():
    """Das Rauschen der Metalle haengt am Ort im Raum; damit es mitwandert, wird es auf den Gegenstand bezogen"""
    for m in bpy.data.materials:
        t = m.node_tree; alt = [n for n in t.nodes if n.type == 'NEW_GEOMETRY']
        if not alt: continue
        c = t.nodes.new('ShaderNodeTexCoord')
        for n in alt:
            for l in list(n.outputs['Position'].links): t.links.new(c.outputs['Object'], l.to_socket)
def bild(name):
    S = bpy.context.scene; S.render.filepath = os.path.join(TMP, name + '.exr'); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(S.render.filepath); w, h = im.size; A = np.empty(w * h * 4, F); im.pixels.foreach_get(A); bpy.data.images.remove(im); A = A.reshape(h, w, 4)
    rgb = np.maximum(A[..., :3], 0); a = np.clip(A[..., 3:], 0, 1); hot = np.clip(rgb - 2.6, 0, 9) * (rgb[..., :1] > rgb[..., 2:] * 2.6); s = w / 1500 * (2.55 / SICHT)
    bl = sum(k * np.stack([engine.blur(hot[..., c], max(1, int(r * s))) for c in range(3)], -1) for r, k in ((5, .35), (18, .30), (60, .30)))
    al = np.maximum(a, np.clip(bl.max(-1, keepdims=True) * 1.2, 0, 1)); x = (rgb + bl) / np.maximum(al, 1e-3) * .95
    x = np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1)  # dieselbe Tonkurve wie im Logo
    P = np.dstack([x * al, al]); P = P.reshape(h // 2, 2, w // 2, 2, 4).mean((1, 3)); al = P[..., 3:]; x = P[..., :3] / np.maximum(al, 1e-4)
    return np.dstack([np.where(x < .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055), al])
def sichere(px, name):
    h, w = px.shape[:2]; i = bpy.data.images.new(name, w, h, alpha=True); i.pixels.foreach_set(px.astype(F).ravel()); i.filepath_raw = os.path.join(TMP if PROBE else Q, name + '.png'); i.file_format = 'PNG'; i.save(); print('FERTIG', i.filepath_raw, flush=True)
teile = list(enumerate(motive.m4())); schlange, schwert = teile[:-6], teile[-6:]
def szene(ps, sicht, k):
    engine.setup((2 * k, 2 * k), 64, sicht); [engine.build(p, .0030, i * 3 + 1) for i, p in ps]; objektraum(); return [o for o in bpy.data.objects if o.type == 'MESH']
szene(schwert, SCHWERT, 512); sichere(bild('schwert'), 'T_Ladeschwert')
obj = szene(schlange, SICHT, K); A = np.zeros((8 * K, 8 * K, 4), F)
for n in (range(0, N, 16) if PROBE else range(N)):
    for o in obj: o.rotation_euler.z = -2 * math.pi * n / N  # im Uhrzeigersinn: der Kopf jagt den Schwanz
    y, x = divmod(n, 8); A[(7 - y) * K:(8 - y) * K, x * K:(x + 1) * K] = bild('schlange')
sichere(A, 'T_Ladeschlange')
