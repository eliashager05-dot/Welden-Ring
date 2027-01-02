"""Stimme des Koenigs: roh1-6.wav (Windows-Stimme Stefan, siehe stimme_roh.ps1) -> tief, breit, aus dem Helm, mit Kathedralenhall"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
arg = sys.argv[1:]; sys.argv = sys.argv[:1] + ['nichts']
q = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ton.py'), encoding='utf8').read().split('\nfor k in sys.argv')[0]; exec(q)
def lies(p):
    with wave.open(p) as w: x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768; r = w.getframerate(); x = x.reshape(-1, w.getnchannels()).mean(1)
    a = np.where(np.abs(x) > .012)[0]; return x[max(0, a[0] - r // 50):a[-1] + r // 12], r
def tempo(x, r, f): i = np.arange(0, len(x) - 1, f * r / SR); return np.interp(i, np.arange(len(x)), x)  # langsamer = tiefer
def koernig(x, f, g=.060):
    """Tonhoehe mal f bei gleicher Dauer, in ueberlappenden Koernern"""
    n = int(g * SR); h = n // 4; w = np.hanning(n); y = np.zeros(len(x) + 2 * n); s = np.zeros_like(y)
    for m in range(0, len(x), h):
        best = 0
        if m > n: # Koern so verschieben, dass es zur bisherigen Welle passt
            z = y[m:m + h]; k = [np.dot(z, np.interp(m + d + np.arange(h) * f, np.arange(len(x)), x, 0, 0)) for d in range(-300, 301, 12)]; best = range(-300, 301, 12)[int(np.argmax(k))]
        y[m:m + n] += np.interp(m + best + np.arange(n) * f, np.arange(len(x)), x, 0, 0) * w; s[m:m + n] += w
    return (y / np.maximum(s, .2))[:len(x)]
def grund(x):
    """mittlere Grundfrequenz"""
    F = []; n = int(.05 * SR)
    for i in range(0, len(x) - 2 * n, n):
        k = x[i:i + 2 * n]; 
        if np.abs(k).max() < .15 * np.abs(x).max(): continue
        c = np.correlate(k, k[:n], 'valid'); a, b = int(SR / 220), int(SR / 38); F.append(SR / (a + c[a:b].argmax()))
    return np.median(F)
# f Groesse des Koerpers (kleiner = groesserer Kehlraum), t Tonhoehe dazu, u Unterton, k Knurren, h Hall, z Verzerrung
def koenig(x, r, f=.76, t=1, u=.35, k=.05, h=.12, z=1.15):
    v = tempo(x, r, f); v = v / np.abs(v).max(); v = koernig(v, t) if t < 1 else v; v = v / np.abs(v).max(); a = tief(np.abs(v), 30); n = np.arange(len(v)) / SR
    y = v.copy()
    if u: w = tief(koernig(v, .5), 260); y += u * w / np.abs(w).max()
    if k: w = band(rausch(n[-1] + .01)[:len(v)] * a * (1 + .8 * np.sin(2 * pi * 31 * n)), 90, 700); y += k * w / np.abs(w).max()
    y = np.tanh(y * z); y = y + .30 * band(y, 80, 200) + .55 * hoch(y, 1500, 2); y = hoch(tief(y, 9000), 42)
    return hall(np.r_[y, np.zeros(int(.25 * SR))], 2.0, h, 3000) if h else y
if __name__ == '__main__':
    if 'osric' in arg:  # die Bestie spricht: groesserer Kehlraum, mehr Knurren, offener Himmel statt Kathedrale (Rohfassung: stimme_roh.ps1)
        for i in range(1, 8): x, r = lies(f'D:/WeldenRing_Cache/bau/stimme/osric{i}.wav'); x = x / np.abs(x).max(); raus(f'Osric{i}', koenig(x, r, f=.80, t=.90, u=.55, k=.16, h=.07, z=1.5), .95)
        sys.exit()
    for i in range(1, 7):
        x, r = lies(f'D:/WeldenRing_Cache/bau/stimme/roh{i}.wav'); x = x / np.abs(x).max(); raus(f'Vladek{i}', koenig(x, r), .95)
