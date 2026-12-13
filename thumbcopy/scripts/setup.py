"""One-time setup for thumbcopy on Windows, macOS or Linux. Everything is free and runs locally.

usage:  python3 setup.py            (Windows: py -3 setup.py)
        python3 setup.py --full     also pre-download the cut-out model (~170 MB) instead of on first use

Creates ~/.thumbcopy/venv (Pillow, NumPy, OpenCV, rembg) and pre-fetches the free fonts, the face model and the
world map. Re-running is safe: it only fetches what is missing. Ends with doctor.py (a self-test).
Set THUMBCOPY_HOME to install somewhere else.
"""
import os, subprocess, sys, venv

for _s in (sys.stdout, sys.stderr):  # Windows consoles: never crash printing a special character
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.environ.get("THUMBCOPY_HOME", os.path.join(os.path.expanduser("~"), ".thumbcopy"))
VENV = os.path.join(HOME, "venv")
PY = os.path.join(VENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(VENV, "bin", "python")


def run(cmd, ok_fail=False):
    print("  $", " ".join(cmd[:6]) + (" ..." if len(cmd) > 6 else ""))
    r = subprocess.run(cmd)
    if r.returncode and not ok_fail:
        raise SystemExit(f"failed: {' '.join(cmd)}")
    return r.returncode == 0


def main():
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    if sys.version_info < (3, 9):
        raise SystemExit(f"Python 3.9+ needed (this is {sys.version.split()[0]}). Install it from python.org (free).")
    os.makedirs(HOME, exist_ok=True)
    if not os.path.exists(PY):
        print(f"creating {VENV}")
        try:
            venv.EnvBuilder(with_pip=True).create(VENV)
        except Exception as e:
            import shutil; shutil.rmtree(VENV, ignore_errors=True)
            hint = ("on Ubuntu/Debian run:  sudo apt install python3-venv python3-pip   then run setup again"
                    if sys.platform.startswith("linux") else "reinstall Python from python.org (free), then run setup again")
            raise SystemExit(f"could not create the Python environment: {e}\n{hint}")
    run([PY, "-m", "pip", "install", "-q", "--upgrade", "pip"], ok_fail=True)
    run([PY, "-m", "pip", "install", "-q", "pillow>=10", "numpy", "opencv-python-headless>=4.8"])
    if not run([PY, "-m", "pip", "install", "-q", "rembg[cpu]"], ok_fail=True):
        print("\n  NOTE: rembg (background removal) did not install on this Python version.\n"
              "  Everything else works. For cut-outs, install Python 3.11 or 3.12 and re-run setup.py with it.\n")
    pre = r'''
import sys; sys.path.insert(0, sys.argv[1])
import fonts, faces, draw_lib
for fam in ["Inter", "Poppins", "Montserrat", "Anton", "Bebas Neue", "Source Serif 4", "Playfair Display", "Bangers"]:
    try: fonts.ensure(fam)
    except Exception as e: print("  font", fam, "failed:", e)
for e in ["🔥", "😱", "✅", "❌", "💰", "👀", "🚀", "🤯"]:
    try: fonts.emoji_img(e, 64)
    except Exception as ex: print("  emoji failed:", ex)
try: faces.model()
except Exception as e: print("  face model failed:", e)
try: draw_lib._countries()
except Exception as e: print("  map data failed:", e)
if "--full" in sys.argv:
    try:
        from rembg import new_session; new_session("isnet-general-use"); print("  cut-out model ready")
    except Exception as e: print("  cut-out model failed:", e)
'''
    print("downloading free fonts, emoji, face model, world map ...")
    subprocess.run([PY, "-c", pre, HERE] + (["--full"] if "--full" in sys.argv else []))
    print("\nrunning the self-test (doctor.py) ...")
    code = subprocess.run([PY, os.path.join(HERE, "doctor.py")]).returncode
    print(f"\nthumbcopy python: {PY}")
    sys.exit(code)


if __name__ == "__main__":
    main()
