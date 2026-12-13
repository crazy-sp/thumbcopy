"""How close is my thumbnail to the reference? Scores + a visual diff sheet.

usage: python compare.py REF.jpg OUT.jpg [SHEET.jpg] [--ignore x,y,w,h ...]
       (render.py SPEC --compare REF does this for you and greys out every picture layer automatically)

Scores (0-100, higher = closer):
  layout   big shapes and light/dark masses in the same places (blurred structure)
  detail   edges line up: card borders, text shapes, outlines (edge overlap F1)
  colour   the same colours in the same places (16x9 Lab map)
  overall  0.4 layout + 0.3 detail + 0.3 colour
It also names the 3 cells (of a 4x3 grid) that differ most and how (darker, more saturated, hue...).
The sheet shows: reference | yours / 50% blend | edges (red = reference, cyan = yours, white = both).
Pictures inside cards will differ on purpose (you don't reuse other creators' images): look at the layout,
the text, the colours and the edges, not the photo content. 85+ layout and 75+ colour = a close copy.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
import numpy as np
from PIL import Image, ImageDraw

import sys
for _s in (sys.stdout, sys.stderr):  # Windows consoles: never crash printing a special character
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _load(p, size=(1280, 720)):
    im = Image.open(p).convert("RGB")
    return im.resize(size, Image.LANCZOS) if im.size != size else im


def ssim(a, b):
    import cv2
    a = a.astype(np.float64); b = b.astype(np.float64)
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mu_a = cv2.GaussianBlur(a, (7, 7), 1.5); mu_b = cv2.GaussianBlur(b, (7, 7), 1.5)
    va = cv2.GaussianBlur(a * a, (7, 7), 1.5) - mu_a ** 2; vb = cv2.GaussianBlur(b * b, (7, 7), 1.5) - mu_b ** 2
    cov = cv2.GaussianBlur(a * b, (7, 7), 1.5) - mu_a * mu_b
    m = ((2 * mu_a * mu_b + C1) * (2 * cov + C2)) / ((mu_a ** 2 + mu_b ** 2 + C1) * (va + vb + C2))
    return float(m.mean())


def edges(im):
    import cv2
    g = np.asarray(im.convert("L").resize((640, 360), Image.LANCZOS))
    return cv2.Canny(cv2.GaussianBlur(g, (3, 3), 0), 60, 160) > 0


def lab(im, size):
    import cv2
    return cv2.cvtColor(np.asarray(im.resize(size, Image.BOX)), cv2.COLOR_RGB2LAB).astype(np.float32)


def scores(ref, out):
    import cv2
    s_layout = ssim(np.asarray(ref.convert("L").resize((64, 36), Image.BOX)), np.asarray(out.convert("L").resize((64, 36), Image.BOX)))
    er, eo = edges(ref), edges(out)
    k = np.ones((7, 7), np.uint8)
    dr, do = cv2.dilate(er.astype(np.uint8), k) > 0, cv2.dilate(eo.astype(np.uint8), k) > 0
    P = (eo & dr).sum() / max(1, eo.sum()); R = (er & do).sum() / max(1, er.sum())
    f1 = 2 * P * R / max(1e-6, P + R)
    lr, lo = lab(ref, (16, 9)), lab(out, (16, 9))
    de = np.sqrt(((lr - lo) ** 2).sum(-1)).mean()
    s_col = max(0.0, 1 - de / 60)
    overall = 0.4 * max(0, s_layout) + 0.3 * f1 + 0.3 * s_col
    # per-cell hints (4 x 3)
    hints = []
    rr, oo = lab(ref, (4, 3)), lab(out, (4, 3))
    cells = []
    for j in range(3):
        for i in range(4):
            a, b = rr[j, i], oo[j, i]
            d = float(np.sqrt(((a - b) ** 2).sum()))
            cells.append((d, i, j, a, b))
    for d, i, j, a, b in sorted(cells, reverse=True)[:3]:
        if d < 12:
            break
        why = []
        dl = (b[0] - a[0]) * 100 / 255
        if abs(dl) > 6: why.append(f"{'brighter' if dl > 0 else 'darker'} by {abs(dl):.0f}%")
        ca, cb = np.hypot(a[1] - 128, a[2] - 128), np.hypot(b[1] - 128, b[2] - 128)
        if abs(cb - ca) > 6: why.append("more saturated" if cb > ca else "less saturated")
        ha, hb = np.degrees(np.arctan2(a[2] - 128, a[1] - 128)), np.degrees(np.arctan2(b[2] - 128, b[1] - 128))
        dh = (hb - ha + 180) % 360 - 180
        if min(ca, cb) > 8 and abs(dh) > 15: why.append(f"hue off by {dh:+.0f} deg")
        hints.append(f"x {i * 320}-{(i + 1) * 320}, y {j * 240}-{(j + 1) * 240}: yours is " + (", ".join(why) or "different in shape: check sizes / positions there on the sheet"))
    return {"layout": round(max(0, s_layout) * 100), "detail": round(f1 * 100), "colour": round(s_col * 100), "overall": round(overall * 100)}, hints, er, eo


def neutralise(im, boxes):
    """Flatten picture areas (cards, screens) to one grey in both images: score the DESIGN, not the photo content."""
    im = im.copy(); d = ImageDraw.Draw(im)
    for x, y, w, h in boxes:
        d.rectangle([x + 6, y + 6, x + w - 7, y + h - 7], fill=(96, 96, 96))
    return im


def mood(ref, out, boxes):
    """Brightness / saturation of the pictures inside each content box, ref vs yours."""
    tips = []
    for i, (x, y, w, h) in enumerate(boxes):
        if w * h < 4000:
            continue
        a = np.asarray(ref.crop((x, y, x + w, y + h)).convert("HSV")).astype(float) / 255
        b = np.asarray(out.crop((x, y, x + w, y + h)).convert("HSV")).astype(float) / 255
        dv = b[..., 2].mean() - a[..., 2].mean(); ds = b[..., 1].mean() - a[..., 1].mean()
        t = []
        if abs(dv) > 0.08:
            t.append(f"brightness {a[..., 2].mean() / max(0.05, b[..., 2].mean()):.2f}")
        if abs(ds) > 0.1:
            t.append(f"saturation {a[..., 1].mean() / max(0.05, b[..., 1].mean()):.2f}")
        if t:
            tips.append(f"picture at [{x},{y},{w},{h}] is {'brighter' if dv > 0 else 'darker'} / {'more' if ds > 0 else 'less'} saturated than the ref's: try \"filter\": {{{', '.join(chr(34) + p.split()[0] + chr(34) + ': ' + p.split()[1] for p in t)}}}")
    return tips


def compare(ref_p, out_p, sheet_p=None, ignore=None):
    ref, out = _load(ref_p), _load(out_p)
    ignore = [b for b in (ignore or []) if b[2] * b[3] < 1280 * 720 * 0.6]
    rs, os_ = (neutralise(ref, ignore), neutralise(out, ignore)) if ignore else (ref, out)
    sc, hints, er, eo = scores(rs, os_)
    what = "design (pictures greyed out)" if ignore else "whole image"
    print(f"  vs {os.path.basename(ref_p)} [{what}]: overall {sc['overall']}  (layout {sc['layout']}, detail {sc['detail']}, colour {sc['colour']})")
    for h in hints:
        print("   -", h)
    for t in mood(ref, out, ignore):
        print("   -", t)
    if sheet_p:
        S = Image.new("RGB", (1280, 760), (10, 10, 10))
        S.paste(ref.resize((640, 360)), (0, 40)); S.paste(out.resize((640, 360)), (640, 40))
        S.paste(Image.blend(rs, os_, 0.5).resize((640, 360)), (0, 400))
        e = np.zeros((360, 640, 3), np.uint8); e[er] = (255, 60, 60); e[eo] = (60, 220, 255); e[er & eo] = (255, 255, 255)
        S.paste(Image.fromarray(e), (640, 400))
        d = ImageDraw.Draw(S)
        for x in range(0, 1280, 80):
            d.line([(x, 400), (x, 760)], fill=(40, 40, 40))
        d.text((8, 8), f"REFERENCE | YOURS      overall {sc['overall']}   layout {sc['layout']}   detail {sc['detail']}   colour {sc['colour']}", fill=(255, 220, 60))
        d.text((8, 404), "50% blend", fill=(255, 220, 60)); d.text((648, 404), "edges: red = ref, cyan = yours, white = both", fill=(255, 220, 60))
        S.save(sheet_p, quality=90)
        print("  diff sheet:", sheet_p)
    return sc


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__); sys.exit(0)
    ig = []
    if "--ignore" in a:
        i = a.index("--ignore"); ig = [[int(v) for v in b.split(",")] for b in a[i + 1:]]; a = a[:i]
    compare(a[0], a[1], a[2] if len(a) > 2 else os.path.splitext(a[1])[0] + "_vs_ref.jpg", ig)
