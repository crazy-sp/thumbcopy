# REF_STUDY.md checklist

Use `study.py`'s outputs: `detect_<ref>.jpg` (F faces, B boxes, T text lines), `elements/<ref>/*.png`, `stats.json`,
`draft_<ref>.json`. Then use `measure.py` for exact boxes and colours, and `fonts.py specimen` for the font.

For every reference:
- **Layout:** every element with its box `[x, y, w, h]` (measured, not guessed), back to front.
- **Text:** the exact words, the font family and weight (specimen-matched), the ink box, the colours per word, the stroke, shadow, glow or plate, rotation.
- **Pictures:** what each shows, its frame (border px and colour, radius, tilt, paper/polaroid), filters (sepia, dark, saturated), glow.
- **Face / person:** size (% of the height, from F), position, pose, covered or not, rim light.
- **Graphics:** icons, arrows, circles, bursts, stickers, maps, charts, drawings, with colour and size.
- **Background:** colour or gradient or photo or map, vignette (stats edge/centre), grain.
- **Numbers:** luminance, saturation, palette hexes, edge colour.
- **The one trick:** what makes it clickable.

Then write:
1. **The system:** the rules every ref shares.
2. **The mapping:** ref → the closest style in styles.md (or "new spec from the draft").
3. **What we can't copy:** other people's faces, other creators' pictures and characters, real company logos, fake numbers.
