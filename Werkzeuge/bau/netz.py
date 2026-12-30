"""Kleiner Baukasten fuer Geometrie: reine numpy-Netze, Rauschen, Ausgabe ueber Blender. Masse in Metern, Blender-Achsen (Z oben)."""
import numpy as np, zlib, struct
from math import pi, sin, cos

# ---------- Rauschen ----------
def _h(ix, iy, iz, s):
    k = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 2147483647 + s * 1274126177) & 0xffffffff
    k = ((k ^ (k >> 13)) * 1274126177) & 0xffffffff
    k = ((k ^ (k >> 16)) * 2246822519) & 0xffffffff
    return ((k ^ (k >> 15)) & 0xffffff) / 0xffffff
def rausch(P, f=1.0, s=0):
    """Wertrauschen in -1..1 an Punkten P (n,3)"""
    q = np.asarray(P, float) * f; i = np.floor(q); u = q - i; u = u * u * u * (u * (u * 6 - 15) + 10); i = i.astype(np.int64)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (u[:, 0] if a else 1 - u[:, 0]) * (u[:, 1] if b else 1 - u[:, 1]) * (u[:, 2] if c else 1 - u[:, 2])
                r = r + w * _h(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, s)
    return r * 2 - 1
def fbm(P, f=1.0, o=4, s=0, g=.5):
    r = 0; a = 1; n = 0
    for k in range(o): r = r + a * rausch(P, f * 2.03 ** k, s + k * 17); n += a; a *= g
    return r / n
def glatt(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------- Netz ----------
class Netz:
    """V (n,3), F Liste von Vierecken/Dreiecken als (m,4) mit -1 fuer Dreiecke, C (n,3) Farbe: R Vertiefung(1=offen) G Kante B Zufall, M (m,) Material"""
    def __init__(s, V=None, F=None, C=None, M=None):
        s.V = np.zeros((0, 3)) if V is None else np.asarray(V, float); s.F = np.zeros((0, 4), int) if F is None else np.asarray(F, int)
        if s.F.shape[1] == 3: s.F = np.c_[s.F, -np.ones(len(s.F), int)]
        s.C = np.tile([1., 0., .5], (len(s.V), 1)) if C is None else np.asarray(C, float)
        s.M = np.zeros(len(s.F), int) if M is None else (np.full(len(s.F), M) if np.isscalar(M) else np.asarray(M, int))
        s.UV = None
    def kopie(s): n = Netz(s.V.copy(), s.F.copy(), s.C.copy(), s.M.copy()); n.UV = None if s.UV is None else s.UV.copy(); return n
    def mat(s, m): s.M[:] = m; return s
    def zufall(s, z): s.C[:, 2] = z; return s
    def schieb(s, *v): s.V = s.V + np.array(v if len(v) == 3 else v[0], float); return s
    def skal(s, *v):
        v = np.array(v if len(v) == 3 else [v[0]] * 3, float); s.V = s.V * v
        if np.prod(v) < 0: s.dreh_um()
        return s
    def dreh_um(s):
        F = s.F.copy(); t = F[:, 3] < 0; F[~t] = F[~t][:, ::-1]; F[t, :3] = F[t, :3][:, ::-1]; s.F = F
        if s.UV is not None: U = s.UV.copy(); U[~t] = U[~t][:, ::-1]; U[t, :3] = U[t, :3][:, ::-1]; s.UV = U
        return s
    def rot(s, achse, grad, um=(0, 0, 0)):
        s.V = (s.V - np.array(um)) @ R(achse, grad).T + np.array(um); return s
    def matr(s, M, t=(0, 0, 0)): s.V = s.V @ np.asarray(M).T + np.array(t); return s
    def spiegel(s, a): v = [1, 1, 1]; v[a] = -1; return s.skal(*v)
    def normalen(s):
        q = s.V[s.F[:, :3]]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); d = s.F[:, 3] >= 0
        q2 = s.V[s.F[:, 3]]; n2 = np.cross(q[:, 2] - q[:, 0], q2 - q[:, 0]); n = n + np.where(d[:, None], n2, 0)
        N = np.zeros_like(s.V)
        for k in range(3): np.add.at(N, s.F[:, k], n)
        np.add.at(N, s.F[d, 3], n[d]); return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
    def rauh(s, staerke, f=2., o=4, seed=0, auf=None):
        """verschiebt entlang der Normalen; auf = Maske"""
        d = fbm(s.V, f, o, seed) * staerke
        if auf is not None: d = d * auf
        s.V = s.V + s.normalen() * d[:, None]; return s
    def __add__(s, o): return summe([s, o])

def R(achse, grad):
    a = np.array({'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[achse] if isinstance(achse, str) else achse, float); a = a / np.linalg.norm(a); g = np.radians(grad)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + sin(g) * K + (1 - cos(g)) * K @ K
def summe(L):
    L = [n for n in L if n is not None and len(n.V)]; o = 0; V = []; F = []; C = []; M = []; U = []; uv = any(n.UV is not None for n in L)
    for n in L:
        f = n.F.copy(); f[f >= 0] += o; o += len(n.V); V.append(n.V); F.append(f); C.append(n.C); M.append(n.M)
        if uv: U.append(n.UV if n.UV is not None else kasten_uv(n))
    r = Netz(np.vstack(V), np.vstack(F), np.vstack(C), np.concatenate(M)); r.UV = np.vstack(U) if uv else None; return r

def gitter(nu, nv, zu_u=False, zu_v=False):
    """Vierecke fuer ein Punktgitter [u][v]"""
    i, j = np.meshgrid(np.arange(nu if zu_u else nu - 1), np.arange(nv if zu_v else nv - 1), indexing='ij'); i = i.ravel(); j = j.ravel()
    a = lambda x, y: (x % nu) * nv + (y % nv); return np.c_[a(i, j), a(i + 1, j), a(i + 1, j + 1), a(i, j + 1)]
def flaeche(P, zu_u=False, zu_v=False, **k): P = np.asarray(P, float); return Netz(P.reshape(-1, 3), gitter(P.shape[0], P.shape[1], zu_u, zu_v), **k)

def quader(l, b, h, fase=.02, n=None, zufall=.5, rauh=0., seed=0, f=2., masch=.08):
    """Abgerundeter Quader um die Mitte. Kantenmaske und Unregelmaessigkeit sind schon drin."""
    d = np.array([l, b, h]) / 2; fase = min(fase, d.min() * .95); V = []; F = []; o = 0
    def reihe(k):
        m = max(2, int(np.ceil(2 * (d[k] - fase) / masch))) if n is None else n
        m = min(m, 60); inn = np.linspace(-(d[k] - fase), d[k] - fase, m + 1); return np.r_[-d[k], -d[k] + fase * .35, inn, d[k] - fase * .35, d[k]]
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3; ru, rv = reihe(u), reihe(v); G = np.stack(np.meshgrid(ru, rv, indexing='ij'), -1)
        for vz in (1, -1):
            P = np.zeros(G.shape[:2] + (3,)); P[..., u] = G[..., 0]; P[..., v] = G[..., 1]; P[..., a] = vz * d[a]; g = gitter(len(ru), len(rv)); V.append(P.reshape(-1, 3)); F.append((g if vz > 0 else g[:, ::-1]) + o); o += P.size // 3
    V = np.vstack(V); F = np.vstack(F); k = np.round(V / 1e-6).astype(np.int64); _, idx, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); V = V[idx]; F = inv.ravel()[F]
    c = np.clip(V, -(d - fase), d - fase); r = V - c; L = np.linalg.norm(r, axis=1, keepdims=True); V = c + np.where(L > 1e-9, r / np.maximum(L, 1e-9) * fase, 0)
    kante = (np.sum(np.abs(r) > 1e-6, axis=1) > 1).astype(float); N = Netz(V, F); N.C[:, 1] = kante; N.C[:, 2] = zufall
    if rauh:
        q = V + seed * 7.31; e = fbm(q, f, 4, seed); N.V = V + N.normalen() * (e * rauh - kante * np.maximum(0, fbm(q, f * 2.5, 2, seed + 5)) * rauh * 2.2)[:, None]
    return N
def drehteil(profil, n=48, bogen=2 * pi, m=0):
    """Profil [(r,z)] um Z"""
    p = np.array(profil, float); w = np.arange(n) / n * bogen if bogen >= 2 * pi - 1e-6 else np.linspace(0, bogen, n)
    P = np.stack([np.outer(np.cos(w), p[:, 0]), np.outer(np.sin(w), p[:, 0]), np.tile(p[:, 1], (n, 1))], -1); return flaeche(P, zu_u=bogen >= 2 * pi - 1e-6, M=m)
def zug(pfad, profil, zu_profil=True, zu_pfad=False, oben=(0, 0, 1), skal=None, m=0, kappen=True):
    """Zieht ein 2D-Profil [(a,b)] einen Pfad entlang; a zeigt seitlich, b in Richtung 'oben'"""
    p = np.array(pfad, float); q = np.array(profil, float)
    if zu_pfad: T = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else: T = np.gradient(p, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; O = np.tile(np.array(oben, float), (len(p), 1)) if np.ndim(oben) == 1 else np.array(oben, float)
    S = np.cross(T, O); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-12; B = np.cross(S, T); k = np.ones(len(p)) if skal is None else np.array(skal, float)
    P = p[:, None] + S[:, None] * (q[None, :, 0:1] * k[:, None, None]) + B[:, None] * (q[None, :, 1:2] * k[:, None, None]); N = flaeche(P, zu_u=zu_pfad, zu_v=zu_profil, M=m)
    if kappen and zu_profil and not zu_pfad:
        o = len(N.V); a = len(q); V = np.vstack([N.V, p[0], p[-1]]); i = np.arange(a); j = (i + 1) % a; e = (len(p) - 1) * a
        D = np.r_[np.c_[np.full(a, o), i, j, -np.ones(a, int)], np.c_[np.full(a, o + 1), e + j, e + i, -np.ones(a, int)]]; N = Netz(V, np.vstack([N.F, D]), None, m)
    v = N.V[N.F[:, :3]]; c = v.mean(1) - np.repeat(p.mean(0)[None], len(v), 0); return richte(N)
def richte(N):
    """Dreht alle Flaechen nach aussen, falls das Netz geschlossen und umgestuelpt ist"""
    f = N.F; a, b, c = N.V[f[:, 0]], N.V[f[:, 1]], N.V[f[:, 2]]; vol = np.einsum('ij,ij->i', a, np.cross(b, c)).sum(); d = f[:, 3] >= 0
    a, b, c = N.V[f[d, 0]], N.V[f[d, 2]], N.V[f[d, 3]]; vol += np.einsum('ij,ij->i', a, np.cross(b, c)).sum(); return N.dreh_um() if vol < 0 else N
def kreis(r, n=12, r2=None): w = np.arange(n) / n * 2 * pi; return np.c_[np.cos(w) * r, np.sin(w) * (r2 or r)]
def rohr(pfad, r, n=10, m=0, skal=None, **k):
    p = np.array(pfad, float); t = p[-1] - p[0]; o = (0, 0, 1) if abs(t[2]) < .9 * np.linalg.norm(t) + 1e-9 else (1, 0, 0); return zug(p, kreis(r, n), oben=k.pop('oben', o), skal=skal, m=m, **k)
def kugel(r=1., n=24, m=0): t = np.linspace(-pi / 2, pi / 2, n // 2 + 1); return drehteil(np.c_[np.maximum(np.cos(t), 1e-4) * r, np.sin(t) * r], n, m=m)

def huelle(f, lo, hi, n):
    """Oberflaeche einer Distanzfunktion f(P)<0 als glattes Netz (surface nets). n = Zellen auf der laengsten Seite"""
    lo = np.array(lo, float); hi = np.array(hi, float); h = (hi - lo).max() / n; k = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + h * np.arange(k[i]) for i in range(3)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); W = np.concatenate([f(x) for x in np.array_split(G.reshape(-1, 3), max(1, G.size // 1500000))]).reshape(k)
    I = W < 0; c = k - 1; S = np.zeros(tuple(c) + (3,)); Z = np.zeros(tuple(c)); 
    def sl(d): return tuple(slice(d[i], d[i] + c[i]) for i in range(3))
    for a in range(3):
        for p in (0, 1):
            for q in (0, 1):
                d0 = [0, 0, 0]; d0[(a + 1) % 3] = p; d0[(a + 2) % 3] = q; d1 = list(d0); d1[a] = 1; A, B = W[sl(d0)], W[sl(d1)]; x = (A < 0) != (B < 0)
                t = np.where(x, A / np.where(x, A - B, 1), 0); v = np.zeros(tuple(c) + (3,)); v[..., (a + 1) % 3] = p; v[..., (a + 2) % 3] = q; v[..., a] = t; S += v * x[..., None]; Z += x
    da = Z > 0; nr = -np.ones(tuple(c), int); nr[da] = np.arange(da.sum()); ij = np.argwhere(da); V = lo + (ij + S[da] / Z[da][:, None]) * h; F = []
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3; s0 = [slice(1, c[i]) for i in range(3)]; s0[a] = slice(0, c[a]); s1 = list(s0); s1[a] = slice(1, c[a] + 1); A = I[tuple(s0)]; B = I[tuple(s1)]
        for x, um in ((A & ~B, False), (~A & B, True)):
            e = np.argwhere(x); e[:, u] += 1; e[:, v] += 1
            def z(p, q): w = e.copy(); w[:, u] -= p; w[:, v] -= q; return nr[w[:, 0], w[:, 1], w[:, 2]]
            Q = np.c_[z(1, 1), z(0, 1), z(0, 0), z(1, 0)]; F.append(Q[:, ::-1] if um else Q)
    return Netz(V, np.vstack(F))
def vereine(a, b, k=.0):
    if k <= 0: return np.minimum(a, b)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def kapsel(P, a, b, r1, r2=None):
    a = np.array(a, float); b = np.array(b, float); d = b - a; t = np.clip((P - a) @ d / (d @ d), 0, 1); r = r1 + ((r1 if r2 is None else r2) - r1) * t; return np.linalg.norm(P - a - t[:, None] * d, axis=1) - r
def ellipsoid(P, c, r): r = np.array(r, float); q = (P - np.array(c)) / r; k = np.linalg.norm(q, axis=1); return (k - 1) * r.min()

def kasten_uv(N, dichte=.5):
    """UV je Ecke aus der Hauptrichtung der Flaeche: 1 Einheit Textur = 1/dichte Meter"""
    q = N.V[np.maximum(N.F, 0)]; n = np.abs(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])); a = n.argmax(1); z = (N.C[N.F[:, 0], 2] * 7.13)[:, None]; U = np.zeros((len(N.F), 4, 2))
    for k, (u, v) in enumerate(((1, 2), (0, 2), (0, 1))): m = a == k; U[m] = np.stack([q[m][..., u], q[m][..., v]], -1) * dichte + z[m][:, None] * [1, .37]
    return U

# ---------- Ausgabe ----------
def nach_blender(N, name, mats=('M',), dichte=.5):
    import bpy
    t = N.F[:, 3] < 0; anz = np.where(t, 3, 4); maske = N.F >= 0; li = N.F[maske]; me = bpy.data.meshes.new(name)
    me.vertices.add(len(N.V)); me.vertices.foreach_set('co', N.V.astype(np.float32).ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li.astype(np.int32)); me.polygons.add(len(N.F))
    me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(anz)[:-1]].astype(np.int32))
    for m in mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set('material_index', N.M.astype(np.int32)); U = N.UV if N.UV is not None else kasten_uv(N, dichte); uv = me.uv_layers.new(name='UV'); uv.data.foreach_set('uv', U[maske].astype(np.float32).ravel())
    c = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); c.data.foreach_set('color', np.c_[N.C, np.ones(len(N.C))][li].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(N.F), bool)); me.update(calc_edges=True); me.validate(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def fbx(o, pfad):
    import bpy
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=pfad, use_selection=True, object_types={'MESH'}, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', use_mesh_modifiers=False, bake_anim=False, colors_type='LINEAR', use_tspace=False)
def png(pfad, A):
    """A (h,w,1|3|4) float 0..1 oder uint8"""
    A = np.asarray(A); A = A if A.dtype == np.uint8 else (np.clip(A, 0, 1) * 255 + .5).astype(np.uint8); A = A[..., None] if A.ndim == 2 else A; h, w, c = A.shape
    k = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff); roh = np.c_[np.zeros((h, 1), np.uint8), A.reshape(h, -1)].tobytes()
    open(pfad, 'wb').write(b'\x89PNG\r\n\x1a\n' + k(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0)) + k(b'IDAT', zlib.compress(roh, 4)) + k(b'IEND', b''))
