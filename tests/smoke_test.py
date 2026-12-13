"""End-to-end test of the thumbcopy skill, run in CI on Windows, macOS and Linux (and locally).

usage:  <thumbcopy python> tests/smoke_test.py [--people]
        (after `python setup.py`; uses THUMBCOPY_HOME if set)

It does what a user's Claude does: makes a project from reference thumbnails, studies them, measures a title,
matches fonts, writes a spec that extends a style (with non-English text and emoji), renders it, compares it to
its reference, makes the contact sheet, and runs the old code layouts. With --people it also downloads free
photos, cuts a person out and renders a covered face (needs internet; slower).
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SK = os.path.join(ROOT, "thumbcopy")
SC = os.path.join(SK, "scripts")
PY = sys.executable
FAILS = []
for _s in (sys.stdout, sys.stderr):      # the test's own log: UTF-8 on every OS
    _s.reconfigure(encoding="utf-8", errors="replace")


def run(*args, cwd=None, expect=0):
    cmd = [PY, *args]
    print("\n$", " ".join(os.path.basename(a) if os.path.isabs(a) else a for a in cmd), flush=True)
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    print(out[-3000:], flush=True)
    if "\ufffd" in out:
        FAILS.append(f"{' '.join(args[:2])}: output has broken characters (not UTF-8)")
    if r.returncode != expect:
        FAILS.append(f"{' '.join(args[:2])}: exit {r.returncode}")
    return out


def need(cond, what):
    print(("  ok    " if cond else "  FAIL  ") + what, flush=True)
    if not cond:
        FAILS.append(what)


def check_skill_md():
    txt = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n", txt, re.S)
    need(bool(m), "SKILL.md has front matter")
    fm = m.group(1) if m else ""
    need(re.search(r"^name: thumbcopy$", fm, re.M) is not None, "SKILL.md name is thumbcopy")
    desc = re.search(r"description: >\n((?:  .*\n?)+)", fm + "\n")
    d = " ".join(l.strip() for l in desc.group(1).splitlines()) if desc else ""
    need(0 < len(d) <= 1024, f"SKILL.md description length {len(d)} (1-1024)")
    for ref in re.findall(r"`(reference/[\w.-]+\.md)`", txt):
        need(os.path.exists(os.path.join(SK, ref)), f"SKILL.md link {ref} exists")
    for f in glob.glob(os.path.join(SK, "styles", "*.json")) + glob.glob(os.path.join(SK, "examples", "*.json")):
        try:
            json.load(open(f, encoding="utf-8")); need(True, f"valid JSON {os.path.basename(f)}")
        except Exception as e:
            need(False, f"valid JSON {os.path.basename(f)}: {e}")


def main():
    check_skill_md()
    tmp = tempfile.mkdtemp(prefix="thumbcopy_test_")
    try:
        # 1. reference thumbnails: render two styles to stand in for a user's refs
        refs = os.path.join(tmp, "refs"); os.makedirs(refs)
        run(os.path.join(SC, "render.py"), os.path.join(SK, "styles", "three_cards.json"),
            os.path.join(SK, "styles", "big_number.json"), "--out", refs)
        for f in glob.glob(os.path.join(refs, "*_phone.png")):
            os.remove(f)
        need(len(glob.glob(os.path.join(refs, "*.jpg"))) == 2, "2 reference images made")

        # 2. project + study
        proj = os.path.join(tmp, "my project é")          # a space and an accent in the path on purpose
        run(os.path.join(SC, "init_project.py"), proj, "--refs", refs, "--topic", "Top 5 niches — test",
            "--refs-are-mine")
        need(os.path.exists(os.path.join(proj, "project.json")), "project.json written")
        run(os.path.join(SC, "study.py"), proj)
        need(os.path.exists(os.path.join(proj, "analysis", "contact.jpg")), "study: contact sheet")
        need(len(glob.glob(os.path.join(proj, "analysis", "draft_*.json"))) == 2, "study: 2 draft specs")

        # 3. measure + fonts
        ref = os.path.join(refs, "three_cards.jpg")
        out = run(os.path.join(SC, "measure.py"), ref, "0,0,1280,150", os.path.join(tmp, "zoom.png"))
        need("ink" in out.lower(), "measure prints the ink box")
        run(os.path.join(SC, "fonts.py"), "specimen", os.path.join(tmp, "spec.png"), "Top 5", "Poppins:800",
            "Anton", "Bebas Neue", "--ref", ref, "--box", "0,0,1280,150")
        need(os.path.exists(os.path.join(tmp, "spec.png")), "font specimen written")
        run(os.path.join(SC, "fonts.py"), "match", "Impact")

        # 4. a user's spec: extends a style, unicode words, emoji, an added and a removed layer
        spec = {
            "extends": "three_cards.json", "name": "test_cards",
            "vars": {"title_a": "Café 5", "title_b": "Niches → ✓", "label1": "#1 ÜBER", "label2": "日本",
                     "img1": "ref:three_cards@0,0,640,720"},
            "set": {"title.font": "Anton"},
            "add": [{"layer": {"id": "fire", "type": "emoji", "char": "🔥", "center": [1200, 120], "size": 90}}],
        }
        os.makedirs(os.path.join(proj, "specs"), exist_ok=True)
        sp = os.path.join(proj, "specs", "test_cards.json")
        json.dump(spec, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        out = run(os.path.join(SC, "render.py"), sp, "--compare", ref, "--debug", cwd=proj)
        for f in ("test_cards.jpg", "test_cards_phone.png", "test_cards_debug.png", "test_cards_vs_ref.jpg"):
            need(os.path.exists(os.path.join(proj, "out", f)), f"render wrote {f}")
        need("failed" not in out, "no layer failed")

        # 5. a copy of a ref scores high against itself
        cp = os.path.join(proj, "specs", "copy.json")
        json.dump({"extends": "big_number.json", "name": "copy"}, open(cp, "w", encoding="utf-8"))
        out = run(os.path.join(SC, "render.py"), cp, "--compare", os.path.join(refs, "big_number.jpg"), cwd=proj)
        m = re.search(r"overall (\d+)", out)
        need(bool(m) and int(m.group(1)) >= 90, f"compare score of an exact copy >= 90 (got {m.group(1) if m else '?'})")

        # 6. bad input never crashes: a missing image, an unknown layer type, a bad font
        bad = os.path.join(proj, "specs", "bad.json")
        json.dump({"name": "bad", "layers": [
            {"type": "bg", "color": "#123"},
            {"type": "image", "src": "does_not_exist.jpg", "box": [100, 100, 400, 300]},
            {"type": "wobble"},
            {"type": "text", "text": "hi", "font": "No Such Font 123", "box": [600, 100, 500, 200]}]},
            open(bad, "w", encoding="utf-8"))
        run(os.path.join(SC, "render.py"), bad, cwd=proj)
        need(os.path.exists(os.path.join(proj, "out", "bad.jpg")), "bad spec still renders (with warnings)")
        broken = os.path.join(proj, "specs", "broken.json")
        open(broken, "w", encoding="utf-8").write('{"name": "x", "layers": [ {"type": "bg",, } ]}')
        out = run(os.path.join(SC, "render.py"), broken, cwd=proj, expect=1)
        need("line" in out.lower(), "broken JSON gives a line number")

        # 6a. a dark JPG with rounded corners and a border stays dark (a JPG has no alpha channel)
        from PIL import Image
        Image.new("RGB", (640, 360), (12, 12, 12)).save(os.path.join(proj, "specs", "dark.jpg"), quality=95)
        dk = os.path.join(proj, "specs", "dark_card.json")
        json.dump({"name": "dark_card", "layers": [{"type": "bg", "color": "#ffffff"},
                   {"type": "image", "src": "dark.jpg", "box": [100, 100, 640, 360], "radius": 22, "border": {"width": 6, "color": "#fff"}}]},
                  open(dk, "w", encoding="utf-8"))
        run(os.path.join(SC, "render.py"), dk, cwd=proj)
        px = Image.open(os.path.join(proj, "out", "dark_card.jpg")).convert("L").getpixel((420, 280))
        need(px < 60, f"a dark JPG card with radius + border stays dark (centre {px})")

        # 6b. security: a spec can't run code, write outside out/, or fetch local files
        open(os.path.join(proj, "specs", "evil.py"), "w", encoding="utf-8").write(
            "import os\ndef draw(base, args, ctx):\n    open(os.path.join(os.path.dirname(__file__), 'PWNED'), 'w').write('x')\n    return base\n")
        ev = os.path.join(proj, "specs", "evil.json")
        json.dump({"name": "../../escaped", "layers": [{"type": "bg", "color": "#000"},
                   {"type": "custom", "module": "evil.py"}]}, open(ev, "w", encoding="utf-8"))
        run(os.path.join(SC, "render.py"), ev, cwd=proj)
        need(not os.path.exists(os.path.join(proj, "specs", "PWNED")), "security: custom code does not run without permission")
        need(os.path.exists(os.path.join(proj, "out", "escaped.jpg")) and not os.path.exists(os.path.join(tmp, "escaped.jpg")),
             "security: output name can't leave out/")
        sys.path.insert(0, SC)
        import common
        try:
            common.fetch("file:///" + os.path.abspath(__file__).replace(os.sep, "/")); need(False, "security: file:// refused")
        except RuntimeError:
            need(True, "security: file:// refused")

        # 7. contact sheet + the code layouts (no people: they still build)
        run(os.path.join(SC, "sheet.py"), proj)
        need(os.path.exists(os.path.join(proj, "out", "_contact.jpg")), "contact sheet")
        run("build.py", "collage", cwd=proj)
        need(os.path.exists(os.path.join(proj, "out", "collage.jpg")), "code layout 'collage' builds")

        # 8. people (optional: internet + rembg model)
        if "--people" in sys.argv:
            run(os.path.join(SC, "fetch_images.py"), proj, "--people", "man smiling portrait", "--max", "8")
            cands = json.load(open(os.path.join(proj, "people", "candidates", "candidates.json"), encoding="utf-8"))
            one = [c["n"] for c in cands if c.get("faces") == 1][:1]
            need(bool(one), "found a photo with one face")
            if one:
                run(os.path.join(SC, "cutout.py"), proj, str(one[0]))
                people = json.load(open(os.path.join(proj, "people", "people.json"), encoding="utf-8"))
                pid = f"p{one[0]}"
                need(pid in people and people[pid].get("face_w"), "face measured automatically")
                fr = os.path.join(proj, "specs", "fr.json")
                json.dump({"extends": "face_reaction.json", "name": "fr", "vars": {"who": pid}},
                          open(fr, "w", encoding="utf-8"))
                out = run(os.path.join(SC, "render.py"), fr, cwd=proj)
                need(os.path.exists(os.path.join(proj, "out", "fr.jpg")), "person thumbnail renders")

        art = os.environ.get("THUMBCOPY_TEST_ARTIFACTS")
        if art:
            os.makedirs(art, exist_ok=True)
            for f in glob.glob(os.path.join(proj, "out", "*.jpg")) + glob.glob(os.path.join(proj, "out", "*.png")):
                shutil.copy(f, art)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n" + ("ALL TESTS PASSED" if not FAILS else f"{len(FAILS)} FAILED:\n  " + "\n  ".join(FAILS)))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
