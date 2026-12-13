"""Render thumbnails from scene specs (JSON). A spec = a canvas + a list of layers, drawn bottom to top.
The full format is in reference/spec-format.md.

usage:
  python render.py SPEC.json [SPEC2.json ...]          -> <project>/out/<name>.jpg + <name>_phone.png
  python render.py specs/*.json --out DIR
  python render.py SPEC.json --var title="Top 5" --var img1=assets/a.jpg      (fill ${title} ${img1} in the spec)
  python render.py SPEC.json --set title.size=120 --set title.text="NEW"      (change one layer property, no file edit)
  python render.py SPEC.json --compare REF.jpg     also writes <name>_vs_ref.jpg and prints how close it is
  python render.py SPEC.json --debug               also writes <name>_debug.png with every layer's box and id

A missing image, person or font never stops the render: it draws a labelled placeholder / uses a fallback and
prints a warning, so you can see the layout and fix the input.
"""
import copy, hashlib, json, math, os, re, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance, ImageOps
import common
from common import color, warn, load_json
import fonts
import draw_lib as dl

WARNINGS = []


def W_(msg):
    WARNINGS.append(msg); warn(msg)


# ================================================================== context
class Ctx:
    def __init__(self, spec_path, spec):
        self.spec_path = os.path.abspath(spec_path) if spec_path else os.getcwd()
        self.spec_dir = os.path.dirname(self.spec_path) if spec_path else os.getcwd()
        self.project = find_project(self.spec_dir)
        self.cfg = load_json(os.path.join(self.project, "project.json")) if self.project else {}
        self.W, self.H = [int(v) for v in spec.get("size", [1280, 720])]
        self._results = None
        self.cache = os.path.join(self.project or self.spec_dir, ".cache"); os.makedirs(self.cache, exist_ok=True)
        brand = dict(self.cfg.get("brand", {})); brand.update(spec.get("brand", {}))
        if brand.get("color"):
            common.NAMED["brand"] = color(brand["color"])
        self.brand = brand
        self.boxes = []   # (id, box) for --debug
        self.content = []  # picture boxes: compare greys them out

    def results(self):
        if self._results is None:
            d = self.cfg.get("results_dir")
            self._results = []
            if d and os.path.isdir(d):
                import kit
                self._results = kit.load_results(d)
        return self._results


def find_project(d):
    d = os.path.abspath(d)
    for _ in range(4):
        if os.path.exists(os.path.join(d, "project.json")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None


# ================================================================== numbers, boxes
def num(v, axis, ctx):
    if isinstance(v, str) and v.strip().endswith("%"):
        return float(v.strip()[:-1]) / 100 * (ctx.W if axis == "x" else ctx.H)
    return float(v)


def get_box(L, ctx, natural=None):
    """-> (x, y, w, h). From box | pos+anchor+(w,h or natural size) | center."""
    if "box" in L:
        x, y, w, h = L["box"]
        return num(x, "x", ctx), num(y, "y", ctx), num(w, "x", ctx), num(h, "y", ctx)
    w = num(L["width"], "x", ctx) if "width" in L else None
    h = num(L["height"], "y", ctx) if "height" in L else None
    if "size" in L and L.get("type") in ("icon", "emoji"):
        w = h = num(L["size"], "x", ctx)
    if natural:
        nw, nh = natural
        if w and not h: h = w * nh / nw
        elif h and not w: w = h * nw / nh
        elif not w and not h: w, h = nw, nh
    w = w or 100; h = h or 100
    if "center" in L:
        cx, cy = num(L["center"][0], "x", ctx), num(L["center"][1], "y", ctx)
        return cx - w / 2, cy - h / 2, w, h
    px, py = L.get("pos", [0, 0])
    px, py = num(px, "x", ctx), num(py, "y", ctx)
    a = L.get("anchor", "lt")
    ax = {"l": 0, "m": .5, "c": .5, "r": 1}[a[0]]; ay = {"t": 0, "m": .5, "c": .5, "b": 1}[a[1]]
    return px - w * ax, py - h * ay, w, h


# ================================================================== images
_img_cache = {}


def placeholder(w, h, label):
    w, h = max(2, int(w)), max(2, int(h))
    im = Image.new("RGBA", (w, h), (58, 60, 66, 255)); d = ImageDraw.Draw(im)
    for k in range(-h, w, 28):
        d.line([(k, h), (k + h, 0)], fill=(72, 74, 80, 255), width=10)
    f = fonts.get("Inter", max(12, min(28, w // 14)), 700)
    d.multiline_text((w / 2, h / 2), "missing:\n" + label[-40:], font=f, fill=(255, 210, 60, 255), anchor="mm", align="center")
    return im


def load_src(src, ctx):
    """'result:N' | 'ref:NAME' | 'people:pid' | a path (spec folder, project, project/assets). None if missing."""
    if src is None:
        return None
    if isinstance(src, Image.Image):
        return src
    key = (src, ctx.project)
    if key in _img_cache:
        return _img_cache[key]
    im = None
    if src.startswith("result:"):
        R = ctx.results()
        if R:
            im = R[int(src.split(":")[1]) % len(R)]
        else:
            W_(f"{src}: no result images (project.json results_dir)")
    elif src.startswith("ref:"):
        if not ctx.cfg.get("refs_are_mine"):
            W_(f"{src}: reference images belong to other creators. Rebuild the element instead, or set "
               f"\"refs_are_mine\": true in project.json if these references are the user's own thumbnails.")
        else:
            name, _, crop = src[4:].partition("@")
            rd = ctx.cfg.get("refs_dir", "")
            for ext in ("", ".jpg", ".jpeg", ".png", ".webp"):
                p = os.path.join(rd, name + ext)
                if os.path.isfile(p):
                    im = Image.open(p).convert("RGBA")
                    if im.size != (1280, 720):
                        im = im.resize((1280, 720), Image.LANCZOS)
                    if crop:
                        x, y, w, h = [int(v) for v in crop.split(",")]
                        im = im.crop((x, y, x + w, y + h))
                    break
    elif src.startswith("people:"):
        p = os.path.join(ctx.project or "", "people", "cut", src[7:] + ".png")
        if os.path.exists(p):
            im = Image.open(p).convert("RGBA")
    else:
        for base in [ctx.spec_dir, ctx.project, os.path.join(ctx.project, "assets") if ctx.project else None, os.getcwd()]:
            if base is None:
                continue
            p = src if os.path.isabs(src) else os.path.join(base, src)
            if os.path.isfile(p):
                try:
                    im = ImageOps.exif_transpose(Image.open(p)).convert("RGBA")
                except Exception as e:
                    W_(f"cannot open {p}: {e}")
                break
    if im is None and not src.startswith("ref:"):
        W_(f"image not found: {src}")
    _img_cache[key] = im
    return im


def cutout(im, ctx, key):
    h = hashlib.md5((str(key) + str(im.size)).encode()).hexdigest()[:12]
    p = os.path.join(ctx.cache, f"cut_{h}.png")
    if os.path.exists(p):
        return Image.open(p).convert("RGBA")
    try:
        from rembg import remove, new_session
    except ImportError:
        W_("rembg is not installed: run setup.py; using the image without cutting it out"); return im
    print("  cutting out", key, "(rembg, first time only)")
    out = remove(im.convert("RGB"), session=new_session("isnet-general-use"))
    a = out.split()[-1].filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    out.putalpha(a); out.save(p)
    return out


def filters(im, f):
    if not f:
        return im
    al = im.split()[-1]; rgb = im.convert("RGB")
    if f.get("gray") or f.get("grayscale"):
        rgb = ImageOps.grayscale(rgb).convert("RGB")
    if f.get("sepia"):
        g = np.asarray(ImageOps.grayscale(rgb)).astype(np.float32); k = float(f["sepia"])
        sep = np.stack([g * 1.0 + 20, g * .92 + 8, g * .76], -1)
        rgb = Image.fromarray((np.asarray(rgb).astype(np.float32) * (1 - k) + sep * k).clip(0, 255).astype(np.uint8))
    if f.get("duotone"):
        a_, b_ = [np.array(color(c)[:3], np.float32) for c in f["duotone"]]
        g = np.asarray(ImageOps.grayscale(rgb)).astype(np.float32)[..., None] / 255
        rgb = Image.fromarray((a_ * (1 - g) + b_ * g).clip(0, 255).astype(np.uint8))
    if "hue" in f:
        hsv = np.asarray(rgb.convert("HSV")).copy(); hsv[..., 0] = ((hsv[..., 0].astype(int) + int(f["hue"] / 360 * 255)) % 256).astype(np.uint8)
        rgb = Image.fromarray(hsv, "HSV").convert("RGB")
    for k, E in (("brightness", ImageEnhance.Brightness), ("contrast", ImageEnhance.Contrast), ("saturation", ImageEnhance.Color)):
        if k in f:
            rgb = E(rgb).enhance(float(f[k]))
    if f.get("tint"):
        c, amt = f["tint"] if isinstance(f["tint"], list) and len(f["tint"]) == 2 and not isinstance(f["tint"][0], (int, float)) else (f["tint"], .3)
        a = np.asarray(rgb).astype(np.float32); cc = np.array(color(c)[:3], np.float32)
        lum = a.mean(-1, keepdims=True) / 255
        rgb = Image.fromarray((a * (1 - amt) + cc * lum * 1.6 * amt).clip(0, 255).astype(np.uint8))
    if f.get("invert"):
        rgb = ImageOps.invert(rgb)
    if f.get("blur"):
        rgb = rgb.filter(ImageFilter.GaussianBlur(float(f["blur"])))
    if f.get("sharpen"):
        rgb = rgb.filter(ImageFilter.UnsharpMask(2, int(100 * float(f["sharpen"])), 2))
    out = rgb.convert("RGBA"); out.putalpha(al)
    if "opacity" in f:
        out.putalpha(al.point(lambda v: int(v * float(f["opacity"]))))
    return out


def fit_image(im, w, h, fit="cover", focus=(0.5, 0.5)):
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    if fit == "stretch":
        return im.resize((w, h), Image.LANCZOS)
    if fit == "contain":
        s = min(w / im.width, h / im.height); r = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0)); out.paste(r, ((w - r.width) // 2, (h - r.height) // 2)); return out
    return dl.fit_cover(im, w, h, focus)


def rr_mask(w, h, r, shape="rrect"):
    s = 3; m = Image.new("L", (w * s, h * s), 0); d = ImageDraw.Draw(m)
    if shape == "circle" or shape == "ellipse":
        d.ellipse([0, 0, w * s - 1, h * s - 1], fill=255)
    else:
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], max(0, r) * s, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def frame_paper(im, margin, seed=1, col="#e2d8c4"):
    import random
    w, h = im.width + margin * 2, im.height + margin * 2
    paper = Image.new("RGBA", (w, h), color(col))
    pn = np.asarray(paper).astype(np.float32); pn[..., :3] -= np.random.default_rng(seed).random((h, w, 1)) * 26
    paper = Image.fromarray(pn.clip(0, 255).astype(np.uint8)); paper.alpha_composite(im, (margin, margin))
    r = random.Random(seed); m = Image.new("L", (w, h), 0)
    pts = [(w / 2 + max(-1, min(1, math.cos(2 * math.pi * t / 40) * 1.6)) * (w / 2 - r.uniform(0, 4)),
            h / 2 + max(-1, min(1, math.sin(2 * math.pi * t / 40) * 1.6)) * (h / 2 - r.uniform(0, 4))) for t in range(40)]
    ImageDraw.Draw(m).polygon(pts, fill=255); paper.putalpha(m)
    edge = ImageChops.subtract(m, m.filter(ImageFilter.GaussianBlur(10)))
    dk = Image.new("RGBA", (w, h), (90, 70, 40, 0)); dk.putalpha(edge.point(lambda v: min(255, v * 3)))
    return Image.alpha_composite(paper, dk)


def frame_polaroid(im, margin, col="#ffffff"):
    w, h = im.width + margin * 2, im.height + margin * 2 + int(margin * 2.6)
    out = Image.new("RGBA", (w, h), color(col)); out.alpha_composite(im, (margin, margin)); return out


def draw_border(im, width, col, radius=0, shape="rrect"):
    s = 3; w, h = im.size
    o = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    if shape in ("circle", "ellipse"):
        d.ellipse([0, 0, w * s - 1, h * s - 1], outline=color(col), width=int(width * s))
    else:
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius * s, outline=color(col), width=int(width * s))
    return Image.alpha_composite(im.convert("RGBA"), o.resize((w, h), Image.LANCZOS))


# ================================================================== layer renderers: return (elem, x, y) or ("base", img)
def L_bg(L, ctx, base):
    W, H = ctx.W, ctx.H
    if "image" in L or "src" in L:
        im = load_src(L.get("image") or L.get("src"), ctx)
        im = fit_image(im, W, H, "cover", L.get("focus", (.5, .5))) if im is not None else placeholder(W, H, str(L.get("image") or L.get("src")))
        im = filters(im, L.get("filter") or {k: L[k] for k in ("blur", "brightness", "contrast", "saturation", "gray", "sepia", "tint", "duotone") if k in L})
    elif "gradient" in L:
        g = L["gradient"]
        im = dl.gradient(W, H, g["stops"] if isinstance(g, dict) else g, g.get("angle", 90) if isinstance(g, dict) else 90)
    elif "radial" in L:
        r = L["radial"]
        im = dl.radial(W, H, r.get("inner", "#333"), r.get("outer", "#000"), r.get("center", (.5, .45)), r.get("radius", .8))
    else:
        im = Image.new("RGBA", (W, H), color(L.get("color", "#000000")))
    if L.get("overlay"):
        im = Image.alpha_composite(im.convert("RGBA"), Image.new("RGBA", (W, H), color(L["overlay"])))
    out = base.copy(); out.alpha_composite(im.convert("RGBA"))
    return "base", out


def L_image(L, ctx, base):
    src = L.get("src")
    im = load_src(src, ctx)
    missing = im is None
    if L.get("crop") and im is not None:
        x, y, w, h = L["crop"]; im = im.crop((int(x), int(y), int(x + w), int(y + h)))
    if im is not None and L.get("cutout"):
        im = cutout(im, ctx, src)
        bb = im.getbbox()
        if bb and L.get("trim", True):
            im = im.crop(bb)
    if L.get("quad"):
        import kit
        q = [[num(p[0], "x", ctx), num(p[1], "y", ctx)] for p in L["quad"]]
        qw = int(max(p[0] for p in q) - min(p[0] for p in q)); qh = int(max(p[1] for p in q) - min(p[1] for p in q))
        src_im = fit_image(im, qw * 2, qh * 2, L.get("fit", "cover"), L.get("focus", (.5, .5))) if im is not None else placeholder(qw * 2, qh * 2, str(src))
        src_im = filters(src_im, L.get("filter")).convert("RGBA")   # a JPG has no alpha: never use its blue channel as one
        r = int(L.get("radius", 0)) * 2
        if r:
            m = rr_mask(src_im.width, src_im.height, r); src_im.putalpha(ImageChops.multiply(src_im.split()[-1], m))
        if L.get("border"):
            src_im = draw_border(src_im, L["border"].get("width", 3) * 2, L["border"].get("color", "#fff"), r)
        return kit.warp(src_im, q, (ctx.W, ctx.H)), 0, 0
    x, y, w, h = get_box(L, ctx, natural=(im.width, im.height) if im is not None else None)
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    fit = L.get("fit", "contain" if L.get("cutout") else "cover")
    el = fit_image(im, w, h, fit, L.get("focus", (.5, .5))) if not missing else placeholder(w, h, str(src))
    el = filters(el, L.get("filter")).convert("RGBA")   # a JPG has no alpha: never use its blue channel as one
    shape = L.get("mask", "rrect"); r = int(L.get("radius", 0))
    if r or shape in ("circle", "ellipse"):
        el.putalpha(ImageChops.multiply(el.split()[-1], rr_mask(w, h, r, shape)))
    if L.get("border"):
        b = L["border"]; el = draw_border(el, b.get("width", 3), b.get("color", "#ffffff"), r, shape)
    fr = L.get("frame")
    if fr:
        m = int(fr.get("margin", max(8, w // 22)))
        el = frame_paper(el, m, fr.get("seed", 1), fr.get("color", "#e2d8c4")) if fr.get("kind", "paper") == "paper" else frame_polaroid(el, m, fr.get("color", "#fff"))
        x, y = x - m, y - m
    return el, x, y


def parse_runs(L):
    """-> list of runs: dicts {text, color, font, weight, italic, scale}."""
    base = {"color": L.get("color", L.get("fill", "#ffffff")), "font": L.get("font", "Poppins"), "weight": L.get("weight", 800),
            "italic": L.get("italic", False), "scale": 1.0}
    runs = []
    if "runs" in L:
        for r in L["runs"]:
            if isinstance(r, (list, tuple)):
                d = dict(base); d["text"] = r[0]
                if len(r) > 1: d["color"] = r[1]
            else:
                d = dict(base); d.update(r)
            runs.append(d)
    else:
        t = str(L.get("text", ""))
        pos = 0
        for m in re.finditer(r"\{([^{}/][^{}]*)\}(.*?)\{/\}", t, re.S):
            if m.start() > pos:
                d = dict(base); d["text"] = t[pos:m.start()]; runs.append(d)
            d = dict(base); d["text"] = m.group(2); d["color"] = m.group(1); runs.append(d)
            pos = m.end()
        if pos < len(t):
            d = dict(base); d["text"] = t[pos:]; runs.append(d)
    if L.get("upper"):
        for r in runs: r["text"] = r["text"].upper()
    return runs


def _tokens(runs):
    """Split runs into (word-or-space-or-newline, run) tokens."""
    out = []
    for r in runs:
        for tok in re.findall(r"\n|[ \t]+|[^\s]+", r["text"]):
            out.append((tok, r))
    return out


def _layout(runs, size, wrap_w, tracking):
    toks = _tokens(runs)
    lines, cur, cw = [], [], 0.0

    def tw(tok, r):
        f = fonts.get(r["font"], size * r.get("scale", 1), r["weight"], r["italic"])
        return f.getlength(tok) + tracking * size * len(tok)
    for tok, r in toks:
        if tok == "\n":
            lines.append(cur); cur, cw = [], 0; continue
        w = tw(tok, r)
        if wrap_w and tok.strip() and cur and cw + w > wrap_w:
            while cur and not cur[-1][0].strip():
                cw -= tw(*cur[-1]); cur.pop()
            lines.append(cur); cur, cw = [], 0
        if not cur and not tok.strip():
            continue
        cur.append((tok, r)); cw += w
    lines.append(cur)
    return [ln for ln in lines if ln] or [[("", runs[0] if runs else {"font": "Inter", "weight": 400, "italic": False, "color": "#fff"})]]


def bounce_block(L, size):
    """Each word drawn on its own, tilted and lifted a little (the hand-made 'bouncy' title look)."""
    import random
    B = L["bounce"] if isinstance(L["bounce"], dict) else {}
    rng = random.Random(B.get("seed", 3))
    rot, dy = float(B.get("rotate", 5)), float(B.get("dy", .08))
    angles = B.get("angles")
    words = []
    for tok, r in _tokens(parse_runs(L)):
        if tok.strip():
            words.append((tok, r))
    if not words:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    sub = {k: v for k, v in L.items() if k not in ("bounce", "text", "runs", "upper")}
    ims = []
    for i, (w, r) in enumerate(words):
        im = text_block(dict(sub, runs=[dict(r, text=w)]), size)
        a = angles[i % len(angles)] if angles else rng.uniform(-rot, rot)
        ims.append((im.rotate(a, Image.BICUBIC, expand=True), rng.uniform(-dy, dy) * size))
    gap = fonts.get(words[0][1]["font"], size, words[0][1]["weight"], words[0][1]["italic"]).getlength(" ") * float(B.get("gap", 1.4))
    Wt = int(sum(im.width for im, _ in ims) + gap * (len(ims) - 1)) + 4
    Ht = int(max(im.height + abs(o) * 2 for im, o in ims)) + 4
    out = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0)); x = 2
    for im, o in ims:
        out.alpha_composite(im, (int(x), int((Ht - im.height) / 2 + o))); x += im.width + gap
    bb = out.getbbox()
    return out.crop(bb) if bb else out


def text_block(L, size, wrap_w=None):
    """Render the text at `size`: returns tight RGBA (ink bbox, strokes and extrusion included)."""
    if L.get("bounce"):
        return bounce_block(L, size)
    runs = parse_runs(L)
    if not runs:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    tracking = float(L.get("tracking", 0))
    lines = _layout(runs, size, wrap_w, tracking)
    lg = float(L.get("line_gap", 1.0))
    strokes = L.get("stroke") or []
    if isinstance(strokes, dict): strokes = [strokes]
    strokes = sorted(strokes, key=lambda s: -s.get("width", 0))
    sw_max = max([int(s.get("width", 0) * size / 100 if s.get("relative") else s.get("width", 0)) for s in strokes] + [0])
    ex = L.get("extrude")
    exd = int(ex.get("depth", 8)) if ex else 0
    pad = sw_max + exd + 30
    widths = []
    for ln in lines:
        wsum = 0
        for tok, r in ln:
            f = fonts.get(r["font"], size * r.get("scale", 1), r["weight"], r["italic"]); wsum += f.getlength(tok) + tracking * size * len(tok)
        widths.append(wsum)
    asc = max(fonts.get(r["font"], size * r.get("scale", 1), r["weight"], r["italic"]).getmetrics()[0] for r in runs)
    desc = max(fonts.get(r["font"], size * r.get("scale", 1), r["weight"], r["italic"]).getmetrics()[1] for r in runs)
    lh = size * lg
    Wc = int(max(widths) + pad * 2 + 10); Hc = int(asc + desc + lh * (len(lines) - 1) + pad * 2)
    align = L.get("align", "center")

    def draw_pass(stroke_w, mono=None):
        """mono=None: coloured fill pass; else a single-colour silhouette with stroke_w."""
        im = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
        masks = []   # (mask, fill) for gradient fills
        for i, ln in enumerate(lines):
            x = pad + {"left": 0, "center": (max(widths) - widths[i]) / 2, "right": max(widths) - widths[i]}.get(align, 0)
            yb = pad + asc + i * lh
            for tok, r in ln:
                f = fonts.get(r["font"], size * r.get("scale", 1), r["weight"], r["italic"])
                fill = r["color"] if mono is None else mono
                tw_ = f.getlength(tok) + tracking * size * len(tok)
                if not tok.strip():
                    x += tw_; continue
                m = Image.new("L", (Wc, Hc), 0); dm = ImageDraw.Draw(m)
                if tracking:
                    xx = x
                    for ch in tok:
                        dm.text((xx, yb), ch, font=f, fill=255, anchor="ls", stroke_width=stroke_w, stroke_fill=255)
                        xx += f.getlength(ch) + tracking * size
                else:
                    dm.text((x, yb), tok, font=f, fill=255, anchor="ls", stroke_width=stroke_w, stroke_fill=255)
                masks.append((m, fill)); x += tw_
        # gradients span the whole block
        for m, fill in masks:
            if isinstance(fill, dict) and "gradient" in fill:
                bb = None
                for mm, _ in masks:
                    b = mm.getbbox()
                    if b: bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
                g = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
                if bb:
                    gg = dl.gradient(bb[2] - bb[0], bb[3] - bb[1], fill["gradient"], fill.get("angle", 90)); g.paste(gg, (bb[0], bb[1]))
                g.putalpha(ImageChops.multiply(g.split()[-1], m)); im.alpha_composite(g)
            else:
                im.alpha_composite(dl.fill_with(m, fill))
        return im

    out = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    sil_w = sw_max
    if ex:
        ang = math.radians(ex.get("angle", 60)); sil = draw_pass(sil_w, ex.get("color", "#000000"))
        for k in range(exd, 0, -1):
            shifted = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0)); shifted.paste(sil, (int(round(math.cos(ang) * k)), int(round(math.sin(ang) * k))), sil)
            out.alpha_composite(shifted)
    for s in strokes:
        w = int(s.get("width", 0) * size / 100) if s.get("relative") else int(s.get("width", 0))
        if w > 0:
            out.alpha_composite(draw_pass(w, s.get("color", "#000000")))
    out.alpha_composite(draw_pass(0))
    bb = out.getbbox()
    return out.crop(bb) if bb else Image.new("RGBA", (1, 1), (0, 0, 0, 0))


def plate(el, P):
    """A coloured plate (pill / box) behind text: P = {color, pad:[x,y], radius, border:{width,color}, gradient}."""
    px, py = P.get("pad", [24, 12]) if isinstance(P.get("pad", 0), list) else [P.get("pad", 20)] * 2
    w, h = el.width + px * 2, el.height + py * 2
    r = P.get("radius", h // 2)
    s = 3; m = Image.new("L", (w * s, h * s), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w * s - 1, h * s - 1], r * s, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    pl = dl.fill_with(m, {"gradient": P["gradient"], "angle": P.get("angle", 90)} if P.get("gradient") else P.get("color", "#e53935"))
    if P.get("border"):
        pl = draw_border(pl, P["border"].get("width", 3), P["border"].get("color", "#fff"), r)
    if P.get("skew"):
        pl = pl.transform(pl.size, Image.AFFINE, (1, math.tan(math.radians(P["skew"])), -h * math.tan(math.radians(P["skew"])) / 2, 0, 1, 0), Image.BICUBIC)
    pl.alpha_composite(el, (px, py))
    return pl, px, py


def L_text(L, ctx, base):
    wrap = L.get("wrap", False)
    if "box" in L:
        bx, by, bw, bh = get_box(L, ctx)
        if "size" in L:
            size = float(L["size"])
            el = text_block(L, size, bw if wrap else None)
            mw = bw
            while el.width > mw * 1.001 and size > 8 and L.get("shrink", True):
                size *= .95; el = text_block(L, size, bw if wrap else None)
        else:   # fit: largest size whose ink fits the box
            lo, hi = 6.0, float(L.get("max_size", 900)); el = None
            for _ in range(16):
                mid = (lo + hi) / 2
                e = text_block(L, mid, bw if wrap else None)
                if e.width <= bw and e.height <= bh:
                    lo, el = mid, e
                else:
                    hi = mid
                if hi - lo < .5:
                    break
            el = el or text_block(L, lo, bw if wrap else None)
        if L.get("plate"):
            el, ppx, ppy = plate(el, L["plate"])
        ha = L.get("align", "center"); va = L.get("valign", "middle")
        x = bx + {"left": 0, "center": (bw - el.width) / 2, "right": bw - el.width}.get(ha, 0)
        y = by + {"top": 0, "middle": (bh - el.height) / 2, "bottom": bh - el.height}.get(va, 0)
        return el, x, y
    size = float(L.get("size", 80))
    el = text_block(L, size, num(L["max_width"], "x", ctx) if wrap and L.get("max_width") else None)
    if L.get("max_width") and not wrap:
        mw = num(L["max_width"], "x", ctx)
        while el.width > mw and size > 8:
            size *= .95; el = text_block(L, size)
    if L.get("plate"):
        el, _, _ = plate(el, L["plate"])
    x, y, _, _ = get_box(dict(L, width=el.width, height=el.height), ctx)
    return el, x, y


def L_shape(L, ctx, base):
    k = L.get("shape", "rect")
    W, H = ctx.W, ctx.H
    if k == "arrow":
        a = [num(L["from"][0], "x", ctx), num(L["from"][1], "y", ctx)]; b = [num(L["to"][0], "x", ctx), num(L["to"][1], "y", ctx)]
        return dl.arrow_layer(W, H, a, b, L.get("bend", .25), L.get("width", 18), L.get("color", "#ff2a2a"), L.get("head", 2.6),
                              L.get("taper", True), L.get("outline"), L.get("hand", False)), 0, 0
    if k in ("line", "polyline", "polygon"):
        s = 3; im = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        pts = [(num(p[0], "x", ctx) * s, num(p[1], "y", ctx) * s) for p in L["points"]]
        if k == "polygon":
            d.polygon(pts, fill=color(L.get("fill", "#ffffff")))
            if L.get("outline"):
                d.line(pts + [pts[0]], fill=color(L["outline"].get("color", "#000")), width=int(L["outline"].get("width", 3) * s), joint="curve")
        else:
            wd = int(L.get("width", 6) * s)
            if L.get("dash"):
                dash, gap = [v * s for v in L["dash"]]
                for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                    seg = math.hypot(x1 - x0, y1 - y0); t = 0
                    while t < seg:
                        t1 = min(seg, t + dash)
                        d.line([(x0 + (x1 - x0) * t / seg, y0 + (y1 - y0) * t / seg), (x0 + (x1 - x0) * t1 / seg, y0 + (y1 - y0) * t1 / seg)], fill=color(L.get("color", "#fff")), width=wd)
                        t = t1 + gap
            else:
                d.line(pts, fill=color(L.get("color", "#ffffff")), width=wd, joint="curve")
                if L.get("round", True):
                    for x_, y_ in (pts[0], pts[-1]):
                        d.ellipse([x_ - wd / 2, y_ - wd / 2, x_ + wd / 2, y_ + wd / 2], fill=color(L.get("color", "#ffffff")))
        return im.resize((W, H), Image.LANCZOS), 0, 0
    x, y, w, h = get_box(L, ctx)
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    if k == "burst":
        return dl.burst(w, h, L.get("points", 14), L.get("inner", .62), L.get("fill", "#ffd400"), L.get("outline"), L.get("seed", 3)), x, y
    if k in ("scribble", "circle_highlight"):
        im, pad = dl.scribble_circle(w, h, L.get("color", "#ff2a2a"), L.get("width", 10), L.get("turns", 1.15), L.get("seed", 5))
        return im, x - pad, y - pad
    if k == "rays":
        s = 2; im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        cx, cy = [v * s for v in L.get("center_px", [w / 2, h / 2])]; n = int(L.get("count", 16)); R = math.hypot(w, h) * s
        c1, c2 = L.get("colors", ["#ffffff@0.18", "#ffffff@0"])
        for i in range(n):
            a0 = 2 * math.pi * i / n + math.radians(L.get("spin", 0)); a1 = a0 + math.pi / n
            d.polygon([(cx, cy), (cx + math.cos(a0) * R, cy + math.sin(a0) * R), (cx + math.cos(a1) * R, cy + math.sin(a1) * R)], fill=color(c1))
        im = im.resize((w, h), Image.LANCZOS)
        if L.get("fade", True):
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); cx2, cy2 = cx / s, cy / s
            fall = np.clip(1 - np.sqrt((xx - cx2) ** 2 + (yy - cy2) ** 2) / (max(w, h) * .75), 0, 1)
            a = np.asarray(im).copy(); a[..., 3] = (a[..., 3] * fall).astype(np.uint8); im = Image.fromarray(a)
        return im, x, y
    s = 3; m = Image.new("L", (w * s, h * s), 0); d = ImageDraw.Draw(m)
    r = int(L.get("radius", 0))
    if k in ("ellipse", "circle"):
        d.ellipse([0, 0, w * s - 1, h * s - 1], fill=255)
    else:
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], r * s, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    fill = L.get("fill", "#ffffff") if "fill" in L or "gradient" not in L else None
    if "gradient" in L:
        g = L["gradient"]; fill = {"gradient": g["stops"] if isinstance(g, dict) else g, "angle": g.get("angle", 90) if isinstance(g, dict) else 90}
    el = dl.fill_with(m, fill) if fill is not None else Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if L.get("outline"):
        el = draw_border(el, L["outline"].get("width", 3), L["outline"].get("color", "#ffffff"), r, "circle" if k in ("ellipse", "circle") else "rrect")
    return el, x, y


def L_icon(L, ctx, base):
    x, y, w, h = get_box(L, ctx)
    n = L.get("name", "check"); size = int(max(w, h))
    import kit
    kit.BRAND.update({k: v for k, v in ctx.brand.items() if v is not None})
    if n in ("brand", "brand3d"):
        el = kit.icon3d(size, L.get("tilt", 0))
    elif n == "brand_flat":
        el = kit.starburst(size, color(L.get("color", "brand"))[:3])
    elif n == "wordmark":
        el = kit.wordmark(int(h), color(L.get("color", "#ffffff"))[:3], L.get("mark", True))
    else:
        el = dl.icon(n, size, L.get("style", "badge"), L.get("color"), L.get("bg"), L.get("glyph_color", "#ffffff"))
    if n != "wordmark" and (el.width > w + 1 or el.height > h + 1):
        s = min(w / el.width, h / el.height); el = el.resize((max(1, int(el.width * s)), max(1, int(el.height * s))), Image.LANCZOS)
    return el, x + (w - el.width) / 2, y + (h - el.height) / 2


def L_emoji(L, ctx, base):
    x, y, w, h = get_box(L, ctx)
    el = fonts.emoji_img(L.get("char", "🔥"), int(max(w, h)))
    return el, x + (w - el.width) / 2, y + (h - el.height) / 2


def L_person(L, ctx, base):
    import kit
    pid = L.get("who") or L.get("person")
    pj = os.path.join(ctx.project or "", "people", "people.json")
    people = {k: v for k, v in (load_json(pj) if os.path.exists(pj) else {}).items() if not k.startswith("_")}
    if pid is None and people:
        pid = (ctx.cfg.get("cast", {}).get(L.get("role", "")) or next((k for k, v in people.items() if v.get("face_w")), None))
    face = [num(L.get("face", [640, 300])[0], "x", ctx), num(L.get("face", [640, 300])[1], "y", ctx)]
    fpx = float(L.get("face_px", 160))
    if not pid or pid not in people or not people[pid].get("face_w"):
        W_(f"person layer '{L.get('id', '')}': " + ("no person chosen (set \"who\" to a people.json id)" if not pid else f"'{pid}' is not in people/people.json with a measured face (run cutout.py)") + ": drawing a silhouette")
        im = Image.new("RGBA", (ctx.W, ctx.H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        fx, fy = face; r = fpx / 2
        d.ellipse([fx - r, fy - r * 1.25, fx + r, fy + r * 1.25], fill=(90, 92, 100, 255))
        d.rounded_rectangle([fx - r * 2.6, fy + r * 1.5, fx + r * 2.6, ctx.H + 40], int(r * 1.4), fill=(90, 92, 100, 255))
        if L.get("cover", ctx.cfg.get("cover_face", True)):
            kit.BRAND.update({k: v for k, v in ctx.brand.items() if v is not None})
            ic = kit.icon3d(int(fpx * 1.25)); im.alpha_composite(ic, (int(fx - ic.width / 2), int(fy - ic.height / 2)))
        return im, 0, 0
    info = people[pid]
    if L.get("reach_bottom", True):          # never a floating torso: grow until the body reaches the bottom edge
        ih = (info.get("size") or [0, 0])[1] or Image.open(os.path.join(ctx.project, "people", "cut", info.get("file", pid + ".png"))).height
        need = (ctx.H + 2 - face[1]) / max(1, ih - info["face"][1]) * info["face_w"]
        if need > fpx:
            W_(f"person '{pid}': face_px {fpx:.0f} -> {need:.0f} so the body reaches the bottom edge (set \"reach_bottom\": false to keep it)")
            fpx = need
    kit.PEOPLE.clear(); kit.PEOPLE.update(people); kit.PROJECT = ctx.project
    kit.P.clear(); kit.P.update(ctx.cfg)
    kit.BRAND.update({k: v for k, v in ctx.brand.items() if v is not None})
    kit.W, kit.H = ctx.W, ctx.H
    canvas = Image.new("RGBA", (ctx.W, ctx.H), (0, 0, 0, 0))
    sl = L.get("side_light")
    out, info = kit.place_person(canvas, pid, face, fpx, rim=tuple(color(L["rim"])[:3]) if L.get("rim") else None,
                                 rim_w=L.get("rim_width", 4), tint_col=tuple(color(L["tint"])[:3]) if L.get("tint") else None,
                                 tint_amt=L.get("tint_amount", .18), dim=L.get("dim", 1.0),
                                 side_light=(tuple(color(sl[0])[:3]), sl[1]) if sl else None,
                                 cover=L.get("cover"), tilt=L.get("tilt"), shadow_op=L.get("shadow_opacity", .45))
    if L.get("flip"):
        out = ImageOps.mirror(out)
    return out, 0, 0


def L_device(L, ctx, base):
    x, y, w, h = get_box(L, ctx)
    sc = load_src(L["screen"], ctx) if L.get("screen") else None
    if L.get("screen") and sc is None:
        sc = placeholder(int(w), int(h), str(L["screen"]))
    if sc is not None and L.get("screen_filter"):
        sc = filters(sc.convert("RGBA"), L["screen_filter"])
    return dl.device(L.get("kind", "laptop"), w, h, sc, L.get("body", "#111214"), L.get("title", ""), L.get("focus", (.5, .5))), x, y


def L_chart(L, ctx, base):
    x, y, w, h = get_box(L, ctx)
    return dl.chart(int(w), int(h), L.get("values", [1, 2, 1.5, 3, 2.6, 4.5]), L.get("kind", "line"), L.get("color", "#2fe05a"),
                    L.get("fill", True), L.get("width", 8), L.get("dot", True), grid=L.get("grid")), x, y


def L_map(L, ctx, base):
    x, y, w, h = get_box(L, ctx)
    el = dl.map_img(int(w), int(h), L.get("focus"), L.get("bbox"), L.get("highlight"), L.get("land", "#5c6846"), L.get("ocean", "#0b2a40"),
                    L.get("border", "#ffffff@0.35"), L.get("relief", True), L.get("labels"), L.get("label_font", "Poppins"), L.get("label_size"),
                    L.get("pad", .12), L.get("seed", 2), L.get("ocean_texture", True), L.get("parts"))
    r = int(L.get("radius", 0))
    if r:
        el.putalpha(ImageChops.multiply(el.split()[-1], rr_mask(el.width, el.height, r)))
    if L.get("frame_border"):
        el = draw_border(el, L["frame_border"].get("width", 3), L["frame_border"].get("color", "#fff"), r)
    return el, x, y


def L_drawing(L, ctx, base):
    x, y, w, h = get_box(L, ctx)
    k = L.get("kind", "stick_figure"); w, h = max(1, int(w)), max(1, int(h))
    if k == "stick_figure":
        el = dl.stick_figure(w, h, L.get("pose", "stand"), L.get("color", "#ffffff"), L.get("width"), L.get("face", "smile"))
    elif k == "money_bag":
        el = dl.money_bag(w, L.get("fill", "#0a0a0a"), L.get("color", "#ffffff"), L.get("sign", "$"), L.get("seed", 1))
    elif k == "cash_fan":
        el = dl.cash_fan(w, L.get("color", "#ffffff"), L.get("fill", "#0a0a0a"))
    elif k == "money_pile":
        el = dl.money_pile(w, h, L.get("color", "#8fc77a"), L.get("ink", "#2e5a2a"), L.get("seed", 4), L.get("peak", .3), L.get("density", 1.0),
                           L.get("profile"), L.get("note", .07))
    elif k == "bill":
        el = dl.bill(w, h, L.get("color", "#8fc77a"), L.get("ink", "#2e5a2a"), L.get("sign", "$"))
    else:
        W_(f"unknown drawing kind '{k}'"); el = placeholder(w, h, "drawing " + k)
    return el, x, y


def L_light(L, ctx, base):
    x, y, w, h = get_box(L, ctx)
    gl = Image.new("RGBA", (ctx.W, ctx.H), (0, 0, 0, 0))
    c = color(L.get("color", "#ff8a3d")); c = c[:3] + (int(L.get("alpha", c[3] if c[3] < 255 else 130)),)
    ImageDraw.Draw(gl).ellipse([x, y, x + w, y + h], fill=c)
    return gl.filter(ImageFilter.GaussianBlur(L.get("blur", max(w, h) * .25))), 0, 0


def L_vignette(L, ctx, base):
    import kit
    return "base", kit.vignette(base, L.get("strength", .5), L.get("power", 2.2))


def L_grain(L, ctx, base):
    a = np.asarray(base).astype(np.int16)
    n = np.random.default_rng(L.get("seed", 1)).normal(0, L.get("amount", 6), a.shape[:2])[..., None]
    a[..., :3] = (a[..., :3] + n).clip(0, 255)
    return "base", Image.fromarray(a.astype(np.uint8))


def L_adjust(L, ctx, base):
    return "base", filters(base, L)


def L_custom(L, ctx, base):
    """Runs a Python file from the user's own project. Off unless the user allows it: a spec shared by someone else
    must never be able to run code on this computer just by being rendered."""
    import importlib.util
    if not (ctx.cfg.get("allow_custom_code") or os.environ.get("THUMBCOPY_ALLOW_CODE") == "1"):
        warn("custom layer skipped: it runs Python code. Only if you wrote it yourself, allow it with "
             '"allow_custom_code": true in project.json or --allow-code')
        return None
    root = os.path.realpath(ctx.project or ctx.spec_dir)
    p = os.path.realpath(os.path.join(ctx.spec_dir, L["module"]))
    if not os.path.exists(p) and ctx.project:
        p = os.path.realpath(os.path.join(ctx.project, L["module"]))
    if os.path.commonpath([root, p]) != root:
        warn(f"custom layer skipped: {L['module']} is outside the project folder")
        return None
    spec = importlib.util.spec_from_file_location("custom_" + hashlib.md5(p.encode()).hexdigest()[:6], p)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    out = getattr(mod, L.get("fn", "draw"))(base, L.get("args", {}), ctx)
    if isinstance(out, tuple):
        return out
    return "base", out


RENDERERS = {"bg": L_bg, "background": L_bg, "image": L_image, "text": L_text, "shape": L_shape, "icon": L_icon, "emoji": L_emoji,
             "person": L_person, "device": L_device, "chart": L_chart, "map": L_map, "drawing": L_drawing, "light": L_light,
             "vignette": L_vignette, "grain": L_grain, "adjust": L_adjust, "custom": L_custom}


# ================================================================== effects + compositing
def _pad_layer(el, x, y, p):
    if p <= 0:
        return el, x, y
    out = Image.new("RGBA", (el.width + p * 2, el.height + p * 2), (0, 0, 0, 0)); out.paste(el, (p, p))
    return out, x - p, y - p


def sticker(el, strokes):
    """Outline around the element's shape (the white 'sticker' border on cut-outs)."""
    import cv2
    if isinstance(strokes, dict): strokes = [strokes]
    out = el
    for s in sorted(strokes, key=lambda s: -s.get("width", 0)):
        w = int(s.get("width", 6))
        a = np.asarray(el.split()[-1])
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (w * 2 + 1, w * 2 + 1))
        d = cv2.dilate(a, k)
        lay = Image.new("RGBA", el.size, color(s.get("color", "#ffffff"))); lay.putalpha(Image.fromarray(d).filter(ImageFilter.GaussianBlur(.7)))
        lay.alpha_composite(out); out = lay
    return out


def screen(base, layer):
    b = np.asarray(base).astype(np.float32) / 255; l = np.asarray(layer).astype(np.float32) / 255
    out = b.copy(); out[..., :3] = 1 - (1 - b[..., :3]) * (1 - l[..., :3] * l[..., 3:4])
    return Image.fromarray((out * 255).clip(0, 255).astype(np.uint8))


def blend(base, layer, mode):
    if mode in (None, "normal"):
        return Image.alpha_composite(base, layer)
    b = np.asarray(base).astype(np.float32) / 255; l = np.asarray(layer).astype(np.float32) / 255
    a = l[..., 3:4]; lb, ll = b[..., :3], l[..., :3]
    if mode == "multiply": mix = lb * ll
    elif mode == "screen": mix = 1 - (1 - lb) * (1 - ll)
    elif mode == "add": mix = np.clip(lb + ll, 0, 1)
    elif mode == "overlay": mix = np.where(lb < .5, 2 * lb * ll, 1 - 2 * (1 - lb) * (1 - ll))
    elif mode == "soft_light": mix = (1 - 2 * ll) * lb * lb + 2 * ll * lb
    elif mode == "darken": mix = np.minimum(lb, ll)
    elif mode == "lighten": mix = np.maximum(lb, ll)
    else:
        W_(f"unknown blend '{mode}'"); return Image.alpha_composite(base, layer)
    out = b.copy(); out[..., :3] = lb * (1 - a) + mix * a
    return Image.fromarray((out * 255).clip(0, 255).astype(np.uint8))


def composite(base, el, x, y, L, ctx):
    if L.get("flip"):
        el = ImageOps.mirror(el)
    if L.get("rotate"):
        cx, cy = x + el.width / 2, y + el.height / 2
        el = el.rotate(float(L["rotate"]), Image.BICUBIC, expand=True)
        x, y = cx - el.width / 2, cy - el.height / 2
    strokes = L.get("sticker") or (L.get("stroke") if L.get("type") not in ("text",) else None)
    if strokes:
        ws = [s.get("width", 6) for s in (strokes if isinstance(strokes, list) else [strokes])]
        el, x, y = _pad_layer(el, x, y, int(max(ws)) + 3)
        el = sticker(el, strokes)
    if "opacity" in L:
        el = el.copy(); el.putalpha(el.split()[-1].point(lambda v: int(v * float(L["opacity"]))))
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.paste(el, (int(round(x)), int(round(y))), el)
    if L.get("clip"):
        cx_, cy_, cw, ch = [int(v) for v in get_box({"box": L["clip"]}, ctx)]
        m = Image.new("L", base.size, 0); m.paste(rr_mask(cw, ch, int(L.get("clip_radius", 0))), (cx_, cy_))
        layer.putalpha(ImageChops.multiply(layer.split()[-1], m))
    al = layer.split()[-1]
    glows = L.get("glow") or []
    for g in (glows if isinstance(glows, list) else [glows]):
        gc = color(g.get("color", "brand")); blur = float(g.get("blur", 25)); st = float(g.get("strength", 1.0))
        a = al.point(lambda v: min(255, int(v * st)))
        if g.get("spread"):
            import cv2
            k = int(g["spread"]); a = Image.fromarray(cv2.dilate(np.asarray(a), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k * 2 + 1, k * 2 + 1))))
        gl = Image.new("RGBA", base.size, gc[:3] + (0,)); gl.putalpha(a.filter(ImageFilter.GaussianBlur(blur)))
        base = screen(base, gl) if g.get("mode", "screen") == "screen" else Image.alpha_composite(base, gl)
    shadows = L.get("shadow") or []
    for s in (shadows if isinstance(shadows, list) else [shadows]):
        if s is True: s = {}
        sc = color(s.get("color", "#000000")); op = float(s.get("opacity", .6)); blur = float(s.get("blur", 16))
        dx, dy = s.get("offset", [0, 10])
        a = al
        if s.get("spread"):
            import cv2
            k = int(s["spread"]); a = Image.fromarray(cv2.dilate(np.asarray(a), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k * 2 + 1, k * 2 + 1))))
        sh = Image.new("RGBA", base.size, sc[:3] + (0,)); sh.putalpha(a.point(lambda v: int(v * op)))
        sh = ImageChops.offset(sh, int(dx), int(dy))
        if blur:
            sh = sh.filter(ImageFilter.GaussianBlur(blur))
        base = Image.alpha_composite(base, sh)
    return blend(base, layer, L.get("blend"))


def finish(im, F):
    if F is False:
        return im.convert("RGB")
    F = F if isinstance(F, dict) else {}
    im = im.convert("RGB")
    sh = float(F.get("sharpen", .45))
    if sh:
        im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=int(100 * sh), threshold=3))
    cl = float(F.get("clarity", .1))
    if cl:
        im = im.filter(ImageFilter.UnsharpMask(radius=14, percent=int(100 * cl), threshold=0))
    im = ImageEnhance.Contrast(im).enhance(float(F.get("contrast", 1.04)))
    im = ImageEnhance.Color(im).enhance(float(F.get("saturation", 1.06)))
    g = float(F.get("grain", 2.0))
    if g:
        a = np.asarray(im).astype(np.int16); n = np.random.default_rng(1).normal(0, g, a.shape[:2])[..., None]
        im = Image.fromarray((a + n).clip(0, 255).astype(np.uint8))
    return im


# ================================================================== spec loading
def subst(obj, vars_):
    if isinstance(obj, str):
        def rep(m):
            k = m.group(1)
            if k in vars_:
                return str(vars_[k])
            W_(f"variable ${{{k}}} has no value (use --var {k}=... or \"vars\")"); return ""
        if re.fullmatch(r"\$\{([^}]+)\}", obj) and obj[2:-1] in vars_ and not isinstance(vars_[obj[2:-1]], str):
            return vars_[obj[2:-1]]
        return re.sub(r"(?<!\$)\$\{([^}]+)\}", rep, obj).replace("$${", "${")
    if isinstance(obj, list):
        return [subst(v, vars_) for v in obj]
    if isinstance(obj, dict):
        return {k: subst(v, vars_) for k, v in obj.items()}
    return obj


def set_path(spec, path, value):
    lid, _, prop = path.partition(".")
    for L in spec.get("layers", []):
        if L.get("id") == lid:
            cur = L; parts = prop.split(".")
            for p in parts[:-1]:
                cur = cur.setdefault(p, {})
            cur[parts[-1]] = value
            return True
    if lid in ("finish", "vars", "size", "name"):
        cur = spec.setdefault(lid, {}) if prop else spec
        if prop: cur[prop] = value
        return True
    W_(f"--set {path}: no layer with id '{lid}'")
    return False


def load_spec(path, seen=None):
    seen = seen or set()
    if path in seen:
        raise SystemExit(f"'extends' loop at {path}")
    seen.add(path)
    spec = load_json(path)
    if "extends" in spec:
        parent = spec["extends"] if os.path.isabs(spec["extends"]) else os.path.join(os.path.dirname(path), spec["extends"])
        if not os.path.exists(parent):
            alt = os.path.join(common.SKILL, "styles", os.path.basename(spec["extends"]))
            parent = alt if os.path.exists(alt) else parent
        base = load_spec(parent, seen)
        out = copy.deepcopy(base)
        for k, v in spec.items():
            if k in ("extends", "set", "add", "remove", "layers"):
                continue
            if k == "vars":
                out.setdefault("vars", {}).update(v)
            else:
                out[k] = v
        if "layers" in spec:
            out["layers"] = spec["layers"]
        rm = set(spec.get("remove", []))
        out["layers"] = [L for L in out.get("layers", []) if L.get("id") not in rm]
        for item in spec.get("add", []):
            if "after" in item or "before" in item:
                ref = item.get("after") or item.get("before")
                idx = next((i for i, L in enumerate(out["layers"]) if L.get("id") == ref), len(out["layers"]) - 1)
                out["layers"].insert(idx + (1 if "after" in item else 0), item["layer"])
            else:
                out["layers"].append(item.get("layer", item))
        for k, v in spec.get("set", {}).items():
            set_path(out, k, v)
        out["_base_dir"] = base.get("_base_dir", os.path.dirname(parent))
        return out
    return spec


def render_spec(spec, spec_path=None, extra_vars=None, sets=None, debug=False):
    ctx = Ctx(spec_path, spec)
    vars_ = dict(ctx.cfg.get("vars", {})); vars_.update(spec.get("vars", {})); vars_.update(extra_vars or {})
    vars_.setdefault("topic", ctx.cfg.get("topic", ""))
    vars_.setdefault("brand", ctx.brand.get("word", ""))
    for k, v in (sets or {}).items():
        set_path(spec, k, v)
    layers = subst(spec.get("layers", []), vars_)
    base = Image.new("RGBA", (ctx.W, ctx.H), color(spec.get("background", "#000000")))
    for i, L in enumerate(layers):
        hid = L.get("hidden")
        if (hid is True or str(hid).lower() in ("true", "1", "yes")) or L.get("type") == "note":
            continue
        t = L.get("type")
        fn = RENDERERS.get(t)
        lid = L.get("id", f"#{i}:{t}")
        if fn is None:
            W_(f"layer {lid}: unknown type '{t}'. Types: {', '.join(RENDERERS)}"); continue
        try:
            out = fn(L, ctx, base)
            if out is None:          # the layer chose to draw nothing (it already said why)
                continue
            if out[0] == "base":
                base = out[1]
            else:
                el, x, y = out
                base = composite(base, el.convert("RGBA"), x, y, L, ctx)
                ctx.boxes.append((lid, (x, y, el.width, el.height)))
                if t in ("image", "device", "map") and not str(L.get("src", "")).startswith("ref:"):
                    ctx.content.append([int(x), int(y), int(el.width), int(el.height)])
        except SystemExit:
            raise
        except Exception as e:
            W_(f"layer {lid} ({t}) failed: {e.__class__.__name__}: {e}")
            if os.environ.get("THUMBCOPY_DEBUG"):
                traceback.print_exc()
    return finish(base, spec.get("finish", {})), ctx


def debug_overlay(im, ctx):
    d_im = im.convert("RGBA"); d = ImageDraw.Draw(d_im)
    f = fonts.get("Inter", 15, 700)
    for k, (lid, (x, y, w, h)) in enumerate(ctx.boxes):
        if w >= ctx.W - 2 and h >= ctx.H - 2:
            continue
        c = [(255, 60, 60), (60, 200, 255), (255, 210, 0), (80, 255, 120), (255, 90, 255)][k % 5]
        d.rectangle([x, y, x + w, y + h], outline=c + (255,), width=2)
        lab = f"{lid} [{int(x)},{int(y)},{int(w)},{int(h)}]"
        d.rectangle([x, y, x + f.getlength(lab) + 6, y + 18], fill=(0, 0, 0, 200)); d.text((x + 3, y + 1), lab, font=f, fill=c + (255,))
    return d_im.convert("RGB")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__); return 0
    specs, out_dir, vars_, sets, ref, debug = [], None, {}, {}, None, False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--out": out_dir = argv[i + 1]; i += 2
        elif a == "--var":
            k, _, v = argv[i + 1].partition("="); vars_[k] = v; i += 2
        elif a == "--set":
            k, _, v = argv[i + 1].partition("=")
            try: v = json.loads(v)
            except Exception: pass
            sets[k] = v; i += 2
        elif a == "--compare": ref = argv[i + 1]; i += 2
        elif a == "--debug": debug = True; i += 1
        elif a == "--allow-code": os.environ["THUMBCOPY_ALLOW_CODE"] = "1"; i += 1
        else: specs.append(a); i += 1
    made = []
    for sp in specs:
        WARNINGS.clear()
        spec = load_spec(os.path.abspath(sp))
        name = spec.get("name") or os.path.splitext(os.path.basename(sp))[0]
        name = re.sub(r"[^\w.-]+", "_", os.path.basename(str(name))).strip("._") or "thumbnail"   # never write outside out/
        im, ctx = render_spec(spec, sp, vars_, sets, debug)
        od = out_dir or os.path.join(ctx.project or os.path.dirname(os.path.abspath(sp)), "out")
        os.makedirs(od, exist_ok=True)
        p = os.path.join(od, name + ".jpg")
        im.save(p, quality=95)
        im.resize((168, int(168 * im.height / im.width)), Image.LANCZOS).save(os.path.join(od, name + "_phone.png"))
        if debug:
            debug_overlay(im, ctx).save(os.path.join(od, name + "_debug.png"))
        print(f"saved {p}" + (f"   ({len(WARNINGS)} warning(s) above)" if WARNINGS else ""))
        if ref:
            import compare
            compare.compare(ref, p, os.path.join(od, name + "_vs_ref.jpg"), ctx.content)
        made.append(p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
