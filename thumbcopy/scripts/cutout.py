"""Cut people out of their photos (rembg, local, free) and make measuring sheets.

usage: python cutout.py PROJECT_DIR 12 40 57        (candidate numbers from fetch_people.py)
       python cutout.py PROJECT_DIR --file /path/me_pointing.jpg [--file ...]   (the user's own photos)

For each person writes people/cut/<id>.png, people/grid_<id>.jpg (photo with a labelled 50 px grid next
to the cut-out on green) and adds a stub to people/people.json + people/CREDITS.md.
Faces are then measured automatically (faces.py). Check people/faces_<id>.jpg; if one is wrong, fix people.json by hand:  face = [x, y] centre of the face (eyes-to-chin middle),
face_w = face width ear to ear (px), tilt = head roll in degrees (+ = clockwise), optional
hand = [x, y] where a held device is, clip = [[x0,y0,x1,y1], ...] boxes to erase (stray objects).
"""
import sys, os, json
from PIL import Image, ImageDraw

proj = os.path.abspath(sys.argv[1]); args = sys.argv[2:]
pd = os.path.join(proj, "people"); cd = os.path.join(pd, "candidates"); os.makedirs(os.path.join(pd, "cut"), exist_ok=True)
pj = os.path.join(pd, "people.json"); people = json.load(open(pj, encoding="utf-8")) if os.path.exists(pj) else {}
cands = {c["n"]: c for c in json.load(open(os.path.join(cd, "candidates.json"), encoding="utf-8"))} if os.path.exists(os.path.join(cd, "candidates.json")) else {}

jobs = []; i = 0
while i < len(args):
    if args[i] == "--file": jobs.append(("own", args[i + 1])); i += 2
    else: jobs.append(("cand", int(args[i]))); i += 1

try:
    from rembg import remove, new_session
except Exception as e:
    sys.exit(f"background removal (rembg) is not installed: {e}\n"
             f"fix: {sys.executable} -m pip install \"rembg[cpu]\"   (or use your own photos already cut out, as PNG with transparency)")

for _s in (sys.stdout, sys.stderr):  # Windows consoles: never crash printing a special character
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sess = new_session("isnet-general-use")
credits = open(os.path.join(pd, "CREDITS.md"), "a", encoding="utf-8")
for kind, v in jobs:
    if kind == "cand":
        src = os.path.join(cd, f"c{v}.jpg"); pid = f"p{v}"; c = cands.get(v, {})
        credits.write(f"- {pid}.png: '{c.get('title')}' by {c.get('creator')}, {str(c.get('license')).upper()}, {c.get('page')}\n")
    else:
        src = v; pid = "own_" + os.path.splitext(os.path.basename(v))[0]
        credits.write(f"- {pid}.png: the creator's own photo\n")
    im = Image.open(src).convert("RGB")
    if max(im.size) > 1600: im.thumbnail((1600, 1600), Image.LANCZOS)
    cut = remove(im, session=sess); cut.save(os.path.join(pd, "cut", pid + ".png"))
    g = im.copy(); d = ImageDraw.Draw(g)
    for x in range(0, im.width, 50): d.line([(x, 0), (x, im.height)], fill=(255, 0, 0) if x % 100 == 0 else (255, 150, 150)); d.text((x + 2, 2), str(x), fill="yellow")
    for y in range(0, im.height, 50): d.line([(0, y), (im.width, y)], fill=(255, 0, 0) if y % 100 == 0 else (255, 150, 150)); d.text((2, y + 2), str(y), fill="yellow")
    bg = Image.new("RGB", cut.size, (40, 200, 40)); bg.paste(cut, (0, 0), cut)
    sh = Image.new("RGB", (im.width * 2, im.height)); sh.paste(g, (0, 0)); sh.paste(bg, (im.width, 0))
    sh.save(os.path.join(pd, f"grid_{pid}.jpg"), quality=88)
    people.setdefault(pid, {"file": pid + ".png", "face": None, "face_w": None, "tilt": 0, "hand": None, "clip": [],
                            "size": list(im.size), "note": "fill face/face_w/tilt from grid_" + pid + ".jpg"})
    print("cut", pid, im.size)
json.dump(people, open(pj, "w", encoding="utf-8"), indent=1)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import faces
faces.measure_project(proj)
print("faces measured automatically: open people/faces_<id>.jpg to check each one; fix by hand in", pj, "if a box is wrong")
