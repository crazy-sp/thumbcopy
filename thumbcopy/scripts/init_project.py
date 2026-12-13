"""Create a thumbcopy project folder.

usage: python init_project.py PROJECT_DIR --refs REFS_DIR [--results RESULTS_DIR] --topic "video topic"
       [--brand-word Claude] [--brand-color 247,119,63] [--icon-png logo.png] [--no-cover] [--refs-are-mine]

--results        the user's own images (thumbnails, renders, screenshots) shown on screens and cards (optional)
--refs-are-mine  the references are the user's OWN thumbnails, so their pictures may be reused ("ref:NAME@x,y,w,h")
Makes:  PROJECT/project.json, PROJECT/specs/, PROJECT/assets/, PROJECT/build.py (code layouts), PROJECT/{analysis,people/cut,out}
Re-running never overwrites build.py or project.json (use --force to reset build.py).
"""
import argparse, json, os, shutil

import sys
for _s in (sys.stdout, sys.stderr):  # Windows consoles: never crash printing a special character
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("project"); ap.add_argument("--refs", required=True); ap.add_argument("--results", default=None)
ap.add_argument("--topic", default=""); ap.add_argument("--brand-word", default="Claude")
ap.add_argument("--brand-color", default="247,119,63"); ap.add_argument("--icon-png", default=None)
ap.add_argument("--no-cover", action="store_true"); ap.add_argument("--refs-are-mine", action="store_true"); ap.add_argument("--force", action="store_true")
a = ap.parse_args()

proj = os.path.abspath(a.project)
for d in ["analysis", "people/cut", "people/candidates", "out", "specs", "assets"]:
    os.makedirs(os.path.join(proj, d), exist_ok=True)

pj = os.path.join(proj, "project.json")
if not os.path.exists(pj):
    cfg = {
        "topic": a.topic,
        "refs_dir": os.path.abspath(a.refs),
        "results_dir": os.path.abspath(a.results) if a.results else None,
        "refs_are_mine": a.refs_are_mine,
        "skill_scripts": HERE,
        "cover_face": not a.no_cover,
        "brand": {"word": a.brand_word, "color": [int(v) for v in a.brand_color.split(",")],
                  "icon_png": os.path.abspath(a.icon_png) if a.icon_png else None, "draw_mark": True},
        "text": {
            "command": "/thumbnails", "statement": "it’s over…", "title1": "Thumbnail", "title2": "Expert",
            "tv_title": "thumbnails", "tv_nav": ["Home", "Thumbnails", "Styles", "Trending", "My List"],
            "tile_labels": ["Style 1", "Style 2", "Style 3", "Style 4", "Style 5", "Style 6"],
            "app_title": "thumbnail-studio  ·  12 variations", "before_lines": ["my video", "thumbnail v1"],
            "before_tag": "BEFORE", "after_tag": "AFTER"},
        "vars": {},
        "cast": {},
        "layouts": [],
        "history": []
    }
    json.dump(cfg, open(pj, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("wrote", pj)
else:
    cfg = json.load(open(pj, encoding="utf-8")); cfg["skill_scripts"] = HERE
    json.dump(cfg, open(pj, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("project.json exists, kept (skill path refreshed)")

bp = os.path.join(proj, "build.py")
if a.force or not os.path.exists(bp):
    shutil.copy(os.path.join(HERE, "templates.py"), bp); print("wrote", bp)
else:
    print("build.py exists, kept")
peo = os.path.join(proj, "people", "people.json")
if not os.path.exists(peo):
    json.dump({}, open(peo, "w", encoding="utf-8")); print("wrote", peo)
