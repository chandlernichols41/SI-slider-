# SI-slider- (image-slider study)

Image-slider version of the adjective/image paradigm. The participant sees one
adjective and one picture, and drags a slider that transforms the picture
(ball size, building height, volume bars) until it fits the word. The response
is the position on the scale. Built in jsPsych 7, the same stack as
`survey-images`: GitHub Pages hosting, DataPipe to OSF, and a SONA credit redirect.

## Files

| File | What it is |
|---|---|
| `study.html` | The participant study (the link SONA sends people to) |
| `index.html` | Researcher preview: scrub every scale and see where the normed N / W / S images fall |
| `config.js` | **The only file you edit to deploy**: DataPipe ID, SONA credit URL, words, versions, slider options |
| `experiment.js` | Timeline: consent, ID, screener, instructions, practice, trials, save, SONA redirect |
| `plugin-image-slider.js` | Custom jsPsych plugin for the slider trial |
| `scenes.js` | Generated list of frames and anchor positions (don't hand-edit) |
| `stimuli/<scene>/f###.jpg` | Frame sequences (480x720), low end to high end |
| `build/build_frames.py` | Rebuilds the frames from the `adjnorm-finished-images` PNGs |
| `build/make_scenes_js.py` | Rewrites `scenes.js` from the `meta.json` files |

## Scenes (13 pairs, 12 pictures)

| Scene | Words | Frames | What changes | Normed images (frame N / W / S) | How it's built |
|---|---|---|---|---|---|
| volume | loud, deafening / quiet, inaudible | 11 | 0 to 10 lit bars, one car display | loud 5/7/10; quiet 5/2/0 | redrawn bars |
| baseball | small, tiny | 41 | ball size in a hand | 40/10/3 | ball rescaled |
| basketball | big, enormous | 41 | ball size by a door | 4/10/38 | ball rescaled |
| building | large, gigantic | 66 | 5 to 70 floors | 5/13/48 | floors restacked, camera pulls back |
| thermometer | cool, cold | 46 | liquid level | 23/12/6 | column redrawn |
| pole | askew, bent | 35 | 0 to 85 degrees of tilt | 0/4/31 | pole rotated, camera pulls back |
| mug | warm, hot | 31 | amount of steam | 0/8/30 | blend of aligned photos |
| pan | hot, scalding | 31 | flame and steam | 0/6/30 | blend of aligned photos |
| bulb | bright, blinding | 31 | glow (centre first, rays last) | 0/6/30 | blend of aligned photos |
| glass | transparent, crystal-clear | 31 | frosted to clear | 0/16/30 | blend of aligned photos |
| river | dirty, filthy | 31 | water colour, then trash pieces | 0/15/30 | stepwise from weak + strong photos |
| carpet | damp, wet | 31 | damp patch, then wet area and puddle | 0/12/30 | stepwise from weak + strong photos |

How each kind is built:

- **Redrawn / rescaled / rotated** scenes start from one source image, so nothing
  ghosts. The frame values are physical (bars, floors, degrees, column height,
  ball diameter), so distances between anchors are meaningful.
- **Blends** (mug, pan, bulb, glass) only work because steam, glow and frosting are
  see-through and the three photos line up to within a pixel or two (the bulb's
  strong image was shifted 32 px to match). The weak image is placed along the
  path in proportion to how different it is from each neighbour, so the anchors
  are positions on the blend, not physical units.
- **River and carpet**: the neutral photo is a different scene, so the low end is a
  clean version made from the weak photo (water recoloured toward the neutral's
  clear water; carpet stain patched with neutral carpet). Their "neutral" anchor
  is that clean frame. The weak and strong photos are 341x512 originals, a little
  soft on screen. The dry carpet frame still shows a faint ring where the stain was
  patched.

Pairs that can't be dialed: obligatory/encouraged, poor/impoverished, faces and
emotions, quality words (good/excellent, pretty/gorgeous, tasty/delicious),
illness, and judgment words. Body size (thin/skinny, fat/obese) has one dimension
but morphs look wrong and are sensitive. Three more have one dimension but the
images don't support it yet: **scarce/gone** (fruit bowl: the full bowl can't be
taken apart fruit by fruit), **rainy/pouring** (the dry photo is a different scene,
and there's no light-rain version of the rainy one), and **wet/soaked** (paper pile:
the glass, water and paper all change at once). New images made as a series
(the same shot with one thing changed) would let these in.

## Design choices (all in `config.js`)

- **One word per scene per participant.** Nobody rates two words on the same picture,
  so there is no within-person contrast set. Each participant gets 12 trials. There
  are 4 versions, each with 6 weak + 6 strong words; every word appears in two
  versions (the four volume words in one each). Assignment uses the DataPipe
  balanced counter, as in the forced-choice study.
- **Loading.** Only the first trial's frames are preloaded; the rest (about 18 MB for
  all 12 scenes) load in the background during consent and practice.
- **Start on the neutral image** (`START_POSITION: "neutral"`). Each trial opens on
  that scene's neutral picture (a regular baseball, a normal basketball, the 10-floor
  building, 5 volume bars). Continue stays disabled until the slider is moved, and
  clicks faster than `MIN_TRIAL_MS` are blocked. `"random"` is still available.
- **Direction counterbalancing** (`COUNTERBALANCE_DIRECTION`). Half the participants
  get the high end on the left. `response_t` is always coded 0 = low end, 1 = high end.
- **Practice** uses a balloon that changes colour ("green"), so participants learn the
  slider without being primed on size or strength comparisons.
- Optional: `HIDE_THUMB_UNTIL_CLICK`, `SHOW_END_LABELS`, and a `sentence` frame per
  word (e.g. `"The music is %w."`).

## Data (one row per trial, `screen == "trial"`)

`word, word_key, pair, strength, scene, response_t, response_frame, response_value,
response_unit, start_frame, start_value, anchor_neutral_frame, anchor_weak_frame,
anchor_strong_frame, diff_from_neutral, diff_from_weak, diff_from_strong, rt,
first_move_rt, n_changes, path, flipped`, plus participant/session columns.
`path` is the sequence of frames visited. The `diff_from_*` columns give the
distance in frames from each normed image (+ = toward the high end). The
prediction is that weak words land nearer W, and strong words nearer S or beyond.
`word_key` is the id (e.g. `hot_mug` vs `hot_pan`); `word` is what was shown.

## Deploy

1. Hosted at `chandlernichols41/SI-slider-`, served by GitHub Pages from the `gh-pages` branch. After pushing changes to `main`, also push them to `gh-pages` (`git push origin main:gh-pages`) so the live site updates.
2. At pipe.jspsych.org, make a new experiment (OSF component), enable data + conditions,
   set conditions = 4, and paste the ID into `CONFIG.DATAPIPE_EXPERIMENT_ID`.
3. In SONA, make it an online external study with URL
   `https://chandlernichols41.github.io/SI-slider-/study.html?id=%SURVEY_CODE%`
   and paste the client-side completion URL into `CONFIG.SONA.CREDIT_URL`, with
   `[SURVEY_CODE]` in place of the code.
4. Pilot: `study.html#all` runs all 26 words; `study.html?assign=2` forces version 2;
   `?flip=0/1` fixes the slider direction. Without a DataPipe ID (or with `DEBUG: true`),
   the data is shown at the end instead of being sent to OSF.

Testing locally: run `py -m http.server` in this folder and open
`http://localhost:8000/`.

## Adding a scene

Any frame sequence works: drop `stimuli/<name>/f000.jpg …` plus a `meta.json`
(`values`, `unit`, `anchors`, `label_low`, `label_high`, `n_frames`), run
`python build/make_scenes_js.py`, and add the words to `CONFIG.WORDS` and `VERSIONS`.
