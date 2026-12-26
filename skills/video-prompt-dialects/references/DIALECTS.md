# Dialects — the per-venue prompt contracts

Global rules bind every dialect; a dialect lifts one only by naming the exception. Sources: ByteDance's
own Seedance 2.5 optimizer spec (`sd25-pe`, the vendor's compiler spec, 92 KB), the ten-model dialect
library (`video-prompting-skill`), the BytePlus 2.0/2.5 guides, fal's 2.5 guide, and our measured runs.

## Global rules

- **G1 — parameters never in the prose**: model name, version, duration, aspect ratio, resolution, frame
  rate, the audio toggle, API field names. Exception: timing that a dialect's schema requires (H3 shot
  timestamps; Seedance cut budgets when the shot document pins beats).
- **G2 — one line by default**; structured layouts only where the schema is structured (H3 fields; the
  Seedance 【】 block; screenplay dialogue on LTX).
- **G3 — for image-to-video the image is the anchor**: write motion, camera, performance, sound and what
  must CHANGE; never re-describe the frame.
- **G4 — the shortest duration that fits the action**; never a model's maximum by default.
- **G5 — observable direction, not adjectives**: subject placement, camera height, light direction, motion
  speed, performance, sound. "cinematic / dynamic / epic" steer nothing.
- **G6 — negatives are targeted**: a specific likely failure, or nothing; on Seedance 2.5 the vendor
  sanctions only subtitles, BGM/audio, logos, watermarks (plus what the shot document asks for) — no
  quality packs, no generic blacklists.
- **A fast move says what stays sharp and where it stops**: the subject sharp, directional blur on the background and the
  motion edges only, and every whip or orbit brakes and re-locks on the subject; a cut is caused by an action (a foot
  lands, a fan covers the lens) rather than stacked as camera words. A practitioner's claim from one take per engine
  (H3, Grok Imagine, Seedance 2.0 — `minimax-h3-agent-skills` practice, 2026-08-24), untested here: a candidate for the
  next action shot's A/B, not a rule yet.
- **A product moves only by its own mechanism or a visible hand**: prompt the before state and the after state, with a cut or an on-screen hand between them, never the move itself — a product that slides, turns or settles with no cause reads as CG (the `3d-product` project, `video-production` CONTEXT-MAP: `skills/3d-product/references/editing.md` § 1; the take's read is `video-take-review` ACCEPTANCE-MATRIX row 5).
- **Point, never describe**: a cited reference gets one narrow job and an exclusion, never adjectives
  (the most expensive lesson: the words beat the picture every time).
- **A genre dialect layers on the model's.** A creator-style / UGC spot swaps the style prefix, the camera clause, the
  light, the motion and the sound words for the phone-native dialect — the device named as the camera, never as a prop;
  positive-spec only; the video-call register — and touches nothing about the addressing, the caps or the tail:
  [PHONE-NATIVE.md](PHONE-NATIVE.md).
- **A held vendor spec is indexed by FEATURE, not only by the rules you came for.** Six consensus rules
  were extracted from the vendor's prompt-optimizer spec; two whole features (the storyboard grid, ordered
  keyframes) sat unread beside them for a week because nobody had a question that named them. On
  adoption, enumerate every feature the spec documents into the dialect table, even those with no use yet.

## Multi-shot, multi-person direction

A clip with more than one cut or more than one person is written for a crew that cannot ask a question and keeps nothing
across a cut that the prompt does not repeat. The rules come from `Emily2040/seedance-2.0` `references/direct-for-the-model.md`:
ten faults in three rendered takes of one banquet scene (Seedance 2.0 on 即梦, 2026-09-26/27), each rule the repair for
one of them. **Untested here** — the first multi-shot dialogue spot measures them on 2.5 — and they sit beside our measured
rule for an audio-driven take (numeric speech windows, `video-gen-cost-gate` § 1), not in place of it.

- **A lock line ends every cut**, in the same words each time: the light source and its colour; each principal's age band,
  hair, wardrobe and distinguishing object; where each stands against a fixed landmark; which way each faces; and which side
  of the room the camera is on. The model forgot all of these between cuts in the first take — a woman delivered her line
  from a doorway she had left two shots earlier. Redundancy is how continuity is bought.
- **One action per cut, by one person; everyone else keeps idle business.** "Hold" and "nothing else moves" render
  mannequins; write the idle instead (the guests keep looking at the door and whisper). Three actions in one block got one.
- **A feeling is a plain word plus one physical anchor** ("embarrassed, the polite smile fades and he swallows"), never an
  idiom (rendered literally: 脸沉下来, "his face darkened", came out as a face turning grey) and never a bare list of muscles (it read as a sulk).
- **A reaction is a reverse angle** from the side of what is reacted to, so the eyes go past the lens toward it; the
  eye-line is written, never inferred from the room.
- **A crossing of the room happens on screen** (its own cut, or the cut's action); a cut from the door straight to her hand
  at the table reads as teleporting. The lock line after the walk states the new place.
- **Prop actions are the hand**: which hand, which grip, the tilt, where the material goes. One continuous motion under
  about two seconds is safe; two grips or a mid-air turn is its own cut.
- **A cut ends inside its own frame**: a close-up cannot end on the puddle by the door; write the move that gets there, or
  the next cut.
- **Delivery is the voice and the eyes** ("quiet but every word clear; her eyes stay on him"), and what the face does after
  the last word — never "flat", which renders a dead face.
- **The load ladder**: seconds per load point S = duration ÷ (beats + load). A beat is a cut (a silent reaction or insert
  counts half); load is 0.5 per camera move inside a cut, 1 per spoken line per 8 words (12 CJK characters), 1 per extra
  actor who acts, 1 per contact that must land, 2 per location change. S ≥ 3 is Safe, 2–3 Stretch, under 2 Ambitious:
  offer a merged version, or two generations that keep every beat. `prompt_lint.py` L37 computes the floor it can read.

## Seedance 2.5 (Higgsfield CLI `seedance_2_5`; Higgsfield API `bytedance/seedance-2.5/*`; fal `bytedance/seedance-2.5/*`; monid `bytedance /v1/video/seedance-2.5`; treg `reapi.video-gen.seedance-2-5.unrestricted` — five routes to one model; which shot goes where, each contract and each measured rate are `video-gen-cost-gate/references/VENUES.md`)

- **Modes**: `t2v` · `omni_reference` (r2v: start image + ≤30 image refs + ≤10 video refs + ≤10 audio, ≤50
  total — on the Higgsfield CLI; fal and the Higgsfield API split i2v and r2v into separate endpoints that
  cannot be mixed) · `video_edit` ·
  `video_extension` (`--extension_mode forward`, the keeper's job id as the video reference).
  On **fal** all three reference modes are the ONE `reference-to-video` endpoint selected by a `task` enum
  (`reference` / `editing` / `extension`); `editing` coerces `aspect_ratio` and `duration` to `auto`,
  `extension` coerces `aspect_ratio`. There is no separate edit or extend path there (VENUES.md § Video).
- **Addressing**: `@Image1 @Video1 @Audio1`, numbered per type in upload order — verify the order before
  citing; emit `@Image1` without a space. The start image is passed on its own flag and referred to as
  "the start frame".
- **Roles**: `@ImageN is used for <subject>'s <appearance, clothing, structure or material>; do not use
  <background, pose, lighting, text, camera angle>`. Never let an image and a video compete for one job.
  One line per subject — never a range ("A and B reference @Image1 and @Image2"). Multi-view refs of one
  subject: give each view a role and state the entity count ("all three images show one person; exactly
  one appears"). Unused uploads: `【Unused Assets】 @Image5 and @Image6 do not participate…`.
- **Layout (complex shot)**: `【Generation Goal】【Reference Asset Roles】【Subjects and Relationships】
  【Event Script】【Maintain Consistency】` + the sound line. The vendor's default event script is STAGES
  with end states (`At the start / Principal event / At the end`); numeric segments only when the author
  wrote them (they are event budgets, whole seconds, contiguous, no overlaps, no "nods three times in one
  second"). The house template uses `Cut N (t–t s)` because the shot document pins beats.
- **State inheritance is the core**: each beat starts from the prior beat's physical result (which hand
  holds what, doors open or closed, counts after transfers, screen direction); cause before reaction;
  occlusion restated ("what reappears"); the hidden interval is never a reset; handoffs state single-object
  ownership ("at the end it is only in her hands"); end deliberately (positions, composition, residual
  motion, hold).
- **Sound markup**: `( )` music · `< >` sound effects · `{ }` dialogue · `【 】` subtitles (ASCII `()`).
  Dialogue: `language + delivery + speaker + {line}` per speaker; "the other characters keep their mouths
  naturally closed"; for no-dialogue shots constrain speech, lips, sound sources and visible text together;
  vertical output produces spurious subtitles — "no subtitles on screen" is a sanctioned negative for every
  9:16 prompt.
- **Supplied-audio polarity**: when `@AudioN` carries the words they must NOT appear in the prompt at all —
  direct the lip-sync to the asset and forbid replacement speech. Text-authored lines are quoted. Written
  dialogue beats reference audio (the audio supplies timbre only) unless the user asks to reuse the words.
- **Edit / extend are phrasing, not flags — and on fal they are BOTH**: the `task` enum tells the gateway which
  mode to bill and which fields to coerce, and the prompt still has to tell the MODEL what to do. Setting the
  flag without the wording below still generates a NEW video. `Video edit: … @Video1 is the sole editing master … Except
  for the objects explicitly modified above, all other visible characters, props and background elements
  in @Video1 remain unchanged` (the scope-closure sentence is mandatory); `Extend @Video1 forward. The first
  frame of the extended segment directly continues from the final frame of @Video1 …` + the single-instance
  sentence ("the same subject remains one continuous object, without duplication or splitting"). Without
  such wording the model generates a NEW video — billed in full, no error. A target aspect/duration that
  differs from the reference video routes to generation with `Please note that this is not video editing.`
- **Keyframes**: `Use @ImageN as the first frame.` / `…as the last frame.` verbatim, standalone, never
  softened to "composition reference"; first and last frames share an aspect ratio.
- **Look plate**: an abstract full-frame field of light and colour cited by every shot in that light —
  `@ImageN is the look: take only its light, palette and contrast; never its content, framing or
  subject`; counts and accents stay in prose (`video-refs-continuity` § look plates). A prompt that also
  restates the plate in prose pays twice for one instruction (L23); dropping the grade prose for a bare
  "Grade exactly to @ImageN" is untested — keep the prose until the removal is measured.
- **Layout-only role (a grey proxy STILL)**: `@ImageN is the layout and camera reference only: take where each person and piece of furniture stands in the frame and how the frame is framed from it; never its grey boxes, black void or materials` — tested 2026-09-10 on Nano Banana Pro (an end still) and on Seedance r2v (frame 0 opened on the new angle; on H3 as `<Picture 3>` under the same sentence it was IGNORED — frame 0 = the picture the prompt calls the whole frame, 09-10, n=1 — so on H3 bake the angle into a real still first and cite that still as `<Picture 1>`); the layout sentence beside it is copied from the proxy's table (`video-refs-continuity` SCENE-PROXY.md § One geometry, three channels).
- **Storyboard grid** (vendor-documented, `sd25-pe`): ONE slot holding a grid of ≤ 15 panels for the whole
  clip, with a verbatim reading-order statement and the vendor's exclusion clause — sketch style, text
  annotations and placeholder characters are NOT content. Draw the figures as deliberate placeholders: at
  twelve panels each figure is ~200 px, exactly the scale at which a bad identity reference is worse than
  none, so identity stays with the character sheets and the grid supplies beats and staging only. Accuracy
  in the storyboard is the failure mode, not the goal. The ordered multi-keyframe form (`@Image1 … @ImageN`
  as staged states) is the high-fidelity counterpart. A board-vs-no-board A/B was generated and never read:
  the grid's beat-adherence gain is unmeasured.
- **Spatial relations anchored to stable objects** ("inside of the counter, facing outward"), never only
  screen-left/right. A clean blocking diagram may fix positions, but arrows, boxes and text in it are NOT
  content — and on our runs 2 of 3 takes rendered such labels into the scene; keep blocking in prose.
- **Camera**: `move + subject + start + direction + arrival`; one move per shot; a term with inconsistent
  meaning (rack focus, dolly zoom, shallow depth) expanded into its observable result. With a scene proxy
  (`video-refs-continuity` SCENE-PROXY.md) the clause is DERIVED from the authored move —
  `scripts/camera_clause.py` gives the move, its magnitude (orbit °, pan °), the lens class and the pace —
  and it is written per CUT: a single-camera sentence beside a reference video that cuts contradicts the video
  it ships with. A grey-box proxy clip in a `@VideoN` slot takes a motion-only role — `@VideoN is the camera and
  blocking reference: take only its camera motion, framing and timing; never its grey geometry, grid, markers or
  materials` — tested 2026-09-10 on Seedance 2.5: the line kept every grey material out; beside a start image
  the camera followed the clip ≈3° of 25°, with refs only ≈55 %, and an object the proxy lacked was removed
  from a take; the clause carries the arrival, the clip rides only complete and never beside a start image
  (L26; `video-refs-continuity` SCENE-PROXY.md § proxy clip). The proxy stays NEUTRAL grey — a box's colour bleeds
  into the render — and a subject under ~10 % of the frame height moving less than half a body height is dropped; an
  impossible pose is corrected, not obeyed (SCENE-PROXY.md § What a proxy cannot pin — another author's measurements).
- **Emotion**: trigger event → immediate observable reaction → the few clearest cues (eyes, brows, mouth,
  breathing, hands) → the target expressed outwardly; a causal reveal shows the trigger BEFORE the reaction
  and keeps both in frame or links them by an eyeline.
- **Wire limits**: 480p / 720p (/1080p on the Higgsfield CLI and on treg — never on the Higgsfield API);
  duration 4–30 s (integer on Higgsfield, or `auto` on fal); prompt ≤ 6000 chars (≈ 2.5–3.2 k worked; > 5 k
  warned; 7840 was trimmed); `ratio` adaptive by default; public https or asset ids on the wire (the
  Higgsfield CLI uploads by UUID); result URLs expire ~24 h.
- **The monid wire shape is NOT the @-flag shape — the DIALECT above is unchanged, the CALL is not.**
  One `content[]` array carries everything: a `{type:"text"}` item holding the whole prompt, then one
  `{type:"image_url", image_url:{url}, role}` per picture with `role` ∈ `first_frame` · `last_frame`
  (only alongside a first frame) · `reference_image` (≤30), plus `video_url` / `audio_url` items (≤10
  each, 2–30 s, ≤30 s total) under `reference_video` / `reference_audio`. **Ordinals are numbered per
  TYPE in ARRAY ORDER, and a first_frame is still an image** — so a start frame occupies `@Image1` and
  every reference shifts by one; `video-gen-cost-gate/scripts/monid_submit.py` prints the resolved map
  before the GO, because a prompt citing the wrong ordinal generates cleanly and bills in full. `ratio`
  is accepted ONLY for t2v and r2v: first/last-frame, video edit and extend inherit their source's
  aspect and REQUIRE `adaptive`. Pictures ride as public https URLs, which monid's own `sfs` store
  issues for $0.00 (`monid_upload.py`) — so nothing here is blocked on "it needs a public URL".
- **The Higgsfield API and treg wire shapes — the DIALECT above is unchanged here too.** The API has five
  dedicated endpoints and no `mode` flag (`hf_api_submit.py`): i2v takes `image_url` [+ `end_image_url`] and
  r2v takes `image_urls` ≤30 + `video_urls` ≤10 + `audio_urls` ≤10, at least one required, so a start image
  never rides beside references there; `video-edit` omits `duration` (the source decides). treg's `reapi`
  row does r2v and i2v in ONE body, with lowercase `@image1` / `@audio1` placeholders in the prompt, and a
  placeholder for media you did not attach is a 400 (references hosted by `treg_host.py`). Caps, prices and
  moderation per venue: `video-gen-cost-gate/references/VENUES.md`.
- **Moderation is on the prompt WORDS**: "penis", "dick", "thrusting" → `nsfw` on the whole batch
  (refunded); a woman looking a man up and down → nsfw on 2/3; a bare-torso waist frame or a headless
  start image → refused unbilled; ALL-CAPS script words trip the refs gate's subject scan. fal additionally
  refuses any photoreal person in a reference (venue-level). Slapstick passes when injury words are avoided
  ("sweeps him clean off his feet and out of the right edge of the frame"; not hit/strike/crush/knocked out).
- **Native audio** (2.5 on Higgsfield): the take's bangs, clangs and knocks ride in it — name them in `< >` and
  keep `generate_audio` on; 2.0-era runs returned silence on no-dialogue shots (per-version flag).
- **From the official 2.0 guide — UNTESTED on 2.5** (BytePlus ModelArk's Seedance 2.0 series guide §§ 9–10, read through
  `SlavaSexton/ComfyUI-Agent-Kit` `shared/seedance/reference.md`). The 2.5 guide claims unasked subtitles, "twins" and
  extension continuity fixed or greatly improved, so each line is a lead to test on 2.5, never a rule:
  - **4–5 references in total**, even where the cap is 50: one or two of the character (a facial close-up plus a full
    body), one scene, one camera-movement video, one audio — the most precise one cited FIRST in the prompt. The full
    allowance makes the model's feature priority ambiguous: style conflicts, blurred identities, drift from intent.
  - **A face that drifts or swaps → a dedicated headshot** (head only, neutral expression, minimal background), cited
    first: "facial features from image 1 (headshot), styling from image 2 (full body)". Never a multi-view or three-view
    sheet — its angles read as different people (`video-refs-continuity` `split_sheet.py` crops one to singles).
  - **"Twins"** → bind each person to their image in every mention ("Zhang San (image 1) throws … toward Li Si (image
    2)") and a tail forbidding identical appearances; the guide says it cannot be eliminated.
  - **Unasked subtitles** → say "subtitle-free", strip text from every reference first (`video-refs-continuity` § 3, the
    text read), and prefer LANDSCAPE, where the guide reports subtitles significantly less often than in portrait — a
    trade against a vertical spot, not a free fix.
  - **An extension seam that jumps or rolls back** → the guide trims 6 frames off the end of the earlier clip and 1 off
    the start of the next at every join, and still prefers ending a segment on a cut. **Not adopted:** `video-edit-edl`
    takes the trim only after a measured test on our own `video_extension` joins (none on disk as of 2026-09-29).

## Seedance 2.0 fast (draft engine; fal; monid `bytedance /v1/video/seedance-2.0-fast` — priced but **NOT adopted**, see `video-gen-cost-gate/references/VENUES.md`)

- Same contract as 2.5 except: `Shot 1:` storyboard line, **never numeric timestamps** ("does not respond
  to timestamps"); slots 9 img / 3 vid / 3 aud (identical to H3, so a refused job recompiles to H3 without
  re-selecting references); duration integer 4–15; no `output_format`; half the price per token;
  `Reference <Subject_N> in <Image_N>` phrasing; multi-view refs not recommended (read as twins); refuses
  real faces; audio cannot be the only input.

## MiniMax H3 (fal `minimax/h3/reference-to-video`, 768P minimum)

- Modes `t2va · i2va · fl2va · l2va · reference`; the schema branches on mode. Base: three fields in
  order, blank-line separated — `integrated_multimodal_description: [Shot 1] …` / `overall_soundscape:` /
  `non_diegetic_music:`. Full-reference: `subject_definitions · summary · retention_analysis ·
  detailed_description · overall_soundscape · non_diegetic_music`.
- **Live-action realism → [`REALISM.md`](REALISM.md) § 3**: the style word first in `[Shot 1]` ("Live-action,
  cinematic, a medium close-up frames …"), the camera as type + amplitude + speed, grain in the video and never in
  its references, negatives that name only artifacts (L40), and a front-end's one scene text in priority order.
- Labels: `<Subject N>` (defined once, its source pictures cited INSIDE the definition — one subject per
  ASSET), `<Picture N>` (a concrete frame), `<Video N>` (camera motion is a Video relationship), `<Audio N>`;
  each label exactly one definition, one `retention_analysis` entry (`fully_preserved · partially_preserved
  · attribute_transfer · weak_reference`), at least one use. A look plate is `attribute_transfer`, never
  a subject — the expander classifies it so unprompted; by hand it took three attempts.
- **Describe an identity by BIOMETRIC traits, never by beauty adjectives.** A `<Subject N>` definition built
  from generic attractiveness language — "attractive Caucasian young woman", "soft oval face", "straight
  slender nose", "flawless skin" — is reported to activate the model's generalised beauty prior and OVERWRITE
  the face its own reference carries, so the take drifts toward a generic pretty face while the citation looks
  correct. Write what a passport would record instead: the actual nose shape, the jaw, the eye colour and
  spacing, the hairline, asymmetries, marks, age in the face. The reference supplies the likeness; the words
  must not compete with it (L33). ⚠ **Reported, not measured by us** — an upstream RefMod guide's claim
  (the RefMods-vs-reference-images guide in the `malcolmrey/various` HuggingFace dataset, § 7.4), adopted
  because the behaviour it asks for is better prompting whichever way the mechanism turns out. To settle it
  yourself: same seed, one take with biometric phrasing and one with beauty phrasing, both citing the same
  identity still; read the faces at 1:1, not downscaled.
- Dialogue VERBATIM: `(S1)` ids by first vocal event, `<d>[English] …</d>`, never invented; `<scenetrans>`,
  `<cutoff>`; visible text in double quotes. Silence is three-valued (`N/A` in both sound fields only on an
  explicit request).
- `[Shot 1]` untimed; later shots `At 00:03.500` strictly increasing inside the duration.
- A `<Video N>` motion reference gets the timecoded form — `[0.0-1.8s] The camera pushes in toward the
  subject. [1.8-3.6s] It arcs right.` — ONE sentence when the move is one continuous phase (inventing phases
  describes a shot nobody authored), and the role sentence `Use <Video N> only as the camera-motion and
  shot-timing reference; do not reproduce its proxy geometry, grid, markers, textures or colours`
  (`camera_clause.py --h3`). Tested 2026-09-10 (Higgsfield, 2K): with `<Video 1>` the camera ran ≈ the full
  authored arc and the room held, 2 of 2 seeds; the clause alone re-staged the shot from behind a sofa that was
  not in the reference, and a "static camera" with no `<Video N>` became an invented push-in — a move with a
  scene proxy ships the clip, always (L27) — a static shot too: a static clip (`scene_proxy.py --move "A -> A"`, clause
  "holds a locked, static frame") held the camera at 54–66 dB with frame 0 on the keeper (09-10, n=1).
  **The role sentence and the clip are ONE unit — ship both or neither (L31).** It is a negation, and H3 has no
  negative stream: with the clip dropped but the sentence left in, the model rendered the nouns it names — a
  floor/ceiling grid and cyan/red markers on every take (local weights, 2026-09-11). Delete the clip, delete the
  sentence. Conversely, a **small** clip is nearly free and beats no clip: a 384×672 ×56 f proxy cost +14 s on a
  170 s take (~8 %) and gave the best still-lock and camera hold measured, where a full-size 768×1344 ×124 f clip
  cost **2.7× per step** — reference tokens ride every sampling step (L27 refined).
- **Local venue (open weights through ComfyUI)** — the dialect is IDENTICAL (same schema, same labels: verified
  against a community shot built the same way), with three deltas the hosted venue hides. (a) No rewriter: text
  reaches the tokenizer verbatim, so every wording rule here applies at full strength and L31 becomes a FAIL
  rather than a nuance. (b) Dialogue must carry the trained envelope or the tag is spoken aloud —
  `(S1) says: <d>[English] We are <i>going</i> to do <i>incredible</i> things!</d>`, speaker id and `[English]`
  included (L32). (c) `retention_analysis` can RELEASE as well as lock: supplying a voice reference for timbre
  and then declaring cadence NOT preserved is how a good reference stops producing a monotone delivery.
  Two tag conventions are in circulation and **both work — they are equivalent, so pick one and be
  consistent**: parenthesised `(laughs) (sighs) (inhale) (clear-throat)` and angle-bracket `<sighs> <chuckle>
  <whisper>…</whisper>` each place a non-verbal vocal event at the same point with near frame-for-frame
  identical envelopes, and **neither tag is ever spoken aloud**. Measured against a no-tag control, which was
  digitally silent in that window — without that control "the two takes differ" is uninterpretable, because
  any prompt-token change reshuffles a generation. ⚠ One tag word, one config, one take per arm, and it
  establishes a non-verbal EVENT, not that the event sounds like the word. That needs an ear. Recipe, cost and config for this venue: `video-gen-cost-gate` references/LOCAL-H3.md.
- `prompt_expansion_mode` REWRITES the prompt (2295 → 3424 chars on `fast`) and invents reference
  descriptions; the rewriter re-derives definitions even on `fast` — persist and diff `expanded_prompt`.
- Wire: duration 5–15 s integer (bills the requested integer); ≤ 9 images (+$0.04 past five), ≤ 3 videos,
  ≤ 3 audio; data URIs accepted; no bitrate parameter (buy pixels: 768P floor).
- **Performance and staging** — upstream-verified on the OPEN-WEIGHT model through ComfyUI, where text enters
  the tokenizer verbatim (`h3-storyboard-skill` `SOURCES.md`, controlled comparisons 2026-08); hosted H3 sits
  behind a rewriter, so the wording rules carry that caveat and the model rules carry none; Seedance UNTESTED:
  - Count expression beats before writing. More than two or three in one shot average into a still face (nine
    beats in one 7 s close-up: 37–42 dB at the peak; the same beats as three 2–3 s shots, one each: 22–23 dB,
    every beat landed). A cut is itself a performance — split at 2–3 s, one main beat per shot (L28).
  - `<d>` does not move faces; it REALLOCATES screen time to the shot carrying the line (55 → 84 frames of a
    74-frame spec) and squeezes its neighbours (56 → 42 — a background character vanished). Dialogue shots and
    background-continuity shots go in separate clips, or both versions are run and cut. Beside a static
    `<Video 1>` the line still lands — verbatim by whisper, the mouth open on it, the camera at 50–60 dB (H3G, 09-10, n=1).
  - Never write "nothing changes / stays where it is" as a shot's state: the stillness leaks across the shot
    (L29). A pause is an edit — end shot A on the stop, open shot B on the reaction.
  - What a character looks at is in frame, or they look at the lens: move the CAMERA to the gaze target
    (`video-refs-continuity` CONTINUITY-AXES § Eyeline), never a head-turn against the story; then forbid the
    lens look in words.
  - An emotional turn written A→B crossfades into rubber-face. Hide the change behind an occlusion (eyes
    closed, head down, a hand, a cut) and open onto the new state; reverse-beat first (tighten before the
    release); the trigger sits in the same or the adjacent shot. A reference-pinned design change swaps the
    same way behind closed eyes.
  - Size and spacing by CROP relationship, never a fraction or a unit ("two thirds as tall" → 45–52 %; "ears a
    palm below the top edge, the base cut by the frame" → 69 %; "a hand's width" is ignored — an in-frame
    object is the ruler) (L30); never name an object that must not appear (it grows); a shape text cannot hold
    → a blank shaped reference image.
  - Dialogue is budgeted by SHOT: the mouth runs the whole shot and ignores the next timestamp, so a
    post-speech beat (a swallow, "finishes speaking") goes to the next shot, and a dubbed line's spoken length
    must fit the shot, not the gap to the next beat (H3G: a `[1.0-3.8s]` line ran 3.2–4.6 s).
  - `<Audio N>` is a mouth-and-breath scaffold, not a voice: timbre lands ~2 semitones high with a narrower
    range and accent drift — the delivered voice is dubbed.
  - A silent STANDING subject in a presenting pose mouths a silent syllable in the first second on H3 (4 of 6 static
    takes, 09-10). **The cause is the START STILL:** frame 0 copies the picture the prompt calls the whole frame, so a
    still that catches the subject mid-word opens the take on an open mouth the model then works. Local, 2026-09-19,
    six paired seeds per arm, first-1.5 s mouth-open ratio (inner-lip gap ÷ mouth width): both stills mid-word 0.31;
    the same room still with ONLY the mouth closed 0.19 — lower on 6 of 6 seeds, shut through 1.5 s on 5 of 6.
    Accept a silent subject's start still with the mouth closed (`video-refs-continuity` § 3). With the concrete
    soundscape below as well the two fixes stack: 0.15, none of six above 0.30, shut through 1.5 s on 6 of 6, and no
    invented sound on 6 of 6 — the seed that invented speech under three other arms included (09-19). What did NOT
    fix it: "nobody speaks" and "keeps his mouth naturally closed" (09-10 — the wording the official guide and the
    community quote), anchoring digital silence as the soundtrack (0.32), deleting every speech word (0.27, a
    little). The seated people held shut under "keep their mouths naturally closed". With no closed-mouth still to
    hand, trim the first second in the edit, or write the line. The mechanism is corroborated from the other side,
    independently on r/StableDiffusion and the Banodoco Discord: the reference's mouth state is read as the RESTING
    state — a closed mouth gave a speaking subject a lazy mouth for the whole clip, and a picture caught mid-syllable
    drove the articulation more than any prompt wording. So a SPEAKING subject's picture shows the mouth open
    mid-syllable (community practice; not measured here).
  - **A quiet shot gets a CONCRETE soundscape, never an absence.** "the room's natural quiet; no speech, no music"
    left invented sound in 2 of 6 takes; "soft living-room room tone with a low ventilation hum continues
    throughout" with `non_diegetic_music: N/A` left it in 0 of 6 and calmed the mouth later in the take (median
    ratio 0.112 → 0.066; local, 2026-09-19). It is the community's standing advice too (hivemind, 2026-09-18/19;
    r/StableDiffusion "How to make H3 stop talking gibberish?"): H3 fills an empty audio lane with talk, so give it
    something to hear (L35).
  - Two pictures of one person did NOT draw him twice on H3: a room still that holds him plus his identity still,
    0 doubles in 48 local takes, bound in the prompt or not (2026-09-19). The room-ref rule of `video-refs-continuity`
    § 2 item 6 was measured on stills and Seedance; on H3 the binding sentence ("exactly as he stands in
    <Picture 1>") stays the house form, not a fix for a failure seen here.
  - Tail: the local model degrades 1.2–1.7 s before the end; two hosted 5 s takes did not (H3A flat to the last
    frame, 2026-09-10). Read every take's last 1.5 s with `video-take-review/scripts/frame_psnr.py` regardless.
  - Verify a beat with PSNR, not the eye: > 45 dB frozen · 30–40 breathing only (a failed beat where one was
    written) · 18–28 an action · < 15 a cut. The local `17n+5` frame grid and `Duration` snapping do not apply
    hosted (integer seconds).

## Create a Meme (web front-end to Seedance 2.5, operator-pasted)

- `@ref1…@ref9` by upload order, `[Video1]` for a motion clip; start + end frame outside the slots and
  usable WITH refs (the front-end's affordance, not the model's).
- **2000 characters, hard** — re-measure after every edit; the 【】 layout written out is 2501.
- Never press "Enhance prompt": it de-brackets tags, reorders clauses, hedges audio.
- The end frame is authoritative — write the prompt to it; it also replaces references when it carries the
  cast.
- Took the sheets fal refused (venue-level partner validation differs).

## Image models (stills, plates, references)

- **kie gpt-image-2.5 image-to-image** (the default still model since 2026-09-10; `-flare-` by default, `-sunburst-` the precision tier — and the tier for a photoreal still, billed at Flare's kie price (measured 2026-10-07), written as a capture per [`REALISM.md`](REALISM.md) § 2; the contract below was measured on gpt-image-2; the first 2.5 still (09-10, three refs incl. a grey layout frame) followed it — roles, preserve list, anti-blend, conflict priority — with no invented element): ref 1 is the edited image; cite the others by role; phrase as a
  transformation; preserve list; anti-blend ("do not blend any two references, do not average their
  builds"); conflict priority ("in favour of @ref1, then @ref2"); 1–3 refs each with one clear job;
  single-subject crops at native resolution (a montage blends into an average). Refuses the WORDS of some
  lettering, not the picture → the copy route (a lettered reference and no lettering words). Composes people
  from references without complaint; draws a 2 cm product piece as a dot on a wide (composite it instead).
- **kie nano-banana-pro** (the fallback): "change only this, count exactly that" — ignores sheets when composing; cannot
  move a figure; flags inputs carrying product pieces at large scale as sensitive; Google's moderator writes
  garment text the OpenAI one refused.
- **Start frames are pre-action** (has-just / about-to, never mid-stride or with the projectile in flight)
  and a coherent MOMENT (where were the bodies a second ago, where next?); a `FIRST FRAME AND BLOCKING`
  section with facings and depth order; a stillness lock naming what has not happened yet; lint for lineups
  (n subjects, similar depth, evenly spaced, facing camera). Generate clean at 480p — no grain, halation or
  chromatic aberration baked into a start frame, because the video inherits it.
- **Anatomy-word density** on the image leg: ~2 body nouns (the preserve list counts); the video leg gates
  on the DEPICTED ACT (throwing at a moving vehicle), not vocabulary.
- **Character sheets** are image-model artefacts: sheet → scene still referencing the sheet → i2v from the
  still; photoreal identity sheets keep asymmetry, age cues and skin texture ("the same person photographed
  repeatedly, not a redesigned digital asset"); crop to single views before any video upload.

## A subject swapped into an existing clip — the swap check (every venue)

An object swap, a video edit that replaces a person, a garment or a product, a remake of a reference clip with our cast:
the clip's motion is kept, so the new subject performs every action the old one did — the ones it cannot do included. Two
hands pull open the coat of a man who now wears a closed zip; a hand goes into a pocket the new jacket lacks. The model
draws something, and it is wrong exactly where the viewer looks.

**Before the prompt is written**, walk the SOURCE clip shot by shot and list every moment a body or a hand touches what is
being replaced: opens, zips, lifts, pockets, puts on, pours, bites, leans on, turns so that it swings. Ask three things of
the new subject at each one:

1. **Has it the part?** A pocket, a handle, a lid, a collar, long hair.
2. **Does its state allow it?** A closed zip does not fall open; a full cup does not tip.
3. **Do its weight and material move like that?** A stiff down jacket does not flare on a turn; a steel case is not
   tossed like a cardboard one.

A "no" is one row of the shot's swap file, `prompts/v2v/<SHOT>.swap.json` — beside the prompt, same stem:

```json
{"swaps": [{"from": "the open vest", "to": "the closed down jacket"}],
 "adapt": [{"at": 7.5, "source": "both hands pull the vest open", "why": "the jacket is zipped to the chest",
            "now": "both hands smooth the closed jacket front outward"}]}
```

- **`now` keeps the arms' path and changes the result** — the first choice, because the motion comes from the clip whatever
  the prompt says. Second: the state changes on screen first (she unzips, then opens it). Last: the action goes.
- `now` is written into the prompt as the action at that time, affirmatively; the source action is never named, not even
  to forbid it (LINT L3).
- **Checked and everything holds → `"adapt": []`.** The empty list says somebody looked; a missing key or file says nobody did.
- The landed take is read at those seconds first (`video-take-review` `window_frames.py`), before the face and the look.

`prompt_lint.py --swap <file>` reads the file against the prompt (L45), and `hf_api_submit.py --mode object-swap` prints a
line above the cost when the file is missing. Both only warn (`--strict` turns a lint warning into a failure, as for every
row). Pattern: `rea-video` (`video-production`
CONTEXT-MAP), re-authored; **not yet measured on a take of ours**.

## Where the venues differ — the compiler's core diff

| axis | Seedance 2.5 | MiniMax H3 |
|---|---|---|
| addressing | ordinal `@Image1` | typed `<Subject N>` with a definition |
| reference semantics | inline "controls only X; do not copy Y" | closed-enum `retention_analysis` |
| structure | prose or the 【】 block | fixed named fields |
| timing | contiguous cut budgets or stages | `[Shot N] At …` strictly increasing |
| supplied-audio dialogue | words must NOT appear | words verbatim in `<d>` |
| slot budget | 30 / 10 / 10, ≤ 50 | 9 / 3 / 3 |
| negatives | sanctioned classes only | global negative rules layer |
