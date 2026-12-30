"""Schreibt Ruhehaltung und Grundanimationen der Figur als JSON und das Koerpernetz als FBX nach D:/WeldenRing_Cache/bau."""
import unreal, json, os
Z='D:/WeldenRing_Cache/bau/'; A='/Game/Characters/Mannequins/'
X=unreal.AnimPoseExtensions; L=unreal.AnimPoseSpaces.LOCAL
def t(x): p,q,s=x.translation,x.rotation,x.scale3d; return [p.x,p.y,p.z,q.x,q.y,q.z,q.w]
me=unreal.load_asset(A+'Meshes/SKM_Manny_Simple'); sk=me.skeleton
ref=X.get_reference_pose(sk); namen=[str(n) for n in X.get_bone_names(ref)]
opt=unreal.AnimPoseEvaluationOptions()
def haltung(pose): return [t(X.get_bone_pose(pose,n,L)) for n in namen]
aus=dict(namen=namen,ref=[t(X.get_ref_bone_pose(ref,n,L)) for n in namen],refwelt=[t(X.get_ref_bone_pose(ref,n,unreal.AnimPoseSpaces.WORLD)) for n in namen],anims={})
for p in unreal.EditorAssetLibrary.list_assets(A+'Anims',True):
    a=unreal.load_asset(p)
    if not isinstance(a,unreal.AnimSequence): continue
    n=a.get_name(); d=a.get_play_length(); f=max(2,int(round(d*30))+1)
    aus['anims'][n]=dict(dauer=d,pfad=p,bilder=[haltung(X.get_anim_pose_at_time(a,min(d,i*d/(f-1)),opt)) for i in range(f)])
    print('WRI',n,round(d,2),'rm',a.get_editor_property('enable_root_motion'),'add',a.get_editor_property('additive_anim_type'))
json.dump(aus,open(Z+'skelett.json','w'))
e=unreal.AssetExportTask(); e.object=me; e.filename=Z+'manny.fbx'; e.automated=True; e.prompt=False; e.replace_identical=True; e.exporter=unreal.SkeletalMeshExporterFBX(); e.options=unreal.FbxExportOption()
print('WRI export',unreal.Exporter.run_asset_export_task(e),len(namen))
