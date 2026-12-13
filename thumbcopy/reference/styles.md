# Style library (`styles/*.json`)

Each style is a full spec with `${variables}`. To use one, write a spec that `extends` it and sets `vars`. Change
any layer with `set`, add layers with `add` (`after` / `before` a layer id), or drop them with `remove`. Run
`render.py styles/<name>.json --debug` to see the layer ids and boxes. Picture variables accept a file in the
project, `result:N` or `people:pid`. A style with no pictures still renders, with labelled placeholders.

```json
{"extends": "three_cards.json", "name": "ep12_cards",
 "vars": {"title_a": "Top 5", "title_b": "Faceless Niches!", "img1": "pyramids.jpg", "focus1": [0.2, 0.5]},
 "set": {"title.font": "Anton"}}
```

## `before_after.json`
Split screen: dull BEFORE on the left, vivid AFTER on the right, a slanted white divider, a big arrow in the middle and a title on top.

Variables: `title`, `before`, `after`, `before_tag`, `after_tag`, `accent`

## `big_number.json`
Listicle: a giant 3D number on the left, the items as stacked pills on the right, an emoji for emotion, a short title.

Variables: `number`, `title`, `item1`, `item2`, `item3`, `emoji`, `bg1`, `bg2`, `num_top`, `num_bot`, `pill`, `pill_text`

## `evidence_board.json`
Detective / documentary board: dark vintage map, aged photo prints, red pins joined by string, a circled place, two-colour headline + red pills. History and true-crime videos.

Variables: `title_a`, `title_b`, `color_a`, `pill1`, `pill2`, `p1`, `p2`, `p3`, `p4`, `sepia1`, `sepia2`, `sepia3`, `sepia4`, `map_bbox`, `map_labels`, `circle_box`

## `face_reaction.json`
The classic: a big person on one side (face covered by the brand icon unless it's the creator's own), the result on a tilted glowing card, a 2-line punchy title, a hand-drawn arrow and a circle on the important part.

Variables: `line1`, `line2`, `accent`, `bg_in`, `bg_out`, `result`, `who`, `glow`

## `map_grid.json`
Two-colour headline over a 2x2 grid of white-framed cards, a stat pill in the centre and green pills on the edges. Map / explainer / 'what I made' videos.

Variables: `title_a`, `title_b`, `color_a`, `img2`, `img3`, `img4`, `label1`, `label2`, `label3`, `label4`, `centre`, `pill1`, `pill2`

## `money_reveal.json`
Money / side-hustle reveal: glowing blue headline + boxed word, stat card top-left, three app tiles bracketed into one big logo, green money pile, two tall glowing cards with captions.

Variables: `title_a`, `title_b`, `kicker_a`, `kicker_b`, `stat_label`, `stat_value`, `img1`, `img2`, `focus1`, `focus2`, `cap1`, `cap2`, `emoji1`, `emoji2`, `logo`

## `stick_reveal.json`
Niche reveal on black: distressed white headline, red hand-lettered pill, tool tiles + 'plus', a glowing play button, a white line-art stick figure holding cash among money bags, two stat cards with green up-arrows.

Variables: `w1`, `w2`, `w3`, `pill`, `stat1_label`, `stat1_value`, `stat2_label`, `stat2_value`, `tool1`, `tool2_glyph`

## `three_cards.json`
Two-colour headline over three tall cards with thin coloured borders; a small label + icon bottom-right of each card. Faceless list / 'made with AI' videos.

Variables: `title_a`, `title_b`, `color_a`, `frame`, `img1`, `img2`, `img3`, `focus1`, `focus2`, `focus3`, `label1`, `label2`, `label3`, `icon`, `no_icons`, `pic_filter`

## `tutorial_device.json`
How-to: the result on a laptop screen, the tool's 3D icon big beside it, a 2-line title top-left (second line in the brand colour), a sticker arrow.

Variables: `line1`, `line2`, `screen`, `bg1`, `bg2`, `tag`

## `versus.json`
A vs B: two colour halves split on a slant, one picture each, a comic VS burst in the middle, labels on each side.

Variables: `left`, `right`, `left_label`, `right_label`, `left_col`, `right_col`, `title`

## Making a new style from a copied ref
Once a copy spec scores 85+ against its ref, replace its words and pictures with `${variables}` (with sensible
defaults in `vars`), add an `about` line, and save it to `SK/styles/<name>.json`. It is then reusable for every
future video. Check it with `doctor.py`, which renders every style.
