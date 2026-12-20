"""Orange Greek alpha app icon for our Craft launcher: real type (Inter, OFL) -> SVG master + 1024 PNG.
Usage: python3 make_alpha_icon.py <Inter-Variable.ttf> <outdir> [weight]"""
import sys, os
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.boundsPen import BoundsPen
from PIL import Image, ImageDraw, ImageFilter, ImageChops

src, out = sys.argv[1], sys.argv[2]; wght = float(sys.argv[3]) if len(sys.argv) > 3 else 600
os.makedirs(out, exist_ok=True)
f = instantiateVariableFont(TTFont(src), {"wght": wght, **({"opsz": 32} if "opsz" in [a.axisTag for a in TTFont(src)["fvar"].axes] else {})})
gs = f.getGlyphSet(); name = f.getBestCmap()[0x03B1]; g = gs[name]
bp = BoundsPen(gs); g.draw(bp); x0, y0, x1, y1 = bp.bounds
S = 1024; TILE = (100, 100, 924, 924); R = 185                 # Apple macOS grid: 824 tile, 100 margin
target_h = 430                                                   # alpha height on the tile
k = target_h / max(y1 - y0, (x1 - x0) * 0.9)
w, h = (x1 - x0) * k, (y1 - y0) * k
ox, oy = (S - w) / 2 - x0 * k, (S + h) / 2 + y0 * k             # font y up -> svg y down
BG, LINE, C1, C2, C3 = "#171411", "#3b3229", "#ffb56b", "#e9853b", "#b65a1f"

# --- SVG master (vector) ---
sp = SVGPathPen(gs); g.draw(sp); d = sp.getCommands()
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}">
  <title>Mantra Craft Launcher</title>
  <defs>
    <linearGradient id="cu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C1}"/><stop offset=".55" stop-color="{C2}"/><stop offset="1" stop-color="{C3}"/></linearGradient>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="28"/></filter>
  </defs>
  <rect x="{TILE[0]}" y="{TILE[1]}" width="824" height="824" rx="{R}" fill="{BG}" stroke="{LINE}" stroke-width="4"/>
  <g transform="translate({ox:.2f} {oy:.2f}) scale({k:.5f} {-k:.5f})">
    <path d="{d}" fill="{C2}" opacity=".45" filter="url(#glow)"/>
    <path d="{d}" fill="url(#cu)" fill-rule="nonzero"/>
  </g>
</svg>
'''
open(f"{out}/alpha-icon.svg", "w").write(svg)

# --- raster 1024 (4x supersampled, even-odd by XOR of contours) ---
SS = 4
def contours():
    rp = RecordingPen(); g.draw(rp); cur = []; res = []
    def T(p): return ((ox + p[0] * k) * SS, (oy - p[1] * k) * SS)
    last = None
    for op, pts in rp.value:
        if op == "moveTo": cur = [T(pts[0])]; last = pts[0]
        elif op == "lineTo": cur.append(T(pts[0])); last = pts[0]
        elif op == "qCurveTo":
            # expand implied on-curve points
            ctrl = list(pts[:-1]); end = pts[-1]; seq = [last]
            for i, c in enumerate(ctrl):
                seq.append(c)
                if i < len(ctrl) - 1: seq.append(((c[0]+ctrl[i+1][0])/2, (c[1]+ctrl[i+1][1])/2))
            seq.append(end)
            for i in range(0, len(seq) - 2, 2):
                a, b, c = seq[i], seq[i+1], seq[i+2]
                for t in [j / 16 for j in range(1, 17)]:
                    cur.append(T(((1-t)**2*a[0]+2*(1-t)*t*b[0]+t*t*c[0], (1-t)**2*a[1]+2*(1-t)*t*b[1]+t*t*c[1])))
            last = end
        elif op == "curveTo":
            a = last; b, c, e = pts
            for t in [j / 24 for j in range(1, 25)]:
                mt = 1 - t
                cur.append(T((mt**3*a[0]+3*mt*mt*t*b[0]+3*mt*t*t*c[0]+t**3*e[0], mt**3*a[1]+3*mt*mt*t*b[1]+3*mt*t*t*c[1]+t**3*e[1])))
            last = e
        elif op in ("closePath", "endPath"): res.append(cur); cur = []
    return res
# true nonzero-winding scanline fill (the glyph is one self-crossing outline)
def nonzero_mask(cs, size):
    import numpy as np
    W = size; arr = np.zeros((W, W), np.uint8); edges = []
    for c in cs:
        for i in range(len(c)):
            (xa, ya), (xb, yb) = c[i], c[(i+1) % len(c)]
            if ya != yb: edges.append((xa, ya, xb, yb, 1 if yb > ya else -1))
    E = np.array(edges, float)
    for y in range(W):
        yc = y + .5
        lo, hi = np.minimum(E[:,1], E[:,3]), np.maximum(E[:,1], E[:,3])
        sel = (yc >= lo) & (yc < hi)
        if not sel.any(): continue
        e = E[sel]; xs = e[:,0] + (yc - e[:,1]) * (e[:,2] - e[:,0]) / (e[:,3] - e[:,1])
        order = np.argsort(xs); xs, d = xs[order], e[order][:,4]; wnd = 0
        for i in range(len(xs) - 1):
            wnd += d[i]
            if wnd != 0: arr[y, max(int(round(xs[i])),0):max(int(round(xs[i+1])),0)] = 255
    return Image.fromarray(arr, "L")
mask = nonzero_mask(contours(), S*SS)
mask = mask.resize((S, S), Image.LANCZOS)
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
tile = Image.new("L", (S*SS, S*SS), 0); ImageDraw.Draw(tile).rounded_rectangle([v*SS for v in TILE], R*SS, fill=255)
tile = tile.resize((S, S), Image.LANCZOS)
hexrgb = lambda h: tuple(int(h[i:i+2], 16) for i in (1, 3, 5))
img.paste(Image.new("RGBA", (S, S), hexrgb(LINE) + (255,)), (0, 0), tile)
inner = Image.new("L", (S*SS, S*SS), 0); ImageDraw.Draw(inner).rounded_rectangle([(TILE[0]+4)*SS, (TILE[1]+4)*SS, (TILE[2]-4)*SS, (TILE[3]-4)*SS], (R-4)*SS, fill=255)
img.paste(Image.new("RGBA", (S, S), hexrgb(BG) + (255,)), (0, 0), inner.resize((S, S), Image.LANCZOS))
glow = Image.new("RGBA", (S, S), hexrgb(C2) + (0,)); glow.putalpha(mask.filter(ImageFilter.GaussianBlur(28)).point(lambda v: int(v * .45)))
img = Image.alpha_composite(img, glow)
grad = Image.new("RGBA", (S, S)); top, bot = (oy - h), oy
def lerp(a, b, t): return tuple(int(a[i] + (b[i]-a[i]) * t) for i in range(3))
gd = ImageDraw.Draw(grad)
for y in range(S):
    t = min(max((y - top) / (bot - top), 0), 1)
    col = lerp(hexrgb(C1), hexrgb(C2), t / .55) if t < .55 else lerp(hexrgb(C2), hexrgb(C3), (t - .55) / .45)
    gd.line([(0, y), (S, y)], fill=col + (255,))
grad.putalpha(mask); img = Image.alpha_composite(img, grad)
img.save(f"{out}/alpha-icon-1024.png")
# tray template (black, 44 px) and colour mark (64 px): the alpha alone, tight
crop = mask.crop(mask.getbbox()); side = max(crop.size); sq = Image.new("L", (side, side), 0); sq.paste(crop, ((side-crop.size[0])//2, (side-crop.size[1])//2))
for px, col, fn in ((44, (0, 0, 0), "alpha-mark-black-44.png"), (64, hexrgb(C2), "alpha-mark-64.png")):
    a = sq.resize((int(px*.86),)*2, Image.LANCZOS); t = Image.new("L", (px, px), 0); t.paste(a, ((px-a.size[0])//2,)*2)
    m = Image.new("RGBA", (px, px), col + (0,)); m.putalpha(t); m.save(f"{out}/{fn}")
print("ok", out, f"glyph={name}", f"wght={wght}")
