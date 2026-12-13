"""Things thumbnails need that are drawn in code (no stock image, no trademark): icons, arrows, bursts,
hand-drawn circles, charts, devices, maps, stick figures, money. Each function returns an RGBA image."""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from common import color, DATA, fetch, warn
import fonts

SS = 4  # supersampling for clean edges


def _canvas(w, h, ss=SS):
    im = Image.new("RGBA", (max(1, int(w * ss)), max(1, int(h * ss))), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _down(im, w, h):
    return im.resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)


def gradient(w, h, stops, angle=90):
    """Linear gradient image. stops = [c1, c2, ...]; angle 90 = top->bottom, 0 = left->right."""
    cs = [np.array(color(c), np.float32) for c in stops]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    t = (x / max(1, w - 1)) * math.cos(a) + (y / max(1, h - 1)) * math.sin(a)
    t = (t - t.min()) / max(1e-6, t.max() - t.min())
    n = len(cs) - 1
    out = np.zeros((h, w, 4), np.float32)
    for i in range(n):
        lo, hi = i / n, (i + 1) / n
        m = ((t >= lo) & (t <= hi))[..., None]
        k = ((t - lo) / (hi - lo))[..., None]
        out = np.where(m, cs[i] * (1 - k) + cs[i + 1] * k, out)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")


def radial(w, h, c_in, c_out, center=(0.5, 0.45), radius=0.75):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((x / w - center[0]) * (w / h)) ** 2 + (y / h - center[1]) ** 2) / radius
    t = np.clip(d, 0, 1)[..., None] ** 1.2
    arr = np.array(color(c_in), np.float32) * (1 - t) + np.array(color(c_out), np.float32) * t
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")


def fill_with(mask, fill):
    """Colour an L mask with a solid colour or {"gradient": [...], "angle": 90}."""
    w, h = mask.size
    if isinstance(fill, dict) and "gradient" in fill:
        im = gradient(w, h, fill["gradient"], fill.get("angle", 90))
    else:
        im = Image.new("RGBA", (w, h), color(fill))
    a = ImageChops.multiply(im.split()[-1], mask)
    im.putalpha(a)
    return im


# ------------------------------------------------------------------ icons
GLYPHS = ["play", "check", "cross", "up", "down", "plus", "minus", "question", "exclaim", "star", "heart", "bolt", "fire",
          "warning", "eye", "lock", "dollar", "search", "bell", "film", "note", "mic", "camera", "cursor", "crown", "clock",
          "arrow", "trend_up", "trend_down", "user", "chat", "code", "sparkle"]
BADGE_COLORS = {"check": "#2fc24a", "cross": "#e53935", "up": "#2fc24a", "down": "#e53935", "plus": "#2fc24a", "minus": "#e53935",
                "question": "#f5a623", "exclaim": "#e53935", "warning": "#ffc107", "play": "#ff0033", "star": "#ffc107",
                "heart": "#ff2d55", "bolt": "#ffcc00", "fire": "#ff6a00", "dollar": "#2fc24a", "trend_up": "#2fc24a",
                "trend_down": "#e53935"}


def _glyph(d, S, name, col):
    """Draw a white-ish glyph centred in an S x S square."""
    c = col
    L = S * 0.075  # line width
    if name == "play":
        d.polygon([(S * .36, S * .26), (S * .36, S * .74), (S * .76, S * .5)], fill=c)
    elif name == "check":
        d.line([(S * .26, S * .52), (S * .43, S * .69), (S * .75, S * .33)], fill=c, width=int(L * 1.3), joint="curve")
    elif name == "cross":
        d.line([(S * .3, S * .3), (S * .7, S * .7)], fill=c, width=int(L * 1.3)); d.line([(S * .7, S * .3), (S * .3, S * .7)], fill=c, width=int(L * 1.3))
    elif name in ("up", "down"):
        k = 1 if name == "up" else -1; cy = S * .5
        d.polygon([(S * .5, cy - k * S * .3), (S * .75, cy - k * S * .02), (S * .25, cy - k * S * .02)], fill=c)
        d.rectangle([S * .41, min(cy - k * S * .05, cy + k * S * .3), S * .59, max(cy - k * S * .05, cy + k * S * .3)], fill=c)
    elif name == "plus":
        d.rectangle([S * .42, S * .24, S * .58, S * .76], fill=c); d.rectangle([S * .24, S * .42, S * .76, S * .58], fill=c)
    elif name == "minus":
        d.rectangle([S * .24, S * .42, S * .76, S * .58], fill=c)
    elif name in ("question", "exclaim", "dollar"):
        ch = {"question": "?", "exclaim": "!", "dollar": "$"}[name]
        f = fonts.get("Poppins", int(S * .62), 900); bb = f.getbbox(ch)
        d.text((S * .5 - (bb[0] + bb[2]) / 2, S * .52 - (bb[1] + bb[3]) / 2), ch, font=f, fill=c)
    elif name in ("star", "sparkle"):
        n, ro, ri = (5, .4, .17) if name == "star" else (4, .42, .1)
        pts = [(S * .5 + math.cos(math.pi * i / n - math.pi / 2) * S * (ro if i % 2 == 0 else ri),
                S * .52 + math.sin(math.pi * i / n - math.pi / 2) * S * (ro if i % 2 == 0 else ri)) for i in range(2 * n)]
        d.polygon(pts, fill=c)
    elif name == "heart":
        d.ellipse([S * .2, S * .26, S * .52, S * .56], fill=c); d.ellipse([S * .48, S * .26, S * .8, S * .56], fill=c)
        d.polygon([(S * .215, S * .46), (S * .785, S * .46), (S * .5, S * .8)], fill=c)
    elif name == "bolt":
        d.polygon([(S * .56, S * .14), (S * .26, S * .56), (S * .47, S * .56), (S * .41, S * .86), (S * .74, S * .42), (S * .53, S * .42)], fill=c)
    elif name == "fire":
        pts = []
        for i in range(60):
            t = i / 60 * 2 * math.pi
            r = .3 + .06 * math.sin(3 * t)
            x = .5 + math.sin(t) * r * .85; y = .6 - math.cos(t) * r * (1.25 if math.cos(t) > 0 else .7)
            pts.append((S * x, S * y))
        d.polygon(pts, fill=c)
    elif name == "warning":
        d.polygon([(S * .5, S * .16), (S * .88, S * .82), (S * .12, S * .82)], fill=c)
        d.rectangle([S * .46, S * .38, S * .54, S * .62], fill=(0, 0, 0, 255)); d.ellipse([S * .455, S * .67, S * .545, S * .76], fill=(0, 0, 0, 255))
    elif name == "eye":
        up = [(S * (.06 + .88 * t / 40), S * (.5 - .3 * math.sin(math.pi * t / 40))) for t in range(41)]
        lo = [(S * (.06 + .88 * t / 40), S * (.5 + .3 * math.sin(math.pi * t / 40))) for t in range(40, -1, -1)]
        d.polygon(up + lo, fill=c)
        d.ellipse([S * .3, S * .3, S * .7, S * .7], fill=(0, 0, 0, 0)); d.ellipse([S * .39, S * .39, S * .61, S * .61], fill=c)
    elif name == "lock":
        d.rounded_rectangle([S * .24, S * .44, S * .76, S * .82], S * .06, fill=c)
        d.arc([S * .32, S * .16, S * .68, S * .6], 180, 360, fill=c, width=int(L))
        d.line([(S * .32, S * .38), (S * .32, S * .46)], fill=c, width=int(L)); d.line([(S * .68, S * .38), (S * .68, S * .46)], fill=c, width=int(L))
    elif name == "search":
        d.ellipse([S * .2, S * .2, S * .62, S * .62], outline=c, width=int(L)); d.line([(S * .56, S * .56), (S * .8, S * .8)], fill=c, width=int(L * 1.3))
    elif name == "bell":
        d.pieslice([S * .24, S * .2, S * .76, S * .74], 180, 360, fill=c); d.rectangle([S * .24, S * .46, S * .76, S * .66], fill=c)
        d.polygon([(S * .18, S * .7), (S * .82, S * .7), (S * .76, S * .62), (S * .24, S * .62)], fill=c); d.ellipse([S * .43, S * .7, S * .57, S * .82], fill=c)
    elif name == "film":
        d.rounded_rectangle([S * .18, S * .24, S * .82, S * .76], S * .06, outline=c, width=int(L))
        for k in range(4):
            d.rectangle([S * (.26 + .14 * k), S * .3, S * (.32 + .14 * k), S * .36], fill=c)
            d.rectangle([S * (.26 + .14 * k), S * .64, S * (.32 + .14 * k), S * .7], fill=c)
    elif name == "note":
        d.ellipse([S * .25, S * .58, S * .47, S * .78], fill=c); d.rectangle([S * .42, S * .22, S * .49, S * .68], fill=c)
        d.polygon([(S * .49, S * .22), (S * .72, S * .3), (S * .72, S * .42), (S * .49, S * .34)], fill=c)
    elif name == "mic":
        d.rounded_rectangle([S * .38, S * .16, S * .62, S * .58], S * .12, fill=c)
        d.arc([S * .28, S * .3, S * .72, S * .7], 0, 180, fill=c, width=int(L * .8)); d.line([(S * .5, S * .7), (S * .5, S * .84)], fill=c, width=int(L * .8))
    elif name == "camera":
        d.rounded_rectangle([S * .16, S * .32, S * .84, S * .78], S * .07, fill=c); d.rectangle([S * .36, S * .24, S * .6, S * .34], fill=c)
        d.ellipse([S * .36, S * .4, S * .64, S * .68], fill=(0, 0, 0, 255)); d.ellipse([S * .42, S * .46, S * .58, S * .62], fill=c)
    elif name == "cursor":
        d.polygon([(S * .3, S * .14), (S * .3, S * .78), (S * .45, S * .63), (S * .56, S * .86), (S * .65, S * .82), (S * .54, S * .59), (S * .74, S * .58)], fill=c)
    elif name == "crown":
        d.polygon([(S * .16, S * .72), (S * .16, S * .32), (S * .34, S * .5), (S * .5, S * .22), (S * .66, S * .5), (S * .84, S * .32), (S * .84, S * .72)], fill=c)
    elif name == "clock":
        d.ellipse([S * .18, S * .18, S * .82, S * .82], outline=c, width=int(L)); d.line([(S * .5, S * .5), (S * .5, S * .3)], fill=c, width=int(L * .8))
        d.line([(S * .5, S * .5), (S * .65, S * .6)], fill=c, width=int(L * .8))
    elif name == "arrow":
        d.rectangle([S * .18, S * .42, S * .6, S * .58], fill=c); d.polygon([(S * .56, S * .24), (S * .84, S * .5), (S * .56, S * .76)], fill=c)
    elif name in ("trend_up", "trend_down"):
        pts = [(S * .16, S * .72), (S * .38, S * .5), (S * .52, S * .6), (S * .8, S * .3)]
        if name == "trend_down":
            pts = [(x, S - y) for x, y in pts]
        d.line(pts, fill=c, width=int(L), joint="curve")
        tip = pts[-1]; dx, dy = pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]; a = math.atan2(dy, dx); r = S * .13
        d.polygon([(tip[0] + math.cos(a) * r * .6, tip[1] + math.sin(a) * r * .6),
                   (tip[0] + math.cos(a + 2.3) * r, tip[1] + math.sin(a + 2.3) * r), (tip[0] + math.cos(a - 2.3) * r, tip[1] + math.sin(a - 2.3) * r)], fill=c)
    elif name == "user":
        d.ellipse([S * .36, S * .16, S * .64, S * .44], fill=c); d.pieslice([S * .2, S * .5, S * .8, S * 1.1], 180, 360, fill=c)
    elif name == "chat":
        d.rounded_rectangle([S * .16, S * .22, S * .84, S * .66], S * .1, fill=c); d.polygon([(S * .3, S * .6), (S * .3, S * .82), (S * .48, S * .64)], fill=c)
    elif name == "code":
        d.line([(S * .38, S * .3), (S * .2, S * .5), (S * .38, S * .7)], fill=c, width=int(L), joint="curve")
        d.line([(S * .62, S * .3), (S * .8, S * .5), (S * .62, S * .7)], fill=c, width=int(L), joint="curve")
    else:
        warn(f"unknown icon glyph '{name}'. Known: {', '.join(GLYPHS)}. Or use an emoji layer.")


def icon(name, size, style="badge", col=None, bg=None, glyph_col="#ffffff"):
    """style: 'badge' (coloured circle + white glyph), 'plain' (glyph only, in col), 'tile' (flat rounded square),
    'app' (glossy 3D app tile, bg = [top, bottom] colours), 'youtube' (red rounded rectangle + white play)."""
    S = size * SS
    if style == "youtube" or (name == "play" and style == "badge" and bg is None):
        h = int(S * .7); im = Image.new("RGBA", (S, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, S - 1, h - 1], int(h * .28), fill=color(bg or col or "#ff0033"))
        d.polygon([(S * .41, h * .3), (S * .41, h * .7), (S * .64, h * .5)], fill=color(glyph_col))
        return _down(im, size, size * .7)
    if style == "app":
        top, bot = [color(c) for c in (bg or ["#ff5a4a", "#c8101a"])]
        im = Image.new("RGBA", (S, int(S * 1.06)), (0, 0, 0, 0))
        m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, int(S * .06), S - 1, int(S * 1.06) - 1], int(S * .24), fill=255)
        im.paste(tuple(int(v * .6) for v in bot[:3]) + (255,), (0, 0), m)
        body = gradient(S, S, [top, bot], 90)
        mb = Image.new("L", (S, S), 0); ImageDraw.Draw(mb).rounded_rectangle([0, 0, S - 1, S - 1], int(S * .24), fill=255)
        im.paste(body, (0, 0), mb)
        gl = Image.new("L", (S, S), 0); ImageDraw.Draw(gl).ellipse([-S * .2, -S * .6, S * 1.2, S * .4], fill=60)
        sheen = Image.new("RGBA", (S, S), (255, 255, 255, 0)); sheen.putalpha(ImageChops.multiply(gl.filter(ImageFilter.GaussianBlur(S * .05)), mb))
        im.alpha_composite(sheen)
        g = Image.new("RGBA", (S, S), (0, 0, 0, 0)); _glyph(ImageDraw.Draw(g), S, name, color(glyph_col))
        im.alpha_composite(g)
        return _down(im, size, size * 1.06)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if style == "badge":
        d.ellipse([0, 0, S - 1, S - 1], fill=color(bg or col or BADGE_COLORS.get(name, "#2f80ff")))
        _glyph(d, S, name, color(glyph_col))
    elif style == "tile":
        d.rounded_rectangle([0, 0, S - 1, S - 1], int(S * .22), fill=color(bg or col or BADGE_COLORS.get(name, "#2f80ff")))
        _glyph(d, S, name, color(glyph_col))
    else:
        _glyph(d, S, name, color(col or "#ffffff"))
    return _down(im, size, size)


# ------------------------------------------------------------------ arrows, bursts, scribbles
def _bezier(p0, p1, p2, n=80):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / n for i in range(n + 1))]


def arrow_layer(W, H, start, end, bend=0.25, width=18, col="#ff2a2a", head=2.6, taper=True, outline=None, hand=False):
    """Curved (bend != 0) or straight arrow on a W x H transparent layer. bend = sideways bulge as a share of length.
    outline = {"width": 8, "color": "#fff"} draws a border around it (the 'sticker' look)."""
    s = 2
    (x0, y0), (x1, y1) = start, end
    L = math.hypot(x1 - x0, y1 - y0) or 1
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    mid = ((x0 + x1) / 2 + nx * bend * L, (y0 + y1) / 2 + ny * bend * L)
    pts = _bezier((x0, y0), mid, (x1, y1))
    hl = width * head
    # stop the shaft where the head begins
    acc, cut = 0, len(pts) - 1
    for i in range(len(pts) - 1, 0, -1):
        acc += math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
        if acc >= hl * .7:
            cut = i; break
    rng = random.Random(7)

    def draw(d, extra, c):
        shaft = pts[:cut + 1]
        for i in range(len(shaft) - 1):
            t = i / max(1, len(shaft) - 1)
            w = (width * (.55 + .45 * t) if taper else width) + extra * 2
            j = (rng.uniform(-1, 1) * width * .04) if hand else 0
            a, b = shaft[i], shaft[i + 1]
            d.line([(a[0] * s + j, a[1] * s), (b[0] * s + j, b[1] * s)], fill=c, width=max(1, int(w * s)))
            d.ellipse([b[0] * s - w * s / 2, b[1] * s - w * s / 2, b[0] * s + w * s / 2, b[1] * s + w * s / 2], fill=c)
        tip = pts[-1]; base = pts[cut]
        ang = math.atan2(tip[1] - base[1], tip[0] - base[0])
        hw = hl * .62 + extra * 1.6; tx, ty = tip[0] + math.cos(ang) * extra * 1.4, tip[1] + math.sin(ang) * extra * 1.4
        bx, by = tip[0] - math.cos(ang) * (hl + extra), tip[1] - math.sin(ang) * (hl + extra)
        d.polygon([(tx * s, ty * s), ((bx + math.cos(ang + math.pi / 2) * hw) * s, (by + math.sin(ang + math.pi / 2) * hw) * s),
                   ((bx - math.cos(ang + math.pi / 2) * hw) * s, (by - math.sin(ang + math.pi / 2) * hw) * s)], fill=c)

    im = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if outline:
        draw(d, outline.get("width", 6), color(outline.get("color", "#ffffff")))
    draw(d, 0, color(col))
    return im.resize((W, H), Image.LANCZOS)


def burst(w, h, n=14, inner=0.62, fill="#ffd400", stroke=None, seed=3, jitter=0.12):
    """Comic 'explosion' star behind a word."""
    im, d = _canvas(w, h)
    rng = random.Random(seed)
    cx, cy = w * SS / 2, h * SS / 2
    pts = []
    for i in range(n * 2):
        a = math.pi * i / n - math.pi / 2
        r = (1 if i % 2 == 0 else inner) * (1 + rng.uniform(-jitter, jitter))
        pts.append((cx + math.cos(a) * r * w * SS / 2 * .98, cy + math.sin(a) * r * h * SS / 2 * .98))
    if stroke:
        sw = stroke.get("width", 6) * SS
        d.polygon(pts, fill=color(stroke.get("color", "#000")))
        sc = [(cx + (x - cx) * (1 - sw / (w * SS / 2)), cy + (y - cy) * (1 - sw / (h * SS / 2))) for x, y in pts]
        d.polygon(sc, fill=color(fill))
    else:
        d.polygon(pts, fill=color(fill))
    return _down(im, w, h)


def scribble_circle(w, h, col="#ff2a2a", width=10, turns=1.15, seed=5):
    """Hand-drawn highlight ring (the red circle around the important thing)."""
    pad = width * 2
    im, d = _canvas(w + pad * 2, h + pad * 2)
    rng = random.Random(seed)
    cx, cy = (w / 2 + pad) * SS, (h / 2 + pad) * SS
    pts, n = [], 160
    a0 = rng.uniform(0, 2 * math.pi)
    for i in range(int(n * turns) + 1):
        t = i / n
        a = a0 + t * 2 * math.pi
        r = 1 + .035 * math.sin(3 * a + rng.uniform(-.2, .2)) + (t - .5) * .06
        pts.append((cx + math.cos(a) * w / 2 * SS * r, cy + math.sin(a) * h / 2 * SS * r))
    d.line(pts, fill=color(col), width=int(width * SS), joint="curve")
    for p in (pts[0], pts[-1]):
        d.ellipse([p[0] - width * SS / 2, p[1] - width * SS / 2, p[0] + width * SS / 2, p[1] + width * SS / 2], fill=color(col))
    return _down(im, w + pad * 2, h + pad * 2), pad


# ------------------------------------------------------------------ charts
def chart(w, h, values, kind="line", col="#2fe05a", fill=True, width=8, dot=True, bars_gap=0.25, grid=None):
    im, d = _canvas(w, h, 2)
    S = 2
    v = [float(x) for x in values] or [0, 1]
    lo, hi = min(v + [0]) if kind == "bar" else min(v), max(v)
    rng = (hi - lo) or 1
    pad = width * 2
    if grid:
        for k in range(1, 4):
            y = h * k / 4 * S
            d.line([(0, y), (w * S, y)], fill=color(grid), width=S)
    if kind == "bar":
        n = len(v); bw = w / n
        for i, val in enumerate(v):
            x0 = (i * bw + bw * bars_gap / 2) * S; x1 = ((i + 1) * bw - bw * bars_gap / 2) * S
            y0 = (h - (val - lo) / rng * (h - pad)) * S
            d.rounded_rectangle([x0, y0, x1, h * S], int(bw * .12 * S), fill=color(col))
        return _down(im, w, h)
    pts = [(pad + i / (len(v) - 1) * (w - pad * 2), pad + (1 - (val - lo) / rng) * (h - pad * 2)) for i, val in enumerate(v)]
    if fill:
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in pts] + [(pts[-1][0] * S, h * S), (pts[0][0] * S, h * S)], fill=255)
        c = color(col)
        g = gradient(im.width, im.height, [c[:3] + (150,), c[:3] + (0,)], 90)
        g.putalpha(ImageChops.multiply(g.split()[-1], m))
        im.alpha_composite(g)
    d.line([(x * S, y * S) for x, y in pts], fill=color(col), width=int(width * S), joint="curve")
    if dot:
        x, y = pts[-1]; r = width * 1.4
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=color(col))
    return _down(im, w, h)


# ------------------------------------------------------------------ devices (screen = an image fitted inside)
def fit_cover(img, w, h, focus=(0.5, 0.5)):
    s = max(w / img.width, h / img.height)
    im = img.resize((max(1, math.ceil(img.width * s)), max(1, math.ceil(img.height * s))), Image.LANCZOS)
    x0 = int(min(max(0, im.width * focus[0] - w / 2), im.width - w)); y0 = int(min(max(0, im.height * focus[1] - h / 2), im.height - h))
    return im.crop((x0, y0, x0 + w, y0 + h))


def _rmask(w, h, r):
    m = Image.new("L", (w * 2, h * 2), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], r * 2, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def device(kind, w, h, screen=None, body="#111214", title="", focus=(0.5, 0.5)):
    """phone | tablet | laptop | monitor | browser | window. `screen` is a PIL image (or None = dark screen)."""
    w, h = int(w), int(h)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bc = color(body)

    def put_screen(box, r=0):
        x, y, sw, sh = [int(v) for v in box]
        sc = fit_cover(screen.convert("RGB"), sw, sh, focus).convert("RGBA") if screen is not None else Image.new("RGBA", (sw, sh), (25, 25, 30, 255))
        im.paste(sc, (x, y), _rmask(sw, sh, r) if r else None)

    if kind in ("phone", "tablet"):
        r = int(min(w, h) * (.14 if kind == "phone" else .06)); bez = int(min(w, h) * (.045 if kind == "phone" else .04))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, w - 1, h - 1], r, fill=bc, outline=(70, 70, 76, 255), width=max(2, w // 120))
        put_screen((bez, bez, w - bez * 2, h - bez * 2), max(2, r - bez))
        if kind == "phone":
            nw = w * .3 if w < h else h * .3; ImageDraw.Draw(im).rounded_rectangle([w / 2 - nw / 2, bez + 6, w / 2 + nw / 2, bez + 6 + nw * .2], nw * .1, fill=(5, 5, 6, 255))
    elif kind == "monitor":
        sh_ = int(h * .82); d = ImageDraw.Draw(im); bez = max(4, int(w * .018))
        d.rounded_rectangle([0, 0, w - 1, sh_], max(4, int(w * .012)), fill=bc)
        put_screen((bez, bez, w - bez * 2, sh_ - bez * 2))
        d.polygon([(w * .44, sh_), (w * .56, sh_), (w * .6, h * .97), (w * .4, h * .97)], fill=tuple(int(c * .8) for c in bc[:3]) + (255,))
        d.rounded_rectangle([w * .3, h * .95, w * .7, h - 1], 4, fill=bc)
    elif kind == "laptop":
        sh_ = int(h * .86); bez = max(4, int(w * .022)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([w * .06, 0, w * .94, sh_], max(4, int(w * .02)), fill=bc)
        put_screen((w * .06 + bez, bez, w * .88 - bez * 2, sh_ - bez * 1.6))
        d.polygon([(0, h * .9), (w, h * .9), (w * .97, h - 1), (w * .03, h - 1)], fill=(190, 192, 198, 255))
        d.rectangle([0, sh_, w, h * .9], fill=(215, 217, 222, 255)); d.rounded_rectangle([w * .43, sh_, w * .57, sh_ + h * .025], 3, fill=(160, 162, 168, 255))
    else:  # browser / window
        bar = max(24, int(h * .08)); r = max(6, int(min(w, h) * .025))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, w - 1, h - 1], r, fill=(32, 33, 36, 255) if kind == "browser" else color(body))
        for i, c in enumerate([(255, 95, 87), (255, 189, 46), (40, 201, 64)]):
            cx = bar * .55 + i * bar * .6; d.ellipse([cx - bar * .2, bar / 2 - bar * .2, cx + bar * .2, bar / 2 + bar * .2], fill=c + (255,))
        if kind == "browser":
            d.rounded_rectangle([bar * 2.4, bar * .2, w - bar * .6, bar * .8], bar * .3, fill=(60, 62, 66, 255))
        if title:
            f = fonts.get("Inter", bar * .42, 600); d.text((bar * 2.7, bar / 2), title, font=f, fill=(220, 220, 225, 255), anchor="lm")
        put_screen((0, bar, w, h - bar))
        m = _rmask(w, h, r); a = ImageChops.multiply(im.split()[-1], m); im.putalpha(a)
    return im


# ------------------------------------------------------------------ maps (Natural Earth, public domain)
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"


def _countries():
    p = os.path.join(DATA, "ne_50m_admin_0_countries.geojson")
    if not os.path.exists(p):
        print("  map: downloading Natural Earth countries (public domain, once)")
        fetch(NE, p, timeout=180)
    g = json.load(open(p, encoding="utf-8"))
    out = []
    for f in g["features"]:
        pr = f["properties"]
        names = {str(pr.get(k, "")).lower() for k in ("ADMIN", "NAME", "NAME_LONG", "ISO_A3", "ISO_A2", "SOVEREIGNT")}
        geo = f["geometry"]
        if not geo:
            continue
        polys = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
        out.append((pr.get("ADMIN", ""), names, polys))
    return out


def _area(ring):
    return abs(sum(ring[i][0] * ring[i - 1][1] - ring[i - 1][0] * ring[i][1] for i in range(len(ring)))) / 2


def map_img(w, h, focus=None, bbox=None, highlight=None, land="#5c6846", ocean="#0b2a40", border="#ffffff@0.35",
            relief=True, labels=None, label_font="Poppins", label_size=None, pad=0.12, seed=2, ocean_texture=True, parts=None):
    """focus = country name (zoom to it) or bbox = [lon0, lat0, lon1, lat1]. highlight = {"Japan": "#e86e28", ...}.
    parts = {"Japan": ["#e8792a", "#3d7fd6", ...]}: colour each island / piece of a country, biggest first.
    labels = [["JAPAN", lon, lat], ["HONSHU", lon, lat, dx, dy], ...]: white bold text; with dx, dy the text is moved
    by (dx, dy) px and a leader line points back to the spot."""
    cs = _countries()
    hl = {k.lower(): v for k, v in (highlight or {}).items()}
    pc = {k.lower(): v for k, v in (parts or {}).items()}
    if bbox is None:
        key = (focus or "").lower()
        tgt = [p for name, names, polys in cs if key and key in names for p in polys]
        if not tgt:
            if focus:
                warn(f"map: country '{focus}' not found; showing the world")
            bbox = [-170, -58, 180, 80]
        else:
            # main landmass + nearby islands: ignore far-away overseas parts
            big = max(tgt, key=lambda p: len(p[0]))
            bx = [pt[0] for pt in big[0]]; by = [pt[1] for pt in big[0]]
            cx0, cy0 = (min(bx) + max(bx)) / 2, (min(by) + max(by)) / 2; span = max(max(bx) - min(bx), max(by) - min(by))
            keep = [p for p in tgt if abs(sum(q[0] for q in p[0]) / len(p[0]) - cx0) < span * 0.8 and abs(sum(q[1] for q in p[0]) / len(p[0]) - cy0) < span * 0.8]
            xs = [pt[0] for p in keep for pt in p[0]]; ys = [pt[1] for p in keep for pt in p[0]]
            bbox = [min(xs), min(ys), max(xs), max(ys)]
    lon0, lat0, lon1, lat1 = bbox
    cy = (lat0 + lat1) / 2; kx = math.cos(math.radians(cy))
    bw, bh = (lon1 - lon0) * kx, (lat1 - lat0)
    k = (1 - pad * 2) * min(w / max(bw, 1e-6), h / max(bh, 1e-6))
    cx = (lon0 + lon1) / 2
    P = lambda lon, lat: (w / 2 + (lon - cx) * kx * k, h / 2 - (lat - cy) * k)
    rng = np.random.default_rng(seed)
    oc = np.array(color(ocean)[:3], np.float32)
    if ocean_texture:
        n = np.asarray(Image.fromarray((rng.random((max(1, h // 6), max(1, w // 6))) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
                       .filter(ImageFilter.GaussianBlur(3))).astype(np.float32)[..., None] / 255
        base = Image.fromarray(np.clip(oc * (.8 + .4 * n), 0, 255).astype(np.uint8)).convert("RGBA")
    else:
        base = Image.new("RGBA", (w, h), tuple(oc.astype(int)) + (255,))
    landm = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dl = ImageDraw.Draw(landm)
    borders = Image.new("RGBA", (w, h), (0, 0, 0, 0)); db = ImageDraw.Draw(borders)
    bc = color(border)
    for name, names, polys in cs:
        fillc = None
        for kk, v in hl.items():
            if kk in names:
                fillc = color(v)
        part_cols = next((v for kk, v in pc.items() if kk in names), None)
        order = sorted(range(len(polys)), key=lambda i: -_area(polys[i][0]))
        rank = {pi: r for r, pi in enumerate(order)}
        for pi, p in enumerate(polys):
            ring = [P(*pt) for pt in p[0]]
            if part_cols:
                fillc = color(part_cols[min(rank[pi], len(part_cols) - 1)])
            xs = [q[0] for q in ring]; ys = [q[1] for q in ring]
            if max(xs) < -50 or min(xs) > w + 50 or max(ys) < -50 or min(ys) > h + 50:
                continue
            dl.polygon(ring, fill=fillc or color(land))
            db.line(ring + [ring[0]], fill=bc, width=max(1, w // 600))
    if relief:
        a = np.asarray(landm).astype(np.float32)
        tex = np.asarray(Image.fromarray((rng.random((h // 2 or 1, w // 2 or 1)) * 255).astype(np.uint8)).resize((w, h)).filter(ImageFilter.GaussianBlur(1.3))).astype(np.float32) / 255
        a[..., :3] *= (.78 + .34 * tex[..., None])
        al = Image.fromarray(a[..., 3].astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
        e = np.asarray(al).astype(np.float32) / 255
        hlgt = np.clip(e - np.roll(e, 3, 0), 0, 1)[..., None]
        a[..., :3] += 110 * hlgt
        landm = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sh.putalpha(landm.split()[-1].point(lambda v: int(v * .55)))
        base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)), (3, 5))
    base.alpha_composite(landm); base.alpha_composite(borders)
    if labels:
        ls = label_size or max(14, int(h * .055))
        f = fonts.get(label_font, ls, 800)
        d = ImageDraw.Draw(base)
        for lab in labels:
            x, y = P(lab[1], lab[2])
            if len(lab) >= 5:
                tx, ty = x + lab[3], y + lab[4]
                d.line([(x, y), (tx - (8 if lab[3] > 0 else -8) if lab[3] else tx, ty)], fill=(255, 255, 255, 230), width=max(1, ls // 10))
                x, y = tx, ty
            d.text((x + 2, y + 3), lab[0], font=f, fill=(0, 0, 0, 200), anchor="mm")
            d.text((x, y), lab[0], font=f, fill=(255, 255, 255, 255), anchor="mm")
    return base


# ------------------------------------------------------------------ stick figures + money
def stick_figure(w, h, pose="stand", col="#ffffff", width=None, face="smile"):
    """pose: stand | arms_up | arms_out | think | point_right | point_left | cheer | shrug | walk. Drawn to fill w x h
    (arms reach the sides of the box, the head is 22% of the height)."""
    im, d = _canvas(w, h)
    S = SS
    c = color(col)
    lw = int((width or max(3, h / 70)) * S)
    hr = h * .11 * S; cx = w / 2 * S; top = h * .02 * S
    d.ellipse([cx - hr, top, cx + hr, top + 2 * hr], outline=c, width=lw)
    if face == "smile":
        d.arc([cx - hr * .45, top + hr * .75, cx + hr * .45, top + hr * 1.45], 15, 165, fill=c, width=max(2, int(lw * .7)))
        for ex in (-.32, .32):
            d.ellipse([cx + ex * hr - lw * .6, top + hr * .55 - lw * .8, cx + ex * hr + lw * .6, top + hr * .55 + lw * .8], fill=c)
    elif face == "shock":
        d.ellipse([cx - hr * .18, top + hr * 1.05, cx + hr * .18, top + hr * 1.5], outline=c, width=max(2, int(lw * .6)))
        for ex in (-.32, .32):
            d.ellipse([cx + ex * hr - lw, top + hr * .5 - lw, cx + ex * hr + lw, top + hr * .5 + lw], fill=c)
    neck = top + 2 * hr; hip = neck + h * .36 * S; sh = neck + h * .07 * S; foot = h * .97 * S
    A = h * .26 * S; AX = w * .46 * S      # vertical / horizontal reach
    d.line([(cx, neck), (cx, hip)], fill=c, width=lw)
    arms = {
        "stand": [(cx - AX * .4, sh + A * .8), (cx, sh), (cx + AX * .4, sh + A * .8)],
        "arms_up": [(cx - AX, sh - A * .3), (cx, sh), (cx + AX, sh - A * .22)],
        "arms_out": [(cx - AX, sh + A * .12), (cx, sh + A * .05), (cx + AX, sh + A * .1)],
        "cheer": [(cx - AX * .55, sh - A * .9), (cx, sh), (cx + AX * .55, sh - A * .9)],
        "point_right": [(cx - AX * .35, sh + A * .8), (cx, sh), (cx + AX, sh - A * .1)],
        "point_left": [(cx - AX, sh - A * .1), (cx, sh), (cx + AX * .35, sh + A * .8)],
        "shrug": [(cx - AX * .7, sh - A * .2), (cx - AX * .4, sh + A * .35), (cx, sh), (cx + AX * .4, sh + A * .35), (cx + AX * .7, sh - A * .2)],
    }
    if pose == "think":
        d.line([(cx, sh), (cx + A * .38, sh + A * .45), (cx + hr * .25, top + hr * 1.75)], fill=c, width=lw, joint="curve")
        d.line([(cx, sh), (cx - A * .35, sh + A * .8)], fill=c, width=lw)
    else:
        d.line(arms.get(pose, arms["stand"]), fill=c, width=lw, joint="curve")
    if pose == "walk":
        d.line([(cx - A * .55, foot), (cx, hip), (cx + A * .3, hip + (foot - hip) * .5), (cx + A * .55, foot)], fill=c, width=lw, joint="curve")
    else:
        d.line([(cx - A * .45, foot), (cx, hip), (cx + A * .45, foot)], fill=c, width=lw, joint="curve")
    return _down(im, w, h)


def money_bag(size, fill="#0a0a0a", line="#ffffff", sign="$", seed=1):
    """A tied sack with a big $ (line art: dark fill, light outline)."""
    S = size * 3; Hh = int(S * 1.2)
    im = Image.new("RGBA", (S, Hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f_, l_ = color(fill), color(line); lw = max(3, int(S * .022))
    rng = random.Random(seed)
    body = []
    for i in range(61):                        # right side from neck to bottom, then mirrored
        t = i / 60
        y = S * .3 + t * S * .86
        wdt = S * (.09 + .39 * math.sin(min(1, t * 1.15) * math.pi / 2) ** 1.5)
        if t > .82:
            wdt *= math.sqrt(max(0, 1 - ((t - .82) / .18) ** 2)) * .55 + .45
        body.append((S / 2 + wdt, y))
    poly = body + [(S - x, y) for x, y in reversed(body)]
    d.polygon(poly, fill=f_)
    d.line(poly + [poly[0]], fill=l_, width=lw, joint="curve")
    top = [(S * .37, S * .3), (S * .26, S * .14), (S * .38, S * .2), (S * .45, S * .06), (S * .52, S * .18), (S * .62, S * .07), (S * .66, S * .2), (S * .76, S * .15), (S * .63, S * .3)]
    d.polygon(top, fill=f_); d.line(top + [top[0]], fill=l_, width=lw, joint="curve")
    d.line([(S * .34, S * .31), (S * .66, S * .31)], fill=l_, width=int(lw * 1.6))
    for k in range(3):                         # folds
        x0 = S * (.3 + .14 * k + rng.uniform(-.02, .02))
        d.arc([x0, S * .4, x0 + S * .18, S * .62], 200, 290, fill=l_, width=max(2, lw // 2))
    f = fonts.get("Poppins", int(S * .5), 800); bb = f.getbbox(sign)
    d.text((S * .5 - (bb[0] + bb[2]) / 2, S * .8 - (bb[1] + bb[3]) / 2), sign, font=f, fill=l_)
    return im.resize((size, int(size * 1.2)), Image.LANCZOS)


def bill(w, h, col="#8fc77a", ink="#2e5a2a", sign="$"):
    S = 3; im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c, k = color(col), color(ink)
    d.rectangle([0, 0, w * S - 1, h * S - 1], fill=c, outline=k, width=max(2, int(h * S * .04)))
    d.rectangle([w * S * .06, h * S * .1, w * S * .94, h * S * .9], outline=k, width=max(1, int(h * S * .02)))
    d.ellipse([w * S * .36, h * S * .18, w * S * .64, h * S * .82], fill=tuple(min(255, int(v * 1.12)) for v in c[:3]) + (255,), outline=k, width=max(1, int(h * S * .02)))
    f = fonts.get("Poppins", int(h * S * .3), 800)
    for x in (.16, .84):
        d.text((w * S * x, h * S * .5), sign, font=f, fill=k, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


def money_pile(w, h, col="#8fc77a", ink="#2e5a2a", seed=4, peak=0.3, density=1.0, profile=None, note=0.07):
    """A heap of drawn bank notes. profile = [[x, top], ...] in 0..1 of the box (top 0 = box top) sets the hill's
    outline; else a single hill peaking at `peak`. note = note width as a share of the box width."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rng = random.Random(seed)
    bw = max(30, int(w * note)); bh = int(bw * .45)
    if profile:
        pr = sorted(profile)
        def top(fx):
            for (x0, t0), (x1, t1) in zip(pr, pr[1:]):
                if x0 <= fx <= x1:
                    return t0 + (t1 - t0) * (fx - x0) / max(1e-6, x1 - x0)
            return pr[0][1] if fx < pr[0][0] else pr[-1][1]
    else:
        top = lambda fx: .05 + .55 * abs(fx - peak) ** 1.2
    n = int((w * h) / (bw * bh) * 2.6 * density)
    notes = []
    for _ in range(n):
        x = rng.uniform(-bw, w)
        t = top(min(1, max(0, (x + bw / 2) / w))) * h
        y = t + (h - t) * rng.random() ** 1.6
        notes.append((y, x, rng.uniform(-40, 40)))
    base = color(col)
    cache = {}
    for y, x, a in sorted(notes):
        k = round(.66 + .34 * (1 - (y / h) * .6) + rng.uniform(-.08, .08), 2)
        if k not in cache:
            cache[k] = bill(bw, bh, tuple(min(255, int(v * k)) for v in base[:3]), ink)
        b = cache[k].rotate(a, Image.BICUBIC, expand=True)
        im.alpha_composite(b, (int(x), int(y - b.height / 2)))
    return im


def cash_fan(size, line="#ffffff", fill="#0a0a0a"):
    S = size * 3; im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    for ang in (-40, -15, 10, 35):
        b = Image.new("RGBA", (int(S * .36), int(S * .62)), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
        d.rectangle([0, 0, b.width - 1, b.height - 1], fill=color(fill), outline=color(line), width=int(S * .012))
        d.ellipse([b.width * .25, b.height * .35, b.width * .75, b.height * .65], outline=color(line), width=int(S * .01))
        d.text((b.width * .5, b.height * .5), "$", font=fonts.get("Poppins", int(S * .09), 700), fill=color(line), anchor="mm")
        b = b.rotate(ang, Image.BICUBIC, expand=True, center=(b.width // 2, b.height))
        im.alpha_composite(b, (int(S * .5 - b.width / 2), int(S * .05)))
    return im.resize((size, size), Image.LANCZOS)
