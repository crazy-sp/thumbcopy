# Code layouts in build.py (person-centred "made with an AI tool" styles)

Most work is done with specs (spec-format.md + styles.md). These older code layouts are still there for refs
that match them closely. Run them with `cd PROJ && PY build.py <layout>`. They need people cut out and measured, and `cast` set.

Each layout is a function in the project's `build.py`. Its role name is the key in `project.json → cast`.
Coordinates are on a 1280×720 canvas.

| Layout | The ref type it copies | Composition | Needs |
|---|---|---|---|
| `monitor_wall` | creator at a desk in front of a wall of monitors that each show a result | 6 screens (3 + 3) with bezels, stands and a desk; the person centred chest-up, face at (640,305); the brand wordmark bottom-left | a chest-up person, 6 results |
| `neon_city` | a low-angle night city, a glowing brand sign, the person holding a device | a 3-layer procedural city, a neon starburst with bloom, a person graded for night with side light in the brand colour, a beam from the hand to a floating glass card | a person holding a tablet or phone (`hand` set) |
| `tv_ui` | a streaming-app home screen on a TV, the creator cut by the left edge | a TV with a nav bar, the wordmark, a chrome-gradient hero word, a 2×3 grid of labelled tiles; the person at the left edge, face at (215,300) | an arms-crossed or chest-up person; `tv_title`, `tv_nav`, `tile_labels` |
| `command` | a giant `/slash-command` title, 4 cards around, the creator holding the brand icon in the centre | a warm brown radial background, the fit-to-width title, 4 perspective-tilted glass cards, the person centred and big | a centred chest-up person; `command` |
| `statement` | a 2–3 word lowercase line ("it's over…"), a laptop full of work, the creator at the right | a grey top-lit background, a brand-colour haze at the bottom-left, a laptop with an app window holding 9 results, the person at the right, a dashed white arrow | a person at the right (glasses or a phone work well); `statement`, `app_title` |
| `collage` | faceless: results scattered and tilted on a light background, a glowing icon, a two-font title | a light background with flowing lines, 8 tilted cards around the edges, confetti, the 3D icon with a glow, title1 black and title2 red italic | `title1`, `title2` (no person) |
| `collage_person` | the collage with a person in the centre and the title at the top | `collage_bg()` + a soft brand light + a centred person + the title at y 18/150 | a chest-up person |
| `before_after` | a dull "before" on a phone or card, an arrow, polished "after" cards | a navy background with bokeh, the person at the left, a tilted grey BEFORE card, a curved brand arrow, the wordmark, 2 glass AFTER cards | a person holding a phone; `before_lines`, tags |

Reusable helpers in `kit.py`:
- **Backgrounds and light:** `radial_bg`, `vignette`, `soft_light`, `glow`, `shadow`.
- **Cards and perspective:** `card`, `place_card` (a box or a perspective quad), `warp`, `fit_crop`.
- **Text:** `text_img`, `fit_text`, `chrome_text`, `tag`.
- **Brand marks:** `starburst`, `icon3d`, `wordmark`.
- **People:** `place_person`, `cover_face`, `rimlight`, `tint`.
- **Output:** `finish`, `save`.

In `build.py`: `screen_img`, `desk_and_monitors`, `city`, `laptop`, `app_window`, `collage_bg`, `two_font_title`, `before_thumb`.

## Adding a layout for a new ref type
1. Copy the closest function, rename it, and register it in `LAYOUTS`.
2. Build in this order: **background → vignette → props and cards → person → face icon → text → arrows/tags**.
   Text and the person go after the vignette so they stay bright.
3. `place_person(b, cast("<role>"), face_dst, face_px)`. A bigger `face_px` gives a bigger person. Make sure the body
   reaches the bottom edge; the builder prints a warning if it doesn't.
