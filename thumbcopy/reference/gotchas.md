# Gotchas (found the hard way)

**Downloads**
- **Openverse API:** Python's urllib gets a 403. Use curl with a User-Agent (fetch_people.py already does).
- **Openverse's `thumbnail` endpoint** is behind a bot check, so download the original `url` instead.
- **Flickr** returns 403 to scripts. Filter to `source=stocksnap,wikimedia,rawpixel`.
- **Unsplash's internal `napi` API** is off-limits. Don't scrape it.

**Tools**
- **OpenCV 5** has no `CascadeClassifier`, so there is no built-in face detector. Read face positions off the grid sheets by eye. That's more accurate for covered faces anyway.
- **Variable fonts:** `set_variation_by_axes` takes values in the font's own axis order. Source Serif is [wght, opsz], not [opsz, wght]. `kit._set_weight` looks the axes up by name.

**Compositing**
- **Vignette after text turns white text grey.** Order: background → vignette → props → person → text.
- **rembg cut-outs keep a 1–3 px fringe** of the old background. `person_img` erodes the alpha (`MinFilter(5)`) and blurs it slightly.
- **A rim light that's too strong** reads as a sticker outline. Keep the strength around 0.55 and the width 4.
- **A daylight stock photo in a night scene** looks pasted on. Use `tint_col` (cool), `dim` around 0.8, and `side_light` in the brand colour. It is still the weakest combination, so prefer night-lit photos for night layouts.
- **A white shirt on a light background** blends in. Put a `soft_light` in the brand colour behind the person, or pick darker clothes.
- **Perspective warp without premultiplying** gives dark edges. `kit.warp` premultiplies.
- **Over-sharpening** looks cheap. `finish()` is deliberately gentle.

**Specs and rendering**
- **Auto-fit text fills its box by the ink**, so a box taller than the ink box makes text wider than wanted. Measure the ink box with measure.py and use it as the box.
- **Two words in two separate boxes get different sizes** when the words change. For a line, use one text layer with `{colour}` markup, or `runs` with `scale`.
- **Words in a row that should tilt one by one:** use `bounce`, not separate layers.
- **Long labels next to icons:** give them a `box` (they shrink to fit) rather than a `size`.
- **A wide photo in a tall card loses its subject.** Set `focus` ([0.8, 0.5] keeps the right side).
- **Country maps:** `parts` colours islands; far-away islands are left out of the zoom; use `bbox` to frame it yourself.
- **The `extends` chain:** a child's `vars` override the parent's, and `set` runs after `add` / `remove`.
- **`compare` greys out picture layers**, so the score is about the design. A low colour score in a cell with no pictures means a wrong background, plate or text colour there.
- **Other creators' pictures, characters and logos** are never pasted in (only `refs_are_mine` allows `ref:` crops). Rebuild the look: free photos, drawn layers, generic icons.
