"""Kontaktbogen: blender -b -P schau.py -- modul ausgabe.png teil[:drehung] ..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import bpy, numpy as np, importlib; from netz import *; from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; mod = importlib.import_module(a[0]); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; s = sc.display.shading; s.light = 'STUDIO'; s.color_type = 'MATERIAL'; s.show_backface_culling = True; s.show_cavity = True; s.cavity_type = 'BOTH'; s.show_shadows = True; PX = int(os.environ.get('PX', 480)); sc.render.resolution_x = sc.render.resolution_y = PX; sc.world = bpy.data.worlds.new('w')
F = dict(Stein=(.5, .5, .48), Metall=(.35, .37, .42), Gold=(.7, .5, .2), Glut=(1, .3, .05), Wachs=(.9, .85, .7), Knochen=(.85, .8, .65), Stoff=(.45, .1, .1), Holz=(.3, .2, .1), Leder=(.3, .2, .12), Kette=(.45, .45, .48), Haut=(.75, .58, .48), Haar=(.10, .09, .09), Juwel=(.1, .45, .6), Tuch=(.16, .17, .20), Silber=(.75, .77, .8), Asche=(.38, .36, .35), Brokat=(.075, .085, .125), Borte=(.62, .50, .26), Spitze=(.86, .83, .78), Feder=(.10, .42, .36), Weste=(.10, .30, .30), Hut=(.07, .065, .065), Auge=(.02, .03, .03))
if a[0] == 'jaeger': F.update(Haut=(.75,.58,.48), Haar=(.10,.07,.05), Leder=(.10,.075,.06), Mantel=(.05,.09,.20), Messing=(.70,.73,.78), Hose=(.06,.055,.06), Weste=(.42,.40,.36), Hut=(.16,.12,.09), Stoff=(.05,.05,.055), Spitze=(.62,.58,.50))
if a[0] == 'koerper': F.update(Metall=(.75,.58,.48))
if a[0] == 'traumvolk': F.update(Haar=(.78,.78,.79), Juwel=(.10,.55,.55), Stoff=(.62,.58,.50), Haut=(.80,.74,.70), Umhang=(.06,.25,.26), Hose=(.16,.14,.12), Leder=(.30,.18,.10), Tuch=(.10,.34,.34), Filz=(.36,.13,.06), Borte=(.62,.45,.20))
if a[0] == 'osric': F.update(Haut=(.16,.13,.12), Fell=(.13,.115,.11), Maehne=(.30,.29,.29), Mantel=(.05,.08,.17), Leder=(.20,.12,.07), Glut=(.9,.10,.03), Eisen=(.24,.25,.28), Mond=(.05,.62,.66), Gravur=(.55,.98,.95), Maul=(.35,.06,.06), Auge=(.75,.95,.9), Knochen=(.62,.57,.46))
if a[0] == 'flasche': F.update(Glut=(.85,.10,.08), Gold=(.72,.50,.18), Metall=(.45,.50,.55), Holz=(.50,.24,.15))
if a[0] == 'gwen': F.update(Haar=(.80, .80, .82), Juwel=(.02, .50, .25), Kette=(.13, .10, .08), Stoff=(.13, .11, .14), Haut=(.80, .69, .64))
for n, f in F.items(): m = bpy.data.materials.new(n); m.diffuse_color = (*f, 1)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; bilder = []
for i, t in enumerate(a[2:]):
    n, _, w = t.partition(':'); w = float(w or 30); N = mod.TEILE[n](); o = nach_blender(N, n, mod.MATS); lo, hi = N.V.min(0), N.V.max(0); c = Vector((lo + hi) / 2); r = np.linalg.norm(hi - lo) / 2; e = float(os.environ.get('EL', .35)); d = Vector((sin(radians := np.radians(w)) * cos(e), cos(radians) * cos(e), sin(e))); cam.location = c + d * r * 4; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = r * float(os.environ.get('ZOOM', 1.75)); cam.data.clip_end = r * 10; p = f'D:/WeldenRing_Cache/tmp/s_{os.getpid()}.png'; sc.render.filepath = p; bpy.ops.render.render(write_still=True); b = bpy.data.images.load(p); q = np.array(b.pixels[:]).reshape(PX, PX, 4)[::-1, :, :3]; bilder.append(q); bpy.data.images.remove(b); bpy.data.objects.remove(o)
k = min(6, len(bilder)); 
while len(bilder) % k: bilder.append(bilder[0] * 0)
png(a[1], np.vstack([np.hstack(bilder[i:i + k]) for i in range(0, len(bilder), k)])); print('WRI ok')
