"""Bringt Bilder und Musik aus Quellen/ ins Projekt und baut das Menuebild M_Menue (Schriftzug, Glut, Nebel)."""
import unreal, os
Q = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Quellen')); Z = '/Game/WR/Menue'
AT = unreal.AssetToolsHelpers.get_asset_tools(); EL = unreal.EditorAssetLibrary; ML = unreal.MaterialEditingLibrary

def lade(name, endung):
    t = unreal.AssetImportTask(); t.filename = os.path.join(Q, name + endung); t.destination_path = Z; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = False
    AT.import_asset_tasks([t]); a = unreal.load_asset(f'{Z}/{name}'); print('WRI', name, a); return a

if os.environ.get('WR_NUR', 'laden') == 'laden': # Ladezeichen; WR_NUR=laden bringt nur dieses
    for n in ('T_Ladeschlange', 'T_Ladeschwert'):
        t = lade(n, '.png')
        for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_BC7, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
                         filter=unreal.TextureFilter.TF_TRILINEAR, never_stream=True, address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP).items(): t.set_editor_property(k, v)
        EL.save_loaded_asset(t)
if not os.environ.get('WR_NUR'):
    for n in ('T_Schriftzug', 'T_BronStudios', 'T_TitanGames'):
        t = lade(n, '.png')
        for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI,
                         mip_gen_settings=unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS, never_stream=True, address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP).items(): t.set_editor_property(k, v)
        EL.save_loaded_asset(t)
    s = lade('S_Menuemusik', '.wav'); s.set_editor_property('looping', False); s.set_editor_property('compression_quality', 80); EL.save_loaded_asset(s); print('WRI Dauer', s.get_editor_property('duration'))

HLSL = r'''
struct FNebel {
  float h(float2 p){ uint2 q=uint2(int2(floor(p))); uint k=q.x*1597334677u^q.y*3812015801u; k=(k^(k>>15))*2246822519u; k^=k>>13; return float(k&0xffffffu)/16777215.; }  // ganzzahlig, sonst reissen Kanten in den Nebel
  float n(float2 p){ float2 i=floor(p),f=p-i; f=f*f*f*(f*(f*6-15)+10); return lerp(lerp(h(i),h(i+float2(1,0)),f.x),lerp(h(i+float2(0,1)),h(i+1),f.x),f.y); }
  float f(float2 p){ float s=0,a=.5; [unroll] for(int k=0;k<5;k++){ s+=a*n(p); p=mul(float2x2(1.62,1.18,-1.18,1.62),p)+17.3; a*=.5; } return s/.97; }
  // Schwaden: verwirbeltes Rauschen, das mit Tempo r zur Seite zieht
  float w(float2 p,float r,float t){ p.x-=r*t; float2 v=float2(f(p*1.3+float2(0,t*.05)),f(p*1.3+float2(5.2,-t*.04)))-.5; return f(p+v*1.5+float2(0,t*.035)); }
} N;
// Schriftzug wie im Bild, mittig, passend zu jedem Seitenverhaeltnis
float a=Seite/1.77778; float2 q=(UV-.5)*(a>1?float2(a,1):float2(1,1/a))+.5;
float3 c=Texture2DSampleLevel(Tex,TexSampler,saturate(q),0).rgb;
// Die Schweissnaehte glimmen langsam auf und ab
float g=saturate((c.r-c.b*1.6)*4)*smoothstep(.56,.50,q.y);
c*=1+g*(.75*(N.n(float2(q.x*7,T*.55))-.5)+.30*(N.n(float2(q.x*23,T*2.1))-.5));
c*=Hell*lerp(1,.16,Dunkel);
// Nebel: zieht von beiden Seiten herein, endet knapp unter RING (y=.716) und loest sich nach oben und zur Mitte hin auf
float x=(UV.x-.5)*Seite, rand=1-abs(UV.x-.5)*2; float2 p=float2(x*2.3,q.y*5.2);
float d=lerp(N.w(p,.085,T),N.w(p+31.7,-.07,T),smoothstep(-.45,.45,x));
float kante=.722+.035*N.n(float2(x*1.7+T*.05,T*.07));
float hoch=smoothstep(kante,1.0,q.y), e=lerp(.62,.11,pow(hoch,.7));  // oben bleiben nur einzelne Schwaden stehen
float da=smoothstep(0,.55,Rein*1.55-rand);
float nebel=smoothstep(e,e+.42,d)*smoothstep(.722,.80,q.y)*lerp(.55,1,hoch)*da*lerp(1,.72,smoothstep(.2,1,rand))*lerp(1,.55,Dunkel);
c=lerp(c,lerp(float3(.050,.062,.082),float3(.215,.250,.300),smoothstep(.28,.80,d)),nebel*.50);
// feines Korn gegen Farbstufen in den dunklen Verlaeufen
c+=(N.h(UV*float2(1913,1087)+frac(T)*61)-.5)*2.2*pow(max(c,.0002),.545)/255;
return max(c,0);
'''
p = f'{Z}/M_Menue'
m = unreal.load_asset(p) if EL.does_asset_exist(p) else None
alt = ML.get_material_property_input_node(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR) if m else None
if os.environ.get('WR_NUR') == 'laden': pass
elif alt:  # nur den Text tauschen: Unreal darf die Knoten nicht loeschen, solange der Spielmodus das Material haelt. Bei neuen Eingaengen M_Menue.uasset vorher loeschen
    alt.set_editor_property('code', HLSL); ML.recompile_material(m); EL.save_loaded_asset(m); print('WRI M_Menue erneuert')
else:
    m = AT.create_asset('M_Menue', Z, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_UI); m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
    y = [0]
    def e(k, **w):
        n = ML.create_material_expression(m, getattr(unreal, 'MaterialExpression' + k), -700, y[0]); y[0] += 160
        for a, b in w.items(): n.set_editor_property(a, b)
        return n
    ein = dict(UV=e('TextureCoordinate'), T=e('Time'), Tex=e('TextureObjectParameter', parameter_name='Schriftzug', texture=unreal.load_asset(f'{Z}/T_Schriftzug')),
               Seite=e('ScalarParameter', parameter_name='Seitenverhaeltnis', default_value=16 / 9), Hell=e('ScalarParameter', parameter_name='Hell', default_value=1),
               Rein=e('ScalarParameter', parameter_name='Rein', default_value=1), Dunkel=e('ScalarParameter', parameter_name='Dunkel', default_value=0))
    cu = ML.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0); cu.set_editor_property('code', HLSL); cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    L = []
    for k in ein: i = unreal.CustomInput(); i.set_editor_property('input_name', k); L.append(i)
    cu.set_editor_property('inputs', L)
    for k, n in ein.items():
        if not ML.connect_material_expressions(n, '', cu, k): print('WRI FEHLER nicht verbunden', k)
    if not ML.connect_material_property(cu, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR): print('WRI FEHLER Ausgang')
    ML.recompile_material(m); EL.save_loaded_asset(m); print('WRI M_Menue fertig')
