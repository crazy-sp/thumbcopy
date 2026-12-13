# thumbcopy: a free Claude skill that makes any YouTube thumbnail exactly how you want it

Show it thumbnails you like. Claude measures every one of them: the faces, cards, text lines, exact colours,
fonts and boxes. It rebuilds each one as an editable scene, checks the copy against the original with a
closeness score, and then makes the same style **for your own video**. Everything is drawn in code with free
tools. There's no Photoshop, no Canva Pro, and no paid AI image credits.

```
/thumbcopy refs=~/thumbs/likes topic="I built a game with Claude" out=~/videos/ep12/thumbs
/thumbcopy make the title bigger and yellow, swap the left photo for a rocket
/thumbcopy a big-number thumbnail for "7 free AI tools", no refs
```

## What it can draw
- **Text:** any Google Font (downloaded on first use; paid fonts like Impact or Gotham get a free look-alike). Multi-colour words, auto-fit to a box, strokes, 3D extrude, gradients, glow, pills and plates, bouncy hand-made titles.
- **Pictures:** cards, rounded or circle masks, borders, aged paper and polaroid frames, perspective tilt, background removal, filters (sepia, duotone, tint…).
- **People:** free CC0 photos or your own, cut out automatically, with faces found and measured automatically. By default a glossy 3D brand icon covers the face.
- **Graphics:** arrows (curved, hand-drawn, outlined), scribble circles, comic bursts, sunburst rays, 30+ icons, colour emoji, devices (phone, laptop, monitor, browser), charts, world maps (any country, islands coloured, labels), stick figures, money bags and money piles.
- **10 ready styles:** three cards, evidence board, money reveal, stick-figure reveal, map grid, face reaction, before/after, versus, big number, tutorial on a laptop.

## Install
1. Put the `thumbcopy` folder in your Claude skills folder:
   - Claude Code: `~/.claude/skills/thumbcopy/` (or `.claude/skills/thumbcopy/` in a project).
   - Claude.ai / desktop: upload the zip under Settings → Capabilities → Skills.
2. Needs Python 3.9+ (free from python.org) and internet the first time. On first use Claude runs
   `scripts/setup.py`, which works on Windows, macOS and Linux. It makes `~/.thumbcopy/` with a Python
   environment and the free fonts, face model and world map, then runs a self-test (`doctor.py`).

## How it works
```
init_project.py  → project folder (project.json, specs/, assets/, out/)
study.py         → analysis/: detected faces / cards / text lines per ref, element crops, colours, a draft spec
measure.py       → exact ink box + colours of any region;  fonts.py specimen → which font matches the ref
render.py        → draws specs/*.json; --compare REF scores the copy; --debug shows every layer's box
fetch_images.py  → public-domain / CC0 photos (Openverse, Wikimedia Commons, NASA) with credits
cutout.py        → background removal + automatic face measurement (faces.py)
sheet.py         → contact sheet + phone-size check of everything in out/
doctor.py        → checks the install and renders every style
```
Every thumbnail is a JSON spec, so a change request is a small edit, and the versions you liked are never overwritten.

## Fair use, built in
- It copies a reference's **design**: layout, type, colour and effects. Other creators' pictures, characters
  and logos aren't pasted in; they're rebuilt from free photos and drawings. If the refs are your own
  thumbnails, `--refs-are-mine` lets you reuse their pictures.
- No made-up numbers (views, revenue, prices). Numbers on a thumbnail are researched and labelled.
- Stock faces are covered by default, and celebrities or other creators are never used as "the person".

## Licences
- This skill: MIT (see LICENSE).
- Fonts: Google Fonts (SIL OFL / Apache / UFL), downloaded with their licence files into `~/.thumbcopy/fonts`.
- Emoji: Noto Emoji (Apache 2.0). Face model: OpenCV YuNet (MIT). Maps: Natural Earth (public domain).
- Photos: public domain / CC0, each recorded in your project's `assets/CREDITS.md` or `people/CREDITS.md`.
- rembg (MIT) and its model are downloaded on the first cut-out.
