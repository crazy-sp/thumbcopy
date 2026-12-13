# QA: check each thumbnail before showing it

- [ ] **Phone check (`out/_phone.png`):** the title and the focal point still read at 168 px, and the eye lands where it should first.
- [ ] **Copy pass only:** `--compare` design score is 85+, or the gap is explained. Look at the edge overlay: titles and card edges line up.
- [ ] **No warnings left** after `saved`: no striped placeholders, no font fallbacks, no silhouettes (unless intended).
- [ ] **Text is pure white or black, not grey.** The vignette goes before text layers.
- [ ] **No collisions:** text over a face, a pill cutting the title, cards cutting words. `--debug` shows every box.
- [ ] **A person reaches the bottom edge**, with no floating torso, no halo from the old background, and light that matches the scene (`tint`, `dim`, `side_light`).
- [ ] **The face is fully covered** (if covering): no eyes or mouth at the icon's edges.
- [ ] **Not crunchy:** no strong sharpening halos. Lower `finish.sharpen` if needed.
- [ ] **One most-vivid thing:** the accent or brand colour, with no competing saturated colour next to it.
- [ ] **The words are true** to the video: no fake numbers or claims, and no other creators' pictures or real logos.
