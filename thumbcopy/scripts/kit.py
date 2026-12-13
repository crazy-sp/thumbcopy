"""thumbcopy toolkit: every thumbnail element drawn in code with free tools (Pillow + NumPy + OpenCV).

Use from a project's build.py:
    from kit import *
    init("/path/to/project")      # loads project.json + people/people.json, the results, brand settings
"""
import json, math, os, random, glob
import numpy as np, cv2, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops, ImageEnhance

import sys
for _s in (sys.stdout, sys.stderr):  # Windows consoles: never crash printing a special character
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

W, H = 1280, 720
HOME = os.environ.get("THUMBCOPY_HOME", os.path.expanduser("~/.thumbcopy"))
FONTS = os.path.join(HOME, "fonts")

# filled by init()
P = {}            # project.json
PEOPLE = {}       # people/people.json
PROJECT = ""
OUT = ""
R = []            # result images (what the video's tool made), shown on screens/cards
BRAND = {"word": "Claude", "color": [247, 119, 63], "icon_png": None, "draw_mark": True}

def init(project):
    global PROJECT, OUT          # P / PEOPLE / R / BRAND are filled in place so 'from kit import *' sees them
    PROJECT = os.path.abspath(project)
    P.clear(); P.update(json.load(open(os.path.join(PROJECT, "project.json"), encoding="utf-8")))
    pj = os.path.join(PROJECT, "people", "people.json")
    PEOPLE.clear(); PEOPLE.update({k: v for k, v in (json.load(open(pj, encoding="utf-8")) if os.path.exists(pj) else {}).items() if not k.startswith("_")})
    OUT = os.path.join(PROJECT, "out"); os.makedirs(OUT, exist_ok=True)
    BRAND.update({k: v for k, v in P.get("brand", {}).items() if v is not None or k == "icon_png"})
    R[:] = load_results(P["results_dir"]) if P.get("results_dir") else []
    if not R:
        print("  warning: no result images (project.json results_dir): screens and cards will show the brand colour")
        R[:] = [Image.new("RGB", (1280, 720), tuple(BRAND["color"][:3]))]
    return P

def load_results(d):
    fs = []
    for ext in ("jpg", "jpeg", "png", "webp"):
        fs += glob.glob(os.path.join(d, "**", "*." + ext), recursive=True)
    groups = {}
    for f in sorted(fs):
        try:
            im = Image.open(f).convert("RGB")
        except Exception:
            continue
        if im.width >= 320 and 1.5 < im.width / im.height < 2.0:     # 16:9-ish only
            groups.setdefault(os.path.dirname(f), []).append(im)
    out, lists = [], list(groups.values())                         # round-robin across sub-folders = variety
    while any(lists):
        for l in lists:
            if l: out.append(l.pop(0))
    return out

def res(i):
    return R[i % len(R)]

def txt(key, default):
    return P.get("text", {}).get(key, default)

# ---------------------------------------------------------------- fonts
FONT_FILES = {"black": "Inter-Black.ttf", "display": "InterDisplay-Black.ttf", "bold": "Inter-Bold.ttf",
              "semi": "Inter-SemiBold.ttf", "serif": "SourceSerif4.ttf", "italic": "PlayfairDisplay-Italic.ttf",
              "poppins": "Poppins-ExtraBold.ttf", "poppins-black": "Poppins-Black.ttf", "poppins-bold": "Poppins-Bold.ttf",
              "poppins-semi": "Poppins-SemiBold.ttf", "montserrat": "Montserrat.ttf", "dirt": "RubikDirt.ttf", "hand": "GochiHand.ttf"}

def _set_weight(f, wght, opsz=None):
    try:
        axes = f.get_variation_axes(); vals = []
        for a in axes:
            n = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
            if n.lower().startswith("weight"): vals.append(wght)
            elif n.lower().startswith("optical") and opsz: vals.append(max(a["minimum"], min(a["maximum"], opsz)))
            else: vals.append(a["default"])
        f.set_variation_by_axes(vals)
    except Exception:
        pass
    return f

LEGACY_FAMILY = {"black": ("Inter", 900), "display": ("Inter", 900), "bold": ("Inter", 700), "semi": ("Inter", 600),
                 "serif": ("Source Serif 4", 560), "italic": ("Playfair Display", 800), "poppins": ("Poppins", 800),
                 "poppins-black": ("Poppins", 900), "poppins-bold": ("Poppins", 700), "poppins-semi": ("Poppins", 600),
                 "montserrat": ("Montserrat", 900), "dirt": ("Rubik Dirt", 400), "hand": ("Gochi Hand", 400)}

def font(name, size):
    """Legacy short names (black, serif, italic...) or any Google Fonts family name ("Anton", "Bebas Neue:400")."""
    import fonts as _fonts
    path = os.path.join(FONTS, FONT_FILES.get(name, "-"))
    if os.path.exists(path):
        f = ImageFont.truetype(path, size)
        if name == "serif": _set_weight(f, 560, 36)
        if name == "italic": _set_weight(f, 800)
        if name == "montserrat": _set_weight(f, 900)
        return f
    fam, wt = LEGACY_FAMILY.get(name, (name.split(":")[0], int(name.split(":")[1]) if ":" in name else 800))
    return _fonts.get(fam, size, wt, italic=(name == "italic"))

# ---------------------------------------------------------------- basics
def canvas(color=(0, 0, 0)):
    return Image.new("RGBA", (W, H), tuple(color) + (255,))

def rrect_mask(w, h, r, ss=4):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], r * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)

def paste(base, im, xy):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.paste(im, (int(xy[0]), int(xy[1])), im)
    return Image.alpha_composite(base, layer)

def shadow(base, im, xy, blur=18, offset=(0, 14), opacity=0.6, color=(0, 0, 0)):
    a = im.split()[-1].point(lambda v: int(v * opacity))
    sh = Image.new("RGBA", im.size, tuple(color) + (0,)); sh.putalpha(a)
    pad = blur * 3
    big = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    big.paste(sh, (pad, pad)); big = big.filter(ImageFilter.GaussianBlur(blur))
    return paste(base, big, (xy[0] - pad + offset[0], xy[1] - pad + offset[1]))

def glow(base, im, xy, color, blur=30, strength=1.0):
    """Screen-blended light around an element's shape."""
    a = im.split()[-1].point(lambda v: min(255, int(v * strength)))
    g = Image.new("RGBA", im.size, tuple(color) + (0,)); g.putalpha(a)
    pad = blur * 3
    big = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    big.paste(g, (pad, pad)); big = big.filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0)); layer.paste(big, (int(xy[0]) - pad, int(xy[1]) - pad), big)
    b = np.asarray(base).astype(np.float32) / 255; l = np.asarray(layer).astype(np.float32) / 255
    out = b.copy(); out[..., :3] = 1 - (1 - b[..., :3]) * (1 - l[..., :3] * l[..., 3:4])
    return Image.fromarray((out * 255).clip(0, 255).astype(np.uint8))

def soft_light(base, box, color, alpha=120, blur=80):
    """A soft coloured blob of light (e.g. the glow behind a person)."""
    gl = Image.new("RGBA", base.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).ellipse(box, fill=tuple(color) + (alpha,))
    return Image.alpha_composite(base, gl.filter(ImageFilter.GaussianBlur(blur)))

def radial_bg(c_in, c_out, center=(0.5, 0.45), radius=0.75, size=(W, H)):
    w, h = size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((x / w - center[0]) * (w / h)) ** 2 + (y / h - center[1]) ** 2) / radius
    t = np.clip(d, 0, 1)[..., None] ** 1.2
    arr = np.array(c_in, np.float32) * (1 - t) + np.array(c_out, np.float32) * t
    return Image.fromarray(arr.astype(np.uint8)).convert("RGBA")

def vignette(im, strength=0.45, power=2.2):
    """Darken the edges. Apply to the BACKGROUND before text and people, or the text goes grey."""
    w, h = im.size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((x / w - 0.5) * 1.6) ** 2 + ((y / h - 0.5) * 1.8) ** 2)
    v = 1 - strength * np.clip(d, 0, 1) ** power
    a = np.asarray(im).astype(np.float32); a[..., :3] *= v[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))

def noise(im, amt=2.5):
    a = np.asarray(im).astype(np.int16)
    n = np.random.default_rng(1).normal(0, amt, a.shape[:2])[..., None]
    a[..., :3] = (a[..., :3] + n).clip(0, 255)
    return Image.fromarray(a.astype(np.uint8))

def finish(im, contrast=1.05, sat=1.08):
    """The 'HDR clarity' polish all the reference thumbnails have. Keep it gentle: more looks crunchy."""
    im = im.convert("RGB")
    im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=45, threshold=3))
    im = im.filter(ImageFilter.UnsharpMask(radius=14, percent=10, threshold=0))
    im = ImageEnhance.Contrast(im).enhance(contrast)
    im = ImageEnhance.Color(im).enhance(sat)
    return noise(im)

def save(im, name):
    im = finish(im)
    im.save(os.path.join(OUT, name + ".jpg"), quality=95)
    im.resize((168, 94), Image.LANCZOS).save(os.path.join(OUT, name + "_phone.png"))   # phone-feed size check
    print("saved", os.path.join(OUT, name + ".jpg"))

# ---------------------------------------------------------------- perspective + cards
def warp(im, quad, size=(W, H)):
    """Warp an RGBA image onto quad [tl, tr, br, bl] in a canvas-sized RGBA layer (premultiplied, no dark fringe)."""
    im = im.convert("RGBA"); w, h = im.size
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(quad))
    pm = np.asarray(im).astype(np.float32); pm[..., :3] *= pm[..., 3:4] / 255
    out = cv2.warpPerspective(pm, M, size, flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    al = out[..., 3:4].clip(1e-3, 255)
    out[..., :3] = np.where(out[..., 3:4] > 0.5, out[..., :3] * 255 / al, 0)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))

def fit_crop(img, w, h):
    s = max(w / img.width, h / img.height)
    im = img.resize((math.ceil(img.width * s), math.ceil(img.height * s)), Image.LANCZOS)
    x0, y0 = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))

def card(img, w, h, r=22, border=3, border_col=(255, 255, 255, 200)):
    """Result card: rounded picture + light glass rim + soft sheen (refs 4/5/8 style)."""
    im = fit_crop(img.convert("RGB"), w, h).convert("RGBA")
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0)); out.paste(im, (0, 0), rrect_mask(w, h, r))
    if border:
        ss = 4; rim = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(rim)
        d.rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], r * ss, outline=border_col, width=border * ss)
        d.rounded_rectangle([border * ss, border * ss, (w - border) * ss - 1, (h - border) * ss - 1], max(1, r - border) * ss,
                            outline=(0, 0, 0, 90), width=ss)
        out = Image.alpha_composite(out, rim.resize((w, h), Image.LANCZOS))
    sheen = Image.new("L", (w, h), 0); ImageDraw.Draw(sheen).polygon([(0, 0), (w * 0.55, 0), (0, h * 0.7)], fill=28)
    sh = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    sh.putalpha(ImageChops.multiply(sheen.filter(ImageFilter.GaussianBlur(30)), out.split()[-1]))
    return Image.alpha_composite(out, sh)

def place_card(base, img, box_or_quad, r=22, border=3, shadow_op=0.7, glow_col=None):
    """box (x, y, w, h) or quad [(x,y)*4] for a perspective-tilted card."""
    if not isinstance(box_or_quad[0], (tuple, list)):
        x, y, w, h = box_or_quad; c = card(img, w, h, r, border)
        if glow_col: base = glow(base, c, (x, y), glow_col, 25, 0.8)
        base = shadow(base, c, (x, y), 22, (0, 16), shadow_op)
        return paste(base, c, (x, y))
    quad = box_or_quad
    w = int(max(p[0] for p in quad) - min(p[0] for p in quad)); h = int(max(p[1] for p in quad) - min(p[1] for p in quad))
    lay = warp(card(img, max(w, 50) * 2, max(h, 30) * 2, r * 2, border * 2), quad, base.size)
    if glow_col: base = glow(base, lay, (0, 0), glow_col, 25, 0.8)
    base = shadow(base, lay, (0, 0), 22, (0, 16), shadow_op)
    return Image.alpha_composite(base, lay)

def tag(text, bg=(243, 105, 48), fg=(255, 255, 255), size=30):
    t = text_img(text, font("black", size), fg)
    g = Image.new("RGBA", (t.width + 28, t.height + 18), (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle([0, 0, g.width - 1, g.height - 1], 8, fill=tuple(bg) + (240,))
    g.paste(t, (14, 9), t); return g

# ---------------------------------------------------------------- brand marks (drawn; a product reference)
def _rays(d, cx, cy, R_, n=12, width=0.16, color=(255, 255, 255, 255), seed=3, taper=False):
    rng = random.Random(seed)
    for i in range(n):
        ang = 2 * math.pi * i / n + rng.uniform(-0.06, 0.06) - math.pi / 2
        L = R_ * rng.uniform(0.80, 1.0); r0 = R_ * 0.10; wd = R_ * width * rng.uniform(0.85, 1.1)
        x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
        x1, y1 = cx + math.cos(ang) * L, cy + math.sin(ang) * L
        if taper:   # club-shaped: thin root, round fat tip
            nx, ny = -math.sin(ang), math.cos(ang); w0, w1 = wd * 0.32, wd * 0.55
            d.polygon([(x0 + nx * w0, y0 + ny * w0), (x1 + nx * w1, y1 + ny * w1), (x1 - nx * w1, y1 - ny * w1), (x0 - nx * w0, y0 - ny * w0)], fill=color)
            d.ellipse([x1 - w1, y1 - w1, x1 + w1, y1 + w1], fill=color)
        else:
            d.line([(x0, y0), (x1, y1)], fill=color, width=int(wd))
            d.ellipse([x1 - wd / 2, y1 - wd / 2, x1 + wd / 2, y1 + wd / 2], fill=color)
    d.ellipse([cx - R_ * 0.2, cy - R_ * 0.2, cx + R_ * 0.2, cy + R_ * 0.2], fill=color)

def starburst(size, color=None, n=12):
    color = tuple(color or BRAND["color"])
    ss = 4; S = size * ss
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    _rays(ImageDraw.Draw(im), S / 2, S / 2, S * 0.48, n, 0.17, color + (255,), taper=True)
    return im.resize((size, size), Image.LANCZOS)

def _shade(c, k):
    return np.array([min(255, max(0, v * k)) for v in c], np.float32)

def icon3d(size, tilt=0, seed=3):
    """Glossy 3D app icon: brand-colour rounded square, bevel, rim light, embossed white rays.
    If brand.icon_png is set, that PNG is used instead (any logo)."""
    if BRAND.get("icon_png"):
        im = Image.open(BRAND["icon_png"]).convert("RGBA"); im.thumbnail((size, size), Image.LANCZOS)
        return im.rotate(tilt, Image.BICUBIC, expand=True) if tilt else im
    base_c = BRAND["color"]
    ss = 3; S = size * ss; pad = int(S * 0.08); B = S - pad * 2; r = int(B * 0.24)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    side = Image.new("L", (S, S), 0); ImageDraw.Draw(side).rounded_rectangle([pad, pad + B * 0.045, pad + B, pad + B + B * 0.045], r, fill=255)
    im.paste(tuple(_shade(base_c, 0.68).astype(int)) + (255,), (0, 0), side)
    y = np.linspace(0, 1, S)[:, None, None]
    top = _shade(base_c, 1.06) + np.array([8, 6, 0]); bot = _shade(base_c, 0.9) * np.array([1, 0.55, 0.2])
    grad = np.broadcast_to(top * (1 - y) + bot * y, (S, S, 3)).clip(0, 255).astype(np.uint8)
    m = Image.new("L", (S, S), 0); ImageDraw.Draw(m).rounded_rectangle([pad, pad, pad + B, pad + B], r, fill=255)
    im.paste(Image.fromarray(np.ascontiguousarray(grad)).convert("RGBA"), (0, 0), m)
    e = np.asarray(m.filter(ImageFilter.GaussianBlur(B * 0.02))).astype(np.float32) / 255
    hl = np.clip(e - np.roll(np.roll(e, int(B * 0.018), 0), int(B * 0.012), 1), 0, 1)
    dk = np.clip(e - np.roll(np.roll(e, -int(B * 0.02), 0), -int(B * 0.012), 1), 0, 1)
    a = np.asarray(im).astype(np.float32)
    a[..., :3] = a[..., :3] * (1 - hl[..., None] * 1.4) + np.array([255, 205, 140]) * hl[..., None] * 1.4
    a[..., :3] *= (1 - dk[..., None] * 0.55)
    gl = Image.new("L", (S, S), 0); ImageDraw.Draw(gl).ellipse([pad - B * 0.2, pad - B * 0.55, pad + B * 1.2, pad + B * 0.42], fill=70)
    g = np.asarray(ImageChops.multiply(gl.filter(ImageFilter.GaussianBlur(B * 0.08)), m)).astype(np.float32)[..., None] / 255
    a[..., :3] = a[..., :3] * (1 - g) + 255 * g
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    rim = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rounded_rectangle([pad + 2, pad + 2, pad + B - 2, pad + B - 2], r, outline=(255, 214, 160, 170), width=max(2, int(B * 0.012)))
    im = Image.alpha_composite(im, rim)
    if BRAND.get("draw_mark", True):
        cx = cy = S / 2; R_ = B * 0.42
        rs = Image.new("RGBA", (S, S), (0, 0, 0, 0)); _rays(ImageDraw.Draw(rs), cx + B * 0.012, cy + B * 0.025, R_, 12, 0.2, (120, 30, 0, 170), seed, True)
        im = Image.alpha_composite(im, rs.filter(ImageFilter.GaussianBlur(B * 0.012)))
        rw = Image.new("RGBA", (S, S), (0, 0, 0, 0)); _rays(ImageDraw.Draw(rw), cx, cy, R_, 12, 0.2, (255, 255, 255, 255), seed, True)
        ra = np.asarray(rw).astype(np.float32); ra[..., :3] *= (1 - 0.10 * np.linspace(0, 1, S)[:, None, None])
        im = Image.alpha_composite(im, Image.fromarray(ra.astype(np.uint8)))
    im = im.resize((size, size), Image.LANCZOS)
    return im.rotate(tilt, Image.BICUBIC, expand=True) if tilt else im

def wordmark(height, color=(255, 255, 255), mark=True, gap=0.28):
    """Flat starburst + serif brand word (refs 1/3/8)."""
    word = BRAND.get("word") or ""
    f = font("serif", int(height * 1.25))
    bb = f.getbbox(word or " "); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    s = starburst(int(height * 1.05)) if mark else None
    im = Image.new("RGBA", ((s.width + int(height * gap) if s else 0) + tw + 10, int(height * 1.35)), (0, 0, 0, 0))
    x = 0
    if s: im.paste(s, (0, (im.height - s.height) // 2 + int(height * 0.05)), s); x = s.width + int(height * gap)
    ImageDraw.Draw(im).text((x - bb[0], (im.height - th) // 2 - bb[1]), word, font=f, fill=tuple(color) + (255,))
    return im

def text_img(text, fnt, fill=(255, 255, 255), tracking=0):
    """Text as a tight RGBA image. Negative tracking = letters touch (the refs' look)."""
    bb = fnt.getbbox(text)
    w = int(sum(fnt.getlength(ch) for ch in text) + abs(tracking) * len(text) + (bb[2] - bb[0])) + 40
    h = bb[3] - bb[1] + 40
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fill = tuple(fill) + ((255,) if len(fill) == 3 else ())
    if tracking == 0:
        d.text((20 - bb[0], 20 - bb[1]), text, font=fnt, fill=fill)
    else:
        x = 20 - bb[0]
        for ch in text:
            d.text((x, 20 - bb[1]), ch, font=fnt, fill=fill); x += fnt.getlength(ch) + tracking
    return im.crop(im.getbbox())

def fit_text(text, name, max_w, start, fill=(255, 255, 255), tracking_ratio=-0.035):
    """Largest size of `text` that fits max_w."""
    size = start
    while size > 30:
        t = text_img(text, font(name, size), fill, int(size * tracking_ratio))
        if t.width <= max_w: return t
        size -= 6
    return t

def chrome_text(text, fnt):
    m = text_img(text, fnt).split()[-1]
    w, h = m.size; y = np.linspace(0, 1, h)[:, None, None]
    g = np.array([255, 255, 255]) * (1 - y) + np.array([150, 152, 175]) * y
    g = np.where(y > 0.55, g * 0.92 + 18, g)
    im = Image.fromarray(np.ascontiguousarray(np.broadcast_to(g, (h, w, 3)).clip(0, 255).astype(np.uint8))).convert("RGBA")
    im.putalpha(m); return im

# ---------------------------------------------------------------- people
def person_img(pid, scale=1.0):
    """Load a cut-out person, eat the old-background fringe, apply its clip boxes, light grade."""
    info = PEOPLE[pid]
    p = Image.open(os.path.join(PROJECT, "people", "cut", info["file"])).convert("RGBA")
    if info.get("clip"):    # boxes [x0,y0,x1,y1] in source px to erase (stray chairs, other people...)
        a = np.asarray(p).copy()
        for x0, y0, x1, y1 in info["clip"]: a[y0:y1, x0:x1, 3] = 0
        p = Image.fromarray(a)
    al = p.split()[-1].filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    p.putalpha(al.point(lambda v: 0 if v < 24 else (255 if v > 235 else v)))
    if scale != 1: p = p.resize((int(p.width * scale), int(p.height * scale)), Image.LANCZOS)
    rgb = ImageEnhance.Contrast(p.convert("RGB")).enhance(1.12).filter(ImageFilter.UnsharpMask(2, 80, 2))
    al = p.split()[-1]; p = rgb.convert("RGBA"); p.putalpha(al)
    return p

def tint(p, color, amount=0.25):
    a = np.asarray(p).astype(np.float32)
    a[..., :3] = a[..., :3] * (1 - amount) + np.array(color, np.float32) * amount * (a[..., :3].mean(-1, keepdims=True) / 160)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))

def rimlight(p, color=(255, 200, 150), width=4, strength=0.55):
    al = p.split()[-1]
    edge = ImageChops.subtract(al, al.filter(ImageFilter.GaussianBlur(width))).point(lambda v: min(255, int(v * 2.2 * strength)))
    lay = Image.new("RGBA", p.size, tuple(color) + (0,)); lay.putalpha(edge)
    return Image.alpha_composite(p, lay)

def cover_face(base, cx, cy, size, tilt=-6, glow_strength=0.9):
    """The face is never shown: the 3D icon sits on it, with a glow and a contact shadow."""
    ic = icon3d(size, tilt)
    x, y = int(cx - ic.width / 2), int(cy - ic.height / 2)
    base = glow(base, ic, (x, y), (255, 110, 30), int(size * 0.18), glow_strength)
    base = shadow(base, ic, (x, y), int(size * 0.06), (int(size * 0.03), int(size * 0.07)), 0.55)
    return paste(base, ic, (x, y))

def cast(role):
    """Which person plays a role: project.json cast[role], else the first person."""
    ready = [k for k, v in PEOPLE.items() if v.get("face") and v.get("face_w")]
    pid = P.get("cast", {}).get(role) or (ready[0] if ready else None)
    if pid is None: raise SystemExit("no people yet: run fetch_people.py + cutout.py and fill people/people.json")
    return pid

def place_person(base, pid, face_dst, face_px, rim=(255, 190, 140), rim_w=4, tint_col=None, tint_amt=0.18,
                 dim=1.0, side_light=None, cover=None, tilt=None, shadow_op=0.55):
    """Put person `pid` so their face centre lands on face_dst and the face is face_px wide in the output.
    people.json gives per person: face [x,y] (source px), face_w (source px), tilt (deg), optional hand [x,y].
    Returns (base, info) where info has 'scale', 'offset' and 'hand' (in output px)."""
    info = PEOPLE[pid]
    if not (info.get("face") and info.get("face_w")):
        raise SystemExit(f"people.json: '{pid}' has no face/face_w yet: read people/grid_{pid}.jpg and fill them")
    scale = face_px / info["face_w"]
    p = person_img(pid, scale)
    if tint_col: p = tint(p, tint_col, tint_amt)
    if dim != 1.0:
        al = p.split()[-1]; p = ImageEnhance.Brightness(p.convert("RGB")).enhance(dim).convert("RGBA"); p.putalpha(al)
    if side_light:
        col, side = side_light; g = np.linspace(1, 0, p.width) if side == "left" else np.linspace(0, 1, p.width)
        a = np.asarray(p).astype(np.float32); k = (g[None, :] ** 2.2 * 0.33)[..., None]
        a[..., :3] = a[..., :3] * (1 - k) + np.array(col, np.float32) * k * (a[..., :3].mean(-1, keepdims=True) / 140)
        p = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    if rim: p = rimlight(p, rim, rim_w)
    fx, fy = info["face"]
    x = int(face_dst[0] - fx * scale); y = int(face_dst[1] - fy * scale)
    if y + p.height < H - 4:
        print(f"  warning: {pid} stops {H - (y + p.height)}px above the bottom edge: raise face_px or lower face_dst")
    base = shadow(base, p, (x, y), 30, (0, 10), shadow_op)
    base = paste(base, p, (x, y))
    if cover if cover is not None else P.get("cover_face", True):
        base = cover_face(base, face_dst[0], face_dst[1], int(face_px * 1.25), info.get("tilt", -5) if tilt is None else tilt)
    hand = info.get("hand")
    return base, {"scale": scale, "offset": (x, y), "hand": (int(x + hand[0] * scale), int(y + hand[1] * scale)) if hand else None}
