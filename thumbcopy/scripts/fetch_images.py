"""Find free images (public domain / CC0 only by default) for any subject, from official open APIs:
Openverse (StockSnap, rawpixel, Wikimedia), Wikimedia Commons, NASA Image Library. No keys, no logins, no scraping.

usage:
  python fetch_images.py PROJECT "astronaut space" "pyramids giza" [--max 24] [--sources openverse,wikimedia,nasa]
        -> PROJECT/assets/cand/c<N>.jpg, candidates.json, sheet_<k>.jpg (numbered contact sheets: open them, pick)
  python fetch_images.py PROJECT --people "man pointing" "woman holding phone"
        -> PROJECT/people/candidates/... (for cutout.py); each candidate is checked for a visible face
  python fetch_images.py PROJECT --pick 12:astronaut 40:pyramids
        -> copies candidates to PROJECT/assets/astronaut.jpg ... and writes PROJECT/assets/CREDITS.md
Options: --allow-by  also accept CC BY (you must then credit the author in the video description; see CREDITS.md)
"""
import json, os, re, shutil, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from common import fetch, fetch_json, warn

OK = ("cc0", "pdm", "public domain", "pd-", "pd ", "cc-zero", "no restrictions", "nasa")


def lic_ok(lic, allow_by):
    l = (lic or "").lower().strip()
    if any(k in l for k in OK) or l == "pd":
        return True
    return allow_by and re.fullmatch(r"cc[- ]by( \d\.\d)?|by", l) is not None


def openverse(q, n, allow_by):
    lic = "cc0,pdm" + (",by" if allow_by else "")
    u = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({"q": q, "license": lic, "source": "stocksnap,wikimedia,rawpixel", "page_size": n})
    out = []
    for r in fetch_json(u).get("results", []):
        url = r["url"]
        pu = urllib.parse.urlparse(url)
        if (pu.scheme == "https" and pu.hostname == "upload.wikimedia.org" and pu.path.startswith("/wikipedia/commons/")
                and not pu.path.lower().endswith(".svg")):
            p = pu.path[len("/wikipedia/commons/"):]   # a/ab/File.jpg -> the 1600 px thumbnail of the same file
            url = "https://upload.wikimedia.org/wikipedia/commons/thumb/" + p + "/1600px-" + pu.path.rsplit("/", 1)[-1]
        out.append({"id": "ov_" + r["id"], "url": url, "license": r.get("license"), "creator": r.get("creator"), "title": r.get("title"),
                    "page": r.get("foreign_landing_url"), "source": "openverse/" + str(r.get("source"))})
    return out


def wikimedia(q, n, allow_by):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrsearch": q + " filetype:bitmap", "gsrnamespace": 6,
        "gsrlimit": n, "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1600})
    out = []
    for p in (fetch_json(u).get("query", {}).get("pages", {}) or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "")
        if not lic_ok(lic, allow_by) or ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        if min(ii.get("width", 0), ii.get("height", 0)) < 500:
            continue
        artist = re.sub("<[^>]+>", "", md.get("Artist", {}).get("value", "")).strip()
        out.append({"id": "wm_" + str(p.get("pageid")), "url": ii.get("thumburl") or ii.get("url"), "license": lic, "creator": artist,
                    "title": p.get("title", "").replace("File:", ""), "page": ii.get("descriptionurl"), "source": "wikimedia"})
    return out


def nasa(q, n, allow_by):
    u = "https://images-api.nasa.gov/search?" + urllib.parse.urlencode({"q": q, "media_type": "image", "page_size": n})
    out = []
    for it in fetch_json(u).get("collection", {}).get("items", [])[:n]:
        d = (it.get("data") or [{}])[0]; links = it.get("links") or []
        if not links:
            continue
        href = links[0]["href"]
        url = href.replace("~thumb.jpg", "~large.jpg") if "~thumb" in href else href
        out.append({"id": "nasa_" + d.get("nasa_id", ""), "url": url, "fallback": href, "license": "NASA media (public domain; check the page for third-party credits)",
                    "creator": d.get("center", "NASA"), "title": d.get("title"), "page": "https://images.nasa.gov/details/" + urllib.parse.quote(d.get("nasa_id", "")),
                    "source": "nasa"})
    return out


SOURCES = {"openverse": openverse, "wikimedia": wikimedia, "nasa": nasa}


def download(c, folder):
    f = os.path.join(folder, f"c{c['n']}.jpg")
    if os.path.exists(f) and os.path.getsize(f) > 5000:
        return c
    for url in [c["url"]] + ([c["fallback"]] if c.get("fallback") else []):
        try:
            fetch(url, f, timeout=60)
            im = Image.open(f); im.load()
            if min(im.size) < 400:
                raise ValueError("too small")
            if im.mode != "RGB":
                im.convert("RGB").save(f, quality=95)
            c["size"] = list(im.size)
            return c
        except Exception:
            if os.path.exists(f):
                os.remove(f)
    return None


def sheets(cands, folder, faces_note=None):
    W_, H_ = 240, 170
    for k in range(0, len(cands), 40):
        ch = cands[k:k + 40]; sh = Image.new("RGB", (W_ * 8, H_ * 5), "black"); d = ImageDraw.Draw(sh)
        for i, c in enumerate(ch):
            try:
                im = Image.open(os.path.join(folder, f"c{c['n']}.jpg")).convert("RGB"); im.thumbnail((W_ - 4, H_ - 4))
            except Exception:
                continue
            x, y = (i % 8) * W_, (i // 8) * H_; sh.paste(im, (x + 2, y + 2))
            lab = f"{c['n']}"
            if faces_note is not None:
                lab += f"  faces:{c.get('faces', '?')}"
            d.rectangle([x, y, x + 8 + 7 * len(lab), y + 16], fill="black"); d.text((x + 4, y + 2), lab, fill="yellow")
        p = os.path.join(folder, f"sheet_{k // 40}.jpg"); sh.save(p, quality=88); print("sheet:", p)


def search(proj, queries, mx=24, sources=("openverse", "wikimedia", "nasa"), people=False, allow_by=False):
    folder = os.path.join(proj, "people", "candidates") if people else os.path.join(proj, "assets", "cand")
    os.makedirs(folder, exist_ok=True)
    jp = os.path.join(folder, "candidates.json")
    cands = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else []
    seen = {c["id"] for c in cands}
    new = []
    for q in queries:
        for s in sources:
            try:
                got = SOURCES[s](q, mx, allow_by)
            except Exception as e:
                warn(f"{s} search failed for '{q}': {e}"); continue
            for c in got:
                if c["id"] in seen or not c.get("url"):
                    continue
                seen.add(c["id"]); c["query"] = q; c["n"] = len(cands) + len(new); new.append(c)
    with ThreadPoolExecutor(8) as ex:
        done = [c for c in ex.map(lambda c: download(c, folder), new) if c]
    if people and done:
        import faces
        for c in done:
            try:
                c["faces"] = len(faces.detect(Image.open(os.path.join(folder, f"c{c['n']}.jpg"))))
            except Exception:
                c["faces"] = "?"
    cands += done
    json.dump(cands, open(jp, "w", encoding="utf-8"), indent=1)
    ok = [c for c in cands if os.path.exists(os.path.join(folder, f"c{c['n']}.jpg"))]
    sheets(ok, folder, True if people else None)
    print(f"{len(done)} new, {len(ok)} total candidates in {folder}")
    if people:
        print("pick people with faces:1, the whole head in frame and the body reaching the bottom; then: cutout.py PROJECT <numbers>")


def pick(proj, picks):
    folder = os.path.join(proj, "assets", "cand")
    cands = {c["n"]: c for c in json.load(open(os.path.join(folder, "candidates.json"), encoding="utf-8"))}
    cr = os.path.join(proj, "assets", "CREDITS.md")
    new = not os.path.exists(cr)
    with open(cr, "a", encoding="utf-8") as f:
        if new:
            f.write("# Image credits\nAll public domain / CC0 unless marked. CC BY items must be credited in the video description.\n\n")
        for p in picks:
            n, _, name = p.partition(":")
            c = cands.get(int(n))
            if not c:
                warn(f"no candidate {n}"); continue
            name = re.sub(r"[^\w.-]+", "_", os.path.basename(name or f"img{n}")).strip("._") or f"img{n}"   # stays inside assets/
            dst = os.path.join(proj, "assets", name + ".jpg")
            shutil.copy(os.path.join(folder, f"c{n}.jpg"), dst)
            f.write(f"- {name}.jpg: \"{c.get('title')}\" by {c.get('creator') or 'unknown'}, {c.get('license')}, {c.get('page')}\n")
            print("picked", dst)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    proj = os.path.abspath(a[0]); rest = a[1:]
    if "--pick" in rest:
        pick(proj, [x for x in rest if x != "--pick"]); sys.exit(0)
    mx = 24; src = ["openverse", "wikimedia", "nasa"]
    if "--max" in rest:
        i = rest.index("--max"); mx = int(rest[i + 1]); del rest[i:i + 2]
    if "--sources" in rest:
        i = rest.index("--sources"); src = rest[i + 1].split(","); del rest[i:i + 2]
    people = "--people" in rest; allow_by = "--allow-by" in rest
    qs = [x for x in rest if not x.startswith("--")]
    if people and src == ["openverse", "wikimedia", "nasa"]:
        src = ["openverse", "wikimedia"]
    search(proj, qs, mx, src, people, allow_by)
