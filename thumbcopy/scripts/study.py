"""Study every reference thumbnail: numbers + detected elements + a draft spec to start the copy from.

usage: python study.py PROJECT [--subjects]

Writes PROJECT/analysis/:
  stats.json             per ref: luminance, saturation, palette, vignette, brand-hue %, faces, cards, text lines
  contact.jpg            all refs on one sheet
  grid_<ref>.jpg         the ref with a labelled 100 px grid
  detect_<ref>.jpg       detected faces (F), cards / boxes (B) and text lines (T), numbered, with their boxes
  elements/<ref>/        each detected element cropped (B1.png, T2.png, F1.png ...) to look at up close
  draft_<ref>.json       a starting spec: background, one layer per detected element, measured colours.
                         Copy it to specs/, fix what the detector got wrong, write the text, render with --compare.
  --subjects             also cut the main subject out of each ref (rembg) into elements/<ref>/subject.png,
                         for STUDY only (or reuse when project.json has "refs_are_mine": true)
"""
import colorsys, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import load_json, hexc
import measure


def iou(a, b):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    ix = max(0, min(ax + aw, bx + bw) - max(ax, bx)); iy = max(0, min(ay + ah, by + bh) - max(ay, by))
    i = ix * iy
    return i / max(1, aw * ah + bw * bh - i)


def find_boxes(im):
    """Rectangular cards / panels / screens (also slightly rotated or rounded)."""
    import cv2
    g = np.asarray(im.convert("L"))
    e = cv2.Canny(cv2.GaussianBlur(g, (5, 5), 0), 40, 120)
    e = cv2.dilate(e, np.ones((3, 3), np.uint8))
    cs, _ = cv2.findContours(e, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cs:
        x, y, w, h = cv2.boundingRect(c)
        A = w * h
        if A < 1280 * 720 * 0.012 or A > 1280 * 720 * 0.8 or w < 60 or h < 50:
            continue
        rect = cv2.minAreaRect(c)
        (rw, rh) = rect[1]
        fill = cv2.contourArea(c) / max(1, rw * rh)
        peri = cv2.arcLength(c, True)
        ap = cv2.approxPolyDP(c, 0.02 * peri, True)
        if fill < 0.8 and not (len(ap) == 4 and cv2.isContourConvex(ap)):
            continue
        ang = rect[2]
        while ang > 45: ang -= 90
        while ang <= -45: ang += 90
        out.append({"box": [int(x), int(y), int(w), int(h)], "rotation": round(float(ang), 1), "quad": [[int(p[0][0]), int(p[0][1])] for p in ap] if len(ap) == 4 else None})
    out.sort(key=lambda b: -b["box"][2] * b["box"][3])
    keep = []
    for b in out:
        if all(iou(b["box"], k["box"]) < 0.75 for k in keep):
            keep.append(b)
    for b in keep:   # border colour: thin ring just inside the edge
        x, y, w, h = b["box"]; a = np.asarray(im).astype(int)
        ring = np.concatenate([a[y + 1:y + 4, x:x + w].reshape(-1, 3), a[y + h - 4:y + h - 1, x:x + w].reshape(-1, 3),
                               a[y:y + h, x + 1:x + 4].reshape(-1, 3), a[y:y + h, x + w - 4:x + w - 1].reshape(-1, 3)])
        if len(ring):
            med = np.median(ring, 0); spread = np.abs(ring - med).mean()
            b["border"] = hexc(med) if spread < 40 else None
    return keep[:12]


def find_text(im, faces, boxes):
    """Text-line candidates: dense strong edges in a short wide band."""
    import cv2
    g = np.asarray(im.convert("L")).astype(np.uint8)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.convertScaleAbs(np.hypot(gx, gy))
    _, th0 = cv2.threshold(mag, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    cands = []
    for kw, kh in ((31, 9), (71, 25)):          # small text, then big titles
        th = cv2.morphologyEx(th0, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (kw, kh)))
        th = cv2.morphologyEx(th, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9)))
        cs, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cands += [(cv2.boundingRect(c), th) for c in cs]
    out = []
    for (x, y, w, h), th in cands:
        if h < 22 or h > 300 or w < h * 1.3 or w * h > 1280 * 720 * 0.25:
            continue
        sub = th[y:y + h, x:x + w] > 0
        if sub.mean() < 0.45:
            continue
        if any(iou([x, y, w, h], f["box"]) > 0.3 for f in faces):
            continue
        if any(iou([x, y, w, h], b["box"]) > 0.6 for b in boxes):
            continue
        if any(iou([x, y, w, h], o["box"]) > 0.5 for o in out):
            continue
        r = measure.region(im, max(0, x - 6), max(0, y - 6), min(1280 - x, w + 12), min(720 - y, h + 12), quiet=True)
        out.append({"box": r["ink_box"] or [x, y, w, h], "colours": r.get("ink_colours", [])[:3], "background": r["background"], "outline": r.get("outline")})
    out.sort(key=lambda t: (t["box"][1], t["box"][0]))
    return out[:14]


def draft(name, st, faces, boxes, texts):
    L = [{"id": "bg", "type": "bg", "color": st["edge_colour"], "note": "measured edge colour; maybe a gradient / photo / map"}]
    for i, b in enumerate(boxes, 1):
        lay = {"id": f"card{i}", "type": "image", "src": "TODO.jpg", "box": b["box"], "radius": 0}
        if b.get("border"):
            lay["border"] = {"width": 3, "color": b["border"]}
        if abs(b.get("rotation", 0)) > 1.5:
            lay["rotate"] = -b["rotation"]
        L.append(lay)
    for i, f in enumerate(faces, 1):
        L.append({"id": f"person{i}", "type": "person", "who": "TODO", "face": f["center"], "face_px": f["width"], "note": f"face {f['pct_height']}% of height"})
    for i, t in enumerate(texts, 1):
        lay = {"id": f"text{i}", "type": "text", "text": "TODO", "font": "Poppins", "weight": 800, "box": t["box"],
               "color": t["colours"][0][0] if t["colours"] else "#ffffff"}
        if t.get("outline"):
            lay["note"] = t["outline"]
        L.append(lay)
    return {"name": name + "_copy", "size": [1280, 720], "note": f"draft from study.py for ref '{name}': check every layer against the ref",
            "layers": L}


def main(proj, subjects=False):
    import faces as F
    cfg = load_json(os.path.join(proj, "project.json"))
    refs = cfg["refs_dir"]; out = os.path.join(proj, "analysis"); os.makedirs(out, exist_ok=True)
    brand = cfg.get("brand", {}).get("color", [247, 119, 63])
    bh = colorsys.rgb_to_hsv(*[v / 255 for v in brand[:3]])[0] * 360
    files = sorted(f for f in glob.glob(os.path.join(refs, "*")) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))
    if not files:
        raise SystemExit("no images in " + refs)
    stats = {}
    for fpath in files:
        name = os.path.splitext(os.path.basename(fpath))[0]
        im = Image.open(fpath).convert("RGB")
        if im.size != (1280, 720):
            im = im.resize((1280, 720), Image.LANCZOS)
        a = np.asarray(im).astype(float) / 255
        hsv = np.asarray(im.convert("HSV")).astype(float) / 255
        h, s, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
        Lm = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
        hd = np.minimum(abs(h - bh), 360 - abs(h - bh))
        q = im.resize((160, 90)).quantize(6, method=Image.Quantize.MEDIANCUT); pal = q.getpalette()
        palette = [{"hex": "#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]), "share": round(c / 14400, 3)} for c, i in sorted(q.getcolors(), reverse=True)]
        edge = np.concatenate([np.asarray(im)[:6].reshape(-1, 3), np.asarray(im)[-6:].reshape(-1, 3)])
        fs = F.detect(im)
        for f in fs:
            f["pct_height"] = round(f["box"][3] / 720 * 100, 1)
        bx = find_boxes(im)
        tx = find_text(im, fs, bx)
        st = {"file": os.path.basename(fpath),
              "mean_luminance": round(Lm.mean(), 3), "mean_saturation": round(s.mean(), 3),
              "edge_density": round(float(np.asarray(im.convert("L").filter(ImageFilter.FIND_EDGES)).mean()), 1),
              "brand_hue_pct": round(float(((hd < 14) & (s > 0.55) & (v > 0.55)).mean() * 100), 2),
              "near_white_pct": round(float((Lm > 0.97).mean() * 100), 2), "near_black_pct": round(float((Lm < 0.03).mean() * 100), 2),
              "grid3x3_luminance": [[round(float(Lm[i * 240:(i + 1) * 240, j * 427:(j + 1) * 427].mean()), 2) for j in range(3)] for i in range(3)],
              "vignette": {"edges": round(float(np.mean([Lm[:40].mean(), Lm[-40:].mean(), Lm[:, :40].mean(), Lm[:, -40:].mean()])), 2),
                           "centre": round(float(Lm[260:460, 500:780].mean()), 2)},
              "edge_colour": hexc(np.median(edge, 0)), "palette": palette,
              "faces": fs, "boxes": bx, "text_lines": tx}
        stats[name] = st
        # grid
        g = im.copy(); d = ImageDraw.Draw(g)
        for gx in range(0, 1280, 100): d.line([(gx, 0), (gx, 720)], fill=(255, 0, 0)); d.text((gx + 2, 2), str(gx), fill="yellow")
        for gy in range(0, 720, 100): d.line([(0, gy), (1280, gy)], fill=(255, 0, 0)); d.text((2, gy + 2), str(gy), fill="yellow")
        g.save(os.path.join(out, f"grid_{name}.jpg"), quality=88)
        # detections + element crops
        el = os.path.join(out, "elements", name); os.makedirs(el, exist_ok=True)
        dd = im.copy(); d = ImageDraw.Draw(dd)
        for tag, items, col in (("F", fs, (255, 0, 255)), ("B", bx, (0, 255, 0)), ("T", tx, (255, 220, 0))):
            for i, it in enumerate(items, 1):
                x, y, w, h = it["box"]
                d.rectangle([x, y, x + w, y + h], outline=col, width=3)
                ly = y - 17 if y >= 17 else y + h + 1
                d.rectangle([x, ly, x + 8 + 8 * len(f"{tag}{i}"), ly + 16], fill=(0, 0, 0)); d.text((x + 3, ly + 2), f"{tag}{i}", fill=col)
                pad = 6
                im.crop((max(0, x - pad), max(0, y - pad), min(1280, x + w + pad), min(720, y + h + pad))).save(os.path.join(el, f"{tag}{i}.png"))
        dd.save(os.path.join(out, f"detect_{name}.jpg"), quality=88)
        json.dump(draft(name, st, fs, bx, tx), open(os.path.join(out, f"draft_{name}.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        if subjects:
            try:
                from rembg import remove, new_session
                remove(im, session=new_session("isnet-general-use")).save(os.path.join(el, "subject.png"))
            except Exception as e:
                print("  subject cut-out failed:", e)
        print(f"{name}: L={st['mean_luminance']} sat={st['mean_saturation']} edge {st['edge_colour']} faces={len(fs)} boxes={len(bx)} "
              f"text-lines={len(tx)} brand%={st['brand_hue_pct']} palette={' '.join(p['hex'] for p in palette)}")
    json.dump(stats, open(os.path.join(out, "stats.json"), "w", encoding="utf-8"), indent=1)
    cols = 4; tw, th = 320, 180; rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), "black"); d = ImageDraw.Draw(sheet)
    for n, f in enumerate(files):
        x, y = (n % cols) * tw, (n // cols) * th
        sheet.paste(Image.open(f).convert("RGB").resize((tw, th)), (x, y)); d.rectangle([x, y, x + 90, y + 16], fill="black")
        d.text((x + 3, y + 2), os.path.splitext(os.path.basename(f))[0][:14], fill="yellow")
    sheet.save(os.path.join(out, "contact.jpg"), quality=90)
    print(f"studied {len(files)} refs -> {out}  (open contact.jpg, then each detect_*.jpg; drafts: draft_*.json)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    main(os.path.abspath(a[0]), "--subjects" in a)
