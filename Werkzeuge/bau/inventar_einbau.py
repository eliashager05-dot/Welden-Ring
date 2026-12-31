"""Bringt die Bilder des Inventars nach Unreal: D:/WeldenRing_Cache/bau/inventar/T_Inv_*.png -> /Game/WR/Welt/Inventar. WR_NUR=Name,Name fuer einzelne."""
import unreal, os, glob
Z = '/Game/WR/Welt/Inventar'; AT = unreal.AssetToolsHelpers.get_asset_tools(); NUR = [x for x in os.environ.get('WR_NUR', '').split(',') if x]; n = 0
for f in sorted(glob.glob('D:/WeldenRing_Cache/bau/inventar/T_Inv_*.png')):
    name = os.path.basename(f)[:-4]
    if NUR and name not in NUR: continue
    t = unreal.AssetImportTask(); t.filename = f; t.destination_path = Z; t.destination_name = name; t.automated = True; t.replace_existing = True; t.save = False
    AT.import_asset_tasks([t]); b = unreal.load_asset(f'{Z}/{name}')
    if not b: print('WRI FEHLER', name, flush=True); continue
    for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI, never_stream=True, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE, filter=unreal.TextureFilter.TF_TRILINEAR).items(): b.set_editor_property(k, v)
    unreal.EditorAssetLibrary.save_loaded_asset(b); n += 1
print('WRI Bilder fertig', n, flush=True)
