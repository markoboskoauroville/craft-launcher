"""Every brand file of our Craft launcher fork, drawn from real type (Inter, OFL): the orange Greek alpha mark,
the 'Mantra Craft' wordmark, the logo parts and the app-icon set. Same file names and view boxes as upstream's,
so no code that loads them changes. Usage: python3 -I make_fork_brand.py <repo> <alpha-icon-1024.png> <alpha-icon.svg> [<small-icon-1024.png> <weight> <small-weight>]
The small icon (64 px and less) and the menu-bar mark may be one step heavier than the master, to stay readable."""
import sys, os, subprocess, shutil, tempfile
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from PIL import Image

repo, icon_png, icon_svg = sys.argv[1:4]
small_png = sys.argv[4] if len(sys.argv) > 4 else icon_png
WEIGHT = float(sys.argv[5]) if len(sys.argv) > 5 else 600
SMALL_WEIGHT = float(sys.argv[6]) if len(sys.argv) > 6 else WEIGHT
FONT = os.path.join(repo, "assets/fonts/Inter-Variable.ttf")
COPPER, INK_DARK, INK_LIGHT, WHITE = "#e9853b", "#0b0b0c", "#f2f1ee", "#ffffff"
def font(w): return instantiateVariableFont(TTFont(FONT), {"wght": w, "opsz": 32})
F_ALPHA, F_SMALL, F_TEXT = font(WEIGHT), font(SMALL_WEIGHT), font(min(WEIGHT, 450))

def glyph_run(f, text, size, x, baseline):
    """[(svg_d, contours)] for each glyph of text, in a y-down space."""
    gs, cmap, hmtx, upm = f.getGlyphSet(), f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    k, out = size / upm, []
    for ch in text:
        name = cmap[ord(ch)]
        t = (k, 0, 0, -k, x, baseline)
        sp = SVGPathPen(gs); gs[name].draw(TransformPen(sp, t))
        rp = RecordingPen(); gs[name].draw(TransformPen(rp, t))
        if sp.getCommands(): out.append((sp.getCommands(), flatten(rp.value)))
        x += hmtx[name][0] * k
    return out, x

def bounds(f, text, size):
    gs, cmap = f.getGlyphSet(), f.getBestCmap(); bp = BoundsPen(gs); gs[cmap[ord(text)]].draw(bp)
    k = size / f["head"].unitsPerEm; x0, y0, x1, y1 = bp.bounds; return x0*k, y0*k, x1*k, y1*k

def flatten(ops):
    res, cur, last = [], [], None
    for op, pts in ops:
        if op == "moveTo": cur = [pts[0]]; last = pts[0]
        elif op == "lineTo": cur.append(pts[0]); last = pts[0]
        elif op == "qCurveTo":
            ctrl, end, seq = list(pts[:-1]), pts[-1], [last]
            for i, c in enumerate(ctrl):
                seq.append(c)
                if i < len(ctrl) - 1: seq.append(((c[0]+ctrl[i+1][0])/2, (c[1]+ctrl[i+1][1])/2))
            seq.append(end)
            for i in range(0, len(seq) - 2, 2):
                a, b, c = seq[i], seq[i+1], seq[i+2]
                for j in range(1, 17):
                    t = j / 16; cur.append(((1-t)**2*a[0]+2*(1-t)*t*b[0]+t*t*c[0], (1-t)**2*a[1]+2*(1-t)*t*b[1]+t*t*c[1]))
            last = end
        elif op == "curveTo":
            a, (b, c, e) = last, pts
            for j in range(1, 25):
                t = j / 24; m = 1 - t
                cur.append((m**3*a[0]+3*m*m*t*b[0]+3*m*t*t*c[0]+t**3*e[0], m**3*a[1]+3*m*m*t*b[1]+3*m*t*t*c[1]+t**3*e[1]))
            last = e
        elif op in ("closePath", "endPath"): res.append(cur); cur = []
    return res

def raster(parts, vb, W, H, SS=4):
    """Nonzero-winding fill of [(contours, hex)] in viewBox vb onto a W x H RGBA image."""
    vx, vy, vw, vh = vb; sx, sy = W*SS/vw, H*SS/vh
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for contours, col in parts:
        edges = []
        for c in contours:
            pts = [((p[0]-vx)*sx, (p[1]-vy)*sy) for p in c]
            for i in range(len(pts)):
                (xa, ya), (xb, yb) = pts[i], pts[(i+1) % len(pts)]
                if ya != yb: edges.append((xa, ya, xb, yb, 1 if yb > ya else -1))
        E = np.array(edges, float); arr = np.zeros((H*SS, W*SS), np.uint8)
        lo, hi = np.minimum(E[:,1], E[:,3]), np.maximum(E[:,1], E[:,3])
        for y in range(H*SS):
            yc = y + .5; sel = (yc >= lo) & (yc < hi)
            if not sel.any(): continue
            e = E[sel]; xs = e[:,0] + (yc-e[:,1])*(e[:,2]-e[:,0])/(e[:,3]-e[:,1]); o = np.argsort(xs); xs, d = xs[o], e[o][:,4]; w = 0
            for i in range(len(xs)-1):
                w += d[i]
                if w: arr[y, max(int(round(xs[i])),0):max(int(round(xs[i+1])),0)] = 255
        m = Image.fromarray(arr, "L").resize((W, H), Image.LANCZOS)
        layer = Image.new("RGBA", (W, H), tuple(int(col[i:i+2], 16) for i in (1, 3, 5)) + (0,)); layer.putalpha(m)
        img = Image.alpha_composite(img, layer)
    return img

def svg(vb, groups, label):
    body = "\n".join(f'  <path fill="{col}" d="{d}"/>' for d, col in groups)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f"{v:g}" for v in vb)}" role="img" aria-label="{label}">\n  <title>{label}</title>\n{body}\n</svg>\n'

def alpha_in_box(cx, cy, h, f=None):
    f = f or F_ALPHA
    x0, y0, x1, y1 = bounds(f, "α", 1000); k = h / (y1 - y0); size = 1000 * k
    x = cx - (x0 + x1) / 2 * k; base = cy + (y0 + y1) / 2 * k
    return glyph_run(f, "α", size, x, base)[0]

w = lambda p, s: open(os.path.join(repo, p), "w").write(s)
# ---- the mark: square view box of upstream, alpha centred
MVB = (-10, -19.42, 136.34, 136.34); mcx, mcy = MVB[0]+MVB[2]/2, MVB[1]+MVB[3]/2
mark = alpha_in_box(mcx, mcy, 96)
for p, col in (("docs/brand/artcraft-mark.svg", COPPER), ("docs/brand/artcraft-mark-black.svg", INK_DARK), ("assets/logo-parts/a.svg", WHITE)):
    w(p, svg(MVB, [(d, col) for d, _ in mark], "Mantra Craft Launcher"))
mc = [c for _, cs in mark for c in cs]
raster([(mc, COPPER)], MVB, 1024, 1024).save(os.path.join(repo, "docs/brand/artcraft-mark.png"))
raster([(mc, INK_DARK)], MVB, 1024, 1024).save(os.path.join(repo, "docs/brand/artcraft-mark-black.png"))
ms = [c for _, cs in alpha_in_box(mcx, mcy, 96, F_SMALL) for c in cs]
raster([(ms, "#000000")], MVB, 44, 44).save(os.path.join(repo, "docs/brand/artcraft-mark-black-44.png"))   # macOS template
raster([(ms, COPPER)], MVB, 64, 64).save(os.path.join(repo, "docs/brand/artcraft-mark-64.png"))
# ---- the wordmark: alpha + 'Mantra Craft', upstream's view box
WVB = (-4, -4, 1038.05, 108)
wa = alpha_in_box(52, 50, 100)
cap = 76; size = cap / 0.727; text, end = glyph_run(F_TEXT, "Mantra Craft", size, 0, 0)
scale = min(1.0, (1030 - 130) / end); size *= scale
text, end = glyph_run(F_TEXT, "Mantra Craft", size, 130, 50 + cap * scale / 2)
for p, a_col, t_col in (("docs/brand/artcraft-logo.svg", COPPER, INK_DARK), ("docs/brand/artcraft-logo-white.svg", COPPER, INK_LIGHT)):
    w(p, svg(WVB, [(d, a_col) for d, _ in wa] + [(d, t_col) for d, _ in text], "Mantra Craft"))
    raster([([c for _, cs in wa for c in cs], a_col), ([c for _, cs in text for c in cs], t_col)], WVB, 3200, 333).save(os.path.join(repo, p[:-4] + ".png"))
w("assets/logo-parts/wordmark-a.svg", svg(WVB, [(d, WHITE) for d, _ in wa], "Mantra Craft"))
w("assets/logo-parts/wordmark-letters.svg", svg(WVB, [(d, WHITE) for d, _ in text], "Mantra Craft"))
# ---- the app icon set, from the 1024 master
ic = Image.open(icon_png).convert("RGBA"); sm = Image.open(small_png).convert("RGBA"); pick = lambda px: sm if px <= 64 else ic; A = os.path.join(repo, "assets/app-icon")
ic.save(os.path.join(A, "artcraft-launcher-1024.png"))
shutil.copy(icon_svg, os.path.join(A, "artcraft-launcher.svg")); shutil.copy(icon_svg, os.path.join(A, "hicolor/scalable/apps/ai.storyteller.artcraft-launcher.svg"))
for s in (16, 24, 32, 48, 64, 128, 256, 512):
    pick(s).resize((s, s), Image.LANCZOS).save(os.path.join(A, f"hicolor/{s}x{s}/apps/ai.storyteller.artcraft-launcher.png"))
ico = [pick(s).resize((s, s), Image.LANCZOS) for s in (16, 24, 32, 48, 64, 128, 256)]
ico[-1].save(os.path.join(A, "artcraft-launcher.ico"), append_images=ico[:-1], sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
tmp = tempfile.mkdtemp(); iset = os.path.join(tmp, "a.iconset"); os.makedirs(iset)
for s in (16, 32, 128, 256, 512):
    pick(s).resize((s, s), Image.LANCZOS).save(f"{iset}/icon_{s}x{s}.png"); pick(s*2).resize((s*2, s*2), Image.LANCZOS).save(f"{iset}/icon_{s}x{s}@2x.png")
subprocess.run(["iconutil", "-c", "icns", iset, "-o", os.path.join(A, "artcraft-launcher.icns")], check=True)
print("brand files written")
