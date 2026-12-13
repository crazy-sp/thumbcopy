"""Find faces automatically (OpenCV YuNet, free, local) and fill people.json for you.

usage:
  python faces.py PROJECT                 measure every person in people/people.json that has no face yet
  python faces.py PROJECT --all           re-measure everyone (overwrites face / face_w / tilt)
  python faces.py --image photo.jpg       print the faces found in any image (refs too)

Fills, per person: face [x, y] = centre of the face, face_w = face width (cheek to cheek, ~ear to ear),
tilt = head roll in degrees (the 3D icon is rotated by this), eyes, and 'faces_found'. It marks the result on
people/grid_<id>.jpg -> open it to check. If 0 or 2+ faces are found, it says so and leaves the entry for you.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
import numpy as np
from PIL import Image, ImageDraw
from common import DATA, fetch, warn, load_json

MODEL_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
WIDTH_K = 1.15  # YuNet box width -> people.json face_w (calibrated on 7 hand-measured faces)


def model():
    p = os.path.join(DATA, "face_detection_yunet_2023mar.onnx")
    if not os.path.exists(p) or os.path.getsize(p) < 100000:
        print("  faces: downloading the YuNet face model (MIT licence, 230 KB, once)")
        fetch(MODEL_URL, p, timeout=60)
    return p


def detect(img, min_score=0.75):
    """img: PIL image. -> list of faces sorted by size: {box, score, center, width, tilt, eyes}."""
    import cv2
    rgb = img.convert("RGBA")
    bg = Image.new("RGBA", rgb.size, (128, 128, 128, 255)); bg.alpha_composite(rgb)
    a = np.asarray(bg.convert("RGB"))[..., ::-1].copy()
    h, w = a.shape[:2]
    s = 1.0
    if max(w, h) > 1600:
        s = 1600 / max(w, h); a = cv2.resize(a, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    det = cv2.FaceDetectorYN.create(model(), "", (a.shape[1], a.shape[0]), min_score, 0.3, 50)
    _, faces = det.detect(a)
    out = []
    for f in (faces if faces is not None else []):
        x, y, fw, fh = [float(v) / s for v in f[:4]]
        re_ = (f[4] / s, f[5] / s); le = (f[6] / s, f[7] / s)          # right eye (image left), left eye
        nose = (f[8] / s, f[9] / s); mr = (f[10] / s, f[11] / s); ml = (f[12] / s, f[13] / s)
        tilt = math.degrees(math.atan2(le[1] - re_[1], le[0] - re_[0]))
        cx = (re_[0] + le[0] + mr[0] + ml[0]) / 4; cy = ((re_[1] + le[1]) / 2 + (mr[1] + ml[1]) / 2) / 2
        out.append({"box": [round(x), round(y), round(fw), round(fh)], "score": round(float(f[14]), 3),
                    "center": [round(cx), round(cy)], "width": round(fw * WIDTH_K), "tilt": round(-tilt, 1),
                    "eyes": [[round(re_[0]), round(re_[1])], [round(le[0]), round(le[1])]], "nose": [round(nose[0]), round(nose[1])]})
    return sorted(out, key=lambda f: -f["box"][2])


def mark(img, faces, path):
    g = img.convert("RGB").copy(); d = ImageDraw.Draw(g)
    for i, f in enumerate(faces):
        x, y, w, h = f["box"]
        d.rectangle([x, y, x + w, y + h], outline=(0, 255, 0) if i == 0 else (255, 255, 0), width=3)
        cx, cy = f["center"]; d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(255, 0, 255))
        d.text((x, y - 14), f"face {i}: w={f['width']} tilt={f['tilt']}", fill=(0, 255, 0))
    g.save(path, quality=88)


def measure_project(proj, everyone=False):
    pj = os.path.join(proj, "people", "people.json")
    people = load_json(pj) if os.path.exists(pj) else {}
    for pid, info in people.items():
        if pid.startswith("_") or (info.get("face_w") and not everyone):
            continue
        p = os.path.join(proj, "people", "cut", info.get("file", pid + ".png"))
        if not os.path.exists(p):
            warn(f"{pid}: no cut-out at {p}"); continue
        im = Image.open(p)
        faces = detect(im)
        info["faces_found"] = len(faces)
        if not faces:
            warn(f"{pid}: no face found (turned away / covered?). Measure it by hand on people/grid_{pid}.jpg or skip this person.")
            continue
        f = faces[0]
        info.update({"face": f["center"], "face_w": f["width"], "tilt": f["tilt"], "eyes": f["eyes"],
                     "note": f"auto-measured by faces.py: check people/faces_{pid}.jpg"})
        if len(faces) > 1 and faces[1]["box"][2] > faces[0]["box"][2] * 0.5:
            warn(f"{pid}: {len(faces)} faces; used the biggest. Erase the others with 'clip' boxes if the cut-out kept them.")
        mark(im, faces, os.path.join(proj, "people", f"faces_{pid}.jpg"))
        print(f"{pid}: face {f['center']} width {f['width']} tilt {f['tilt']} (score {f['score']})")
    json.dump(people, open(pj, "w", encoding="utf-8"), indent=1)
    return people


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    if a[0] == "--image":
        for p in a[1:]:
            print(p, json.dumps(detect(Image.open(p))))
    else:
        measure_project(os.path.abspath(a[0]), "--all" in a)
