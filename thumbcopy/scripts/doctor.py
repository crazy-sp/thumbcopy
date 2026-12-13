"""Check that thumbcopy works on this machine, and say exactly how to fix what doesn't.

usage: <thumbcopy python> doctor.py          (the python inside ~/.thumbcopy/venv)
Renders every style in styles/ as a self-test into ~/.thumbcopy/selftest/.
"""
import glob, importlib, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
os.environ["THUMBCOPY_QUIET"] = "1"
from common import HOME, SKILL

ok = True


def check(name, fn, fix, optional=False):
    global ok
    try:
        r = fn()
        print(f"  OK    {name}" + (f": {r}" if r else ""))
    except BaseException as e:
        msg = (str(e).splitlines() or [type(e).__name__])[0][:160]
        if optional:
            print(f"  WARN  {name}: {msg}\n        (optional) {fix}")
        else:
            ok = False
            print(f"  FAIL  {name}: {msg}\n        fix: {fix}")


def libs():
    v = []
    for m in ("PIL", "numpy", "cv2"):
        v.append(f"{m} {importlib.import_module(m).__version__}")
    return ", ".join(v)


def raqm():
    from PIL import features
    return "complex text layout on" if features.check("raqm") else "basic layout (fine for Latin text)"


def rembg_ok():
    import rembg
    return "rembg " + getattr(rembg, "__version__", "")


def font_ok():
    import fonts
    f = fonts.get("Poppins", 60, 800); return os.path.basename(f.path)


def faces_ok():
    import cv2, faces
    faces.model()
    assert hasattr(cv2, "FaceDetectorYN"), "OpenCV too old: needs 4.8+"
    return "YuNet ready"


def styles_ok():
    import render
    out = os.path.join(HOME, "selftest"); os.makedirs(out, exist_ok=True)
    n, t = 0, time.time()
    for sp in sorted(glob.glob(os.path.join(SKILL, "styles", "*.json"))):
        render.WARNINGS.clear()
        spec = render.load_spec(sp)
        im, ctx = render.render_spec(spec, sp)
        failed = [w for w in render.WARNINGS if "failed" in w]
        if failed:
            raise RuntimeError(f"{os.path.basename(sp)}: {failed[0]}")
        im.save(os.path.join(out, os.path.splitext(os.path.basename(sp))[0] + ".jpg"), quality=85); n += 1
    return f"{n} styles rendered in {time.time() - t:.0f}s -> {out}"


if __name__ == "__main__":
    print(f"thumbcopy doctor  (python {sys.version.split()[0]}, home {HOME})")
    check("python libraries", libs, "run setup.py again")
    check("text layout", raqm, "nothing to do")
    check("background removal", rembg_ok, f'only needed to cut people out of photos: "{sys.executable}" -m pip install "rembg[cpu]"', optional=True)
    check("fonts", font_ok, "needs internet once: run setup.py again")
    check("face finder", faces_ok, "needs internet once: run setup.py again")
    check("styles render", styles_ok, "open an issue on the thumbcopy GitHub page with this output")
    print("\nall good" if ok else "\nsome checks failed: see the fix lines above, or open an issue with this output")
    sys.exit(0 if ok else 1)
