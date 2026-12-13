"""Contact sheets of a project's output: full-size grid + the 168 px phone-feed check.

usage: python sheet.py PROJECT_DIR      -> out/_contact.jpg, out/_phone.png
"""
import sys, os, glob
from PIL import Image, ImageDraw

for _s in (sys.stdout, sys.stderr):  # Windows consoles: never crash printing a special character
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

out = os.path.join(os.path.abspath(sys.argv[1]), "out")
fs = sorted(f for f in glob.glob(os.path.join(out, "*.jpg")) if not os.path.basename(f).startswith("_") and not f.endswith("_vs_ref.jpg"))
if not fs: raise SystemExit("nothing in " + out)
cols = 2; rows = (len(fs) + 1) // 2
sh = Image.new("RGB", (640 * cols, 360 * rows), (12, 12, 12)); d = ImageDraw.Draw(sh)
for i, f in enumerate(fs):
    x, y = (i % cols) * 640, (i // cols) * 360
    sh.paste(Image.open(f).convert("RGB").resize((640, 360), Image.LANCZOS), (x, y))
    lab = os.path.basename(f)[:-4]
    d.rectangle([x, y + 342, x + 8 + 7 * len(lab), y + 360], fill="black"); d.text((x + 4, y + 345), lab, fill="yellow")
sh.save(os.path.join(out, "_contact.jpg"), quality=90)
ph = Image.new("RGB", (4 * 180 + 10, ((len(fs) + 3) // 4) * 106 + 10), (15, 15, 15))
for i, f in enumerate(fs):
    ph.paste(Image.open(f).convert("RGB").resize((168, 94), Image.LANCZOS), (10 + (i % 4) * 180, 10 + (i // 4) * 106))
ph.resize((ph.width * 2, ph.height * 2), Image.NEAREST).save(os.path.join(out, "_phone.png"))
print("contact sheets:", os.path.join(out, "_contact.jpg"), os.path.join(out, "_phone.png"))
