"""Measure one part of an image exactly: ink box, text/background colours, outline, zoomed view with a fine grid.

usage:
  python measure.py IMAGE x,y,w,h [OUT.png]       region (1280x720 coordinates; other sizes are scaled to 1280x720)
  python measure.py IMAGE --point x,y [x,y ...]   colour at points (3x3 average)

Prints, for the region:
  ink box      the tight box of everything that is not background -> use it as a text layer's "box"
  background   the colour around the edge of the region
  ink colours  the main colours of the ink (text fill first), with shares
  outline      whether the ink has a dark/light outline ring, and roughly how thick
Writes OUT.png (default: next to IMAGE): the region zoomed up to 4x with a 10 px grid, labelled every 50 px.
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


def load(p):
    im = Image.open(p).convert("RGB")
    return im.resize((1280, 720), Image.LANCZOS) if im.width / im.height > 1.7 and im.size != (1280, 720) else im


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c[:3])


def region(im, x, y, w, h, out=None, quiet=False):
    import cv2
    a = np.asarray(im.crop((x, y, x + w, y + h))).astype(np.int32)
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = np.median(border, 0)
    dist = np.sqrt(((a - bg) ** 2).sum(-1))
    ink = dist > 60
    ink = cv2.morphologyEx(ink.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
    res = {"region": [x, y, w, h], "background": hexc(bg)}
    if ink.sum() < 10:
        res["ink_box"] = None
    else:
        ys, xs = np.where(ink)
        res["ink_box"] = [int(x + xs.min()), int(y + ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
        px = a[ink]
        q = Image.fromarray(px.reshape(-1, 1, 3).astype(np.uint8)).quantize(4, method=Image.Quantize.MEDIANCUT)
        pal = q.getpalette(); cnt = sorted(q.getcolors(), reverse=True)
        res["ink_colours"] = [(hexc(pal[i * 3:i * 3 + 3]), round(c / len(px), 2)) for c, i in cnt]
        # outline: compare the ring just inside the ink edge with the ink interior
        er = cv2.erode(ink.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2) > 0
        ring = ink & ~er
        if er.sum() > 30 and ring.sum() > 30:
            Lr = a[ring].mean(-1).mean(); Li = a[er].mean(-1).mean()
            if abs(Lr - Li) > 60:
                thick = 0
                cur = ink.copy()
                for t in range(1, 15):
                    cur = cv2.erode(cur.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
                    if cur.sum() == 0 or abs(a[cur].mean(-1).mean() - Li) < 25:
                        thick = t; break
                res["outline"] = f"{'dark' if Lr < Li else 'light'} outline {hexc(a[ring].mean(0))}, ~{thick} px; fill {hexc(np.median(a[er], 0))}"
    if not quiet:
        print(f"region {res['region']}  background {res['background']}")
        print(f"  ink box   {res['ink_box']}")
        for c, s in res.get("ink_colours", []):
            print(f"  ink colour {c}  {int(s * 100)}%")
        if res.get("outline"):
            print("  outline   " + res["outline"])
    if out:
        k = max(1, min(4, int(1200 / max(w, 1)), int(900 / max(h, 1))))
        z = im.crop((x, y, x + w, y + h)).resize((w * k, h * k), Image.NEAREST); d = ImageDraw.Draw(z)
        for gx in range((x // 10 + 1) * 10, x + w, 10):
            c = (255, 0, 0) if gx % 50 == 0 else (120, 40, 40)
            d.line([((gx - x) * k, 0), ((gx - x) * k, h * k)], fill=c)
            if gx % 50 == 0: d.text(((gx - x) * k + 2, 2), str(gx), fill=(255, 255, 0))
        for gy in range((y // 10 + 1) * 10, y + h, 10):
            c = (255, 0, 0) if gy % 50 == 0 else (120, 40, 40)
            d.line([(0, (gy - y) * k), (w * k, (gy - y) * k)], fill=c)
            if gy % 50 == 0: d.text((2, (gy - y) * k + 2), str(gy), fill=(255, 255, 0))
        if res.get("ink_box"):
            bx, by, bw, bh = res["ink_box"]
            d.rectangle([(bx - x) * k, (by - y) * k, (bx - x + bw) * k, (by - y + bh) * k], outline=(0, 255, 0), width=2)
        z.save(out)
        if not quiet:
            print("  zoom:", out)
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__); sys.exit(0)
    im = load(a[0])
    if a[1] == "--point":
        arr = np.asarray(im).astype(int)
        for p in a[2:]:
            px, py = [int(v) for v in p.split(",")]
            c = arr[max(0, py - 1):py + 2, max(0, px - 1):px + 2].reshape(-1, 3).mean(0)
            print(f"({px},{py}) {hexc(c)}  rgb{tuple(int(v) for v in c)}")
    else:
        x, y, w, h = [int(v) for v in a[1].split(",")]
        out = a[2] if len(a) > 2 else os.path.splitext(a[0])[0] + f"_measure_{x}_{y}.png"
        region(im, x, y, w, h, out)
