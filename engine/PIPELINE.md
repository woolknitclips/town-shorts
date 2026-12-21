# Town Shorts — how each episode is made

Series format: "In this town, every(body/pet/…) ___. Except mine/me." A wacky but logical story with a twist ending,
told fast (a cut about every 1–1.5 s), about 20–30 s long, vertical 1080x1920, 30 fps.
Style: ROBLOX-STYLE, RENDERED IN BLENDER (the user's choice, Dec 15 2026: "almost replicate the reference videos design
wise ... make the characters from roblox ... use blender for the animals"). The reference is a Roblox story short, so
everything should look like a Roblox game captured in-engine:
- People: original characters in the classic blocky-avatar style (`rbxcast.person`): rounded smooth-plastic parts
  (torso 2x2x1, arms and legs 1x2x1 studs), a rounded head with a simple painted face (two black oval eyes with a
  highlight, a curved line mouth, brows that carry the mood; open mouth when talking), chunky smooth hair and hats as
  accessories, bright plastic colours. No real Roblox assets, logos, the Roblox name on screen, or known Roblox characters.
- Animals: smooth subdivision meshes modelled in Blender (`rbxcast.quad/dog/cat/pig/cow/bunny/raccoon/bird/duck`),
  cute "pet game" proportions, animated head/ears/legs/tail/mouth/blinks.
- Look: Blender Workbench render (`bscene.py`): clean plastic shading, soft sun shadows, cavity edges, bright Roblox
  palette (grass lifted to bright green), a deep-blue cartoon sky with puffy clouds, slight bloom.
- Town: the same floating-island suburb (`blocks.suburb()` etc.) drawn through the Blender backend.
`bscene.render_scene` replaces the old raymarcher; `import bscene, rbxcast` BEFORE `from blocks import *` (rbxcast swaps
the cast functions in voxcast/blocks/r15 so crowd(), noob(), dog()... all draw in the new style). Never switch back to
the voxel/pixel look or the old renderer.
LIP-SYNC (user request): talking characters' mouths follow the real narration voice. In shot builders use `speak(t)`
(from the template's `lipsync()` + `shot_off()`) as `talk=` for whoever is talking in that shot; never `tk(t)` flapping
for speech (tk is only for laughing).
NOBODY STIFF (user request): `voxcast.T` drives idle motion — breathing, swaying, weight shifts, head turns and tilts,
blinking, talking gestures and nods, walking bounce, animals looking around. The template sets `vc.T` at the top of every
frame builder; keep that line. Still give people real actions on top (point, wave, cheer, jump, react to the beat). Setting:
a floating-island block town (see the reference look under LOTS OF LIFE), busy suburb (cars, benches, kids jumping, balloons, birds, crowds with pets), word-by-word captions,
white chat bubbles for talking characters. Original characters only — never characters from shows or games.

## STORYTELLING + DESIGN (user's reference: a Roblox story short with a "rule of the world" premise)
Use the reference's STRUCTURE and LOOK only — never copy its story, characters, lines or premise.
Story structure (aim 40–58 s, 15–20 short lines — the old-man voice is slower; still fast cuts every ~1.5–2 s;
STORY DEPTH below comes first — this structure is only the default skeleton):
1. HOOK RULE (line 1): "In this town, every time ___, ___." A simple rule with clear stakes (money, points, superpowers,
   weather, a reward). The rule must be easy to picture in one shot.
2. HOW IT PLAYS OUT: 2–3 quick shots showing the rule working and who wins/loses because of it.
3. CONTRAST: two characters on opposite sides of the rule — one thriving (rich, famous, lucky), one struggling
   (kind but losing out: broken car held with tape, counting coins, empty lunch tray).
4. THE "ME"/PROTAGONIST NOTICES something small and specific (a sad moment the others miss).
5. A CLEVER, KIND PLAN that uses the rule itself (e.g. getting the whole town to secretly help), shown in 3–5 beats:
   a phone/text moment, people agreeing, the plan happening.
6. PAYOFF: the plan works and the struggling character gets one sincere beat (surprise -> happy), but the LAST line is
   always a joke (a twist, a callback or a dry button), never a moral or "and everyone was happy".

## STORY DEPTH (user request, Dec 16 2026: "i want the future videos to be more polished and the stories to have some
depth to them") — read this BEFORE writing a single line
Funny, fast and short is not enough any more: each episode needs a story a viewer would retell. Before writing LINES,
write a STORY SPINE as a comment at the top of epN.py and check the script against it:
- HERO: one specific want ("win back his old crossing", "be invited once") and one specific flaw, fear or habit that is
  in their way (stubborn, too proud to ask, lies to look cool, scared of the dark). "Kind but poor" is not a flaw.
- STAKES: what the hero personally loses if nothing changes — concrete and small is fine (a friendship, a spot on the
  team, a grandparent's tradition), not "the town is doomed".
- THE TURN (around line 8–11): the obvious plan fails, backfires or a reveal reframes everything (the rule bites back,
  the rival had a reason, the "monster" was lonely, the hero was wrong). No story that goes plan -> it works.
- THE CHOICE: the hero makes a decision that COSTS them something (gives up their advantage, admits a mistake, risks
  looking silly, shares the prize). The payoff comes from that choice — not from luck, and not only from a crowd.
- CHANGE: someone (ideally the hero) is visibly different by the end; show it in the last shots, don't say it.
- PLANT & PAYOFF: plant two specific details in the first third (an object, a habit, a line) and pay both off later.
  The final line should usually call one of them back.
- RIVALS AND SIDE CHARACTERS have a point of view: they want something too. No pure villains, no characters who
  exist only to be laughed at.
- THEME in one sentence, never said aloud ("being remembered beats being famous").
- LET THE PEAK BREATHE: give the emotional or dramatic peak one held, line-free beat (`PAUSE = {line: 0.8-1.2}` in the
  template) with the music swelling, before the button. Jokes never undercut the peak line itself; the button comes after.
- Still funny: at least 5 laugh lines, deadpan old-man narrator, the slang rules below.
- VARY THE SHAPE: the "smug winner vs kind struggler + the town secretly helps" shape was used in 003, 004, 005, 008
  and 012 — do not use it again until it has been absent for 6 episodes. Shapes to explore: a mystery with clues, a
  misunderstanding, a hero who is wrong and has to apologise, rivals who become a team, a sacrifice, a secret kept or
  revealed, a two-hander between unlikely partners, a promise that is hard to keep, a story told from the "villain's" side.
- Log it: the log row's premise ends with the turn and the choice, so later episodes can avoid repeating them.

## POLISH (same request) — the quality bar before anything is published
- STILLS: `python3 epN.py stills 270` now writes `sheet.jpg` (mid-shot) AND `sheet_ends.jpg` (first and last frame of
  every shot) and prints `CAMERA WARN` lines for cameras underground, at the island rim or on top of their target.
  Look at both sheets and fix every warning — a pushing camera that starts inside a cliff rock looks fine mid-shot.
- FRAMING: the template's shot cameras frame tight; most outdoor shots need the camera 1.3–1.6x further back (see the
  `DIST` multiplier wrapper in `ep16.py`'s `build_shot`). No heads, hands or props cut by the frame edge, no camera
  pushed through scenery, nothing in the foreground covering a face, faces turned toward the camera on their line.
- LIGHT: no blown-out glows (emissive halos covering more than about a quarter of the frame); night scenes still
  readable. Keep each character's outfit and signature colour identical in every shot; keep time of day and screen
  direction consistent inside a scene.
- PERFORMANCE: every line has a matching action — the talking character lip-syncs (`speak(t)`), poses change with the
  beat, reaction shots are real reactions (shock -> smile), and the emotional beat gets a slow push-in.
- AUDIO: the template now ducks the music under the narration and lets it swell in pauses (`duck()`); keep SFX small.
- FINAL REVIEW (do not skip): after `postN.py`, pull one frame per second of the finished mp4 into a contact sheet and
  look at every frame. If any shot is broken (blocked camera, cut-off face, empty frame, glitch), fix it, delete that
  `shotNN.mp4` and run `render` again (only missing shots re-render), then rerun `postN.py` — before publishing.

## STORY MOODS — every episode must feel different (user request, Dec 15 2026: "make sure the stories are
interesting and differ heavily from one another, create scary, exciting, warming and funny scenarios")
Each episode has ONE main mood. Pick a mood that is DIFFERENT from the previous episode's, and make sure the last
4 episodes in `episodes/log.md` cover all four moods (each log row starts its premise with the mood in brackets,
e.g. "[spooky] In this town ..."). Also vary the story SHAPE: never reuse the last episode's structure, main
location, type of hero or type of ending. Every mood still keeps the rule hook ("In this town, every time ___, ___."),
the old-man narrator, a few dry jokes and a last line that lands (a twist, a callback or a dry button).
- SPOOKY (scary, but fine for kids and teens — think campfire story / "Goosebumps", never horror): a rule with an eerie
  side (shadows that wander off at midnight, a fog that hides whatever you forget, a house that rearranges itself).
  Build suspense: night tint, fog, flickering lamps, empty streets, something glimpsed in the background, slow push-ins,
  worried faces, whispered chat bubbles ("did you hear that?"). Stakes are mystery and nerves, not harm. The scare
  resolves into a reveal or twist (the "monster" is lonely, lost, or was the narrator's cat). NEVER: gore, blood,
  death, injury, kidnapping, weapons, demons/occult, jump-scare noise blasts, or anything traumatising.
  Music: the template beat in a minor key, slower and sparser (drop the claps, keep a low 808 pulse).
- EXCITING (action / adventure): a race against the clock, a chase, a rescue, a big competition, a storm rolling in,
  a runaway parade float. The rule creates the danger AND the way out. Fast cuts (~1–1.3 s), swooping cameras, a
  countdown sticker ("00:10"), crowds cheering, a near-miss, a last-second win. No real violence or crime.
  Music: the beat at full energy, busier hats.
- WARMING (heartfelt): someone small or overlooked, a kind plan, one genuinely touching beat (a reunion, a thank-you,
  a lost pet found, a grandparent's wish). Earn it with specific details, keep the narrator dry so it never gets
  sappy, and still end on a gentle joke. Music: softer (fewer drums, warm keys), swelling gently at the payoff.
- FUNNY (pure comedy): maximum absurd escalation, rivalries, bureaucracy, loopholes and a big twist. Laugh density as in
  COMEDY WRITING. Music: the normal beat.
The structure under STORYTELLING + DESIGN (smug winner vs. kind struggler, clever plan) is the WARMING/FUNNY default;
SPOOKY and EXCITING episodes may use other shapes (a mystery that gets solved, a countdown, a quest, a chase, an
underdog competition) as long as the rule drives the plot. "NOT DARK" in COMEDY WRITING still applies, except that
SPOOKY episodes may use the kid-safe eerie atmosphere described above.

## BIG, VARIED PREMISES (user request, Dec 15 2026: "very broad and vast ideas for the situations in the towns")
Every episode needs a premise that feels HUGE and different from the last ones:
- Pick the rule from a DIFFERENT category than the last 3 episodes in `episodes/log.md`. Categories (the examples are
  only seeds; never reuse one verbatim): physics and gravity (gravity flips at noon), weather (it rains whatever the
  town is thinking about), time (every lie adds a minute to your day), money and currency (you pay in naps, compliments,
  aura), bodies and abilities (your shadow does your chores), animals (pets run for mayor), food (food tastes like your
  mood), tech and the internet (Wi-Fi depends on how polite you are), sports and rankings (everything is a ranked
  match), nature and geography (the town sits on a giant sleeping turtle), government and laws (laws are decided by
  rock-paper-scissors), school and work, kid-friendly magic (on Tuesdays every door opens somewhere random), scale
  (everything doubles in size when someone sneezes), sky and space (the moon visits on weekends), sound and music (on
  Fridays you may only speak in rhyme), holidays and seasons (a goat picks today's holiday).
- THINK BIG: the rule changes how the WHOLE town works. Show its ripple effects in a quick montage before the main story
  (traffic, jobs, school, the mayor, the economy, the pets), with specific, funny details.
- Build the locations the premise needs (stadium, town hall, school gym, beach boardwalk, snowy hill, market square,
  rooftop, farm, museum...) and travel between them with `zoom_in` over the floating island; don't stay on one street.
- It still has to be logical: the struggling character's problem and the clever plan both come from the rule.

## COMEDY WRITING (user request, Dec 2026: "actually funny, not dark humor, not super childish")
Write it like a sharp sitcom cold open or a deadpan YouTube narrator, for teens and adults who like cartoons.
- THE ENGINE: the rule is absurd, but everyone treats it as completely normal and boring. The jokes come from taking the rule
  seriously and following its logical consequences (bureaucracy, side effects, people exploiting loopholes, petty rivalries).
- LAUGH DENSITY: at least one real joke every 2–3 lines, and at least 6 laugh lines in a 14–19 line script. Before voicing,
  mark each line as SETUP or JOKE; if a stretch of 3 lines has no joke, rewrite it.
- TOOLS (use several per script):
  * Specific details instead of generic ones ("a pigeon with a press pass", not "a bird").
  * Rule of three where the third item breaks the pattern.
  * Deadpan understatement and dry narrator asides ("This was not legal." / "He had not been invited.").
  * Grand stakes, petty outcome (and the reverse).
  * Self-serious characters: the winner is smug and slightly ridiculous; officials treat nonsense with total seriousness.
  * A setup in the first third that gets a callback in the last line.
  * Put the punch word LAST in the line, so the caption lands on it; short lines (mostly under 12 words).
- NOT CHILDISH: no baby words (silly, yummy, super-duper, oopsie), no "yay!", no exclamation-mark spam, no explaining the joke
  after it lands, no toilet humor, no cartoonish names (Mr. Silly). Characters talk like real people. The narrator is
  smart and a little dry, not a kids' show host. Bubbles and stickers follow the same tone ("noted.", "not again", "x7").
- NOT DARK: no death, injury, illness, crime, cruelty, bullying, gross content or real horror (kid-safe eerie suspense is
  allowed in SPOOKY episodes, see STORY MOODS), and no punching down. The butt of the
  joke is the rule, the bureaucracy or the overconfident character, and the teasing stays light.
- EXAMPLES (tone only — never reuse these lines or premises):
  childish: "Everyone was super happy and Peanut got a yummy treat!"  ->  funny: "Peanut now has a badge, a salary and a lawyer."
  childish: "The mayor was very very sad!"  ->  funny: "The mayor called an emergency meeting. About a hat."
  flat: "Cats run the bank."  ->  funny: "Cats run the bank. Loans are approved if you knock something off the desk."
- The HOOK title and the video's title/description use the same dry tone (e.g. "the mayor's dog has more medals than the army").
Narration: first person or close third person, plain conversational words, past tense after the hook.

Design (on top of the LOTS OF LIFE rules):
- Mostly CLOSE-UPS and medium shots: faces fill a third to half of the frame; over-the-shoulder shots; low angles for
  the "winner", high angles for the sad moment. Fewer wide shots (use them for establishing the place).
- Real-feeling LOCATIONS built for each story (classroom with desks/whiteboard, hallway with lockers, cafeteria,
  parking lot, shop counter, bedroom at night) — not only the suburb street. Signs on walls with the place's name.
- PROPS in hands that tell the story: phones (with a glowing screen), money, sandwiches/trays, coins, cake, trophies.
- Expressive faces that change with the beat: eyes closed/sleeping, worried brows, big smile, crying, shock.
- MOTION-GRAPHIC STICKERS popping over the action at key moments (big bold colored text like "+$100", "ZZZ", "!!",
  "$$$", hearts, sparkles) — scale-pop in, wobble, fade out. 3–6 per episode.
- Captions: the current word-by-word captions in the middle of the frame (white, bold, black outline).
- Music: an ORIGINAL hip-hop / trap-style beat (user request Dec 15 2026: "make the music more hip"): the template's
  `music()` — kick, clap, swung hi-hats with trap rolls, gliding 808, electric-piano chords, a plucky hook that gets busier
  after the payoff. Keep it under the narration (music RMS about 8 dB below the voice). No copyrighted songs or samples.
- SOUND EFFECTS (user request, Dec 2026 — repeated twice, take it seriously): only small, soft effects — pops, soft boings,
  light dings/blips, crickets. NEVER: booms, stings, rimshots, loud cheers, crowd-noise beds, whooshes on cuts, snores or any
  other noise bursts. Music swell at the payoff stays gentle (x1.25). Build the SFX on their own track and cap its peak at
  30% of the loudest narration peak, as `post6.py`'s `audio()` does — copy that function and only change the event times.

## GEN Z / BRAIN-ROT ENERGY (user request, Dec 15 2026: "more approachable by gen z trends, such as brain rot or
popular trends from the past months")
On top of COMEDY WRITING (still dry, still funny, still not childish or dark):
- Before writing, run ONE quick web search for this month's TikTok / Gen Z trends and slang and pick 1–2 that fit the
  premise. Use slang the way a narrator who is very online would: naturally, not every line.
- Good fits (Dec 2026): aura / +1000 aura / aura farming, "locked in", "chat" (narrator talks to chat), W / L, NPC,
  side quest, main character, delulu, "it's giving", "huss" focus energy, "odd-shaped and thriving", "a random day in".
  Use the rule itself as a stat the town tracks (aura points, W/L counts, a leaderboard).
- The narrator is an OLD MAN (see Voice): a grandpa who has fully learned the slang and uses it with total, deadpan
  confidence ("Ollie had zero aura. I checked."), with the odd old-timer aside ("back in my day, we waved for free").
- Brain-rot texture: absurd escalation delivered deadpan, meme-sticker punctuation ("+1000 AURA", "L", "W",
  "LOCKED IN", "NPC"), quick reaction cut-ins (a character's shocked close-up), an occasional "chat, ..." aside.
  Optionally one ORIGINAL absurd creature (e.g. an animal with one ridiculous trait) built in Blender.
- Never: copyrighted meme characters (Skibidi Toilet, the named "Italian brainrot" characters, game/show characters),
  real people or streamers, real song audio, brands, or slang that is sexual, drug-related, body-shaming or mean.
- The HOOK title, YouTube title and TikTok caption use the same voice (e.g. "this town runs on AURA").

## STREET LAYOUT (blocks.py constants — use them, never old hard-coded z values)
- `FRONT_Z = -1.9`: front sidewalk (camera side) — main characters stand here at y = 0.12.
- Road from z -1.38 to 3.38 with a planted median at `ROAD_C = 1.0`; cars/buses drive in `LANES = (-0.3, 2.3)`.
- `BACK_Z = 4.25`: back sidewalk (crowds, benches, mailboxes); `YARD_Z` = front yards (kids, balloons); houses at z ~8.6.
- A storefront or job board belongs on the FRONT sidewalk edge (z ≈ -1.6, facing the camera) or behind the back sidewalk
  (z ≥ 4.7); never in the road. Stages / town-hall scenes use `suburb(sc, t, seed, plaza=True)` (paved square for |x| < 4.5).

## LOTS OF LIFE (the user's top request — check every shot against this)
- Every outdoor shot uses `suburb_l(...)` / `town_life(...)` AND a `crowd(...)`: cars driving by, people walking with dogs
  and cats on both sidewalks, kids jumping, people on benches, balloons, birds, flowers, mailboxes, lamps.
- Nobody stands still: walkers swing arms and legs, bystanders wave, cheer, jump, point or turn to look (`look=`),
  pets wag and talk. Background characters react to the story beat (shock faces on a twist, cheering on the payoff).
- 2–4 chat bubbles per episode, including from background townspeople ("did you see that?!", "no way", "lol").
- Fill the frame front-to-back: something in the foreground, the main characters mid-ground, busy street behind.
  Never let a crowd member block the main character's face.
- SPACE PEOPLE APART (user request): characters must never touch, overlap or clip into each other. `crowd()` gives everyone
  their own slot at least `gap` (1.5) apart and moves each sidewalk at one speed; keep that. Place main/side characters at
  least 1.4 apart in x (more when arms are raised), use `avoid=(x, half_width, z_max)` to keep the crowd clear of them,
  and in circles/huddles use a radius big enough that neighbors don't touch. Check this on the stills sheet.
- FAR-AWAY TOWN SHOTS (user request): the town is a floating island (`island()` in blocks.py: flat dark-green grass,
  light grey roads and paths, small brightly painted houses with white roofs, round dark trees, brown blocky cliffs around
  the rim). Open every episode with a far-away shot of the whole island that zooms down onto the main character(s) of the
  story: use `zoom_in(t, dur, end_cam, end_target)` for shot (0, 0) and give it 1.5–2.5 s (split line 0 late or not at all).
  Use another `zoom_in` whenever the story moves to a new place (e.g. arriving at the party). End the zoom framed on the
  story's main character, not on an empty street.
- Camera never sits still: push-ins, small handheld shake, and at least two shots with a moving or swooping camera.
- Indoor or stage scenes get an audience with mixed reactions, plus confetti or props on big moments.

## Files
- `bscene.py` — THE RENDERER (Blender Workbench via `pip install --break-system-packages bpy`; the cp313 wheel works
  headless on CPU, ~2–4 s per 576x1024 frame). Same contract as the old `render_scene`.
- `rbxcast.py` — THE CAST (Roblox-style people + Blender-modelled animals; see Style above).
- `block.c` — the old raymarcher (no longer used for episodes; `ep7.py` and older need it).
- `yarn3d.py` — Scene builder + `render_scene()` (set `yarn3d.RENDERER='block'`, `yarn3d.BLOOM=True`).
- `voxcast.py` — THE CAST. `person()` (hair styles messy/swoop/long/bun/buzz/spiky/curly; hats cap/beanie/tophat/chef/mail;
  props phone/coin/sandwich/mic/balloon; moods smile/sad/shock/smug/angry), ready-made townspeople in `CAST` (narrator, mia,
  granny, mailman, chef, mayor, teacher, skater, kid — use as `person(sc, pos, s, yaw, **CAST['mia'], mood=..., talk=...)`),
  animals `dog cat bunny bird duck pig cow goldfish fishbowl` (all take talk/look/t). Give each episode at least one animal
  (a pigeon flock, a dog on a leash, ducks at a pond, a cow at a farm stand...). New blocks: `Scene.vox(center, size, col,
  pattern, accent)` / `Scene.vchain(...)` in yarn3d.py — use them for new voxel props so everything matches.
- `sheet.py` — model sheets of the cast (`python3 sheet.py OUTDIR`).
- `r15.py` — `avatar()` (now draws the voxel person), `town_life()` (cars, benches, kids, balloons, birds, flowers, lamps, mailboxes).
- `blocks.py` — `suburb()`, `stage()`, `spotlight()`, pets: `cat()`, `dog()`, `fishbowl()`, `rock()`, `mic()`.
- `knit.py` — audio helpers (`load_wav`, `write_wav`, `boing`, `pluck`, `finish`).
- `rbxcast.py` fixes (Dec 21 2026): raised arms now swing OUTWARD (they used to cross in front of the body and face), sad
  and angry brows are no longer swapped, shirt stripes no longer flicker, new poses `knock` (driven by `rbxcast.KNOCK`) and
  `hug`. Leave room at the sides for wide arms; for a prop held out to the side aim the camera between the face and the prop.
- `ep27.py` (episode 023) — reference for doors (`door()` with a `view()` diorama behind it), many small indoor sets, pause-aware
  word timing (`word_times`), splits by seconds from the line's end (negative numbers in SPLIT), and two-process rendering:
  `HALF=0 python3 epN.py render & HALF=1 python3 epN.py render &`, then a plain `render` to assemble the video.
- `ep8.py` — the TEMPLATE for new episodes. ALWAYS copy `ep8.py` (and `post8.py`), never a later episode file:
  `ep9.py`/`post9.py` (episode 005) were built from the older template (af_heart voice, older cast and music) and are
  kept only as references for their props (bus, bus interior, mall, museum, diner, big phone, battery sticker).
  `ep8.py` (Roblox style via bscene + rbxcast; holds a 6-line DEMO of the
  "Wave for Ollie" story in the Gen Z voice — never reuse its premise or lines). Copy it, replace LINES, SPLIT, cast
  dicts, shot builders and STICKERS. Its helpers (bakery, bedroom, truck, scooter, mirror, wave_crowd, aura_pop,
  house_lights, night TINT, window_frame...) can be reused. `python3 ep8.py stills 270` makes a contact sheet;
  `python3 ep8.py render` renders (EGL warnings in the log are harmless). `ep6.py`/`ep7.py` are older-style references.
  `ep16.py` (episode 012) is a reference for night lighting with glowing props (Glow/LIGHT tints, `glow()` halos,
  `draw_fx`), the `DIST` camera multiplier, a house-and-yard set, hallway/kitchen/bedroom sets and the warming music.
  Copy helpers from it, but still start from `ep8.py`.
- `post8.py` (copy of `post6.py`'s quiet-SFX audio) — engagement pass (hook title, zoom punches, shake, flash, small quiet SFX). Copy it for each episode and
  update its events and HOOK (never boom/sting/loud cheer).

## Voice
OLD-MAN NARRATOR (user request, Dec 15 2026): Kokoro voice "am_santa", speed 1.1, pitched down 1 semitone, with a slight
age tremble (vibrato + gentle compression) — the defaults in `engine/voice.py`, all done by
`engine/voice.py` in the cloud workspace (no computer or VoiceStudio needed):
`pip install --break-system-packages kokoro-onnx soundfile` then
`python3 engine/voice.py EPDIR/vo2 "line 1" "line 2" ...` → EPDIR/vo2/p0.wav, p1.wav, ...
The model (~350 MB) downloads from GitHub releases on first use into `models/` (git-ignored; do not commit it).
Measure each line with a low threshold (0.004) so shot lengths fit the whole line.
YEARS (user request): `voice.py` rewrites years for the voice only, the way people say them ("1987" -> "nineteen
eighty-seven", "2007" -> "two thousand seven", "2026" -> "twenty twenty-six", "the 90s" -> "the nineties"); captions keep
the digits. Write years as plain digits in LINES. Write other numbers from 1000 to 2199 with a comma ("1,500 coins") or
in words so they are not read as years.
VoiceStudio is no longer used.

## Steps per episode
0. Setup: `pip install --break-system-packages bpy cairocffi opencv-python-headless numpy kokoro-onnx soundfile`.
1. Write a NEW random story (never reuse a premise; check `episodes/log.md`), 14–19 short lines, following STORY MOODS
   (a different mood from the last episode), BIG, VARIED PREMISES, COMEDY WRITING
   and GEN Z / BRAIN-ROT ENERGY (one quick trend search first). Do the SETUP/JOKE check before generating the voice.
2. Generate the voice lines with `engine/voice.py` into `EPDIR/vo2/p{i}.wav`.
3. Copy `ep8.py` to a new episode file; rewrite LINES, SPLIT, shots, BUBBLES; check a stills sheet and fix framing.
4. Render (`python3 epN.py render`, Blender, ~60–90 min for 50 s), then your copy of `post8.py` (update its events).
5. Save to `episodes/NNN Title.mp4`, append to `episodes/log.md`.
6. Publish: put the mp4 at a public URL (GitHub repo), then Windsor.ai:
   - YouTube via the Blotato MCP connector (Windsor's YouTube upload hit a daily limit — do not use Windsor):
     `blotato_create_post` with accountId "62704", platform "youtube", mediaUrls [the Blotato-hosted URL from
     blotato_upload_media], title (≤100 chars, ends with ` #shorts`), text = the description below,
     privacyStatus "public", shouldNotifySubscribers true, isMadeForKids false. Poll blotato_get_post_status until
     published. Call it only ONCE; if interrupted, check blotato_list_posts before retrying so nothing posts twice.
     HASHTAGS (description): put exactly these three FIRST, on the first line, because YouTube shows the first three
     above the title: `#shorts #animation #funny`. Then a 1–2 sentence teaser of the story, then the line
     "New episode every few hours. Subscribe so you don't miss the next weird town!", then a final line with
     `#roblox #robloxanimation #storytime #comedy #cartoon`, ONE or TWO episode-specific topic hashtags
     (e.g. #talkingpets, #petrock, #superheroes — real, commonly searched words about the episode's subject), and `#woolknit`.
     Keep the total at 10–12 hashtags — never more than 15. No spaces inside hashtags; nothing misleading or off-topic.
   - TikTok via the Blotato MCP connector (Windsor's TikTok posting refuses our URLs — do not use it):
     a) `blotato_upload_media` with url = the raw GitHub URL → returns a Blotato-hosted URL.
     b) `blotato_list_accounts` (platform tiktok) and post to EVERY TikTok account listed there (the user wants the same
        video on all their TikTok accounts; currently one account, id 75159 — @leonida.state.news, which is the same account as @woolknitnews under an older username).
     c) `blotato_create_post` for each: platform "tiktok", mediaUrls [Blotato URL], privacyLevel PUBLIC_TO_EVERYONE,
        disabledComments/disabledDuet/disabledStitch false, isBrandedContent false, isYourBrand false, isAiGenerated true.
        Poll `blotato_get_post_status` (≥10 s apart) until published; record the public URL.
     TikTok CAPTION (text): one-line teaser + `#fyp #foryou #foryoupage #viral #funny #animation #roblox #robloxanimation
     #storytime #comedy` + 1–2 episode-specific topic hashtags + `#woolknit` (about 13 hashtags; keep them relevant).
