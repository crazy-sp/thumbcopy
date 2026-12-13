# Spec format: one thumbnail = one JSON file

`render.py` draws a spec's `layers` from bottom to top on a 1280×720 canvas. Every number is in pixels on that
canvas, or a string percentage like `"50%"`.

```json
{
  "name": "my_thumb",                  // output file name: out/my_thumb.jpg (default: the spec's file name)
  "size": [1280, 720],                 // optional
  "extends": "three_cards.json",       // optional: start from another spec (looked up next to this file, then in styles/)
  "vars": {"title": "Top 5"},          // fills ${title} anywhere below (also from project.json "vars" and --var)
  "set": {"title.size": 120},          // with extends: change one property of a layer ("<layer id>.<key>")
  "add": [{"after": "card2", "layer": {...}}],   // with extends: insert layers ("after" / "before" an id, or append)
  "remove": ["card3"],                 // with extends: drop layers by id
  "layers": [ ... ],
  "finish": {"sharpen": 0.45, "clarity": 0.1, "contrast": 1.04, "saturation": 1.06, "grain": 2}   // or false
}
```
(The `//` comments are only for this page. JSON can't hold comments: use a `"note"` key instead.)

`${name}` inside a string is replaced by the variable. If the whole string is one variable whose value is a
list, number or object, the value keeps its type (`"focus": "${focus1}"` → `[0.8, 0.5]`). Write `$${` for a
literal `${`, which money text needs: `"{#30d158}$${/}15-40"` gives a green `$` and then `15-40`.

## Colours
`"#ff2a2a"`, `"#ff2a2a80"` (with alpha), `[255, 42, 42]`, `"red"`, `"white@0.5"` (50% alpha), and `"brand"` (the
project's brand colour).

A **gradient fill** is written `{"gradient": ["#3aa6ff", "#2f6bff"], "angle": 90}`. Angle 90 runs top to bottom
and 0 runs left to right. It works for text `fill` and shape `gradient`.

## Placing a layer (most types)
- `"box": [x, y, w, h]`: the area the layer fills. This is the best choice when copying a ref: measure the box.
- `"pos": [x, y]` + `"anchor": "lt"`: the anchor is h (`l`, `m`, `r`) + v (`t`, `m`, `b`). For example `"mb"` means
  pos is the bottom-middle. The size comes from `width`/`height`/`size`, or the layer's natural size.
- `"center": [x, y]`.

## Effects on any layer
| key | example | what it does |
|---|---|---|
| `rotate` | `-4` | degrees, counter-clockwise, around the layer's centre |
| `flip` | `true` | mirror left-right |
| `opacity` | `0.8` | |
| `shadow` | `{"blur": 16, "offset": [0, 10], "opacity": 0.6, "color": "#000", "spread": 0}` or `true` or a list | drop shadow |
| `glow` | `{"color": "#3c8cff", "blur": 25, "strength": 1.0, "spread": 0}` or a list | light behind the shape (screen blend) |
| `sticker` | `{"width": 8, "color": "#fff"}` or a list | outline around the shape (the cut-out sticker look) |
| `blend` | `"screen"` | `normal` `multiply` `screen` `add` `overlay` `soft_light` `darken` `lighten` |
| `clip` | `[x, y, w, h]` + `clip_radius` | only show the part inside this box |
| `hidden` | `true` / `"${no_icons}"` | skip the layer |
| `id` | `"title"` | a name used by `--set`, `set`, `add`, `remove` and in `--debug` |

## Layer types

### `bg`: the background (always the full canvas)
Use exactly one of these, plus an optional `overlay`:
- `{"type": "bg", "color": "#000"}`
- `{"type": "bg", "gradient": {"stops": ["#1a1a2e", "#000"], "angle": 120}}`
- `{"type": "bg", "radial": {"inner": "#2a3b6a", "outer": "#05070d", "center": [0.5, 0.4], "radius": 0.85}}`
- `{"type": "bg", "image": "city.jpg", "focus": [0.5, 0.5], "blur": 8, "brightness": 0.6, "tint": ["#0040ff", 0.3], "overlay": "#000@0.3"}`

### `image`: a photo, screenshot, card or cut-out
`src` can be any of these:
- a file (looked up in the spec folder, the project and `project/assets`);
- `result:N`, the Nth image in project.json `results_dir`;
- `people:p12`, a cut-out person;
- `ref:NAME@x,y,w,h`, a crop of a reference. This only works when project.json has `"refs_are_mine": true`.

| key | default | |
|---|---|---|
| `box` | | where it goes (or `pos` + `width` to keep the aspect ratio) |
| `fit` | `cover` | `cover` (fill + crop), `contain` (fit inside), `stretch` |
| `focus` | `[0.5, 0.5]` | the point to keep when cropping: `[0.8, 0.5]` keeps the right side |
| `crop` | | `[x, y, w, h]` in source pixels, applied first |
| `radius` | 0 | rounded corners |
| `mask` | `rrect` | `circle` / `ellipse` |
| `border` | | `{"width": 4, "color": "#fff"}` |
| `frame` | | `{"kind": "paper", "margin": 22, "seed": 3}` (aged print) or `{"kind": "polaroid", "margin": 12}` |
| `filter` | | see Filters below |
| `cutout` | false | remove the background (rembg, cached); then `fit` defaults to `contain` |
| `quad` | | `[[x, y] × 4]` (tl, tr, br, bl): perspective-warp the picture into these corners, ignoring `box` |

**Filters** (for `filter`, the `bg` keys and the `adjust` layer):
- `brightness`, `contrast`, `saturation`: 1 means unchanged.
- `gray`.
- `sepia`: 0–1.
- `tint`: `["#ff0000", 0.3]`.
- `duotone`: `["#100020", "#ff9a3c"]`.
- `hue`: degrees.
- `blur`, `sharpen`, `invert`, `opacity`.

### `text`
| key | default | |
|---|---|---|
| `text` | | `"{#ff0000}Top 5{/} Faceless Niches"`: `{colour}…{/}` colours part of the line; `\n` starts a new line |
| `runs` | | alternative: `[{"text": "Top 5 ", "color": "#f00", "scale": 1.3, "font": "Anton", "weight": 400}, {"text": "Niches"}]`; each run can change its colour, font, weight, italic and size (`scale`) |
| `font` | `Poppins` | any Google Fonts family, downloaded on first use; a paid name such as "Impact" is swapped for a free look-alike; or a path to a .ttf |
| `weight` / `italic` | 800 / false | |
| `box` (no `size`) | | **auto-fit**: the biggest size whose ink fits the box. This is the way to match a ref exactly: measure its ink box with measure.py |
| `size` | | font size in px (with `box`: shrinks if too wide, unless `"shrink": false`) |
| `align` / `valign` | center / middle | inside the box: `left` `center` `right` / `top` `middle` `bottom` |
| `wrap` | false | wrap words to the box width (or `max_width`) |
| `max_width` | | with `pos`: shrink to this width |
| `line_gap` | 1.0 | line height × size |
| `tracking` | 0 | letter spacing × size (`-0.03` = tight) |
| `upper` | false | |
| `color` / `fill` | white | a solid colour or a gradient |
| `stroke` | | `[{"width": 10, "color": "#000"}, {"width": 4, "color": "#fff"}]`: outlines, drawn widest first |
| `extrude` | | `{"depth": 12, "color": "#5a1a00", "angle": 60}`: 3D block text |
| `plate` | | `{"color": "#e53935", "pad": [22, 8], "radius": 12, "border": {...}, "gradient": [...], "skew": -10}`: a pill or box behind the text |
| `bounce` | | `{"angles": [5, -3, 4], "dy": 0.07}` or `{"rotate": 5, "seed": 2}`: each word tilted on its own (a hand-made title; single line) |

### `shape`
`shape` is one of these:

| shape | keys |
|---|---|
| `rect` | `box`, `radius`, `fill` or `gradient: {"stops": [...], "angle": 90}`, `outline: {"width", "color"}` |
| `ellipse` / `circle` | the same as `rect` |
| `line` / `polyline` | `points: [[x, y], ...]`, `width`, `color`, `dash: [20, 12]`, `round` |
| `polygon` | `points`, `fill`, `outline` |
| `arrow` | `from`, `to`, `bend` (0 = straight, ±0.3 = curved), `width`, `head` (× width), `taper`, `color`, `outline: {"width", "color"}`, `hand` (wobbly) |
| `burst` | `box`, `points` (spikes), `inner` (0–1), `fill`, `outline`: a comic explosion behind a word |
| `scribble` | `box`, `color`, `width`, `turns`: a hand-drawn ring around the important thing |
| `rays` | `box`, `center_px`, `count`, `colors: [c1, c2]`, `spin`, `fade`: sunburst stripes |

### `icon`
`name` is one of:
- **drawn glyphs:** `play check cross up down plus minus question exclaim star sparkle heart bolt fire warning eye lock dollar search bell film note mic camera cursor crown clock arrow trend_up trend_down user chat code`;
- `brand`: the glossy 3D brand icon, or the project's `icon_png`;
- `brand_flat`: a flat starburst;
- `wordmark`: the mark + the brand word.

`style` is one of these:
- `badge`: a coloured circle with a white glyph (the default);
- `plain`: the glyph only, in `color`;
- `tile`: a flat rounded square;
- `app`: a glossy 3D app tile, with `bg: [top, bottom]`;
- `youtube`: a red rounded play button.

The other keys are `bg`, `glyph_color`, `color`, and `box` or `pos` + `size`. These are generic drawings: never
recreate a real company's logo.

### `emoji`
`{"type": "emoji", "char": "🤯", "center": [1100, 560], "size": 160}`: Noto Emoji images (free), downloaded once each.

### `person`
`{"type": "person", "who": "p12", "face": [640, 300], "face_px": 180}`. `who` is an id in people/people.json; if it
is empty, the person comes from project.json `cast`.
- `face`: where the face centre lands.
- `face_px`: the face width in px, which sets the person's size. The body must reach the bottom edge.
- `cover`: true/false. The default comes from project.json `cover_face`; the brand icon covers the face.
- `tilt`: the icon's angle.
- `rim`: the rim light colour; `rim_width`.
- `tint` + `tint_amount`, `dim`, `side_light: ["#ff8a3d", "left"]`, `flip`.

With no person ready, it draws a grey silhouette.

### `device`
`{"type": "device", "kind": "laptop", "box": [...], "screen": "result:0"}`:
- `kind`: `phone`, `tablet`, `laptop`, `monitor`, `browser`, `window`;
- `title` (window/browser), `body` colour, `focus`, `screen_filter`.

### `chart`
`{"type": "chart", "kind": "line", "values": [1, 1.4, 1.2, 2.6, 4], "box": [...], "color": "#2fe05a"}`:
- `kind`: `line` or `bar`;
- `fill`, `width`, `dot`, `grid`.

### `map` (Natural Earth, public domain)
- `focus`: `"Japan"` zooms to a country, or use `bbox`: `[lon0, lat0, lon1, lat1]`.
- `highlight: {"Italy": "#e0673a"}`.
- `parts: {"Japan": ["#e8792a", "#3d7fd6", "#d8372a", "#e3b62c"]}`: one colour per island or piece, biggest first.
- `land`, `ocean`, `border`, `relief`, `ocean_texture`, `pad`.
- `labels: [["HONSHU", 139, 37.5, 55, -10]]`: text, lon, lat, and an optional dx, dy that adds a leader line.
- `label_font`, `label_size`, `radius`, `frame_border`.

### `drawing`
`kind` is one of these:
- `stick_figure`, with `pose`: `stand arms_up arms_out think point_right point_left cheer shrug walk`. Also `color`, `width`, and `face`: `smile` / `shock` / `none`;
- `money_bag`;
- `cash_fan`;
- `money_pile`, with `profile: [[x, top], ...]` (0–1 in the box), `note` (note width), `density`, `color`, `ink`;
- `bill`.

### Whole-image layers
- `light`: a soft coloured blob, with `box`, `color`, `alpha`, `blur`, `blend`.
- `vignette`: `strength`, `power`. Put it after the background and before the text.
- `grain`: `amount`.
- `adjust`: any filter keys, applied to everything below.
- `custom`: `{"module": "custom.py", "fn": "draw", "args": {}}`. Here `draw(base, args, ctx)` returns the new base
  **Off by default, because it runs code.** It works only when project.json has `"allow_custom_code": true` (or with
  `render.py --allow-code`), and only for a file inside the project folder. Never turn it on for a spec someone else
  sent you.
  image, or `(rgba_element, x, y)`. This is the escape hatch for anything the types above can't draw.
- `note`: ignored. Write comments as `"note"` keys anywhere.

## Command line
```
PY render.py specs/a.json specs/b.json            # -> out/<name>.jpg + <name>_phone.png
PY render.py specs/a.json --compare REF.jpg       # + out/<name>_vs_ref.jpg and closeness scores
PY render.py specs/a.json --debug                 # + out/<name>_debug.png: every layer's id and [x, y, w, h]
PY render.py specs/a.json --set title.size=120 --set card1.rotate=-6 --var title="NEW"
```
A missing picture, person, font or icon never stops the build. You get a labelled placeholder (or Inter for a
missing font) and a warning, and the count of warnings is printed after `saved`. If a JSON error stops it, the
message shows the line and column.
