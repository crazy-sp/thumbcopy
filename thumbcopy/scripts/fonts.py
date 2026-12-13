"""Any Google Fonts family (all free: SIL OFL / Apache / UFL), downloaded on first use, plus colour emoji.

usage:
  python fonts.py get "Bebas Neue" "Anton" ...           download families
  python fonts.py match "Impact"                          free look-alike for a paid/system font
  python fonts.py styles                                  font families grouped by the look they give
  python fonts.py specimen OUT.png "TEXT" "Anton" "Bebas Neue:400" "Poppins:900" ... [--ref REF.jpg --box x,y,w,h]
        renders TEXT in each font (one row each) under a crop of the reference, to pick the closest match by eye
  python fonts.py list                                    families already downloaded

In a spec:  "font": "Poppins", "weight": 800, "italic": false     (or "font": "/path/to/own.ttf")
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FONTS, fetch, warn

GF = "https://raw.githubusercontent.com/google/fonts/main/{lic}/{slug}/{file}"
WEIGHTS = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold",
           700: "Bold", 800: "ExtraBold", 900: "Black"}

# paid / system fonts people see in thumbnails -> closest free family (weight)
ALIASES = {
    "impact": ("Anton", 400), "bebas": ("Bebas Neue", 400), "bebas neue": ("Bebas Neue", 400),
    "the bold font": ("Anton", 400), "league gothic": ("League Gothic", 400),
    "futura": ("Jost", 700), "futura bold": ("Jost", 800), "gotham": ("Montserrat", 800), "gotham black": ("Montserrat", 900),
    "proxima nova": ("Figtree", 800), "helvetica": ("Inter", 700), "helvetica neue": ("Inter", 700), "arial": ("Arimo", 700),
    "arial black": ("Archivo Black", 400), "sf pro": ("Inter", 700), "san francisco": ("Inter", 700),
    "avenir": ("Nunito Sans", 800), "gilroy": ("Plus Jakarta Sans", 800), "product sans": ("Poppins", 600),
    "burbank": ("Lilita One", 400), "burbank big condensed": ("Lilita One", 400), "komika axis": ("Bangers", 400),
    "obelix pro": ("Luckiest Guy", 400), "coolvetica": ("Inter Tight", 800), "akira": ("Dela Gothic One", 400),
    "akira expanded": ("Dela Gothic One", 400), "montserrat black": ("Montserrat", 900), "roboto black": ("Roboto", 900),
    "trajan": ("Cinzel", 700), "times new roman": ("Tinos", 700), "georgia": ("Gelasio", 700), "garamond": ("EB Garamond", 700),
    "comic sans": ("Comic Neue", 700), "segoe ui": ("Noto Sans", 700), "din": ("Barlow", 700), "din condensed": ("Barlow Condensed", 700),
    "eurostile": ("Michroma", 400), "bank gothic": ("Orbitron", 700), "brush script": ("Pacifico", 400),
    "trade gothic": ("Oswald", 700), "knockout": ("Oswald", 700), "druk": ("Anton", 400), "druk wide": ("Dela Gothic One", 400),
}

STYLES = {
    "heavy geometric sans (most YouTube titles)": ["Poppins:900", "Montserrat:900", "Inter:900", "Archivo Black", "Figtree:900", "Outfit:900"],
    "condensed / tall impact": ["Anton", "Bebas Neue", "Oswald:700", "League Gothic", "Barlow Condensed:800", "Antonio:700"],
    "rounded / playful / gaming": ["Lilita One", "Luckiest Guy", "Bangers", "Fredoka:700", "Baloo 2:800", "Titan One"],
    "serif / documentary / premium": ["Playfair Display:900", "DM Serif Display", "Source Serif 4:700", "Cinzel:800", "Abril Fatface"],
    "handwritten / marker": ["Permanent Marker", "Gochi Hand", "Caveat Brush", "Rock Salt", "Kalam:700", "Patrick Hand"],
    "distressed / grunge": ["Rubik Dirt", "Rubik Wet Paint", "Special Elite", "Rubik Glitch", "Bungee Shade"],
    "tech / sci-fi": ["Orbitron:900", "Audiowide", "Michroma", "Exo 2:900", "Rajdhani:700"],
    "code / mono": ["JetBrains Mono:800", "Fira Code:700", "Space Mono:700", "IBM Plex Mono:700"],
    "horror": ["Creepster", "Nosifer", "Butcherman", "Eater"],
    "pixel / retro game": ["Press Start 2P", "Silkscreen", "VT323", "Pixelify Sans:700"],
    "script / elegant": ["Pacifico", "Dancing Script:700", "Great Vibes", "Lobster"],
}

LEGACY = {"black": "Inter-Black.ttf", "display": "InterDisplay-Black.ttf", "bold": "Inter-Bold.ttf", "semi": "Inter-SemiBold.ttf",
          "serif": "SourceSerif4.ttf", "italic": "PlayfairDisplay-Italic.ttf"}


def slug(family):
    return re.sub(r"[^a-z0-9]", "", family.lower())


def _parse_metadata(txt):
    fonts = []
    for blk in re.findall(r"fonts \{(.*?)\n\}", txt, re.S):
        g = lambda k: (re.search(k + r':\s*"?([^"\n]+)"?', blk) or [None, None])[1]
        fonts.append({"style": g("style"), "weight": int(g("weight") or 400), "file": g("filename")})
    return fonts


_missing = set()


def ensure(family):
    """Download a Google Fonts family into FONTS/<slug>/ (once). Returns the folder or None."""
    s = slug(family)
    if s in _missing:
        return None
    d = os.path.join(FONTS, s)
    if os.path.isdir(d) and any(f.endswith((".ttf", ".otf")) for f in os.listdir(d)):
        return d
    for lic in ("ofl", "apache", "ufl"):
        try:
            meta = fetch(GF.format(lic=lic, slug=s, file="METADATA.pb"), timeout=30).decode("utf-8")
        except Exception:
            continue
        files = {f["file"] for f in _parse_metadata(meta) if f["file"]}
        if not files:
            continue
        os.makedirs(d, exist_ok=True)
        for fn in sorted(files):
            fetch(GF.format(lic=lic, slug=s, file=fn.replace("[", "%5B").replace("]", "%5D")), os.path.join(d, fn))
        for lf in ("OFL.txt", "LICENSE.txt", "UFL.txt"):
            try:
                fetch(GF.format(lic=lic, slug=s, file=lf), os.path.join(d, lf), timeout=20); break
            except Exception:
                pass
        open(os.path.join(d, "METADATA.pb"), "w", encoding="utf-8").write(meta)
        print(f"  font: downloaded {family} ({lic.upper()}) -> {d}")
        return d
    _missing.add(s)
    return None


def _candidates(d):
    meta = os.path.join(d, "METADATA.pb")
    if os.path.exists(meta):
        out = [f for f in _parse_metadata(open(meta, encoding="utf-8").read()) if f["file"] and os.path.exists(os.path.join(d, f["file"]))]
        if out:
            return out
    out = []
    for fn in os.listdir(d):
        if fn.endswith((".ttf", ".otf")):
            wt = next((k for k, v in WEIGHTS.items() if v.lower() in fn.lower().replace("-", "")), 400)
            out.append({"file": fn, "style": "italic" if "italic" in fn.lower() else "normal", "weight": wt})
    return out


def resolve(family, weight=400, italic=False):
    """-> (path, variable_weight_or_None). Downloads if needed. Falls back to Inter with a warning."""
    if not family:
        family = "Inter"
    if os.path.sep in family or family.lower().endswith((".ttf", ".otf")):
        if os.path.exists(family):
            return family, None
        warn(f"font file not found: {family}; using Inter")
        family = "Inter"
    if family in LEGACY and os.path.exists(os.path.join(FONTS, LEGACY[family])):
        return os.path.join(FONTS, LEGACY[family]), None
    d = ensure(family)
    key = family.lower().strip()
    if d is None and key in ALIASES:
        fam2, w2 = ALIASES[key]
        warn(f"'{family}' is not a free font: using the look-alike '{fam2}'")
        family, weight = fam2, weight if weight != 400 else w2
        d = ensure(family)
    if d is None:
        warn(f"font family '{family}' not found on Google Fonts; using Inter. Try: python fonts.py match \"{family}\"")
        if family == "Inter":
            raise SystemExit("cannot download Inter: check the internet connection, then run setup.py")
        return resolve("Inter", weight, italic)
    want = "italic" if italic else "normal"
    cands = _candidates(d)
    same = [c for c in cands if (c["style"] or "normal") == want] or cands
    variable = [c for c in same if "[" in c["file"]]
    if variable:
        return os.path.join(d, variable[0]["file"]), weight
    best = min(same, key=lambda c: abs(c["weight"] - weight))
    return os.path.join(d, best["file"]), None


_cache = {}


def get(family="Inter", size=40, weight=400, italic=False):
    """A Pillow FreeTypeFont, variable axes set by name (weight, optical size, width)."""
    from PIL import ImageFont
    size = max(4, int(round(size)))
    k = (family, size, weight, italic)
    if k in _cache:
        return _cache[k]
    path, vw = resolve(family, weight, italic)
    f = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM if _raqm() else ImageFont.Layout.BASIC)
    try:
        axes = f.get_variation_axes()
        vals = []
        for a in axes:
            n = a["name"].decode() if isinstance(a["name"], bytes) else str(a["name"])
            n = n.lower()
            if n.startswith("weight"):
                vals.append(max(a["minimum"], min(a["maximum"], vw if vw else weight)))
            elif n.startswith("optical"):
                vals.append(max(a["minimum"], min(a["maximum"], min(size, 72))))
            elif n.startswith("italic"):
                vals.append(1 if italic else 0)
            else:
                vals.append(a["default"])
        if axes:
            f.set_variation_by_axes(vals)
    except Exception:
        pass
    _cache[k] = f
    return f


def _raqm():
    from PIL import features
    return features.check("raqm")


# ------------------------------------------------------------------ emoji (Noto Emoji PNGs, Apache 2.0, one small file each)
EMOJI = "https://raw.githubusercontent.com/googlefonts/noto-emoji/main/2D/png/512/emoji_u{code}.png"


def emoji_img(ch, size):
    """A colour emoji as RGBA, `size` px on its longest side. Downloaded once per emoji."""
    from PIL import Image
    cps = [f"{ord(c):x}" for c in ch if ord(c) != 0xFE0F]
    d = os.path.join(FONTS, "emoji"); os.makedirs(d, exist_ok=True)
    for code in ("_".join(cps), "_".join(c for c in cps if c != "200d")):
        p = os.path.join(d, code + ".png")
        if not os.path.exists(p):
            try:
                fetch(EMOJI.format(code=code), p, timeout=30)
            except Exception:
                continue
        im = Image.open(p).convert("RGBA")
        im = im.crop(im.getbbox() or (0, 0, im.width, im.height))
        s = size / max(im.size)
        return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    warn(f"emoji {ch!r} not found in Noto Emoji")
    return Image.new("RGBA", (size, size), (0, 0, 0, 0))


# ------------------------------------------------------------------ CLI
def _spec(s):
    fam, _, w = s.partition(":")
    it = w.endswith("i")
    return fam, int(w.rstrip("i") or 400), it


def specimen(out, text, fams, ref=None, box=None):
    from PIL import Image, ImageDraw
    rows = []
    if ref:
        im = Image.open(ref).convert("RGB")
        if im.size != (1280, 720):
            im = im.resize((1280, 720), Image.LANCZOS)
        if box:
            x, y, w, h = box
            im = im.crop((x, y, x + w, y + h))
        im.thumbnail((1400, 220), Image.LANCZOS)
        rows.append(("REFERENCE", im))
    for s in fams:
        fam, wt, it = _spec(s)
        try:
            f = get(fam, 120, wt, it)
        except SystemExit as e:
            warn(str(e)); continue
        bb = f.getbbox(text)
        im = Image.new("RGB", (bb[2] - bb[0] + 40, bb[3] - bb[1] + 40), (20, 20, 20))
        ImageDraw.Draw(im).text((20 - bb[0], 20 - bb[1]), text, font=f, fill="white")
        im.thumbnail((1400, 160), Image.LANCZOS)
        rows.append((s, im))
    W_ = max(r[1].width for r in rows) + 260
    H_ = sum(r[1].height + 16 for r in rows) + 10
    sh = Image.new("RGB", (W_, H_), (8, 8, 8)); d = ImageDraw.Draw(sh); y = 8
    lab = get("Inter", 22, 700)
    for name, im in rows:
        d.text((10, y + im.height // 2 - 12), name[:24], font=lab, fill=(255, 210, 60))
        sh.paste(im, (250, y)); y += im.height + 16
    sh.save(out)
    print("specimen:", out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    cmd = a[0]
    if cmd == "get":
        for fam in a[1:]:
            print(fam, "->", ensure(fam) or "NOT FOUND (check the exact Google Fonts name)")
    elif cmd == "match":
        q = " ".join(a[1:]).lower()
        hit = ALIASES.get(q)
        print(f"{' '.join(a[1:])} -> {hit[0]} (weight {hit[1]})" if hit else
              f"no alias; if it is a Google Font use it directly, else run: python fonts.py styles")
    elif cmd == "styles":
        for k, v in STYLES.items():
            print(f"{k}:\n    " + ", ".join(v))
    elif cmd == "list":
        for d in sorted(os.listdir(FONTS)):
            if os.path.isdir(os.path.join(FONTS, d)):
                print(d)
    elif cmd == "specimen":
        ref = box = None
        if "--ref" in a:
            i = a.index("--ref"); ref = a[i + 1]; del a[i:i + 2]
        if "--box" in a:
            i = a.index("--box"); box = [int(v) for v in a[i + 1].split(",")]; del a[i:i + 2]
        specimen(a[1], a[2], a[3:], ref, box)
    else:
        print(__doc__)
