"""Project build script, copied from the thumbcopy skill by init_project.py. EDIT THIS COPY freely:
change requests ("put the T1 guy in the middle of the collage") become new functions here.

Run:  ~/.thumbcopy/venv/bin/python build.py [layout ...]      (no args = all layouts)
Each layout is one reference type. Text, people, brand and results all come from project.json.
"""
import os, sys, json, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, json.load(open(os.path.join(HERE, "project.json"), encoding="utf-8"))["skill_scripts"])
from kit import *

init(HERE)

# =====================================================================
# monitor_wall: person in front of a wall of screens, brand wordmark bottom-left
# =====================================================================
def screen_img(img, w, h, bezel=10, r=10, bright=1.08):
    im = fit_crop(ImageEnhance.Brightness(img.convert("RGB")).enhance(bright), w - 2 * bezel, h - 2 * bezel)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste((14, 15, 18, 255), (0, 0), rrect_mask(w, h, r)); out.paste(im, (bezel, bezel))
    ImageDraw.Draw(out).rounded_rectangle([1, 1, w - 2, h - 2], r, outline=(70, 72, 80, 255), width=2)
    return out

def desk_and_monitors(b, pics):
    yy = np.linspace(0, 1, 160)[:, None, None]
    col = np.array([128, 90, 88]) * (1 - yy) + np.array([58, 38, 38]) * yy
    b = paste(b, Image.fromarray(np.concatenate([np.broadcast_to(col, (160, W, 3)), np.full((160, W, 1), 255)], -1).astype(np.uint8)), (0, 560))
    boxes = [(8, 10, 420, 245), (436, 30, 400, 228), (852, 10, 420, 245), (8, 262, 420, 245), (436, 270, 400, 228), (852, 262, 420, 245)]
    for (x, y, w, h), pic in zip(boxes, pics):
        if y > 200:
            ImageDraw.Draw(b).rectangle([x + w // 2 - 14, y + h, x + w // 2 + 14, 600], fill=(20, 21, 24, 255))
            ImageDraw.Draw(b).rounded_rectangle([x + w // 2 - 110, 592, x + w // 2 + 110, 610], 6, fill=(26, 27, 30, 255))
        s = screen_img(pic, w, h); b = glow(b, s, (x, y), (120, 140, 200), 40, 0.35); b = paste(b, s, (x, y))
    spill = Image.new("RGBA", (W, 160), (0, 0, 0, 0)); ImageDraw.Draw(spill).ellipse([100, 0, 1180, 200], fill=(150, 160, 220, 60))
    return paste(b, spill.filter(ImageFilter.GaussianBlur(40)), (0, 560))

def monitor_wall():
    b = radial_bg((34, 38, 48), (6, 8, 12), (0.5, 0.35), 0.9)
    b = desk_and_monitors(b, [res(0), res(2), res(1), res(3), res(5), res(4)])
    b = vignette(b, 0.45)
    b, _ = place_person(b, cast("monitor_wall"), (640, 305), 244, rim=(170, 190, 255), tint_col=(120, 140, 200))
    if BRAND.get("word"):
        wm = wordmark(58); b = shadow(b, wm, (24, 620), 10, (0, 4), 0.8); b = paste(b, wm, (24, 620))
    return b

# =====================================================================
# neon_city: night city, neon brand sign, the result floats out of the person's device
# =====================================================================
def city(seed=4):
    r = random.Random(seed); y = np.linspace(0, 1, H)[:, None, None]
    top, mid, bot = np.array([8, 14, 30]), np.array([30, 44, 78]), np.array([62, 40, 70])
    c = np.where(y < 0.6, top + (mid - top) * (y / 0.6), mid + (bot - mid) * ((y - 0.6) / 0.4))
    img = Image.fromarray(np.ascontiguousarray(np.broadcast_to(c, (H, W, 3)).astype(np.uint8))).convert("RGBA")
    for layer, (col, blur, hmin, hmax, win_a) in enumerate([((30, 40, 66), 5, 250, 520, 70), ((18, 24, 42), 2, 300, 650, 120), ((10, 12, 20), 0, 380, 720, 170)]):
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); x = -40
        while x < W:
            bw = r.randint(70, 170); bh = r.randint(hmin, hmax); ty = H - bh
            if layer == 2 and 330 < x < 980: x += bw; continue
            d.rectangle([x, ty, x + bw, H], fill=col + (255,))
            for wy in range(ty + 12, H, 16):
                for wx in range(x + 8, x + bw - 8, 13):
                    if r.random() < 0.28:
                        d.rectangle([wx, wy, wx + 6, wy + 8], fill=((255, 214, 150) if r.random() < 0.7 else (160, 200, 255)) + (win_a,))
            if r.random() < 0.5: d.ellipse([x + bw // 2 - 4, ty - 10, x + bw // 2 + 4, ty - 2], fill=(255, 40, 40, 255))
            x += bw + r.randint(4, 30)
        img = Image.alpha_composite(img, L.filter(ImageFilter.GaussianBlur(blur)) if blur else L)
        hz = Image.new("RGBA", (W, H), (70, 80, 130, 0)); hz.putalpha(Image.fromarray(np.linspace(0, 90, H).astype(np.uint8)[:, None].repeat(W, 1)))
        img = Image.alpha_composite(img, hz)
    return img

def neon_city():
    b = vignette(city().filter(ImageFilter.GaussianBlur(1.2)), 0.5)
    c = BRAND["color"]; sb = starburst(230, [min(255, v + 10) for v in c])
    core = starburst(230, (255, 225, 190)).filter(ImageFilter.GaussianBlur(1.5))
    ca = np.asarray(core).copy(); ca[..., 3] = (ca[..., 3] * 0.35).astype(np.uint8); core = Image.fromarray(ca)
    fat = sb.copy(); fat.putalpha(sb.split()[-1].filter(ImageFilter.MaxFilter(21)))
    b = glow(b, fat, (30, 250), c, 80, 1.0); b = glow(b, fat, (30, 250), c, 30, 1.3); b = glow(b, sb, (30, 250), c, 6, 2.0)
    b = paste(paste(b, sb, (30, 250)), core, (30, 250))
    b, info = place_person(b, cast("neon_city"), (560, 215), 161, rim=(150, 175, 255), tint_col=(40, 70, 190), tint_amt=0.3,
                           dim=0.8, side_light=(c, "left"))
    tx, ty = info["hand"] or (650, 500)
    q = [(730, 60), (1240, 90), (1230, 370), (720, 330)]
    beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(beam).polygon([(tx - 50, ty - 20), (tx + 60, ty - 30), q[2], q[3]], fill=tuple(c) + (110,))
    b = Image.alpha_composite(b, beam.filter(ImageFilter.GaussianBlur(18)))
    return place_card(b, res(1), q, r=16, border=3, glow_col=c)

# =====================================================================
# tv_ui: a streaming-app TV full of results, face cut by the left edge
# =====================================================================
def tv_ui():
    b = radial_bg((72, 74, 82), (16, 17, 22), (0.62, 0.4), 0.95)
    ImageDraw.Draw(b).rectangle([0, 640, W, H], fill=(30, 30, 34, 255))
    tx, ty, tw, th = 380, 12, 880, 630
    tv = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); ImageDraw.Draw(tv).rounded_rectangle([0, 0, tw - 1, th - 1], 14, fill=(10, 10, 12, 255))
    scr = radial_bg((44, 40, 62), (16, 15, 24), (0.5, 0.25), 0.9, (tw - 24, th - 24)); sd = ImageDraw.Draw(scr)
    nf = font("semi", 19); x = 92
    sd.ellipse([40, 62, 74, 96], outline=(220, 220, 230, 255), width=2)
    for i, t in enumerate(txt("tv_nav", ["Home", "Thumbnails", "Styles", "Trending", "My List"])):
        w_ = nf.getlength(t)
        if i == 0: sd.rounded_rectangle([x - 14, 60, x + w_ + 14, 98], 19, fill=(70, 68, 88, 255))
        sd.text((x, 66), t, font=nf, fill=(235, 235, 240, 255)); x += w_ + 40
    for k, cx in enumerate([tw - 180, tw - 128, tw - 72]):
        if k == 2: sd.rounded_rectangle([cx - 18, 58, cx + 18, 94], 6, fill=(200, 200, 210, 255))
        else: sd.ellipse([cx - 13, 62, cx + 13, 88], outline=(220, 220, 230, 255), width=3)
    if BRAND.get("word"):
        wm = wordmark(54); scr = paste(scr, wm, ((scr.width - wm.width) // 2 - 10, 100))
    ct = chrome_text(txt("tv_title", "thumbnails"), font("display", 104))
    scr = shadow(scr, ct, ((scr.width - ct.width) // 2, 170), 10, (0, 6), 0.6); scr = paste(scr, ct, ((scr.width - ct.width) // 2, 170))
    labels = txt("tile_labels", ["Style 1", "Style 2", "Style 3", "Style 4", "Style 5", "Style 6"])
    tw2, th2 = 248, 140; gx = (scr.width - 3 * tw2) // 4; lf = font("semi", 18)
    for i in range(6):
        cx = gx + (i % 3) * (tw2 + gx); cy = 300 + (i // 3) * (th2 + 52)
        scr = place_card(scr, res(i), (cx, cy, tw2, th2), r=14, border=2, shadow_op=0.5)
        lab = labels[i % len(labels)]; ImageDraw.Draw(scr).text((cx + (tw2 - lf.getlength(lab)) / 2, cy + th2 + 8), lab, font=lf, fill=(225, 225, 232, 255))
    tv.paste(scr, (12, 12)); b = shadow(b, tv, (tx, ty), 30, (0, 20), 0.7); b = paste(b, tv, (tx, ty))
    for lx in [tx + 120, tx + tw - 150]:
        ImageDraw.Draw(b).polygon([(lx, ty + th), (lx + 30, ty + th), (lx + 10, 700), (lx - 20, 700)], fill=(40, 40, 46, 255))
    b = vignette(b, 0.35)
    b, _ = place_person(b, cast("tv_ui"), (215, 300), 172, rim=(220, 220, 255), rim_w=5)
    return b

# =====================================================================
# command: giant "/command" title, 4 tilted glass cards, person + icon centre (refs of the "/skill" type)
# =====================================================================
def command():
    b = radial_bg((150, 92, 55), (14, 8, 6), (0.5, 0.55), 0.78)
    t = fit_text(txt("command", "/thumbnails"), "display", 1220, 170)
    b = shadow(b, t, ((W - t.width) // 2, 12), 14, (0, 8), 0.6); b = paste(b, t, ((W - t.width) // 2, 12))
    qs = [[(30, 222), (452, 236), (446, 452), (36, 462)], [(828, 236), (1250, 222), (1244, 462), (834, 452)],
          [(36, 480), (446, 470), (452, 690), (30, 704)], [(834, 470), (1244, 480), (1250, 704), (828, 690)]]
    for i, q in enumerate(qs): b = place_card(b, res(i), q, r=18, border=4, shadow_op=0.75)
    b, _ = place_person(b, cast("command"), (640, 360), 239, rim=(255, 190, 140), rim_w=7)
    return b

# =====================================================================
# statement: a 2-3 word line ("it's over…"), a laptop full of results, person at the right, dashed arrow
# =====================================================================
def laptop(screen):
    L = Image.new("RGBA", (820, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rounded_rectangle([60, 0, 760, 420], 20, fill=(22, 22, 26, 255), outline=(80, 80, 88, 255), width=3)
    d.polygon([(40, 430), (780, 430), (820, 540), (0, 540)], fill=(58, 58, 64, 255))
    d.polygon([(40, 430), (780, 430), (785, 445), (35, 445)], fill=(95, 95, 104, 255))
    for row in range(5):
        for col in range(18):
            xk = 90 + col * 36 - row * 4; yk = 455 + row * 15
            d.rounded_rectangle([xk, yk, xk + 30, yk + 11], 2, fill=(34, 34, 38, 255))
    d.rounded_rectangle([300, 527, 520, 538], 3, fill=(70, 70, 76, 255))
    L.paste(screen.resize((664, 384), Image.LANCZOS), (78, 18)); return L

def app_window():
    win = Image.new("RGBA", (996, 576), (24, 25, 30, 255)); d = ImageDraw.Draw(win)
    d.rectangle([0, 0, 996, 34], fill=(36, 37, 44, 255))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]): d.ellipse([14 + i * 22, 11, 26 + i * 22, 23], fill=c + (255,))
    d.text((90, 8), txt("app_title", "thumbnail-studio  ·  12 variations"), font=font("semi", 16), fill=(180, 180, 190, 255))
    d.rectangle([0, 34, 150, 576], fill=(30, 31, 37, 255))
    for i in range(9): d.rounded_rectangle([16, 56 + i * 38, 134, 80 + i * 38], 5, fill=tuple(BRAND["color"]) + (255,) if i == 0 else (48, 49, 58, 255))
    for i in range(9):
        win = place_card(win, res(i), (170 + (i % 3) * 274, 50 + (i // 3) * 174, 262, 148), r=8, border=2, shadow_op=0.4)
    return win

def statement():
    b = radial_bg((120, 120, 124), (10, 10, 11), (0.62, 0.0), 0.95)
    b = soft_light(b, [-200, 280, 420, 760], BRAND["color"], 110, 90)
    b = vignette(b, 0.4)
    lp = laptop(app_window()); lp = lp.resize((int(lp.width * 0.92), int(lp.height * 0.92)), Image.LANCZOS)
    b = shadow(b, lp, (300, 205), 30, (0, 20), 0.8); b = glow(b, lp, (300, 205), (140, 150, 200), 40, 0.25); b = paste(b, lp, (300, 205))
    t = fit_text(txt("statement", "it’s over…"), "display", 900, 210, tracking_ratio=-0.048)
    b = shadow(b, t, (34, 8), 16, (0, 10), 0.65); b = paste(b, t, (34, 8))
    b, _ = place_person(b, cast("statement"), (1010, 330), 160, rim=(255, 210, 170), rim_w=6)
    arr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(arr)
    pts = [(905 - 150 * t_, 440 + 10 * t_ - 70 * math.sin(math.pi * t_)) for t_ in np.linspace(0, 1, 40)]
    for i in range(0, len(pts) - 2, 4): d.line([pts[i], pts[i + 2]], fill=(255, 255, 255, 250), width=7)
    ex, ey = pts[-1]; px, py = pts[-4]; ang = math.atan2(ey - py, ex - px)
    d.polygon([(ex + 26 * math.cos(ang), ey + 26 * math.sin(ang)), (ex + 22 * math.cos(ang + 2.4), ey + 22 * math.sin(ang + 2.4)),
               (ex + 22 * math.cos(ang - 2.4), ey + 22 * math.sin(ang - 2.4))], fill=(255, 255, 255, 255))
    b = shadow(b, arr, (0, 0), 6, (0, 3), 0.7); return Image.alpha_composite(b, arr)

# =====================================================================
# collage: light background, scattered tilted results, glowing icon, two-font title (faceless)
# =====================================================================
def collage_bg(seed=7):
    b = Image.new("RGBA", (W, H), (246, 244, 247, 255)); d = ImageDraw.Draw(b)
    for k in range(-20, 60):
        d.line([(x, k * 18 + 40 * math.sin(x / 210 + k * 0.3)) for x in range(0, W + 20, 20)], fill=(228, 226, 232, 255), width=1)
    spots = [(-90, -50, 400, -8), (-130, 250, 360, 6), (-70, 520, 380, -5), (330, 590, 290, 4), (660, 600, 290, -3),
             (960, -60, 390, 7), (1050, 230, 360, -6), (950, 500, 400, 5)]
    for i, (x, y, w, rot) in enumerate(spots):
        c = card(res(i), w, int(w * 9 / 16), 22, 0).rotate(rot, Image.BICUBIC, expand=True)
        b = shadow(b, c, (x, y), 18, (0, 14), 0.35); b = paste(b, c, (x, y))
    r2 = random.Random(seed)
    for _ in range(26):
        x, y, s = r2.randint(330, 950), r2.randint(40, 560), r2.randint(4, 10)
        ImageDraw.Draw(b).rounded_rectangle([x, y, x + s, y + s], 2, fill=r2.choice([(150, 90, 230), tuple(BRAND["color"]), (120, 190, 90)]) + (255,))
    return b

def two_font_title(b, ys=(262, 415), sizes=(132, 140)):
    t1 = fit_text(txt("title1", "Thumbnail"), "black", 1000, sizes[0], (12, 12, 14), -0.03)
    t2 = text_img(txt("title2", "Expert"), font("italic", sizes[1]), (214, 30, 36))
    for t, y in [(t1, ys[0]), (t2, ys[1])]:
        x = (W - t.width) // 2
        halo = Image.new("RGBA", t.size, (0, 0, 0, 0)); halo.putalpha(t.split()[-1])
        b = glow(b, halo, (x, y), (255, 255, 255), 22, 3.0); b = paste(b, t, (x, y))
    return b

def collage():
    b = collage_bg()
    ic = icon3d(215, 0); b = glow(b, ic, (532, 18), BRAND["color"], 50, 1.3)
    b = shadow(b, ic, (532, 18), 14, (0, 12), 0.45); b = paste(b, ic, (532, 18))
    return two_font_title(b)

# =====================================================================
# collage_person: the collage with a person in the centre and the title on top
# =====================================================================
def collage_person():
    b = soft_light(collage_bg(), [400, 260, 880, 760], BRAND["color"], 120, 80)
    b, _ = place_person(b, cast("collage_person"), (640, 462), 228, rim=None)
    return two_font_title(b, ys=(18, 150), sizes=(124, 128))

# =====================================================================
# before_after: dull 'before' card, curved brand arrow, two glass 'after' cards
# =====================================================================
def before_thumb():
    im = Image.new("RGB", (1280, 720), (214, 214, 214)); d = ImageDraw.Draw(im)
    ph = res(0).convert("L").convert("RGB").resize((560, 315)); im.paste(ImageEnhance.Brightness(ph).enhance(1.3), (60, 200))
    f = font("semi", 46)
    for i, line in enumerate(txt("before_lines", ["my video", "thumbnail v1"])): d.text((660, 300 + 60 * i), line, font=f, fill=(60, 60, 60))
    return im

def before_after():
    rng = random.Random(7); c = BRAND["color"]
    b = radial_bg((22, 34, 58), (4, 8, 16), (0.35, 0.45), 0.95)
    bk = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(bk)
    for _ in range(40):
        x, y, s = rng.randint(0, 760), rng.randint(250, 420), rng.randint(6, 26)
        d.ellipse([x, y, x + s, y + s], fill=rng.choice([(255, 190, 110), (255, 230, 170), (140, 180, 255)]) + (rng.randint(60, 150),))
    b = vignette(Image.alpha_composite(b, bk.filter(ImageFilter.GaussianBlur(4))), 0.4)
    b, _ = place_person(b, cast("before_after"), (240, 330), 180, rim=(150, 190, 255), rim_w=6, tint_col=(90, 120, 190))
    b = place_card(b, before_thumb(), [(360, 480), (660, 462), (670, 645), (352, 655)], r=16, border=4, shadow_op=0.85)
    b = paste(b, tag(txt("before_tag", "BEFORE"), (60, 64, 76), (230, 230, 235)), (370, 436))
    b = place_card(b, res(1), (735, 30, 520, 292), r=22, border=4, glow_col=(90, 160, 255))
    b = place_card(b, res(2), (735, 380, 520, 292), r=22, border=4, glow_col=(90, 160, 255))
    tg = tag(txt("after_tag", "AFTER"), c); b = shadow(b, tg, (1110, 350), 8, (0, 4), 0.6); b = paste(b, tg, (1110, 350))
    if BRAND.get("word"):
        wm = wordmark(58); b = shadow(b, wm, (395, 150), 10, (0, 4), 0.8); b = paste(b, wm, (395, 150))
    ar = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(ar)
    pts = [((540 + 150 * t) * 2, (420 - 150 * math.sin(t * math.pi / 2) ** 0.8) * 2) for t in np.linspace(0, 1, 40)]
    wds = np.linspace(6, 34, len(pts))
    for i in range(len(pts) - 1): d.line([pts[i], pts[i + 1]], fill=tuple(c) + (255,), width=int(wds[i]))
    ex, ey = pts[-1]; d.polygon([(ex + 70, ey + 4), (ex - 6, ey - 52), (ex - 6, ey + 60)], fill=tuple(c) + (255,))
    ar = ar.resize((W, H), Image.LANCZOS); b = shadow(b, ar, (0, 0), 8, (0, 6), 0.7)
    return Image.alpha_composite(b, ar)

# ---------------------------------------------------------------------
LAYOUTS = {"monitor_wall": monitor_wall, "neon_city": neon_city, "tv_ui": tv_ui, "command": command,
           "statement": statement, "collage": collage, "collage_person": collage_person, "before_after": before_after}
# Change requests: add a new function above and register it here, e.g. LAYOUTS["v2_collage_center"] = ...

if __name__ == "__main__":
    names = sys.argv[1:] or P.get("layouts") or list(LAYOUTS)
    for n in names:
        print("building", n); save(LAYOUTS[n](), n)
    import subprocess
    subprocess.run([sys.executable, os.path.join(P["skill_scripts"], "sheet.py"), HERE], check=False)
