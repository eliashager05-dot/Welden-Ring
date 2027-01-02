"""Bringt Netze, Bilder, Materialien und Bewegungen nach Unreal. Umgebung WR_TEIL: bilder,material,hub,mauer,netze,drache,anim,ton (hub, mauer, drache und flasche nur auf Wunsch)"""
import fnmatch, unreal, os, json, glob, time
B = 'D:/WeldenRing_Cache/bau/'; W = '/Game/WR/Welt'; AT = unreal.AssetToolsHelpers.get_asset_tools(); EL = unreal.EditorAssetLibrary; ML = unreal.MaterialEditingLibrary
TEIL = os.environ.get('WR_TEIL', 'bilder,material,netze,anim,ton').split(','); NUR = [x for x in os.environ.get('WR_NUR', '').split(',') if x]; T0 = time.time()
def sage(*a): print('WRI', int(time.time() - T0), *a, flush=True)
def lade(datei, ziel, name, opt=None, fab=None):
    t = unreal.AssetImportTask(); t.filename = datei; t.destination_path = ziel; t.destination_name = name; t.automated = True; t.replace_existing = True; t.save = False
    if opt: t.options = opt
    if fab: t.factory = fab
    AT.import_asset_tasks([t]); return unreal.load_asset(f'{ziel}/{name}')
unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
TC = unreal.TextureCompressionSettings
if 'bilder' in TEIL:
    for f in sorted(glob.glob(B + 'tex/*.png')):
        n = os.path.basename(f)[:-4]
        if NUR and not any(fnmatch.fnmatchcase(n, x) for x in NUR): continue
        t = lade(f, W + '/Bilder', n)
        if not t: sage('FEHLER', n); continue
        if '_Sym_' in n: w = dict(srgb=True, compression_settings=TC.TC_EDITOR_ICON, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI, never_stream=True)
        elif n.endswith('_N'): w = dict(srgb=False, compression_settings=TC.TC_NORMALMAP, lod_group=unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
        elif n.endswith('_M'): w = dict(srgb=False, compression_settings=TC.TC_MASKS)
        else: w = dict(srgb=True, compression_settings=TC.TC_DEFAULT if 'Glas' not in n and 'Rose' not in n else TC.TC_BC7)
        for k, v in w.items(): t.set_editor_property(k, v)
        EL.save_loaded_asset(t)
    sage('Bilder fertig')
tex = lambda n: unreal.load_asset(n if n[0] == '/' else f'{W}/Bilder/{n}')
MP = unreal.MaterialProperty; CO = unreal.CustomMaterialOutputType; ST = unreal.MaterialSamplerType
class Mat:
    """Baut ein Material um einen Shader-Text herum"""
    def __init__(s, name, **eig):
        p = f'{W}/Mat/{name}'
        if EL.does_asset_exist(p): s.m = unreal.load_asset(p); ML.delete_all_material_expressions(s.m)
        else: s.m = AT.create_asset(name, W + '/Mat', unreal.Material, unreal.MaterialFactoryNew())
        s.n = name; s.y = 0
        for k, v in eig.items(): s.m.set_editor_property(k, v)
    def e(s, k, **w):
        n = ML.create_material_expression(s.m, getattr(unreal, 'MaterialExpression' + k), -900, s.y); s.y += 140
        for a, b in w.items(): n.set_editor_property(a, b)
        return n
    def z(s, name, v): return s.e('ScalarParameter', parameter_name=name, default_value=v)
    def f(s, name, *v): return (s.e('VectorParameter', parameter_name=name, default_value=unreal.LinearColor(*v)), 'RGBA' if len(v) > 9 else '')
    def t(s, name, bild, art, uv=None):
        n = s.e('TextureSampleParameter2D', parameter_name=name, texture=tex(bild), sampler_type=art, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        if uv: s.v(uv, n, 'UVs')
        return n
    def v(s, a, b, ein):
        a, aus = a if isinstance(a, tuple) else (a, '')
        if not ML.connect_material_expressions(a, aus, b, ein): sage('FEHLER Verbindung', s.n, ein)
    def hlsl(s, code, ein, aus='float', mehr=(), rechne=-400):
        c = ML.create_material_expression(s.m, unreal.MaterialExpressionCustom, rechne, 0); A = dict(float=CO.CMOT_FLOAT1, float2=CO.CMOT_FLOAT2, float3=CO.CMOT_FLOAT3, float4=CO.CMOT_FLOAT4); c.set_editor_property('code', code); c.set_editor_property('output_type', A[aus]); L = []
        for k in ein: i = unreal.CustomInput(); i.set_editor_property('input_name', k); L.append(i)
        c.set_editor_property('inputs', L); M = []
        for k, t in mehr: o = unreal.CustomOutput(); o.set_editor_property('output_name', k); o.set_editor_property('output_type', A[t]); M.append(o)
        c.set_editor_property('additional_outputs', M)
        for k, n in ein.items(): s.v(n, c, k)
        return c
    def an(s, a, p):
        a, aus = a if isinstance(a, tuple) else (a, '')
        if not ML.connect_material_property(a, aus, getattr(MP, 'MP_' + p)): sage('FEHLER Ausgang', s.n, p)
    def fertig(s, *nutz):
        for u in nutz: ML.set_material_usage(s.m, getattr(unreal.MaterialUsage, 'MATUSAGE_' + u))
        ML.recompile_material(s.m); EL.save_loaded_asset(s.m); sage('Material', s.n); return s.m
def abl(name, mutter, bilder=None, **w):
    p = f'{W}/Mat/{name}'; m = unreal.load_asset(p) if EL.does_asset_exist(p) else AT.create_asset(name, W + '/Mat', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); ML.set_material_instance_parent(m, unreal.load_asset(f'{W}/Mat/{mutter}')); ML.clear_all_material_instance_parameters(m)
    for k, v in (bilder or {}).items(): ML.set_material_instance_texture_parameter_value(m, k, tex(v))
    for k, v in w.items():
        if isinstance(v, tuple): ML.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v))
        else: ML.set_material_instance_scalar_parameter_value(m, k, v)
    ML.update_material_instance(m); EL.save_loaded_asset(m)
RAUSCH = '''struct FR { float h(float2 p){ uint2 q=uint2(int2(floor(p))); uint k=q.x*1597334677u^q.y*3812015801u; k=(k^(k>>15))*2246822519u; k^=k>>13; return float(k&0xffffffu)/16777215.; }
 float n(float2 p){ float2 i=floor(p),f=p-i; f=f*f*(3-2*f); return lerp(lerp(h(i),h(i+float2(1,0)),f.x),lerp(h(i+float2(0,1)),h(i+1),f.x),f.y); }
 float f(float2 p,int o){ float s=0,a=.5,g=0; [loop] for(int k=0;k<o;k++){ s+=a*n(p); g+=a; p=mul(float2x2(1.62,1.18,-1.18,1.62),p)+17.3; a*=.5; } return s/g; } } R;
'''
NM = [x for x in os.environ.get('WR_MAT', '').split(',') if x]
if 'material' in TEIL:
    OF = '''float3 B=D*Ton.rgb*2; float tief=1-saturate(VC.r); float v=lerp(1,.80+.40*VC.b,Streu);
B*=v*lerp(1,.35,tief*Ritze); float gr=lerp(1,lerp(.62,1.18,G.b)*lerp(.85,1.1,G.r),Gross); B*=gr;
float kt=saturate(VC.g*Kante*(.6+.8*G.g)); B=lerp(B,KFarbe.rgb,kt*.8);
Rau=saturate(M.g*RauMal+(1-gr)*.12-kt*.15); Met=saturate(lerp(M.b*MetMal,1,kt*KMet)); Ao=M.r*lerp(1,.55,tief);
float3 Nn=N; Nn.xy*=NMal; float w=0;
if(Nass>0){ w=smoothstep(.62-.25*Nass,.70-.10*Nass,G.b+(.5-M.r)*.35+(G.g-.5)*.08)*smoothstep(.9,.97,PN.z); float feucht=smoothstep(.35,.7,G.b+(1-M.r)*.3); B*=lerp(1,.62,max(w,feucht*.7)); Rau=lerp(lerp(Rau,Rau*.62,feucht),.045,w); Nn.xy*=1-w*.94; Met*=1-w; }
Nor=normalize(Nn); float gl=.55+.45*sin(T*2.1+G.r*9+VC.b*6); Emi=GFarbe.rgb*Glut*(.45+.9*G.g*gl); return B;'''
    m = Mat('M_Flaeche'); uv0 = m.e('TextureCoordinate'); K = m.z('Kacheln', 1); uv = m.e('Multiply'); m.v(uv0, uv, 'A'); m.v(K, uv, 'B'); wp = m.e('WorldPosition'); pn = m.e('PixelNormalWS') if False else m.e('VertexNormalWS')
    gz = m.z('Grosskachel', .0011); tri = m.hlsl('float3 n=abs(PN); float2 p=n.z>max(n.x,n.y)?P.xy:(n.x>n.y?P.yz:P.xz); return Fest>0?UV*.37:p*S;', dict(P=wp, PN=pn, S=gz, UV=uv0, Fest=m.z('Bewegt', 0)), 'float2', rechne=-650)
    SC, SN, SM = ST.SAMPLERTYPE_COLOR, ST.SAMPLERTYPE_NORMAL, ST.SAMPLERTYPE_MASKS; d = m.t('Farbe', 'T_Stein_D', SC, uv); n = m.t('Normale', 'T_Stein_N', SN, uv); mm = m.t('Maske', 'T_Stein_M', SM, uv); g = m.t('Rauschen', 'T_Rausch_M', SM, tri); vc = m.e('VertexColor')
    c = m.hlsl(OF, dict(D=(d, 'RGB'), N=(n, 'RGB'), M=(mm, 'RGB'), G=(g, 'RGB'), VC=(vc, ''), PN=pn, T=m.e('Time'), Ton=m.f('Ton', .5, .5, .5, 1), KFarbe=m.f('Kantenfarbe', .5, .48, .44, 1), GFarbe=m.f('Glutfarbe', 1, .22, .03, 1), Streu=m.z('Streuung', 1), Ritze=m.z('Ritze', 1), Gross=m.z('Grossraum', 1), Kante=m.z('Kante', .5), KMet=m.z('Kantenmetall', 0), RauMal=m.z('Rauheit', 1), MetMal=m.z('Metall', 1), NMal=m.z('Normalkraft', 1), Nass=m.z('Nass', 0), Glut=m.z('Glut', 0)), 'float3', (('Rau', 'float'), ('Met', 'float'), ('Ao', 'float'), ('Nor', 'float3'), ('Emi', 'float3')))
    m.an((c, 'return'), 'BASE_COLOR'); m.an((c, 'Rau'), 'ROUGHNESS'); m.an((c, 'Met'), 'METALLIC'); m.an((c, 'Ao'), 'AMBIENT_OCCLUSION'); m.an((c, 'Nor'), 'NORMAL'); m.an((c, 'Emi'), 'EMISSIVE_COLOR'); m.fertig('NANITE', 'INSTANCED_STATIC_MESHES', 'SKELETAL_MESH')
    S3 = lambda n: dict(Farbe=f'T_{n}_D', Normale=f'T_{n}_N', Maske=f'T_{n}_M'); F = 'M_Flaeche'; bew = dict(Bewegt=1, Streuung=.4, Grossraum=.6)
    abl('MI_Stein', F, S3('Stein')); abl('MI_Boden', F, S3('Stein'), Nass=.75, Ton=(.42, .42, .44, 1)); abl('MI_Prunk', F, S3('Stein'), Ton=(.36, .35, .36, 1), Kante=.9)
    abl('MI_Metall', F, S3('Metall'), Ton=(.22, .21, .21, 1), Rauheit=1.15, Kantenmetall=1); abl('MI_Gold', F, S3('Metall'), Ton=(.62, .42, .17, 1), Kantenfarbe=(.85, .62, .28, 1), Kantenmetall=1, Kante=.8)
    abl('MI_Glut', F, S3('Stein'), Ton=(.12, .08, .07, 1), Glut=.7); abl('MI_Asche', F, S3('Stein'), Ton=(.12, .10, .09, 1), Glut=5.)
    abl('MI_Wachs', F, S3('Stoff'), Ton=(1.6, 1.35, .95, 1), Normalkraft=.15, Rauheit=.55, Glut=.05, Glutfarbe=(1, .55, .2, 1)); abl('MI_Knochen', F, S3('Stein'), Ton=(.95, .84, .62, 1), Normalkraft=.5, Kacheln=2.); abl('MI_Holz', F, S3('Leder'), Ton=(.45, .40, .36, 1), Rauheit=1.2); abl('MI_Erde', F, S3('Boden'), Kacheln=.4)
    for p, ton, gold in (('R', (.50, .52, .56, 1), (.72, .52, .24, 1)), ('K', (.085, .08, .085, 1), (.55, .36, .13, 1))):
        abl(f'MI_{p}_Metall', F, S3('Metall'), Ton=ton, Kantenfarbe=(.62, .63, .66, 1) if p == 'R' else (.30, .27, .25, 1), Kantenmetall=1, Kante=.7, Rauheit=1.0 if p == 'R' else .85, **bew); abl(f'MI_{p}_Gold', F, S3('Metall'), Ton=gold, Kantenfarbe=(.9, .68, .32, 1), Kantenmetall=1, Kante=.8, **bew)
        abl(f'MI_{p}_Leder', F, S3('Leder'), Ton=(.45, .42, .40, 1), **bew); abl(f'MI_{p}_Kette', F, S3('Kette'), Ton=(.45, .45, .48, 1) if p == 'R' else (.16, .15, .15, 1), Kacheln=1., **bew); abl(f'MI_{p}_Koerper', F, S3('Kette'), Ton=(.36, .36, .39, 1) if p == 'R' else (.13, .12, .12, 1), Kacheln=9., Ritze=0., Kante=0., Bewegt=1., Streuung=0., Grossraum=.5)
        abl(f'MI_{p}_Stoff', F, S3('Stoff'), Ton=(.55, .06, .05, 1) if p == 'R' else (.05, .045, .05, 1), **bew)
    abl('MI_K_Glut', F, S3('Metall'), Ton=(.10, .06, .05, 1), Glut=6., **bew); abl('MI_K_Klinge', F, S3('Metall'), Ton=(.16, .15, .16, 1), Kantenfarbe=(.5, .48, .46, 1), Kantenmetall=1, Kante=.9, **bew); abl('MI_R_Klinge', F, S3('Metall'), Ton=(.62, .64, .70, 1), Kantenfarbe=(.8, .82, .86, 1), Kantenmetall=1, Kante=1., Rauheit=.62, **bew)
    BU, BA, BT, BM, BP = (getattr(unreal.BlendMode, 'BLEND_' + x) for x in ('OPAQUE', 'ADDITIVE', 'TRANSLUCENT', 'MASKED', 'ALPHA_COMPOSITE')); UN = unreal.MaterialShadingModel.MSM_UNLIT
    # Stoff: Banner (UV 0..1), Umhang, Gras, Spinnweben
    m = Mat('M_Stoffbahn', two_sided=True, blend_mode=BM); uv = m.e('TextureCoordinate'); wp = m.e('WorldPosition'); vc = m.e('VertexColor'); T = m.e('Time'); K = m.z('Kacheln', 2); u2 = m.e('Multiply'); m.v(uv, u2, 'A'); m.v(K, u2, 'B'); d = m.t('Farbe', 'T_Stoff_D', SC, u2); n = m.t('Normale', 'T_Stoff_N', SN, u2)
    c = m.hlsl(RAUSCH + '''float2 q=UV; float3 B=D*Ton.rgb*2; float g=R.f(q*float2(6,9)+3,4); B*=lerp(.45,1.15,g);
if(Wappen>0){ float2 p=(q-float2(.5,.36))*float2(1.5,4.2); float r=length(p),a=atan2(p.y,p.x); float ri=smoothstep(.055,.045,abs(r-.42))*(1-smoothstep(.20,.16,abs(a-1.2))); float sw=smoothstep(.035,.025,abs(p.x))*step(abs(p.y+.02),.72)+smoothstep(.16,.15,abs(p.x))*step(abs(p.y+.38),.03); float rand=smoothstep(.060,.052,abs(abs(q.x-.5)-.43)*1.5); float z=saturate(ri+sw+rand*.8)*smoothstep(.25,.5,R.f(q*float2(17,40),3)); B=lerp(B,Gold.rgb*(.5+D.r),z); }
float loch=1; if(Risse>0){ float k=saturate((q.y-(1-Risse))/Risse); loch=step(k*1.05,R.f(q*float2(9,3.2)+7,4)+.28)*step(k*.92,R.n(float2(q.x*23,3))*.35+.62); } Deck=loch; Rau=.93; return B;''', dict(UV=uv, D=(d, 'RGB'), Ton=m.f('Ton', .30, .03, .03, 1), Gold=m.f('Goldfarbe', .42, .27, .09, 1), Wappen=m.z('Wappen', 0), Risse=m.z('Risse', 0)), 'float3', (('Deck', 'float'), ('Rau', 'float')))
    m.an((c, 'return'), 'BASE_COLOR'); m.an((c, 'Deck'), 'OPACITY_MASK'); m.an((c, 'Rau'), 'ROUGHNESS'); m.an((n, 'RGB'), 'NORMAL')
    we = m.hlsl('float s=T*1.3+P.x*.004+P.y*.003; return float3(sin(s)+.4*sin(s*2.3+P.z*.01),cos(s*.83)+.4*sin(s*1.9+P.z*.012),0)*Wind*VC.g*VC.g;', dict(P=(wp, ''), T=T, VC=(vc, ''), Wind=m.z('Wind', 0)), 'float3'); m.an(we, 'WORLD_POSITION_OFFSET'); m.fertig('INSTANCED_STATIC_MESHES', 'NANITE', 'SKELETAL_MESH')
    abl('MI_Banner', 'M_Stoffbahn', None, Wappen=1., Wind=7.); abl('MI_Banner_Schwarz', 'M_Stoffbahn', None, Ton=(.05, .05, .06, 1), Wappen=1., Wind=7.); abl('MI_Umhang_R', 'M_Stoffbahn', None, Ton=(.34, .025, .025, 1), Risse=.42, Kacheln=3.); abl('MI_Umhang_K', 'M_Stoffbahn', None, Ton=(.04, .035, .04, 1), Risse=.55, Kacheln=3.); abl('MI_Web', 'M_Stoffbahn', None, Ton=(1.2, 1.2, 1.25, 1))
    m = Mat('M_Gras', two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE); vc = m.e('VertexColor'); wp = m.e('WorldPosition'); c = m.hlsl('float3 a=lerp(float3(.09,.06,.02),float3(.55,.33,.09),VC.r); a*=.6+.8*VC.b; Sub=a*.7; return a;', dict(VC=(vc, '')), 'float3', (('Sub', 'float3'),)); m.an((c, 'return'), 'BASE_COLOR'); m.an((c, 'Sub'), 'SUBSURFACE_COLOR'); m.an(m.z('Rauheit', .8), 'ROUGHNESS'); m.an(m.hlsl('float s=T*1.6+P.x*.006+P.y*.004; return float3(6+5*sin(s)+2*sin(s*3.1),3*sin(s*1.3),-1)*VC.r*VC.r;', dict(P=(wp, ''), T=m.e('Time'), VC=(vc, '')), 'float3'), 'WORLD_POSITION_OFFSET'); m.fertig('INSTANCED_STATIC_MESHES', 'NANITE')
    m = Mat('M_Glas', two_sided=True); uv = m.e('TextureCoordinate'); d = m.t('Bild', 'T_Glas_Saal_D', SC, uv); c = m.hlsl('float3 q=D*D; q=lerp(dot(q,float3(.3,.5,.2)).xxx,q,.62); return q*Hell*Farbe.rgb;', dict(D=(d, 'RGB'), Hell=m.z('Hell', 1.), Farbe=m.f('Farbe', 1, 1, 1, 1)), 'float3'); m.an(c, 'EMISSIVE_COLOR'); m.an(m.hlsl('return D*.25;', dict(D=(d, 'RGB')), 'float3'), 'BASE_COLOR'); m.an(m.z('Rauheit', .25), 'ROUGHNESS'); m.fertig('INSTANCED_STATIC_MESHES', 'NANITE'); abl('MI_Glas_Saal', 'M_Glas'); abl('MI_Glas_Gruft', 'M_Glas', dict(Bild='T_Glas_Gruft_D'), Hell=1.6); abl('MI_Glas_Rose', 'M_Glas', dict(Bild='T_Rose_D'), Hell=1.)
    # Flammen: Karten drehen sich im Shader zur Kamera
    def inst(m): a = m.e('Constant3Vector', constant=unreal.LinearColor(0, 0, 0, 0)); t = m.e('TransformPosition', transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); m.v(a, t, 'Input') ; return t
    m = Mat('M_Flamme', two_sided=True, blend_mode=BP, shading_model=UN, disable_depth_test=False); uv = m.e('TextureCoordinate'); wp = m.e('WorldPosition'); ip = inst(m); T = m.e('Time'); zz = m.e('PerInstanceRandom')
    m.an(m.hlsl('float3 k=GetTranslatedWorldCameraPosFromView_WR; return 0;' if False else 'float3 v=Kam-P; v.z=0; v=normalize(v+1e-4); float3 r=float3(-v.y,v.x,0); float3 l=W-P; float x=dot(l,float3(1,0,0)),z=l.z; float wz=sin(T*5+Z*40)*.05+sin(T*11.3+Z*17)*.03; return P+r*(x+wz*z)+float3(0,0,z)-W;', dict(Kam=m.e('CameraPositionWS'), P=(ip, ''), W=(wp, ''), T=T, Z=zz), 'float3'), 'WORLD_POSITION_OFFSET')
    c = m.hlsl(RAUSCH + '''float2 p=float2(UV.x*2-1,1-UV.y); float t=T*(1.5+Klein*.4)+Z*57; float s=(R.f(float2(p.x*2.2+Z*9,p.y*2.4-t*1.5),4)-.5); float s2=(R.f(float2(p.x*4.5+Z*31,p.y*4-t*2.4),3)-.5); p.x+=(s*.9+s2*.35)*p.y*(1-Klein*.75); float b=lerp(.50,.05,pow(p.y,lerp(.75,1.1,Klein)))*smoothstep(-.02,.13,p.y)*lerp(1,.9,Klein); float f=saturate(1-abs(p.x)/max(b,.01)); f*=smoothstep(1.0,.55,p.y+s*.5*(1-Klein)); float k=smoothstep(.0,.75,f); float ausd=lerp(smoothstep(.0,.5,f+s*1.1-p.y*.22),k,Klein); float3 col=lerp(Aussen.rgb,Innen.rgb,saturate(k*1.25-p.y*.35)); col=lerp(col,float3(.10,.18,.9)*.6,smoothstep(.16,.02,p.y)*.55); Deck=ausd*Deckung; return col*ausd*Hell*(.85+.3*sin(T*9+Z*50)*sin(T*5.3+Z*20));''', dict(UV=uv, T=T, Z=zz, Klein=m.z('Klein', 0), Aussen=m.f('Aussen', 1, .16, .01, 1), Innen=m.f('Innen', 1, .62, .20, 1), Hell=m.z('Hell', 9), Deckung=m.z('Deckung', .15)), 'float3', (('Deck', 'float'),))
    m.an((c, 'return'), 'EMISSIVE_COLOR'); m.an((c, 'Deck'), 'OPACITY'); m.fertig('INSTANCED_STATIC_MESHES'); abl('MI_Flamme', 'M_Flamme'); abl('MI_Kerze', 'M_Flamme', None, Klein=1., Hell=16.); abl('MI_Flamme_Dunkel', 'M_Flamme', None, Aussen=(.42, .02, .0, 1), Innen=(1, .20, .02, 1), Hell=5., Deckung=.75)
    # Teilchen: Karten vom Programm gedreht; eigene Werte je Teilchen: Farbe 0-2, Deckung 3, Dichte 4, Art 5 (0 Rauch, 1 Funke, 2 Flocke)
    m = Mat('M_Teilchen', two_sided=True, blend_mode=BP, shading_model=UN); uv = m.e('TextureCoordinate'); D_ = [m.e('PerInstanceCustomData', data_index=i, const_default_value=1. if i < 4 else 0.) for i in range(6)]; tf = m.e('DepthFade'); 
    c = m.hlsl(RAUSCH + 'float2 p=UV*2-1; float r=length(p); float a; if(Art<.5){ float n=R.f(UV*2.6+Z*37,4); a=smoothstep(1,.1,r+(n-.5)*.9)*n*1.3; } else if(Art<1.5) a=pow(saturate(1-abs(p.y)),2)*smoothstep(1,.55,abs(p.x)); else a=step(r+R.n(UV*4+Z*19)*.6,.85); a*=A*F; Deck=saturate(a*Dichte); return float3(C0,C1,C2)*a;', dict(UV=uv, C0=D_[0], C1=D_[1], C2=D_[2], A=D_[3], Dichte=D_[4], Art=D_[5], Z=m.e('PerInstanceRandom'), F=tf), 'float3', (('Deck', 'float'),)); m.an((c, 'return'), 'EMISSIVE_COLOR'); m.an((c, 'Deck'), 'OPACITY'); m.fertig('INSTANCED_STATIC_MESHES')
    # Nebelwand
    m = Mat('M_Nebelwand', two_sided=True, blend_mode=BP, shading_model=UN); uv = m.e('TextureCoordinate'); c = m.hlsl(RAUSCH + '''float2 p=(UV-.5)*float2(5,8.1); float t=T*.22; float2 h=p-float2(HandX,HandY); float d=length(h); float w=Stoss*exp(-d*1.1); p+=normalize(h+1e-3)*w*.55*sin(d*7-T*9); float2 q=float2(p.x*.55,p.y*.32+t); float2 v=float2(R.f(q*1.4+float2(0,t),4),R.f(q*1.4+float2(5.2,-t*.7),4))-.5; float a=R.f(q+v*2.2,5); float b=R.f(q*2.6+v*3.1+float2(9,-t*2.2),4); float s=smoothstep(.30,.74,a*.68+b*.42); float fa=pow(saturate(1-abs(a-.5)*6.5),3); float3 c=lerp(float3(.20,.23,.30),float3(.92,.90,.84),s); c+=float3(1.,.66,.24)*fa*(.5+b)*1.2; c+=float3(1,.70,.30)*w*1.6; float rand=smoothstep(0,.5,min(UV.x,1-UV.x)*5+(b-.5)*.6)*smoothstep(0,.6,(1-UV.y)*8+(a-.4)); float loch=smoothstep(Auf*4.2-.6,Auf*4.2+.5,d+(b-.5)*1.4+.01); loch=lerp(1,loch,step(.001,Auf)); float al=saturate(.62+.5*s)*max(rand,.55)*loch*Da; Deck=al*.96; return c*al*Hell;''', dict(UV=uv, T=m.e('Time'), HandX=m.z('HandX', 0), HandY=m.z('HandY', 2.6), Stoss=m.z('Stoss', 0), Auf=m.z('Auf', 0), Da=m.z('Da', 1), Hell=m.z('Hell', 1.1)), 'float3', (('Deck', 'float'),)); m.an((c, 'return'), 'EMISSIVE_COLOR'); m.an((c, 'Deck'), 'OPACITY'); m.fertig('INSTANCED_STATIC_MESHES')
    # Klingenspur
    m = Mat('M_Spur', two_sided=True, blend_mode=BP, shading_model=UN); uv = m.e('TextureCoordinate'); vc = m.e('VertexColor'); c = m.hlsl(RAUSCH + 'float a=VC*pow(saturate(UV.y),1.6)*(.35+.9*R.f(float2(UV.x*7,UV.y*3)+T*.7,3)); a*=smoothstep(1.,.86,UV.y)*.6+.4; Deck=a*Dichte; return Farbe.rgb*a;', dict(UV=uv, VC=(vc, 'A'), T=m.e('Time'), Farbe=m.f('Farbe', .55, .62, .75, 1), Dichte=m.z('Dichte', .1)), 'float3', (('Deck', 'float'),)); m.an((c, 'return'), 'EMISSIVE_COLOR'); m.an((c, 'Deck'), 'OPACITY'); m.fertig()
    # Gefahrenzone am Boden: Fuell 0..1 Vorwarnung, Blitz = Ausbruch
    m = Mat('M_Zone', two_sided=True, blend_mode=BP, shading_model=UN, disable_depth_test=False); uv = m.e('TextureCoordinate'); c = m.hlsl(RAUSCH + '''float2 p=UV*2-1; float r=length(p),a=atan2(p.y,p.x); float n=R.f(p*6+T*.4,4); float ra=smoothstep(.035,.0,abs(r-.96+(n-.5)*.03)); float fu=smoothstep(.02,.0,abs(r-Fuell*.96))*.9; float ri=pow(saturate(1-abs(R.f(p*5+3,4)-.5)*9),3); float in_=step(r,.96)*(.10+.45*ri*Fuell+.12*smoothstep(Fuell,Fuell-.25,r)); float al=(ra+fu+in_)*Da; float bl=smoothstep(1,.0,r)*Blitz; Deck=saturate(al*.35); return Farbe.rgb*(al*2.4+bl*8);''', dict(UV=uv, T=m.e('Time'), Fuell=m.z('Fuell', 0), Da=m.z('Da', 1), Blitz=m.z('Blitz', 0), Farbe=m.f('Farbe', 1, .17, .02, 1)), 'float3', (('Deck', 'float'),)); m.an((c, 'return'), 'EMISSIVE_COLOR'); m.an((c, 'Deck'), 'OPACITY'); m.fertig('INSTANCED_STATIC_MESHES')
    # Druckwelle / Flammenwelle: Zylinder- oder Wandflaeche mit UV
    m = Mat('M_Welle', two_sided=True, blend_mode=BP, shading_model=UN); uv = m.e('TextureCoordinate'); c = m.hlsl(RAUSCH + 'float h=1-UV.y; float2 q=float2(UV.x*Kach,h*1.6-T*2.3); float n=R.f(q+R.f(q*2+T,3)*.8,5); float a=smoothstep(h*1.05-.12,h*1.05+.32,n*1.05)*smoothstep(0,.04,h)*Da; a*=smoothstep(0,.06,UV.x)*smoothstep(1,.94,UV.x)*(1-Ring)+Ring; float3 c=lerp(Farbe.rgb,float3(1,.72,.30),saturate(n*1.7-h*1.6)); Deck=a*.45; return c*a*Hell;', dict(UV=uv, T=m.e('Time'), Kach=m.z('Kacheln', 6), Da=m.z('Da', 1), Ring=m.z('Ring', 0), Hell=m.z('Hell', 7), Farbe=m.f('Farbe', 1, .13, .01, 1)), 'float3', (('Deck', 'float'),)); m.an((c, 'return'), 'EMISSIVE_COLOR'); m.an((c, 'Deck'), 'OPACITY'); m.fertig('INSTANCED_STATIC_MESHES')
    # Himmel: Nacht mit Mond, am Ende goldener Morgen
    m = Mat('M_Himmel', two_sided=True, shading_model=UN, is_sky=True); wp = m.e('WorldPosition'); k = m.e('CameraPositionWS'); c = m.hlsl(RAUSCH + '''float3 d=normalize(P-K); float h=saturate(d.z); float2 q=d.xy/(d.z+.18); float w=R.f(q*1.3+float2(T*.006,0),6); float w2=R.f(q*3.1+w*2-T*.01,5); float wo=smoothstep(.42,.75,w*.7+w2*.35); float3 M=normalize(Mond.xyz); float c=dot(d,M); float mo=smoothstep(.99930,.99945,c); float2 mq=(d-M*c).xy*90; float mf=.65+.5*R.f(mq+4,4); float hof=pow(saturate(c),420)*.35+pow(saturate(c),30)*.07;
float3 n=lerp(float3(.020,.030,.055),float3(.004,.007,.018),pow(h,.6)); float st=pow(R.h(floor(d.xy/(abs(d.z)+.4)*260)),420)*1.4*(1-wo)*step(.05,d.z); n+=st; n+=float3(.62,.74,1)*(mo*mf*9*(1-wo*.85)+hof*(.5+w)); n=lerp(n,float3(.028,.038,.060)+float3(.30,.38,.52)*hof*1.4,wo*.8);
float3 S=normalize(Sonne.xyz); float s=saturate(dot(d,S)); float3 t=lerp(float3(.95,.50,.17),float3(.20,.22,.27),pow(h,.42)); t+=float3(1,.55,.18)*(pow(s,8)*.9+pow(s,220)*6); t=lerp(t,lerp(float3(.34,.24,.18),float3(1.05,.66,.32),pow(s,2)),wo*.75); return lerp(n,t*1.1,Tag)*Hell;''', dict(P=(wp, ''), K=k, T=m.e('Time'), Mond=m.f('Mond', .5, -.6, .55, 0), Sonne=m.f('Sonne', 1, .1, .12, 0), Tag=m.z('Tag', 0), Hell=m.z('Hell', 1)), 'float3'); m.an(c, 'EMISSIVE_COLOR'); m.fertig()
    for nm, code in (('M_Blut', 'float2 p=UV*2-1; float n=R.f(UV*5+Z*31,5); float a=smoothstep(.75,.35,length(p)+(n-.5)*1.5); a*=.92; Deck=a; Rau=lerp(.55,.16,smoothstep(.4,.8,n)); return float3(.060,.004,.003)*(.6+n);'), ('M_Brand', 'float2 p=UV*2-1; float n=R.f(UV*6+Z*31,5); float a=smoothstep(1.,.25,length(p)+(n-.5)*.9); Deck=a*.85; Rau=.95; return float3(.010,.009,.008);')):
        m = Mat(nm, material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=BT); c = m.hlsl(RAUSCH + code, dict(UV=m.e('TextureCoordinate'), Z=m.z('Zufall', 0)), 'float3', (('Deck', 'float'), ('Rau', 'float'))); m.an((c, 'return'), 'BASE_COLOR'); m.an((c, 'Deck'), 'OPACITY'); m.an((c, 'Rau'), 'ROUGHNESS'); m.fertig()
    sage('Materialien fertig')
SLOT = dict(Stein='MI_Stein', Metall='MI_Metall', Gold='MI_Gold', Glut='MI_Glut', Wachs='MI_Wachs', Knochen='MI_Knochen', Stoff='MI_Banner', Holz='MI_Holz', Leder='MI_R_Leder', Kette='MI_R_Kette')
SONDER = {'Glas_Saal': 'MI_Glas_Saal', 'Glas_Gruft': 'MI_Glas_Gruft', 'Glas_Rose': 'MI_Glas_Rose', 'Nebelwand': 'M_Nebelwand', 'Gelaende': 'MI_Erde', 'Grasbueschel': 'M_Gras', 'Spinnweb': 'MI_Web'}
if 'hub' in TEIL: # Ringhort und Vorderhof; einzeln, damit die uebrigen Materialien unberuehrt bleiben
    S3 = lambda n: dict(Farbe=f'T_{n}_D', Normale=f'T_{n}_N', Maske=f'T_{n}_M'); F = 'M_Flaeche'; bew = dict(Bewegt=1, Streuung=.5, Grossraum=.7)
    abl('MI_Hub', F, S3('Stein'), Ton=(.27, .28, .29, 1), Kante=.8, Kantenfarbe=(.36, .36, .34, 1)); abl('MI_HubBoden', F, S3('Stein'), Ton=(.24, .25, .27, 1), Nass=.95, Kante=.6); abl('MI_HubGold', F, S3('Metall'), Ton=(.50, .32, .11, 1), Kantenfarbe=(.95, .66, .26, 1), Kantenmetall=1, Kante=1., Rauheit=.9); abl('MI_HubGlut', F, S3('Stein'), Ton=(.12, .08, .07, 1), Glut=7., Glutfarbe=(1, .36, .06, 1)); abl('MI_Pfeiler', F, S3('Stein'), Ton=(.055, .055, .06, 1), Kante=.9, Kantenfarbe=(.22, .21, .2, 1), Rauheit=.75)
    abl('MI_Wasser', F, S3('Stein'), Ton=(.008, .010, .012, 1), Rauheit=.05, Normalkraft=.02, Streuung=0., Ritze=0., Grossraum=0., Kante=0.); abl('MI_Verband', F, S3('Stoff'), Ton=(.42, .20, .15, 1), **bew)
    # Schwebende Zeichenkreise. Werte je Karte: 0 Samen, 1 Helligkeit
    m = Mat('M_Zeichen', two_sided=True, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT); uv = m.e('TextureCoordinate')
    c = m.hlsl(RAUSCH + '''float2 p=UV*2-1; float r=length(p); float z=Samen; float h0=R.h(float2(z,1)),h1=R.h(float2(z,2)),h2=R.h(float2(z,3)); float a=atan2(p.y,p.x)+T*(h0-.5)*.12+z*2.4; p=r*float2(cos(a),sin(a)); float v=0; float w=max(fwidth(r)*1.2,.0045);
#define LI(d) (smoothstep(w,0,abs(d))+.0016/(abs(d)+.012))
float luecke=smoothstep(.16,.20,abs(frac(a/6.2832+h1)-.5)*6.2832); v+=LI(r-.95)*luecke+.7*LI(r-.915); v+=.8*LI(r-.77);
float n=26+floor(h2*22); float u=(frac(a/6.2832)*n); float i=floor(u); float2 q=float2(frac(u)-.5,(r-.843)/.06); float s=0; if(abs(q.y)<1.&&abs(q.x)<.40){ float k1=R.h(float2(i,z+7)),k2=R.h(float2(i,z+13)),k3=R.h(float2(i,z+19)); float b=.09; s+=smoothstep(b,0,abs(q.x-(k1-.5)*.4))*step(k3,.85); s+=smoothstep(b*1.6,0,abs(q.y-(k2-.5)*1.5)); if(k3>.4) s+=smoothstep(b*1.4,0,abs(q.y-q.x*3.2*(k1>.5?1:-1))); if(k2>.6) s+=smoothstep(b*1.4,0,abs(length(q*float2(2.,.8))-.5)); } v+=s*.9;
float m=3+floor(h0*4); float se=6.2832/m; float an=(frac(a/se)-.5)*se; float2 o=r*float2(cos(an),sin(an)); float d=length(o-float2(.60,0)); v+=LI(d-.155)+.6*LI(d-.115); v+=.7*LI(o.x-.60*cos(se*.5))*step(r,.60)*step(.155,d); if(h1>.45) v+=.8*LI(r-.36)*luecke; if(h2>.5) v+=.6*(LI(o.y)*step(r,.445)); v*=step(r,.985);
v*=.55+.45*R.f(p*3+z,3)+.15*sin(T*.9+z*5); return Farbe.rgb*max(v,0)*Hell*Da;''', dict(UV=uv, T=m.e('Time'), Samen=m.e('PerInstanceCustomData', data_index=0, const_default_value=1.), Hell=m.e('PerInstanceCustomData', data_index=1, const_default_value=1.), Da=m.z('Da', 1), Farbe=m.f('Farbe', 1, .50, .12, 1)), 'float3'); m.an(c, 'EMISSIVE_COLOR'); m.fertig('INSTANCED_STATIC_MESHES')
if 'mauer' in TEIL: # Hohe Mauer: Stein, Dachziegel, Ferne, Himmel und die Ausruestung der Gegner
    S3 = lambda n: dict(Farbe=f'T_{n}_D', Normale=f'T_{n}_N', Maske=f'T_{n}_M'); F = 'M_Flaeche'; bew = dict(Bewegt=1, Streuung=.5, Grossraum=.8)
    abl('MI_Mauer', F, S3('Stein'), Ton=(.40, .365, .29, 1), Kante=.7, Kantenfarbe=(.52, .47, .36, 1)); abl('MI_MauerBoden', F, S3('Stein'), Ton=(.36, .33, .27, 1), Kante=.6, Kantenfarbe=(.48, .43, .33, 1), Nass=.25); abl('MI_MauerFern', F, S3('Stein'), Ton=(.36, .33, .27, 1), Kante=.6, Kantenfarbe=(.50, .45, .34, 1), Kacheln=.35, Grosskachel=.00012)
    abl('MI_MauerGrund', F, S3('Boden'), Ton=(.34, .28, .19, 1), Kacheln=420., Grosskachel=.00006); abl('MI_Dach', F, S3('Stein'), Ton=(.30, .115, .065, 1), Kante=.7, Kantenfarbe=(.42, .20, .12, 1), Rauheit=.95); abl('MI_DachFern', F, S3('Stein'), Ton=(.27, .12, .075, 1), Kante=.4, Kantenfarbe=(.38, .20, .13, 1), Kacheln=.4)
    abl('MI_MauerAsche', F, S3('Boden'), Ton=(.34, .335, .32, 1), Normalkraft=.18, Kacheln=1., Rauheit=1.3, Kante=.2); abl('MI_Stroh', F, S3('Stoff'), Ton=(.55, .42, .20, 1), Kante=.4, Kantenfarbe=(.72, .56, .28, 1)); abl('MI_Beter', F, S3('Stein'), Ton=(.52, .48, .38, 1), Normalkraft=.8, Kante=.6, Kantenfarbe=(.66, .61, .48, 1)); abl('MI_Leiche', F, S3('Leder'), Ton=(.42, .35, .27, 1), Kacheln=2.)
    abl('MI_MauerHolz', F, S3('Leder'), Ton=(.46, .37, .27, 1), Rauheit=1.25); abl('MI_Rune', F, S3('Stein'), Ton=(.10, .12, .07, 1), Glut=9., Glutfarbe=(.62, .85, .26, 1)); abl('MI_Scherbe', F, S3('Metall'), Ton=(.30, .33, .36, 1), Kante=1., Kantenfarbe=(.75, .82, .9, 1), Kantenmetall=1, Glut=1.2, Glutfarbe=(.55, .70, 1, 1)); abl('MI_MauerFahne', 'M_Stoffbahn', None, Ton=(.24, .035, .025, 1), Wappen=1., Wind=30., Risse=.35)
    abl('MI_G_Metall', F, S3('Metall'), Ton=(.27, .235, .205, 1), Kantenfarbe=(.52, .44, .36, 1), Kantenmetall=1, Kante=.6, Rauheit=1.2, **bew); abl('MI_G_Gold', F, S3('Metall'), Ton=(.42, .29, .13, 1), Kantenfarbe=(.72, .52, .26, 1), Kantenmetall=1, Kante=.7, **bew); abl('MI_G_Klinge', F, S3('Metall'), Ton=(.42, .40, .38, 1), Kantenfarbe=(.74, .72, .68, 1), Kantenmetall=1, Kante=1., Rauheit=.8, **bew)
    abl('MI_G_Leder', F, S3('Leder'), Ton=(.36, .29, .22, 1), **bew); abl('MI_G_Kette', F, S3('Kette'), Ton=(.30, .27, .24, 1), **bew); abl('MI_G_Stoff', F, S3('Stoff'), Ton=(.30, .095, .055, 1), **bew); abl('MI_G_Holz', F, S3('Leder'), Ton=(.40, .30, .20, 1), Rauheit=1.2, **bew); abl('MI_G_Koerper', F, S3('Stoff'), Ton=(.20, .17, .135, 1), Kacheln=5., Ritze=0., Kante=0., Bewegt=1., Streuung=0., Grossraum=.7)
    # Himmel: gelbgraue Wolkendecke, links bricht die Sonne durch
    m = Mat('M_HimmelMauer', two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, is_sky=True); c = m.hlsl(RAUSCH + '''float3 d=normalize(P-K); float h=saturate(d.z); float2 q=d.xy/(d.z+.24); float t=T*.004; float w=R.f(q*1.1+float2(t,t*.4),6); float w2=R.f(q*2.7+w*2.2-t*2,6); float w3=R.f(q*7+w2*2+t*3,4); float wo=saturate(w*.62+w2*.40+w3*.10); float3 S=normalize(Sonne.xyz); float s=saturate(dot(d,S));
float3 hell=lerp(float3(.98,.82,.52),float3(.74,.70,.60),pow(h,.5)), dunkel=lerp(float3(.60,.50,.34),float3(.215,.20,.175),pow(h,.45)); float3 f=lerp(hell,dunkel,smoothstep(.40,.66,wo)); f*=.86+.28*w3; f+=float3(1,.80,.46)*(pow(s,5)*.55+pow(s,40)*1.1*smoothstep(.72,.40,wo)); float saum=pow(saturate(1-abs(wo-.47)*7),2)*pow(s,2); f+=float3(1,.86,.58)*saum*.5; f=lerp(f,float3(.86,.70,.43)+float3(.5,.36,.16)*pow(s,4),pow(1-h,9)*.85); return f*Hell;''', dict(P=(m.e('WorldPosition'), ''), K=m.e('CameraPositionWS'), T=m.e('Time'), Sonne=m.f('Sonne', .6, -.7, .35, 0), Hell=m.z('Hell', .5)), 'float3'); m.an(c, 'EMISSIVE_COLOR'); m.fertig()
STADT_ = '''struct FS { float3 l(float r,float g,float b){ return pow(float3(r,g,b)/255.,2.2); }
 float3 stein(float z){ float3 a[7]={l(216,204,178),l(205,187,157),l(197,184,157),l(182,168,141),l(169,163,148),l(167,139,101),l(147,136,117)}; float p=z*6.999; int i=int(p); return a[min(i,6)]; }
 float3 ziegel(float z){ float3 a[6]={l(152,94,69),l(166,109,85),l(137,87,67),l(118,81,63),l(164,122,97),l(178,139,112)}; return a[min(int(z*5.999),5)]; } } S;
float3 Q=P*.01; float weit=length(P-K)*.01; float b=Bild>0?frac(M.b*3.7+VC.b):VC.b; float tief=Dach>0?1-VC.r:saturate((1-VC.r)*1.15); float kt=Nah>0?VC.g:saturate(VC.g*2-1); float dr=Nah>0?saturate(-.15+1.2*R.f(Q.xy*.3+Q.z*.21,3)-.45):saturate(1-VC.g*2);
float oben=saturate(PN.z); float2 w=abs(PN.x)>abs(PN.y)?Q.yz:Q.xz; float gro=R.f(Q.xy*.045+Q.z*.02+3,3), mit=R.f(w*.55+Q.x*.13+Q.y*.17,4), fein=R.f(w*6.3+Q.xy*1.7,3);
float mk=dot(D,1./3.); float bl=lerp(1,clamp(mk/Mittel,.45,1.5),Korn); float3 B; float nah=1-smoothstep(40,160,weit);
if(Dach>0){ B=S.ziegel(b)*lerp(.82,1.16,frac(b*17.3)); B=lerp(B,S.ziegel(frac(gro*2.1)),.30); B*=bl; B=lerp(B,S.l(150,132,110),smoothstep(.52,.80,mit)*.38); float ru=smoothstep(.50,.78,R.f(float2(w.x*2.2+b,w.y*.16),3)); B*=1-.34*ru; B=lerp(B,S.l(101,107,72)*.75,smoothstep(.60,.76,R.f(Q.xy*.8+Q.z*.5+31,4))*.55*(1-.4*b)); B*=lerp(1,.20,smoothstep(.3,1,tief)); Rau=.80+.10*fein; }
else { B=S.stein(frac(b*.999)); B=lerp(B,S.stein(frac(gro*1.9+.13)),.42); B*=lerp(.84,1.12,frac(b*23.7)); B*=bl; float alt=smoothstep(.42,.66,gro); B=lerp(B,B*float3(.80,.79,.77),alt*.8); B*=lerp(.90,1.07,fein);
 float ri=smoothstep(.56,.80,R.f(float2(w.x*1.5,w.y*.11)+7,4))*(1-oben); B=lerp(B,S.l(101,94,80)*.80,ri*.55); B=lerp(B,S.l(226,218,200),smoothstep(.68,.82,R.f(float2(w.x*2.6+40,w.y*.22),3))*(1-oben)*.35);
 B=lerp(B,S.l(101,94,80)*.70,dr*.72); float mo=smoothstep(.52,.72,R.f(w*.9+19,4)+dr*.28+oben*.14+tief*.10); B=lerp(B,S.l(119,123,92)*lerp(.55,.95,fein),mo*.62*Moos*lerp(1,.55,alt)); B=lerp(B,S.l(216,204,178)*1.05,kt*.45*(1-dr)); B=lerp(B,S.l(122,114,98)*.42*lerp(.8,1.2,fein),smoothstep(.35,.85,tief)); Rau=.86+.10*fein-.05*kt; }
B*=Hell; float gra=dot(B,float3(.3,.59,.11)); if(Dach>0) B=lerp(B,gra*float3(1.10,1,.86),.24); float fe=smoothstep(90,520,weit); B=lerp(B,gra*float3(1.06,1.0,.90),fe*.38); B=lerp(B,float3(.34,.315,.27)*Hell,fe*.16);
Rau=saturate(lerp(Rau,M.g,.25)); Ao=lerp(1,.45,tief)*lerp(1,M.r,lerp(.5,1,Bild)); float3 n=N; n.xy*=NMal*(Bild>0?1:nah); Nor=normalize(n); return B;'''
if 'stadt' in TEIL: # Stadt hinter der Hohen Mauer: Farbtoene aus der Vorgabe, jeder Stein und jeder Ziegel mit eigenem Ton
    SC, SN, SM = ST.SAMPLERTYPE_COLOR, ST.SAMPLERTYPE_NORMAL, ST.SAMPLERTYPE_MASKS; m = Mat('M_Stadt'); u0 = m.e('TextureCoordinate'); uv = m.e('Multiply'); m.v(u0, uv, 'A'); m.v(m.z('Kacheln', 1), uv, 'B'); d = m.t('Farbe', 'T_Stein_D', SC, uv); n = m.t('Normale', 'T_Stein_N', SN, uv); mm = m.t('Maske', 'T_Stein_M', SM, uv)
    c = m.hlsl(RAUSCH + STADT_, dict(D=(d, 'RGB'), N=(n, 'RGB'), M=(mm, 'RGB'), VC=(m.e('VertexColor'), ''), P=(m.e('WorldPosition'), ''), PN=m.e('VertexNormalWS'), K=m.e('CameraPositionWS'), Dach=m.z('Dach', 0), Bild=m.z('Bild', 0), Nah=m.z('Nah', 0), Moos=m.z('Moos', .7), Hell=m.z('Hell', .5), Korn=m.z('Korn', .6), Mittel=m.z('Mittel', .17), NMal=m.z('Normalkraft', 1)), 'float3', (('Rau', 'float'), ('Ao', 'float'), ('Nor', 'float3')))
    m.an((c, 'return'), 'BASE_COLOR'); m.an((c, 'Rau'), 'ROUGHNESS'); m.an((c, 'Ao'), 'AMBIENT_OCCLUSION'); m.an((c, 'Nor'), 'NORMAL'); m.an(m.z('Glanz', .25), 'SPECULAR'); m.fertig('NANITE', 'INSTANCED_STATIC_MESHES')
    S3 = lambda n: dict(Farbe=f'T_{n}_D', Normale=f'T_{n}_N', Maske=f'T_{n}_M'); F = 'M_Flaeche'
    abl('MI_StadtStein', 'M_Stadt', S3('Stein'), Kacheln=2., Hell=.58); abl('MI_StadtZiegel', 'M_Stadt', S3('Stein'), Kacheln=2., Dach=1., Korn=.5); abl('MI_StadtMauerNah', 'M_Stadt', S3('Stein'), Nah=1., Hell=.38, Moos=.4); abl('MI_StadtDachNah', 'M_Stadt', S3('Stein'), Nah=1., Dach=1., Korn=.5)
    abl('MI_StadtQuader', 'M_Stadt', S3('Quader'), Kacheln=.5, Bild=1., Mittel=.29, Korn=.9, Hell=.56, Normalkraft=1.3); abl('MI_StadtSchindel', 'M_Stadt', S3('Schindel'), Kacheln=.5, Bild=1., Dach=1., Mittel=.26, Korn=.9, Normalkraft=1.3)
    abl('MI_StadtEisen', F, S3('Metall'), Ton=(.10, .085, .075, 1), Kante=.5, Kantenfarbe=(.20, .11, .065, 1), Metall=.6, Rauheit=1.5); abl('MI_StadtHolz', F, S3('Leder'), Ton=(.36, .26, .17, 1), Kacheln=2., Kante=.5, Kantenfarbe=(.30, .24, .18, 1), Rauheit=1.35); abl('MI_StadtFenster', F, S3('Metall'), Ton=(.022, .020, .018, 1), Kante=0., Metall=0., Rauheit=2.1, Normalkraft=.5); abl('MI_StadtBanner', F, S3('Stoff'), Ton=(.20, .045, .032, 1), Kacheln=3., Kante=.35, Kantenfarbe=(.12, .09, .06, 1))
    sage('Stadt Materialien fertig')
if 'stadt' in TEIL or 'nebel' in TEIL: # Nebelmeer ueber dem Grund der Stadt: eine Flaeche, die Dichte waechst mit der Tiefe darunter, daher keine sichtbare Kante an den Waenden
    m = Mat('M_Nebelmeer', two_sided=True, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, compute_fog_per_pixel=True)
    c = m.hlsl(RAUSCH + '''float3 v=P-K; float3 q=(K+v*(SD/max(PD,1)))*.01, o=P*.01; float2 w=float2(T*.9,T*.35); float weit=length(v)*.01;
float gro=R.f(o.xy*.016+w*.016,4), mit=R.f(o.xy*.07+w*.05+gro*1.7,4), am=R.f(q.xy*.05+w*.045+9,3);
float d=max(0,o.z-q.z); float h=max(0,d-(am-.5)*Woge-(gro-.5)*Woge*1.3); float rz=max(abs(normalize(v).z),.05); Deck=1-exp(-min(h*h*Dichte/(2*rz),40)); Deck=max(Deck,smoothstep(Boden*.72,Boden*.95,d));
float s=smoothstep(.28,.74,gro*.45+mit*.55); s=lerp(s,.6,smoothstep(150,900,weit)); return Farbe.rgb*lerp(Schatten,1.12,s);''', dict(P=(m.e('WorldPosition'), ''), K=m.e('CameraPositionWS'), SD=m.e('SceneDepth'), PD=m.e('PixelDepth'), T=m.e('Time'), Woge=m.z('Woge', 7), Dichte=m.z('Dichte', .035), Boden=m.z('Boden', 11.5), Schatten=m.z('Schatten', .55), Farbe=m.f('Farbe', .30, .252, .172, 1)), 'float3', (('Deck', 'float'),)); m.an((c, 'return'), 'EMISSIVE_COLOR'); m.an((c, 'Deck'), 'OPACITY'); m.fertig()
FERN = ('Mauer_Burg', 'Mauer_Dom', 'Mauer_Haus_', 'Mauer_Fernturm', 'Mauer_Ringmauer'); SLOT_STADT = dict(Stein='MI_StadtStein', Gold='MI_StadtZiegel', Metall='MI_StadtEisen', Holz='MI_StadtHolz', Knochen='MI_StadtFenster', Stoff='MI_StadtBanner'); NAH = ('Mauer_Turm', 'Mauer_Spitzturm', 'Mauer_Tuermchen', 'Mauer_Wand', 'Mauer_Strebe', 'Mauer_Zinne', 'Mauer_Zinne_Bruch', 'Mauer_Giebel', 'Mauer_Dach')
def stadtstoff(k, o, sonst):
    if k in ('Mauer_Burg', 'Mauer_Dom'): return dict(Stein='MI_StadtQuader', Gold='MI_StadtSchindel').get(o) or SLOT_STADT.get(o, sonst)
    if k in NAH: return dict(Stein='MI_StadtMauerNah', Gold='MI_StadtDachNah', Holz='MI_MauerHolz').get(o) or SLOT_STADT.get(o, sonst)
    return SLOT_STADT.get(o, sonst)
SLOT_MAUER = dict(Stein='MI_Mauer', Gold='MI_Dach', Holz='MI_MauerHolz', Glut='MI_Glut', Stoff='MI_G_Stoff')
SLOT_VOLK = dict(Haut='MI_V_Haut', Haar='MI_V_Haar', Juwel='MI_V_Juwel', Silber='MI_V_Silber', Asche='MI_MauerAsche', Metall='MI_G_Metall', Gold='MI_R_Gold', Leder='MI_V_Leder', Holz='MI_G_Holz', Wachs='MI_V_Wachs', Glut='MI_HubGlut')
VOLK = {'Maid_': dict(Stoff='MI_V_MaidKleid', Tuch='MI_V_MaidUmhang', Haut='MI_V_MaidHaut', Holz='MI_V_MaidStab'), 'Haendler_': dict(Stoff='MI_V_Mantel', Tuch='MI_V_Teppich', Haar='MI_V_HaarGrau'), 'Schmied_': dict(Stoff='MI_V_Hose', Haar='MI_V_HaarRot', Haut='MI_V_HautRuss'), 'Rabe_': dict(Haar='MI_V_Rabe', Metall='MI_V_Schnabel', Juwel='MI_V_Auge'),
    'Schmiede_': dict(Stein='MI_Schmiede', Juwel='MI_Wasser', Glut='MI_Esse', Leder='MI_R_Leder', Metall='MI_V_Eisen', Holz='MI_MauerHolz'), 'Leuchtfeuer': dict(Stein='MI_Schmiede', Glut='MI_Esse', Metall='MI_V_Eisen'), 'Koeder': dict(Glut='MI_V_Beere', Stoff='MI_G_Stoff', Haar='MI_V_Rabe')}
if 'ringvolk' in TEIL: # Leute im Ringhort, Schmiede, Leuchtfeuer
    S3 = lambda n: dict(Farbe=f'T_{n}_D', Normale=f'T_{n}_N', Maske=f'T_{n}_M'); F = 'M_Flaeche'; bew = dict(Bewegt=1, Streuung=.5, Grossraum=.7); ha = dict(Normalkraft=.18, Kacheln=3., Rauheit=.85, Ritze=.3, Kante=0., Bewegt=1, Streuung=.2, Grossraum=.5)
    abl('MI_V_Haut', F, S3('Stein'), Ton=(.40, .27, .20, 1), **ha); abl('MI_V_MaidHaut', F, S3('Stein'), Ton=(.50, .385, .33, 1), **ha); abl('MI_V_HautRuss', F, S3('Stein'), Ton=(.36, .235, .175, 1), **{**ha, 'Grossraum': 1.}); abl('MI_V_Wachs', F, S3('Stoff'), Ton=(.52, .46, .37, 1), Normalkraft=.10, Rauheit=.45, Bewegt=1, Ritze=0., Kante=0.)
    for n, t, k, ra in (('Haar', (.045, .040, .042, 1), (.11, .10, .10, 1), .8), ('HaarGrau', (.34, .33, .32, 1), (.52, .51, .50, 1), .95), ('HaarRot', (.17, .070, .032, 1), (.30, .14, .07, 1), .85), ('Rabe', (.016, .016, .021, 1), (.055, .065, .11, 1), .52)): abl('MI_V_' + n, F, S3('Leder'), Ton=t, Kantenfarbe=k, Kante=.4, Rauheit=ra, Normalkraft=.5, **bew)
    abl('MI_V_MaidKleid', F, S3('Stoff'), Ton=(.055, .100, .170, 1), Kacheln=2., Normalkraft=1.2, **bew); abl('MI_V_MaidUmhang', F, S3('Stoff'), Ton=(.024, .037, .070, 1), Kacheln=2., **bew); abl('MI_V_MaidStab', F, S3('Leder'), Ton=(.085, .070, .065, 1), Rauheit=.8, **bew); abl('MI_V_Mantel', F, S3('Stoff'), Ton=(.15, .115, .078, 1), Kacheln=1.5, **bew); abl('MI_V_Teppich', F, S3('Stoff'), Ton=(.17, .055, .045, 1), **bew); abl('MI_V_Hose', F, S3('Stoff'), Ton=(.12, .11, .105, 1), Kacheln=2., **bew)
    abl('MI_V_Leder', F, S3('Leder'), Ton=(.30, .20, .13, 1), **bew); abl('MI_V_Silber', F, S3('Metall'), Ton=(.72, .74, .78, 1), Kantenfarbe=(.92, .93, .95, 1), Kantenmetall=1, Kante=.6, Rauheit=.7, **bew); abl('MI_V_Eisen', F, S3('Metall'), Ton=(.17, .165, .17, 1), Kantenfarbe=(.55, .54, .54, 1), Kantenmetall=1, Kante=.9, **bew); abl('MI_V_Juwel', F, S3('Metall'), Ton=(.015, .20, .36, 1), Rauheit=.35, Glut=.25, Glutfarbe=(.04, .35, .75, 1), **bew)
    abl('MI_V_Schnabel', F, S3('Leder'), Ton=(.05, .048, .05, 1), Rauheit=.55, **bew); abl('MI_V_Auge', F, S3('Metall'), Ton=(.01, .01, .012, 1), Rauheit=.12, Normalkraft=0., **bew); abl('MI_V_Beere', F, S3('Stoff'), Ton=(.55, .015, .02, 1), Rauheit=.45, Normalkraft=.1, **bew)
    abl('MI_Schmiede', F, S3('Stein'), Ton=(.21, .195, .18, 1), Kante=.7, Kantenfarbe=(.32, .29, .26, 1)); abl('MI_Esse', F, S3('Stein'), Ton=(.12, .06, .04, 1), Glut=11., Glutfarbe=(1, .24, .03, 1))
    sage('Ringvolk Materialien fertig')
VOLK['Gwen_'] = dict(Brokat='MI_W_Brokat', Borte='MI_W_Borte', Spitze='MI_W_Spitze', Haut='MI_W_Haut', Haar='MI_W_Haar', Juwel='MI_W_Juwel', Silber='MI_W_Silber', Feder='MI_W_Feder', Weste='MI_W_Weste', Hut='MI_W_Hut', Auge='MI_V_Auge', Stoff='MI_W_Tuch', Leder='MI_W_Leder', Gold='MI_W_Gold', Metall='MI_G_Klinge')
VOLK['Turm_'] = dict(Stein='MI_T_Stein', Metall='MI_T_Eisen', Gold='MI_T_Messing', Glut='MI_T_Licht', Wachs='MI_V_Wachs', Knochen='MI_T_Dach', Stoff='MI_T_Polster', Holz='MI_T_Holz')
if 'osric' in TEIL: # Osric und das Mondlichtschwert
    S3 = lambda n: dict(Farbe=f'T_{n}_D', Normale=f'T_{n}_N', Maske=f'T_{n}_M'); F = 'M_Flaeche'; bew = dict(Bewegt=1, Streuung=.5, Grossraum=.6)
    abl('MI_O_Haut', F, S3('Leder'), Ton=(.115, .085, .078, 1), Kacheln=2.5, Kantenfarbe=(.20, .13, .11, 1), Kante=.3, Rauheit=.80, **bew); abl('MI_O_Fell', F, S3('Stoff'), Ton=(.060, .050, .046, 1), Kantenfarbe=(.15, .125, .11, 1), Kante=.7, Rauheit=.92, Normalkraft=.4, **{**bew, 'Streuung': .8}); abl('MI_O_Maehne', F, S3('Stoff'), Ton=(.17, .165, .17, 1), Kantenfarbe=(.44, .44, .46, 1), Kante=.8, Rauheit=.85, Normalkraft=.4, **{**bew, 'Streuung': .9})
    abl('MI_O_Knochen', F, S3('Stein'), Ton=(.42, .36, .26, 1), Kacheln=3., Kantenfarbe=(.62, .56, .44, 1), Kante=.6, Rauheit=.62, **bew); abl('MI_O_Mantel', F, S3('Stoff'), Ton=(.026, .042, .092, 1), Kacheln=2., Kantenfarbe=(.10, .12, .17, 1), Kante=.8, **bew); abl('MI_O_Leder', F, S3('Leder'), Ton=(.15, .090, .052, 1), Kantenfarbe=(.34, .22, .13, 1), Kante=.8, **bew)
    abl('MI_O_Ader', F, S3('Stein'), Ton=(.16, .020, .010, 1), Rauheit=.5, Glut=1.1, Glutfarbe=(1., .10, .02, 1), **bew); abl('MI_O_Eisen', F, S3('Metall'), Ton=(.15, .155, .175, 1), Kantenfarbe=(.50, .51, .55, 1), Kantenmetall=1, Kante=.9, Rauheit=.85, **bew); abl('MI_O_Maul', F, S3('Stoff'), Ton=(.17, .018, .016, 1), Rauheit=.35, Normalkraft=.3, **bew); abl('MI_O_Auge', F, S3('Stoff'), Ton=(.40, .55, .52, 1), Rauheit=.25, Normalkraft=0., Glut=1.6, Glutfarbe=(.55, .95, .88, 1), **bew)
    abl('MI_O_Mond', F, S3('Metall'), Ton=(.020, .30, .32, 1), Kacheln=.8, Kantenfarbe=(.45, .95, .92, 1), Kante=.8, Rauheit=.38, Normalkraft=.5, Glut=1.2, Glutfarbe=(.01, .42, .46, 1), **bew); abl('MI_O_Gravur', F, S3('Metall'), Ton=(.25, .70, .68, 1), Rauheit=.3, Normalkraft=.1, Glut=3.2, Glutfarbe=(.16, .95, .90, 1), **bew); sage('Osric Materialien fertig')
VOLK['Osric_'] = {n: 'MI_O_' + m for n, m in dict(Haut='Haut', Fell='Fell', Knochen='Knochen', Mantel='Mantel', Leder='Leder', Glut='Ader', Eisen='Eisen', Mond='Mond', Gravur='Gravur', Auge='Auge', Maul='Maul', Maehne='Maehne').items()}
VOLK['Gwen_Saebel'] = VOLK['Gwen_Dolch'] = VOLK['Gwen_Zwilling'] = {**VOLK['Gwen_'], 'Metall': 'MI_W_Klinge'}
if 'turm' in TEIL: # Astraler Glockenturm und Lady Gwen
    S3 = lambda n: dict(Farbe=f'T_{n}_D', Normale=f'T_{n}_N', Maske=f'T_{n}_M'); F = 'M_Flaeche'; bew = dict(Bewegt=1, Streuung=.35, Grossraum=.6); ha = dict(Normalkraft=.15, Kacheln=3., Rauheit=.80, Ritze=.3, Bewegt=1, Streuung=.15, Grossraum=.35)
    abl('MI_W_Brokat', F, S3('Brokat'), Ton=(.066, .074, .108, 1), Kacheln=1.5, Kante=.3, Kantenfarbe=(.12, .125, .14, 1), **bew); abl('MI_W_Weste', F, S3('Brokat'), Ton=(.06, .20, .19, 1), Kacheln=1.8, Kante=0., Metall=1, **bew); abl('MI_W_Borte', F, S3('Borte'), Ton=(.62, .54, .40, 1), Kante=0., **bew)
    abl('MI_W_Spitze', F, S3('Stoff'), Ton=(.66, .61, .53, 1), Kacheln=4., Normalkraft=.6, Kante=1.25, Kantenfarbe=(.115, .018, .012, 1), Ritze=.8, **bew); abl('MI_W_Haut', F, S3('Stoff'), Ton=(.60, .495, .455, 1), Kante=1., Kantenfarbe=(.22, .050, .050, 1), **{**ha, 'Normalkraft': .06, 'Ritze': .08, 'Streuung': .04, 'Grossraum': .10, 'Rauheit': .62}); abl('MI_W_Haar', F, S3('Stoff'), Ton=(.90, .94, 1.04, 1), Kantenfarbe=(.93, .95, 1., 1), Kante=.4, Rauheit=.62, Normalkraft=.4, Bewegt=1, Streuung=.8, Grossraum=.3)
    abl('MI_W_Juwel', F, S3('Metall'), Ton=(.01, .30, .10, 1), Rauheit=.22, Normalkraft=.1, Glut=.12, Glutfarbe=(.03, .55, .20, 1), **bew); abl('MI_W_Silber', F, S3('Metall'), Ton=(.62, .64, .68, 1), Kantenfarbe=(.92, .93, .95, 1), Kantenmetall=1, Kante=.8, Rauheit=.62, **bew); abl('MI_W_Gold', F, S3('Metall'), Ton=(.58, .42, .19, 1), Kantenfarbe=(.86, .68, .36, 1), Kantenmetall=1, Kante=.8, Rauheit=.8, **bew); abl('MI_W_Klinge', F, S3('Metall'), Ton=(.55, .56, .60, 1), Kantenfarbe=(.92, .93, .96, 1), Kantenmetall=1, Kante=1., Rauheit=.55, **bew)
    abl('MI_W_Feder', F, S3('Stoff'), Ton=(.03, .21, .17, 1), Kantenfarbe=(.10, .42, .34, 1), Kante=.4, Rauheit=.6, Normalkraft=.3, Bewegt=1, Streuung=1., Grossraum=.3); abl('MI_W_Hut', F, S3('Leder'), Ton=(.095, .085, .080, 1), Kantenfarbe=(.24, .20, .16, 1), Kante=.7, Rauheit=.78, **bew); abl('MI_W_Tuch', F, S3('Stoff'), Ton=(.075, .062, .080, 1), Kacheln=2., **bew); abl('MI_W_Leder', F, S3('Leder'), Ton=(.33, .205, .115, 1), Kantenfarbe=(.55, .38, .22, 1), Kante=.75, Rauheit=.82, **bew); abl('MI_W_Koerper', F, S3('Leder'), Ton=(.11, .085, .065, 1), Kacheln=5., Ritze=0., Kante=0., Bewegt=1., Streuung=0., Grossraum=.6)
    abl('MI_T_Stein', F, S3('Stein'), Ton=(.335, .315, .275, 1), Kante=.7, Kantenfarbe=(.50, .46, .37, 1)); abl('MI_T_Dach', F, S3('Stein'), Ton=(.185, .185, .19, 1), Kante=.5, Kantenfarbe=(.32, .31, .30, 1)); abl('MI_T_Holz', F, S3('Leder'), Ton=(.17, .125, .085, 1), Kante=.6, Kantenfarbe=(.34, .25, .17, 1), Rauheit=1.0); abl('MI_T_Eisen', F, S3('Metall'), Ton=(.13, .135, .155, 1), Kantenfarbe=(.42, .42, .44, 1), Kantenmetall=1, Kante=.8)
    abl('MI_T_Messing', F, S3('Metall'), Ton=(.46, .34, .16, 1), Kantenfarbe=(.78, .60, .32, 1), Kantenmetall=1, Kante=.8, Rauheit=.95); abl('MI_T_Polster', F, S3('Leder'), Ton=(.045, .052, .085, 1), Kacheln=2., Rauheit=.62, Kante=0., Bewegt=1); abl('MI_T_Licht', F, S3('Stein'), Ton=(.45, .42, .30, 1), Kante=0., Normalkraft=.3, Glut=1.9, Glutfarbe=(1., .90, .62, 1), Rauheit=.5)
    m = Mat('M_Sternentor', two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT); c = m.hlsl(RAUSCH + '''float2 p=(UV-.5)*2; float r=length(p); float w=atan2(p.y,p.x); float t=T*.05; float2 q=float2(cos(w+1.6/(r+.35)-t*2),sin(w+1.6/(r+.35)-t*2))*r; float n=R.f(q*2.2+t,5); float n2=R.f(q*5-t*2,4); float3 f=lerp(float3(.006,.012,.05),float3(.10,.20,.52),pow(n,2.2)*1.6); f+=float3(.55,.50,.85)*pow(n2,5)*1.4; f+=float3(.75,.85,1.)*pow(saturate(1-r*1.1),3)*.9;
float st=0; [loop] for(int k=0;k<3;k++){ float2 g=q*(9+k*8); float2 i=floor(g),u=frac(g)-.5; float h=R.h(i+k*37); float2 o=(float2(R.h(i+3),R.h(i+7))-.5)*.6; float d=length(u-o); st+=step(.72,h)*saturate(1-d*14)*(.5+.5*sin(T*(1+h*2)+h*40)); } f+=st*float3(.9,.95,1.)*2.2; return f*Hell;''', dict(UV=m.e('TextureCoordinate'), T=m.e('Time'), Hell=m.z('Hell', 1.2)), 'float3'); m.an(c, 'EMISSIVE_COLOR'); m.fertig()
    sage('Turm und Gwen Materialien fertig')
_xfig = dict(Stoff='MI_X_Kleid', Tuch='MI_X_Aermel', Haut='MI_X_Porzellan', Haar='MI_W_Haar', Juwel='MI_X_Rot', Silber='MI_W_Silber', Spitze='MI_W_Spitze', Auge='MI_V_Auge', Borte='MI_W_Gold', Gold='MI_W_Gold', Umhang='MI_X_Umhang', Hut='MI_X_Leder', Filz='MI_X_Kupferhaar', Leder='MI_X_Leder', Metall='MI_V_Eisen', Holz='MI_X_Holz', Glut='MI_X_Kerze', Wachs='MI_V_Wachs', Stein='MI_X_Stein')
VOLK['Traum_'] = dict(Stein='MI_X_Stein', Metall='MI_X_Eisen', Gold='MI_X_Dach', Glut='MI_X_Kerze', Wachs='MI_V_Wachs', Stoff='MI_X_Teppich', Holz='MI_X_Holz', Blume='M_Blume', Glas='MI_X_Glas', Efeu='MI_X_Efeu', Buch='MI_X_Buch')
for _n in ('Traum_Baum', 'Traum_Riesenbaum', 'Traum_Efeu', 'Traum_Strauch'): VOLK[_n] = {**VOLK['Traum_'], 'Holz': 'MI_X_Rinde'}
VOLK['Traum_Boden'] = {**VOLK['Traum_'], 'Holz': 'MI_X_Erde'}; VOLK['Traum_Haus_Dach'] = {**VOLK['Traum_'], 'Stein': 'MI_X_Dach'}; VOLK['Traum_Fern'] = dict(Stein='MI_X_Fern'); VOLK['Traum_Blumen'] = {**VOLK['Traum_'], 'Gold': 'MI_W_Gold'}
for _n in ('Traum_Weg', 'Traum_Treppe', 'Traum_Platten'): VOLK[_n] = {**VOLK['Traum_'], 'Stein': 'MI_X_Pflaster'}
VOLK['Traum_Puppe'] = VOLK['Traum_Laterne'] = VOLK['Traum_Sitzstein'] = _xfig; VOLK['Traum_Alter'] = VOLK['Traum_Rollstuhl'] = {**_xfig, 'Stoff': 'MI_X_Mantel', 'Umhang': 'MI_X_Lumpen', 'Haut': 'MI_X_Alt', 'Haar': 'MI_X_Weisshaar', 'Hose': 'MI_X_Wein', 'Filz': 'MI_W_Hut', 'Hut': 'MI_W_Hut', 'Juwel': 'MI_X_Schal', 'Spitze': 'MI_X_Leinen'}
VOLK['J_'] = {**VOLK['Gwen_'], 'Mantel': 'MI_J_Mantel', 'Messing': 'MI_J_Messing', 'Hose': 'MI_J_Hose', 'Leder': 'MI_J_Leder', 'Hut': 'MI_J_Hut', 'Weste': 'MI_J_Weste', 'Stoff': 'MI_J_Hose', 'Spitze': 'MI_X_Leinen', 'Haut': 'MI_J_Haut', 'Haar': 'MI_V_Haar', 'Juwel': 'MI_X_Rot'}
if 'traum' in TEIL: # Garten der stehenden Stunde: Stein, Erde, Blumen, Himmel, Uhrwerkpuppe, Uhrmacher, Gewand, Haut
    S3 = lambda n: dict(Farbe=f'T_{n}_D', Normale=f'T_{n}_N', Maske=f'T_{n}_M'); F = 'M_Flaeche'; REIN = {**S3('Stoff'), 'Farbe': '/Engine/EngineResources/WhiteSquareTexture'}; rein = lambda *t: tuple(x * .27 for x in t) + (1,)  # ohne die Flecken im Stoffbild
    bew = dict(Bewegt=1, Streuung=.4, Grossraum=.6); ha = dict(Normalkraft=.08, Kacheln=3., Ritze=.25, Bewegt=1, Streuung=.05, Grossraum=.15, Kante=.8)
    abl('MI_X_Stein', F, S3('Stein'), Ton=(.25, .25, .255, 1), Kante=.6, Kantenfarbe=(.36, .36, .35, 1)); abl('MI_X_Pflaster', F, S3('Stein'), Ton=(.27, .265, .255, 1), Kante=.5, Kantenfarbe=(.36, .35, .33, 1), Nass=.30); abl('MI_X_Dach', F, S3('Stein'), Ton=(.060, .175, .150, 1), Kante=.5, Kantenfarbe=(.16, .32, .28, 1), Rauheit=.85); abl('MI_X_Fern', F, S3('Stein'), Ton=(.23, .24, .26, 1), Kacheln=.3, Grosskachel=.0001)
    abl('MI_X_Erde', F, S3('Boden'), Ton=(.105, .105, .068, 1), Kacheln=1.1, Rauheit=1.2, Kante=0.); abl('MI_X_Eisen', F, S3('Metall'), Ton=(.07, .072, .08, 1), Kantenfarbe=(.24, .24, .25, 1), Kantenmetall=1, Kante=.6, Rauheit=1.1); abl('MI_X_Holz', F, S3('Leder'), Ton=(.145, .092, .056, 1), Kante=.5, Kantenfarbe=(.27, .18, .11, 1), Rauheit=.95); abl('MI_X_Rinde', F, S3('Leder'), Ton=(.155, .135, .115, 1), Kante=.3, Kacheln=1.4, Normalkraft=1.4, Rauheit=1.25)
    abl('MI_X_Teppich', F, S3('Brokat'), Ton=(.045, .155, .165, 1), Kacheln=3., Kante=0., Bewegt=1); abl('MI_X_Glas', F, S3('Stein'), Ton=(.10, .08, .05, 1), Rauheit=.4, Normalkraft=.5, Glut=1.1, Glutfarbe=(1, .62, .26, 1), Kante=0.); abl('MI_X_Efeu', F, S3('Leder'), Ton=(.075, .125, .060, 1), Kante=0., Rauheit=.9, Normalkraft=.4); abl('MI_X_Buch', F, S3('Leder'), Ton=(.20, .095, .055, 1), Kante=.6, Kantenfarbe=(.36, .24, .12, 1), Streuung=2.); abl('MI_X_Kerze', F, S3('Stein'), Ton=(.3, .2, .1, 1), Glut=9., Glutfarbe=(1, .55, .18, 1), Kante=0.)
    for n, b, t, k in (('Kleid', 'Stoff', (.46, .43, .37, 1), 2.), ('Aermel', 'Stoff', (.045, .165, .170, 1), 2.), ('Rot', 'Stoff', (.03, .30, .30, 1), 2.), ('Umhang', 'Brokat', (.030, .120, .130, 1), 1.8), ('Kupferhaar', 'Stoff', (.235, .085, .040, 1), 3.), ('Leder', 'Leder', (.19, .115, .065, 1), 1.), ('Mantel', 'Stoff', (.155, .205, .255, 1), 4.), ('Lumpen', 'Stoff', (.035, .125, .130, 1), 1.5), ('Wein', 'Stoff', (.115, .100, .088, 1), 2.), ('Schal', 'Stoff', (.06, .22, .22, 1), 2.), ('Leinen', 'Stoff', (.40, .36, .30, 1), 3.)): abl('MI_X_' + n, F, REIN if n in ('Kleid', 'Mantel', 'Aermel') else S3(b), Ton=rein(*t[:3]) if n in ('Kleid', 'Mantel', 'Aermel') else t, Kacheln=k, Kante=.25, Kantenfarbe=tuple(min(1, x * 1.7) for x in t[:3]) + (1,), **{**bew, 'Grossraum': .2})
    abl('MI_X_Weisshaar', F, REIN, Ton=rein(.60, .58, .55), Rauheit=.9, Normalkraft=.1, Ritze=.5, Streuung=.35, Grossraum=0., Kante=0., Bewegt=1); abl('MI_X_Porzellan', F, REIN, Ton=rein(.78, .735, .71), Kantenfarbe=(.34, .15, .15, 1), Rauheit=.42, **{**ha, 'Normalkraft': .02, 'Ritze': .1, 'Streuung': 0., 'Grossraum': 0., 'Kante': .35}); abl('MI_X_Alt', F, REIN, Ton=rein(.47, .385, .345), Kantenfarbe=(.30, .15, .13, 1), Rauheit=.72, **{**ha, 'Ritze': .7, 'Grossraum': .05}); abl('MI_J_Haut', F, REIN, Ton=rein(.47, .335, .265), Kantenfarbe=(.24, .085, .07, 1), Rauheit=.66, **{**ha, 'Ritze': .6})
    abl('MI_J_Mantel', F, REIN, Ton=rein(.034, .046, .082), Kantenfarbe=(.085, .11, .17, 1), Kante=.5, Rauheit=.95, **{**bew, 'Streuung': .2, 'Grossraum': .2}); abl('MI_J_Leder', F, S3('Leder'), Ton=(.105, .075, .058, 1), Kantenfarbe=(.24, .175, .125, 1), Kante=.7, Rauheit=.8, **bew); abl('MI_J_Hut', F, S3('Leder'), Ton=(.105, .075, .055, 1), Kantenfarbe=(.13, .12, .115, 1), Kante=.7, Rauheit=.95, **bew); abl('MI_J_Hose', F, S3('Stoff'), Ton=(.045, .042, .046, 1), Kacheln=2., Kante=0., **bew)
    abl('MI_J_Weste', F, S3('Stoff'), Ton=(.30, .285, .250, 1), Kacheln=2., Kante=.2, **bew); abl('MI_J_Messing', F, S3('Metall'), Ton=(.60, .63, .68, 1), Kantenfarbe=(.90, .92, .95, 1), Kantenmetall=1, Kante=.8, Rauheit=.7, **bew)
    m = Mat('M_Blume', two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE); vc = m.e('VertexColor'); wp = m.e('WorldPosition'); c = m.hlsl('float3 g=lerp(float3(.012,.020,.009),float3(.050,.085,.035),VC.r); g*=.6+.8*VC.b; float3 a=lerp(g,float3(.70,.80,.86)*(.82+.18*VC.b),smoothstep(.15,.7,VC.g)); Sub=a*.55; Leucht=a*VC.g*.020; return a;', dict(VC=(vc, '')), 'float3', (('Sub', 'float3'), ('Leucht', 'float3'))); m.an((c, 'return'), 'BASE_COLOR'); m.an((c, 'Sub'), 'SUBSURFACE_COLOR'); m.an((c, 'Leucht'), 'EMISSIVE_COLOR'); m.an(m.z('Rauheit', .7), 'ROUGHNESS')
    m.an(m.hlsl('float s=T*1.1+P.x*.005+P.y*.0035; return float3(2.2*sin(s)+1.*sin(s*2.7+P.y*.02),2.*sin(s*.8+1),0)*VC.r*VC.r;', dict(P=(wp, ''), T=m.e('Time'), VC=(vc, '')), 'float3'), 'WORLD_POSITION_OFFSET'); m.fertig('INSTANCED_STATIC_MESHES', 'NANITE')
    m = Mat('M_HimmelTraum', two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, is_sky=True); c = m.hlsl(RAUSCH + '''float3 d=normalize(P-K); float h=saturate(d.z); float2 q=d.xy/(d.z+.22); float t=T*.0035; float w=R.f(q*1.15+float2(t,t*.3),6); float w2=R.f(q*2.9+w*2.1-t*2,6); float wo=smoothstep(.40,.74,w*.66+w2*.40); float3 M=normalize(Mond.xyz); float c=dot(d,M); float a=acos(clamp(c,-1,1)); float g=Gross; float mo=smoothstep(g,g*.975,a);
float3 X=normalize(cross(float3(0,0,1),M)),Y=cross(M,X); float2 m2=float2(dot(d,X),dot(d,Y))/g; float mf=.80+.30*R.f(m2*2.1+4,5)-.22*smoothstep(.50,.66,R.f(m2*1.4+9,3)); mf*=lerp(1,.80,saturate(a/g)*saturate(a/g)); float hof=exp(-max(a-g,0)*5.5)*.20+exp(-max(a-g,0)*26)*.22;
float3 n=lerp(float3(.050,.062,.088),float3(.011,.015,.030),pow(h,.55)); float st=pow(R.h(floor(d.xy/(abs(d.z)+.4)*260)),460)*1.1*(1-wo)*step(.05,d.z)*(1-mo); n+=st; float3 gelb=float3(.50,.92,.88); float wi=atan2(m2.y,m2.x)/6.2832*12; float ma=abs(frac(wi+.5)-.5)/12*6.2832*length(m2); float rl=length(m2); float kr=smoothstep(.05,.0,abs(rl-1.62))*step(.30,R.h(float2(floor(wi+.5),3)))*.5+smoothstep(.055,.02,ma)*smoothstep(1.50,1.53,rl)*smoothstep(1.94,1.90,rl); kr*=step(0,c)*(1-wo*.7); n+=gelb*kr*.55; n+=gelb*mo*mf*1.55*(1-wo*.45)+gelb*hof*(.55+.7*w)*(1-mo); n=lerp(n,float3(.050,.056,.075)+gelb*hof*.9,wo*.62*(1-mo)); n=lerp(n,float3(.062,.072,.095)+gelb*hof*.5,pow(1-h,10)*.8*(1-mo*.7)); return n*Hell;''', dict(P=(m.e('WorldPosition'), ''), K=m.e('CameraPositionWS'), T=m.e('Time'), Mond=m.f('Mond', .87, -.27, .41, 0), Gross=m.z('Gross', .095), Hell=m.z('Hell', 1.)), 'float3'); m.an(c, 'EMISSIVE_COLOR'); m.fertig()
    # Haut des Ritters: kurze Leinenhose, und was angezogen ist, faerbt den Koerper darunter dunkel, damit nirgends Haut durchblitzt
    m = Mat('M_Haut'); pre = m.e('PreSkinnedPosition'); vi = m.e('VertexInterpolator'); ML.connect_material_expressions(pre, '', vi, ''); uv = m.e('TextureCoordinate')
    c = m.hlsl(RAUSCH + '''float3 q=float3(abs(P.x),P.y,P.z); float h=dot(q-float3(47.8,15.7,104.5),float3(.47,.647,-.603)); float n=R.f(P.xz*.35+P.y*.2,4),f=R.f(P.xz*6+P.y*3,3); float3 b=float3(.47,.335,.265)*(.80+.40*n); b=lerp(b,float3(.40,.20,.16),saturate((h-7)*.05)*.35+saturate((9-P.z)*.1)*.25); float na=R.f(P.xz*float2(.9,.14)+21,3); b=lerp(b,float3(.52,.27,.235),smoothstep(.72,.80,na)*.55); b*=lerp(.72,1,smoothstep(.30,.52,R.f(P.xz*.11+5,4)));
Rau=.58+.10*f; float arm=step(30,q.x)*step(q.z,130); float sa=sin(P.x*.9+P.y*.5)*.7; float lein=smoothstep(101.2,100.8,P.z+sa*.4)*smoothstep(73.5,73.9,P.z+sa*1.4+2*(n-.5))*(1-arm); float web=.82+.18*sin(P.z*9)*sin((P.x+P.y)*9); float3 L=float3(.235,.195,.145)*(.55+.8*n)*web; L*=1-.55*smoothstep(.9,0,abs(P.z-99.3)); b=lerp(b,L,lein); Rau=lerp(Rau,.95,lein);
float dk=max(max(Hose*step(P.z,103)*(1-arm),Hemd*step(96,P.z)*step(h,-1)),max(Hemd*arm*step(h,-1),Handschuhe*step(-1.5,h)*arm)); float3 S=lerp(float3(.040,.037,.040),float3(.050,.036,.028),step(-1.5,h)*arm)*(.7+.6*n); b=lerp(b,S,dk); Rau=lerp(Rau,.82,dk); return b;''', dict(P=(vi, ''), Hose=m.z('Hose', 0), Hemd=m.z('Hemd', 0), Handschuhe=m.z('Handschuhe', 0)), 'float3', (('Rau', 'float'),)); m.an((c, 'return'), 'BASE_COLOR'); m.an((c, 'Rau'), 'ROUGHNESS'); m.fertig('SKELETAL_MESH')
    sage('Traum Materialien fertig')
VOLK['Flasche'] = dict(Glut='MI_Flasche_Glut', Gold='MI_Flasche_Gold', Metall='MI_Flasche_Hals', Holz='MI_Flasche_Kork')
if 'flasche' in TEIL: # Glutflasche: undurchsichtig gerechnet, der Blick wird im Shader an jeder Schliffflaeche gebrochen
    S3 = lambda n: dict(Farbe=f'T_{n}_D', Normale=f'T_{n}_N', Maske=f'T_{n}_M'); F = 'M_Flaeche'
    m = Mat('M_Flasche'); c = m.hlsl('''float h=VC.r,e=VC.g,b=VC.b,nv=saturate(dot(N,V)); float3 r=refract(-V,N,.70); float tief=pow(nv,1.4),unten=saturate(.5-.5*r.z); float puls=.92+.08*sin(T*1.9+b*6);
float3 q=lerp(float3(.30,.006,.012),float3(1,.10,.075),smoothstep(.30,.95,unten)*(.35+.65*tief)); q=lerp(q,float3(1,.16,.010),smoothstep(.84,.88,b)*tief*.85); q*=.60+.55*frac(b*7.3);
float voll=smoothstep(.80,.72,h+.02*sin(T*2.3+b*5)); q=lerp(float3(.075,.022,.028)*(.4+.6*tief),q*lerp(1.25,.75,h),voll); q=lerp(q,float3(1,.36,.28)*.55,e*(.15+.45*nv));
Basis=lerp(float3(.10,.03,.035),q*.22,voll); return q*Glut*puls;''', dict(VC=(m.e('VertexColor'), ''), N=m.e('VertexNormalWS'), V=m.e('CameraVectorWS'), T=m.e('Time'), Glut=m.z('Glut', 1.)), 'float3', (('Basis', 'float3'),))
    m.an((c, 'return'), 'EMISSIVE_COLOR'); m.an((c, 'Basis'), 'BASE_COLOR'); m.an(m.z('Rauheit', .09), 'ROUGHNESS'); m.an(m.z('Glanz', .7), 'SPECULAR'); m.fertig('INSTANCED_STATIC_MESHES'); abl('MI_Flasche_Glut', 'M_Flasche')
    fest = dict(Bewegt=1, Streuung=0., Grossraum=.3); abl('MI_Flasche_Gold', F, S3('Metall'), Ton=(.78, .50, .17, 1), Kantenfarbe=(1, .76, .36, 1), Kantenmetall=1, Kante=.9, Rauheit=.75, Normalkraft=.5, **fest); abl('MI_Flasche_Hals', F, S3('Metall'), Ton=(.44, .50, .55, 1), Kantenfarbe=(.78, .86, .92, 1), Kantenmetall=1, Kante=.8, Rauheit=.45, Normalkraft=.15, **fest)
    abl('MI_Flasche_Kork', F, S3('Leder'), Ton=(.60, .27, .16, 1), Kantenfarbe=(.78, .40, .26, 1), Kante=.8, Normalkraft=.3, Rauheit=.95, **fest); sage('Flasche Materialien fertig')
SLOT_HUB = dict(Stein='MI_Hub', Gold='MI_HubGold', Glut='MI_HubGlut')
if 'netze' in TEIL:
    op = unreal.FbxImportUI(); op.import_mesh = True; op.import_as_skeletal = False; op.import_materials = False; op.import_textures = False; op.import_animations = False; op.automated_import_should_detect_type = False; op.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; d = op.static_mesh_import_data
    for k, v in dict(combine_meshes=True, convert_scene=True, force_front_x_axis=False, import_uniform_scale=100., auto_generate_collision=False, generate_lightmap_u_vs=False, build_nanite=True, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, remove_degenerates=False).items():
        try: d.set_editor_property(k, v)
        except Exception as x: sage('Hinweis', k, str(x)[:80])
    fehlt = []
    for f in sorted(glob.glob(B + 'fbx/SM_*.fbx')):
        n = os.path.basename(f)[:-4]; k = n[3:]
        if NUR and not any(fnmatch.fnmatchcase(k, x) for x in NUR): continue
        a = lade(f, W + '/Netze', n, op, unreal.FbxFactory())
        if not a: sage('FEHLER', n); fehlt.append(n); continue
        fig = k[:2] in ('R_', 'K_') or k.endswith('_frei') or k in ('Bruchschwert', 'Krone'); p = 'K' if k[:2] == 'K_' or k in ('Grossschwert_frei', 'Krone') else 'R'; L = a.get_editor_property('static_materials'); neu = []
        for s in L:
            o = str(s.get_editor_property('material_slot_name')).split('.')[0]; mi = SONDER.get(k) or SLOT.get(o, 'MI_Stein')
            if o == 'Stein' and k.startswith('Boden_'): mi = 'MI_Boden'
            if o == 'Stein' and k in ('Ornament', 'Torrahmen', 'Thron', 'Altar', 'Sarkophag'): mi = 'MI_Prunk'
            if fig: mi = f'MI_{p}_{o}' if o in ('Metall', 'Gold', 'Leder', 'Kette', 'Stoff') else 'MI_K_Glut' if o == 'Glut' else mi
            if k[:4] == 'Hub_': mi = 'MI_Wasser' if k == 'Hub_Wasser' else 'MI_HubBoden' if o == 'Stein' and k in ('Hub_Boden', 'Hub_Becken') else 'MI_Pfeiler' if o == 'Stein' and k == 'Hub_Pfeiler' else SLOT_HUB.get(o, mi)
            if k in ('Stumpf', 'Handschuh'): mi = dict(Stoff='MI_Verband', Metall='MI_R_Metall', Glut='MI_HubGlut')[o]
            if k[:6] == 'Mauer_':
                mi = stadtstoff(k, o, mi) if k.startswith(FERN) or k in NAH else SLOT_MAUER.get(o, mi)
                mi = {('Mauer_Boden_A', 'Stein'): 'MI_MauerBoden', ('Mauer_Boden_B', 'Stein'): 'MI_MauerBoden', ('Mauer_Plattform', 'Stein'): 'MI_MauerBoden', ('Mauer_Aschebecken', 'Wachs'): 'MI_MauerAsche', ('Mauer_Strauch', 'Wachs'): 'MI_Stroh', ('Mauer_Beter_A', 'Knochen'): 'MI_Beter', ('Mauer_Beter_B', 'Knochen'): 'MI_Beter', ('Mauer_Leichenbaum', 'Knochen'): 'MI_Leiche', ('Mauer_Teleportstein', 'Glut'): 'MI_Rune', ('Mauer_Teleportstein', 'Stein'): 'MI_Hub', ('Mauer_Scherbe', 'Stein'): 'MI_Scherbe', ('Mauer_Scherbe', 'Metall'): 'MI_Scherbe', ('Mauer_Fahne', 'Stoff'): 'MI_MauerFahne'}.get((k, o), mi)
            if k[:2] == 'G_' or k in ('Speer_frei', 'Hellebarde_frei', 'Pfeil_frei'): mi = 'MI_G_Klinge' if o == 'Metall' and k.endswith('_frei') else f'MI_G_{o}'
            if k[:9] == 'Prothese_': mi = dict(Metall='MI_K_Metall', Gold='MI_R_Gold', Leder='MI_R_Leder')[o]
            if o == 'Metall' and 'chwert' in k: mi = f'MI_{p}_Klinge'
            if o == 'Glut' and k in ('Feuerschale', 'Wandfackel', 'Aschealtar'): mi = 'MI_Asche'
            for vor, tab in VOLK.items():
                if k.startswith(vor): mi = tab.get(o) or SLOT_VOLK.get(o, mi)
            if k in ('Turm_Treppe', 'Turm_Gelaender', 'Turm_GelaenderS') and o == 'Stein': mi = 'MI_Mauer'
            if k == 'Turm_Schwelle' and o == 'Stein': mi = 'MI_MauerBoden'
            s.set_editor_property('material_interface', unreal.load_asset(f'{W}/Mat/{mi}')); neu.append(s)
        a.set_editor_property('static_materials', neu); ns = a.get_editor_property('nanite_settings'); ns.set_editor_property('enabled', k not in ('Nebelwand', 'Banner', 'Flasche', 'Mauer_Fahne') and not k.startswith('Glas_')); a.set_editor_property('nanite_settings', ns); EL.save_loaded_asset(a); b = a.get_bounding_box(); sage(n, [str(x.get_editor_property('material_slot_name')) for x in neu], [round(x) for x in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)])
    sage('Netze fertig, Fehler:', fehlt)
if 'nackt' in TEIL: # Koerper ohne Ruestung: Netz aus koerper.py bekommt die Gewichte der Gliederpuppe. Braucht -EnablePlugins=GeometryScripting (WR_ZUSATZ)
    GA, GB = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_BoneWeights; q = unreal.load_asset(W + '/SKM_Koerper'); voll = unreal.DynamicMesh(); R_ = GA.copy_mesh_from_skeletal_mesh(q, voll, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD()); sage('Puppe gelesen', R_, voll.get_triangle_count())
    for sm, ziel in (('SM_J_Haut', 'SKM_Nackt'), ('SM_J_Leib', 'SKM_Jaeger')):
        d = unreal.DynamicMesh(); R_ = GA.copy_mesh_from_static_mesh_v2(unreal.load_asset(f'{W}/Netze/{sm}'), d, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL)); sage(sm, R_, d.get_triangle_count())
        try: R_ = GB.transfer_bone_weights_from_mesh(voll, d)
        except TypeError as x: sage('Hinweis', str(x)[:300]); R_ = GB.transfer_bone_weights_from_mesh(voll, d, unreal.GeometryScriptTransferBoneWeightsOptions())
        p = f'{W}/{ziel}'
        if EL.does_asset_exist(p): EL.delete_asset(p)
        a = EL.duplicate_asset(W + '/SKM_Koerper', p); o = unreal.GeometryScriptCopyMeshToAssetOptions(); R_ = GA.copy_mesh_to_skeletal_mesh(d, a, o, unreal.GeometryScriptMeshWriteLOD()); sage(ziel, R_)
        L = a.get_editor_property('materials'); neu = []
        for s in L: s.set_editor_property('material_interface', unreal.load_asset(f'{W}/Mat/M_Haut')); neu.append(s)
        a.set_editor_property('materials', neu); EL.save_loaded_asset(a); b = a.get_bounds(); sage(ziel, 'fertig', len(neu), b.origin, b.box_extent)
if 'osricleib' in TEIL: # eine Haut mit Fell, Mantel und Riemen; sie bekommt die Gewichte der Gliederpuppe und behaelt ihre eigenen Stoffe. Braucht -EnablePlugins=GeometryScripting (WR_ZUSATZ)
    GA, GB = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_BoneWeights; q = unreal.load_asset(W + '/SKM_Koerper'); voll = unreal.DynamicMesh(); GA.copy_mesh_from_skeletal_mesh(q, voll, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    st_ = unreal.load_asset(f'{W}/Netze/SM_Osric_Leib'); d = unreal.DynamicMesh(); R_ = GA.copy_mesh_from_static_mesh_v2(st_, d, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD(lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL)); sage('Osric_Leib', R_, d.get_triangle_count())
    try: GB.transfer_bone_weights_from_mesh(voll, d)
    except TypeError: GB.transfer_bone_weights_from_mesh(voll, d, unreal.GeometryScriptTransferBoneWeightsOptions())
    p = W + '/SKM_Osric'
    if EL.does_asset_exist(p): EL.delete_asset(p)
    a = EL.duplicate_asset(W + '/SKM_Koerper', p); stoffe = [s.get_editor_property('material_interface') for s in st_.get_editor_property('static_materials')]; namen = [s.get_editor_property('material_slot_name') for s in st_.get_editor_property('static_materials')]; o = unreal.GeometryScriptCopyMeshToAssetOptions()
    for k_, v_ in dict(replace_materials=True, new_materials=stoffe, new_material_slot_names=namen).items():
        try: o.set_editor_property(k_, v_)
        except Exception as x: sage('Hinweis', k_, str(x)[:200])
    R_ = GA.copy_mesh_to_skeletal_mesh(d, a, o, unreal.GeometryScriptMeshWriteLOD()); EL.save_loaded_asset(a); b = a.get_bounds(); sage('SKM_Osric', R_, [str(s.get_editor_property('material_slot_name')) + '=' + (s.get_editor_property('material_interface').get_name() if s.get_editor_property('material_interface') else '-') for s in a.get_editor_property('materials')], b.origin, b.box_extent); EL.delete_asset(f'{W}/Netze/SM_Osric_Leib')
if 'inventar' in TEIL: exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'inventar_einbau.py'), encoding='utf8').read())
if 'drache' in TEIL: # Sunfyre: eigene Bilder, eigene Stoffe, Netz mit drei Stufen. Braucht keinen anderen Teil
    SC, SN, SM = ST.SAMPLERTYPE_COLOR, ST.SAMPLERTYPE_NORMAL, ST.SAMPLERTYPE_MASKS
    for f in sorted(glob.glob(B + 'drache/tex/T_D_*.png')):
        n = os.path.basename(f)[:-4]
        if n.endswith('_H'): continue
        t = lade(f, W + '/Bilder', n)
        if not t: sage('FEHLER', n); continue
        for k, v in (dict(srgb=False, compression_settings=TC.TC_NORMALMAP, lod_group=unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP) if n[-2:] == '_N' else dict(srgb=False, compression_settings=TC.TC_MASKS, lod_group=unreal.TextureGroup.TEXTUREGROUP_CHARACTER) if n[-2:] == '_M' else dict(srgb=True, compression_settings=TC.TC_BC7, lod_group=unreal.TextureGroup.TEXTUREGROUP_CHARACTER)).items(): t.set_editor_property(k, v)
        EL.save_loaded_asset(t); sage('Bild', n)
    DB = lambda n: dict(Farbe=f'T_D_{n}_D', Normale=f'T_D_{n}_N', Maske=f'T_D_{n}_M')
    def dreifach(m, n): uv = m.e('TextureCoordinate'); return m.t('Farbe', f'T_D_{n}_D', SC, uv), m.t('Normale', f'T_D_{n}_N', SN, uv), m.t('Maske', f'T_D_{n}_M', SM, uv)
    # Gold: Schiller am flachen Rand in Gruenblau, etwas Eigenlicht aus der Grundfarbe, damit es im Dunkeln Gold bleibt
    m = Mat('M_D_Gold'); d, n, k = dreifach(m, 'Schuppen')
    c = m.hlsl('float f=1-saturate(dot(normalize(N),normalize(V))); float r=f*f*f; float3 ir=lerp(Schiller.rgb,Schiller2.rgb,saturate(.5+.5*sin(f*7+M.g*9))); float s=saturate(r*Schillern*M.b); Rau=clamp(M.g*Rauheit,.08,1); Met=saturate(M.b*Metall); Ao=lerp(1,M.r,.85); Licht=D*M.r*(Eigenlicht*(.45+1.6*r)); return lerp(D*Ton.rgb,ir,s);', dict(D=(d, 'RGB'), M=(k, 'RGB'), N=m.e('PixelNormalWS'), V=m.e('CameraVectorWS'), Ton=m.f('Ton', 1, 1, 1, 1), Schiller=m.f('Schiller', .16, .62, .56, 1), Schiller2=m.f('Schiller2', .95, .62, .30, 1), Schillern=m.z('Schillern', .38), Rauheit=m.z('Rauheit', 1), Metall=m.z('Metall', 1), Eigenlicht=m.z('Eigenlicht', .03)), 'float3', (('Rau', 'float'), ('Met', 'float'), ('Ao', 'float'), ('Licht', 'float3')))
    for a, p in (('return', 'BASE_COLOR'), ('Rau', 'ROUGHNESS'), ('Met', 'METALLIC'), ('Ao', 'AMBIENT_OCCLUSION'), ('Licht', 'EMISSIVE_COLOR')): m.an((c, a), p)
    m.an(m.hlsl('return normalize(float3(N.xy*Kraft,N.z));', dict(N=(n, 'RGB'), Kraft=m.z('Normalkraft', 1)), 'float3'), 'NORMAL'); m.fertig('SKELETAL_MESH')
    # Flughaut: eine Lage, von beiden Seiten sichtbar, Licht scheint durch (Maske B), Adern und Knochen bleiben dunkel
    m = Mat('M_D_Flughaut', two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE); d, n, k = dreifach(m, 'Flug')
    c = m.hlsl('float f=1-saturate(abs(dot(normalize(N),normalize(V)))); float r=f*f*f; Rau=clamp(M.g*Rauheit,.1,1); Ao=lerp(1,M.r,.7); Durch=pow(saturate(D),1.25)*Durchfarbe.rgb*(M.b*Durchlass); Licht=D*M.b*Eigenlicht; return lerp(D,Schiller.rgb,saturate(r*Schillern));', dict(D=(d, 'RGB'), M=(k, 'RGB'), N=m.e('PixelNormalWS'), V=m.e('CameraVectorWS'), Schiller=m.f('Schiller', .40, .62, .64, 1), Schillern=m.z('Schillern', .30), Durchfarbe=m.f('Durchfarbe', 1.25, .92, .86, 1), Durchlass=m.z('Durchlass', 1.5), Rauheit=m.z('Rauheit', 1), Eigenlicht=m.z('Eigenlicht', .012)), 'float3', (('Rau', 'float'), ('Ao', 'float'), ('Durch', 'float3'), ('Licht', 'float3')))
    for a, p in (('return', 'BASE_COLOR'), ('Rau', 'ROUGHNESS'), ('Ao', 'AMBIENT_OCCLUSION'), ('Durch', 'SUBSURFACE_COLOR'), ('Licht', 'EMISSIVE_COLOR')): m.an((c, a), p)
    m.an((n, 'RGB'), 'NORMAL'); m.fertig('SKELETAL_MESH')
    m = Mat('M_D_Auge'); d, n, k = dreifach(m, 'Auge'); c = m.hlsl('Rau=M.g; return D*M.b*Glut;', dict(D=(d, 'RGB'), M=(k, 'RGB'), Glut=m.z('Glut', .5)), 'float3', (('Rau', 'float'),)); m.an((d, 'RGB'), 'BASE_COLOR'); m.an((c, 'return'), 'EMISSIVE_COLOR'); m.an((c, 'Rau'), 'ROUGHNESS'); m.an((n, 'RGB'), 'NORMAL'); m.fertig('SKELETAL_MESH')
    abl('MI_D_Schuppen', 'M_D_Gold', DB('Schuppen')); abl('MI_D_Bauch', 'M_D_Gold', DB('Bauch')); abl('MI_D_Kopf', 'M_D_Gold', DB('Kopf'), Schillern=.28); abl('MI_D_Horn', 'M_D_Gold', DB('Horn'), Schillern=.06, Eigenlicht=.015); abl('MI_D_Flughaut', 'M_D_Flughaut', DB('Flug')); abl('MI_D_Auge', 'M_D_Auge', DB('Auge'))
    # Das alte Netz samt Skelett loescht ue.sh vor dem Start. Im laufenden Editor geloescht, bleiben seine Slots im neuen haengen
    op = unreal.FbxImportUI(); op.import_mesh = True; op.import_as_skeletal = True; op.import_materials = False; op.import_textures = False; op.import_animations = False; op.create_physics_asset = False; op.automated_import_should_detect_type = False; op.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH; d = op.skeletal_mesh_import_data
    for k, v in dict(convert_scene=True, force_front_x_axis=False, import_uniform_scale=1., vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items(): d.set_editor_property(k, v)
    a = lade(B + 'fbx/SKM_Drache.fbx', W + '/Drache', 'SKM_Drache', op, unreal.FbxFactory())
    for i in (1, 2):
        if unreal.SkeletalMeshEditorSubsystem.import_lod(a, i, B + f'fbx/SKM_Drache_LOD{i}.fbx') != i: sage('FEHLER LOD', i)
    try:
        su = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        for i, g in ((1, .28), (2, .08)): su.set_lod_properties(a, i, {'ScreenSize': f'(Default={g})'})
    except Exception as e: sage('LOD-Groessen nicht gesetzt', e)
    neu = []
    for s in a.get_editor_property('materials'): o = str(s.get_editor_property('material_slot_name')).split('.')[0]; s.set_editor_property('material_interface', unreal.load_asset(f'{W}/Mat/MI_D_{o}')); neu.append(s); sage('Drache', o)
    a.set_editor_property('materials', neu); EL.save_loaded_asset(a); EL.save_loaded_asset(a.get_editor_property('skeleton')); b = a.get_bounds(); sage('Drache Mitte', b.origin, 'halbe Groesse', b.box_extent, a.get_editor_property('skeleton').get_name(), 'LODs', unreal.SkeletalMeshEditorSubsystem.get_lod_count(a))
if 'anim' in TEIL:
    sk = unreal.load_asset('/Game/Characters/Mannequins/Meshes/SK_Mannequin'); me = unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple'); REF = json.load(open(B + 'skelett.json'))['ref']
    for wer in 'RLKMGO':
        if not os.path.exists(B + f'anim_{wer}.json'): continue
        D = json.load(open(B + f'anim_{wer}.json')); NA = D['namen']
        for n, c in D['clips'].items():
            if NUR and not any(fnmatch.fnmatchcase(n, x) for x in NUR): continue
            p = f'{W}/Anim/A_{n}'; 
            if EL.does_asset_exist(p): EL.delete_asset(p)
            fa = unreal.AnimSequenceFactory(); fa.set_editor_property('target_skeleton', sk); fa.set_editor_property('preview_skeletal_mesh', me); a = AT.create_asset(f'A_{n}', W + '/Anim', unreal.AnimSequence, fa); q = c['bilder']; z = len(q); k = a.get_editor_property('controller') if hasattr(a, 'controller') else a.controller; k.open_bracket(unreal.Text('WR'), False); k.set_frame_rate(unreal.FrameRate(30, 1), False); k.set_number_of_frames(unreal.FrameNumber(z - 1), False); V = unreal.Vector; Q = unreal.Quat; eins = [V(1, 1, 1)] * z
            for i, b in enumerate(NA):
                if i and max(abs(q[t][i][j] - REF[i][j]) for t in range(0, z, max(1, z // 12)) for j in range(7)) < 1e-4: continue
                k.add_bone_curve(b, False); k.set_bone_track_keys(b, [V(*q[t][i][:3]) for t in range(z)], [Q(*q[t][i][3:]) for t in range(z)], eins, False)
            k.close_bracket(False); a.set_editor_property('retarget_source_asset', None) if False else None; EL.save_loaded_asset(a); sage(n, z, round(a.get_play_length(), 3))
    sage('Bewegungen fertig')
if 'ton' in TEIL:
    for f in sorted(glob.glob(B + 'ton/*.wav')):
        n = os.path.basename(f)[:-4]
        if NUR and not any(fnmatch.fnmatchcase(n, x) for x in NUR): continue
        s = lade(f, W + '/Ton', n)
        if not s: sage('FEHLER', n); continue
        s.set_editor_property('looping', '_L_' in n); s.set_editor_property('compression_quality', 60); EL.save_loaded_asset(s)
    sage('Ton fertig')
if 'koerper' in TEIL:
    p = W + '/SKM_Koerper'
    if EL.does_asset_exist(p): EL.delete_asset(p)
    a = EL.duplicate_asset('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple', p); a.set_editor_property('post_process_anim_blueprint', None); L = a.get_editor_property('materials'); neu = []
    for s in L: s.set_editor_property('material_interface', unreal.load_asset(f'{W}/Mat/MI_R_Koerper')); neu.append(s)
    a.set_editor_property('materials', neu); EL.save_loaded_asset(a); sage('Koerper', len(neu))
if 'spur' in TEIL: pass
