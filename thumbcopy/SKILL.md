---
name: thumbcopy
description: >
  Make any YouTube thumbnail exactly as the user wants, free, in code. Study a folder of reference thumbnails
  pixel by pixel (auto-detected faces, cards, text lines, exact colours and fonts), copy each layout as an
  editable JSON scene spec, check it against the reference with a closeness score, then remake it for the
  user's own video. Everything is drawn with free tools: Pillow, OpenCV, rembg, any Google Font, Noto emoji,
  public-domain photos and maps. It covers faces (masked with a 3D brand icon by default), devices, maps,
  charts, arrows, stick figures, money, and a 10-style library. Then it takes change requests and re-renders.
  Use when the user types /thumbcopy, gives reference thumbnails and wants "thumbnails like these", asks to
  copy or recreate a thumbnail style, asks for a thumbnail for a video, or asks to change one made with this skill.
license: MIT
---

# thumbcopy

Every thumbnail is a **spec**: a JSON list of layers (background, images, text, shapes, icons, people, devices,
maps…) that `render.py` draws. To copy a reference, write the spec that reproduces it and check it with
`--compare`. To make it for a new video, change the spec's variables. To handle a change request, edit or
extend the spec. **Read `reference/spec-format.md` before writing a spec.**

`SK` = this skill's folder. `PY` = `~/.thumbcopy/venv/bin/python` (Windows: `%USERPROFILE%\.thumbcopy\venv\Scripts\python.exe`).
`PROJ` = the project folder.

| The user… | Do |
|---|---|
| gives reference thumbnails (+ a topic) | **A. Copy + make** |
| wants a thumbnail but has no refs | **B. From the style library** |
| asks to change thumbnails already made | **C. Change** |

## 0. Setup (once per machine)
If `PY` doesn't exist, run `python3 SK/scripts/setup.py` (Windows: `py -3 SK\scripts\setup.py`). It takes 1–3
minutes and ends with a self-test. Later, if anything breaks, run `PY SK/scripts/doctor.py`: it says what is
wrong and how to fix it.

## A. Copy the refs, then make them for the user's topic

**1. Project.** Ask only for what's missing: the refs folder, a topic, the output folder (suggest
`<video folder>/thumbs`), and the user's own result images if the video shows something they made.
```
PY SK/scripts/init_project.py PROJ --refs REFS --topic "TOPIC" [--results DIR] [--brand-word X --brand-color r,g,b --icon-png logo.png] [--no-cover] [--refs-are-mine]
```
Use `--refs-are-mine` only when the refs are the user's own thumbnails. It lets specs reuse their pictures.

**2. Study.** `PY SK/scripts/study.py PROJ`. Then **look**:
- `analysis/contact.jpg`;
- every ref at full size;
- every `analysis/detect_<ref>.jpg`, which marks faces F, cards B and text lines T;
- the crops in `analysis/elements/<ref>/`.

Then measure exactly:
- `PY SK/scripts/measure.py REF x,y,w,h` gives the ink box, text and background colours, outline, and a zoom with a 10 px grid. Use it on every title, pill, card and border.
- `PY SK/scripts/measure.py REF --point x,y ...` gives exact colours.
- `PY SK/scripts/fonts.py specimen OUT.png "TITLE" "Poppins:800" "Anton" "Bebas Neue" "Montserrat:900" --ref REF --box x,y,w,h` puts candidate fonts under the ref's title; pick the closest. `fonts.py styles` lists families by look. `fonts.py match "Impact"` gives a free look-alike for a paid font.

Write a short `PROJ/REF_STUDY.md` following `reference/study-checklist.md`: per ref, the layout, elements,
fonts, colours and the one trick, then the rules shared by all refs. Show the user a 3–5 line summary.

**3. Copy pass** (one spec per ref, `PROJ/specs/copy_<ref>.json`). Start from the closest style in
`SK/styles/` (`"extends": "three_cards.json"` + `vars`; see `reference/styles.md`). If none fits, start from
`analysis/draft_<ref>.json`, the auto-made layer list. Use the ref's own words in this pass. Then iterate:
```
cd PROJ && PY SK/scripts/render.py specs/copy_1.json --compare REFS/1.jpg --debug
```
Open `out/copy_1_vs_ref.jpg`. It shows the ref and yours side by side, a blend, and an edge overlay (red = ref,
cyan = yours). Fix what differs (positions, sizes, fonts, colours, effects), re-render, and repeat until the
**design score is 85+** or the remaining gap is explained. Pictures are greyed out in the score on purpose.
The printed hints ("darker by 14%", "try filter brightness 0.7") tell you what to change.

**Pictures in the copy.** Never paste pictures cut from other creators' refs into the output (unless
`refs_are_mine`). Rebuild them with one of these:
- free photos: `PY SK/scripts/fetch_images.py PROJ "query" ...`, then open `assets/cand/sheet_*.jpg` and run `--pick N:name`. These come from Openverse, Wikimedia Commons and NASA, public domain / CC0 only, and credits go to `assets/CREDITS.md`;
- the user's own results (`result:N`);
- drawn layers: maps, devices, charts, stick figures, icons, emoji;
- people: `fetch_images.py PROJ --people "man pointing" ...`, then `cutout.py PROJ <numbers>`. Faces are measured automatically; check `people/faces_<id>.jpg`.

**4. Make pass** (`PROJ/specs/<topic>_<style>.json` for each style the user wants, usually one per ref):
`{"extends": "copy_1.json", "vars": {...new words and pictures...}}`. The words follow `reference/craft-rules.md`:
2–5 words, true to the video, with **no invented numbers**. If a number is shown, it is researched and labelled
(e.g. "Finance RPM (est.) $15–40"). Research the topic if the words need facts.

**5. QA, then report.** Run `PY SK/scripts/sheet.py PROJ`, then open **every** `out/*.jpg` and `out/_phone.png`
and check them against `reference/qa.md`. Fix and re-render. Report: one line per thumbnail, the 1–2 best and why,
the weakest and why, the file paths, sources for any facts, and what would make them better.

## B. No refs: use the style library
Pick 1–3 styles from `reference/styles.md` that fit the video. Write `PROJ/specs/<name>.json` with `extends` +
`vars` (+ `set` / `add` / `remove` for changes), gather pictures as in A3, then render and run QA as in A5.

## C. Change requests (`/thumbcopy make the title bigger`, `swap the photo`, `mix X and Y`)
1. Find the project (the one the user names, or the last one used) and the spec behind the image they mean (`out/<name>.jpg` ↔ `specs/<name>.json`).
   Run `render.py <spec> --debug` to see every layer's id and box.
2. **Never overwrite a version they liked.** Make `specs/<name>_v2.json` with `{"extends": "<name>.json", "set": {...}, "add": [...], "remove": [...]}`.
   To mix two thumbnails, copy layers from both into one spec.
3. Render, open the image, check it against qa.md, and show it. Add `{"request": "...", "made": "out/<name>_v2.jpg"}` to `history` in project.json.

## Rules
- **Free only.** No paid APIs, image-generation credits or logins. Use CC0/PD images, Google Fonts, Noto emoji and Natural Earth maps.
- **Faces:** stock faces are covered by the brand icon by default. Never use a celebrity, a public figure or another creator as "the person", not even masked. The user's own face is fine when they ask.
- **Other creators' work:** copy the *design* (layout, type, colour, effects), not their pictures, logos or characters. Draw generic icons (`icon` layer) instead of real company logos.
- **Honest:** no fake view counts, revenue, prices or before/after claims. The copy pass may keep a ref's numbers only as a private study; the make pass replaces them.
- The brand icon is a product reference ("made with X"). Never make a thumbnail look like official material from the brand.

## When something goes wrong
| Symptom | Fix |
|---|---|
| `warning: image not found` + a striped box | wrong path: files are looked up in the spec folder, then the project, then `PROJ/assets` |
| a font warning, Inter used | `PY SK/scripts/fonts.py get "Family Name"` (exact Google Fonts name), or `fonts.py match "Paid Font"` |
| a grey silhouette instead of a person | run cutout.py, set `"who"`, and check people.json has `face_w` |
| text too small or big in its box | the box is the ink box: re-measure with measure.py, or give `size` |
| `layer X failed: ...` | the rest still rendered; fix that layer's keys (spec-format.md), with `THUMBCOPY_DEBUG=1` for a traceback |
| anything else | `PY SK/scripts/doctor.py` |

Code layouts with people (`monitor_wall`, `neon_city`, `tv_ui`, `command`, `statement`, `collage`, `before_after`) also
exist in `PROJ/build.py` (see `reference/layouts.md`). Use them when a ref matches them closely; otherwise use specs.
