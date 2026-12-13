"""Shared helpers for thumbcopy scripts: paths, downloads, colours, small utilities. Standard library + Pillow only."""
import json, os, re, shutil, subprocess, sys, urllib.request, urllib.error

HOME = os.environ.get("THUMBCOPY_HOME", os.path.join(os.path.expanduser("~"), ".thumbcopy"))
FONTS = os.path.join(HOME, "fonts")
DATA = os.path.join(HOME, "data")
SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(SCRIPTS)
UA = "thumbcopy/1.0 (free thumbnail skill; +https://github.com/crazy-sp/thumbcopy)"

for _d in (FONTS, DATA):
    os.makedirs(_d, exist_ok=True)


def utf8_console():
    """Windows consoles default to cp1252: never crash on an emoji or arrow in a message."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


utf8_console()


def venv_python():
    for p in (os.path.join(HOME, "venv", "bin", "python"), os.path.join(HOME, "venv", "Scripts", "python.exe")):
        if os.path.exists(p):
            return p
    return None


def warn(*a):
    if not os.environ.get("THUMBCOPY_QUIET"):
        print("  warning:", *a, file=sys.stderr)


# ------------------------------------------------------------------ http (urllib first, curl as fallback)
def fetch(url, out=None, timeout=60, headers=None, tries=3):
    """GET url -> bytes (or write to `out` and return the path). Retries; raises RuntimeError on failure."""
    import time
    for i in range(tries):
        try:
            return _fetch(url, out, timeout, headers)
        except RuntimeError as e:
            if i == tries - 1 or "404" in str(e):   # missing file: no point retrying
                raise
            time.sleep(1.5 * (i + 1))


def _fetch(url, out=None, timeout=60, headers=None):
    if not str(url).lower().startswith(("https://", "http://")):
        raise RuntimeError(f"refused to download a non-web address: {str(url)[:80]}")   # no file://, ftp:// ...
    hdr = {"User-Agent": UA}
    hdr.update(headers or {})
    data, err = None, None
    try:
        req = urllib.request.Request(url, headers=hdr)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
    except Exception as e:                      # some hosts block urllib's TLS fingerprint: try curl
        err = e
        if shutil.which("curl"):
            r = subprocess.run(["curl", "-sSL", "-f", "-m", str(timeout), "-A", hdr["User-Agent"], url], capture_output=True)
            if r.returncode == 0 and r.stdout:
                data = r.stdout
            else:
                err = RuntimeError(f"curl exit {r.returncode}: {r.stderr.decode(errors='ignore')[:200]}")
    if data is None:
        raise RuntimeError(f"download failed: {url} ({err})")
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        tmp = out + ".part"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, out)
        return out
    return data


def fetch_json(url, timeout=60):
    return json.loads(fetch(url, timeout=timeout).decode("utf-8"))


# ------------------------------------------------------------------ colours
NAMED = {"brand": (247, 119, 63, 255)}   # replaced by the project's brand colour


def color(v, default=(255, 255, 255, 255)):
    """'#rgb' '#rrggbb' '#rrggbbaa' [r,g,b] [r,g,b,a] 'red' 'brand' 'white@0.5' -> (r,g,b,a)."""
    if v is None:
        return default
    if isinstance(v, (list, tuple)):
        c = [int(round(x)) for x in v]
        return tuple(c[:3]) + ((c[3],) if len(c) > 3 else (255,))
    s = str(v).strip()
    alpha = None
    if "@" in s:
        s, a = s.split("@", 1)
        alpha = int(round(float(a) * 255)) if float(a) <= 1 else int(float(a))
    if s.lower() == "brand" and NAMED.get("brand"):
        c = tuple(NAMED["brand"][:3]) + (255,)
    elif re.fullmatch(r"#?[0-9a-fA-F]{8}", s):
        s = s.lstrip("#"); c = tuple(int(s[i:i + 2], 16) for i in (0, 2, 4, 6))
    elif re.fullmatch(r"#?[0-9a-fA-F]{6}", s):
        s = s.lstrip("#"); c = tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    elif re.fullmatch(r"#[0-9a-fA-F]{3}", s):
        c = tuple(int(ch * 2, 16) for ch in s[1:]) + (255,)
    else:
        from PIL import ImageColor
        try:
            c = ImageColor.getrgb(s)
            c = c + (255,) if len(c) == 3 else c
        except ValueError:
            warn(f"unknown colour '{v}', using white")
            c = (255, 255, 255, 255)
    if alpha is not None:
        c = c[:3] + (alpha,)
    return c


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(x) for x in c[:3])


def load_json(path):
    """json.load with a readable error (line, column, the line itself)."""
    txt = open(path, encoding="utf-8").read()
    try:
        return json.loads(txt)
    except json.JSONDecodeError as e:
        line = txt.splitlines()[e.lineno - 1] if e.lineno - 1 < len(txt.splitlines()) else ""
        raise SystemExit(f"{path}: JSON error at line {e.lineno}, column {e.colno}: {e.msg}\n    {line}\n    {' ' * (e.colno - 1)}^")
