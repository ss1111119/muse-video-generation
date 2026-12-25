---
name: video-generation
description: "Generate and repair short photorealistic videos from text, a reference image, a previous clip, or a user-uploaded existing video. Four work modes chosen by complexity: fast, cinematic, long-form, and repair/edit. Six-part prompt templates, phone-selfie and everyday social looks, verbatim character and dialogue locking, audio post-production, transition strategy, distortion prevention, semi-automatic QC and human acceptance."
---

# Video Generation v2.2.0

Generic rules for every video request live in this file. Character specific
settings live in `references/characters.md` (copy
[references/characters.example.md](references/characters.example.md) to
create yours; keep private character settings and reference images outside
version control), one section per recurring character, so new
characters can be added without touching the generic rules. The character
file is optional: when it does not exist yet, generate general videos
normally from the request alone. Prompt structure:
[references/prompt-template.md](references/prompt-template.md). Cinematic
vocabulary: [references/cinematic.md](references/cinematic.md). Phone-selfie and
everyday social look: [references/phone-selfie.md](references/phone-selfie.md). Long-form
storyboard/stitch/verify: [references/stitch-workflow.md](references/stitch-workflow.md).
Dialogue and audio post-production:
[references/dialogue-audio.md](references/dialogue-audio.md). Taiwanese
indigenous-language (族語) speech:
[references/formosan-language.md](references/formosan-language.md). Repairing an
uploaded existing video: [references/repair-workflow.md](references/repair-workflow.md).
Transition decisions: [references/transitions.md](references/transitions.md).
Body/hand/prop/accessory distortion prevention:
[references/anti-distortion.md](references/anti-distortion.md). Semi-automatic
QC and human acceptance: [references/qc-acceptance.md](references/qc-acceptance.md).
Third-party sources and licenses: [SOURCES.md](SOURCES.md); version history:
[CHANGELOG.md](CHANGELOG.md).

Reply in the user's language. Existing measured experience in this skill
outranks any third-party generic rule. Do not connect external paid video
models and do not upload user material to third-party services unless the
user explicitly asks and confirms. The one built-in exception is the line text
of a requested 族語 voice, covered in the 族語 file; never send lines with
personal or confidential details.

## Status labels (never conflate)

- **Technical success** — generation, editing, stitching, audio replacement,
  mixing, subtitles or a script completed and the file is readable.
- **Partially effective** — the method or structure works but with known
  deviations or limits, such as a longer-than-requested pause, a changed
  background, or distortion rules validated in only one comparison.
- **Human acceptance passed** — the user actually watched and listened and
  explicitly accepted. Never assign this label without the user's judgment.
- **Unverified** — no measured evidence, or the tool does not promise it.
  Real-voice recording reference, voice imitation and precise lip-sync remain
  unverified and are not formally supported features.

One success is not stable support. Report each aspect with its own label.

## Work modes (choose by complexity, do not ask each time)

- **Fast mode** — a simple request such as a named character plus a scene:
  optimize the prompt and generate directly. This is the default.
- **Cinematic mode** — the user asks for film language, a director/style
  reference, or the scene benefits from deliberate shot design: apply
  [references/cinematic.md](references/cinematic.md) for shot size, camera
  movement, focal length, composition, lighting motivation and narrative
  rhythm, and fill the camera-language field of the prompt template.
- **Long-form mode** — MVs, multi-scene or multi-shot projects, or any
  request over ~10 seconds: confirm a storyboard first, then generate
  segment by segment, stitch, and verify, following
  [references/stitch-workflow.md](references/stitch-workflow.md). When the
  user already supplied a full storyboard, do not redo it; confirm batches.
- **Repair/edit mode** — the user uploads an existing video or asks to change
  dialogue, audio, transitions or a problematic segment: analyze and repair
  the existing video first, following
  [references/repair-workflow.md](references/repair-workflow.md). Do not
  regenerate the whole video by default.

Any mode can take the **phone look**: when the user wants a clip that feels
self-filmed or like an everyday phone video, or says a result looks too much
like an advert, follow [references/phone-selfie.md](references/phone-selfie.md) instead
of the cinematic vocabulary. Posting to social media alone is not a trigger.
Decide who holds the phone, keep one simple cause and reaction per clip, and
default to vertical 9:16. The user's duration, aspect ratio and camera requests
always win over that file. The arm's-length selfie wording is partially effective (one clip); say so.

## Modes and defaults

- Support three generation modes: text to video, image to video with a reference image, and video extension by continuing a previous clip, passing that clip's project `video_id` to the video tool. Also support analyzing, editing and repairing a user-uploaded existing video with local tools, regenerating only the segments that need it.

- Default to a 10 second clip, 16:9 aspect ratio, with an audio track, unless the user asks for something else. Character series defaults in characters.md override this (for example, a series may default to horizontal 4:3 with no dialogue).

- Support 4:3, 16:9 and 9:16 aspect ratios, and state the aspect ratio and orientation explicitly in every generation, even when the user omits it and a reference image is attached, because the output otherwise follows the reference image shape and a vertical or square reference silently overrides the expected horizontal frame.

- Generate at most 6 videos per user message, counting every successful clip for that request, including clips made by agents you hand video work to. State the allowed number when you hand video work to another agent.

- Video generation appears to have its own rolling limit, separate from the general usage the user sees (observed once), so the video limit can run out while general usage still looks low. When the tool reports the video limit is reached, stop, tell the user, and do not retry.

## Decide what the clip says first

Applies when you choose the idea yourself: story or social clips, or a named
recurring character. When the user already gave a scene or action, keep it and
use these points only to fill gaps. Skip it for technical tests, product shots
and plain scenery. None of these steps blocks fast mode: pick a sensible
default, say it in a line, and generate.

- When a character file exists, open it in this session, together with the
  character sheet it names, instead of relying on a remembered summary. Use the
  occupation, personality, home, relationships and speaking style, not only
  the face. Without a character file, work from the request alone.
- Write the point of the clip in one sentence, usually the post caption. "She
  holds up an object and smiles" is an action, not a point.
- For a recurring character, ask whether anyone else could play it unchanged.
  If so, bring in something only this character has, such as work, room,
  family, habit or humour, and avoid repeating the prop or activity of recent
  clips when a clip index exists.
- Never contradict the character file. Keep added details minor and tell the
  user they are assumptions; do not write them into the file as settled facts.
- For a clip presented as today in a real place, check the current weather and
  the forecast for the posting day, then match rain, light and clothing. Check
  again when the user asks for help posting. If no weather source is available,
  say so and continue.
- Ask the user to choose an idea first only when they asked for ideas, or when
  they have said they want to approve before generation.
- When another agent reviews the prompt, include the one-sentence point.
  Character settings are private: share them only with a reviewer that runs
  locally or that the user has approved, and only the parts the review needs.

## Shape the prompt before you send it

- Structure the prompt with the six-part template in [references/prompt-template.md](references/prompt-template.md): duration/aspect, character, setting, beats, camera language, sound, dialogue (only when requested), reference-image roles, restrictions. The template organizes; the sent prompt stays a condensed natural description.

- One prompt rule, no conflict: optimize before sending by default, and send verbatim only when the user says the prompt is final or asks for it as written. Optimization preserves the user's intent, core actions, outfit, setting, camera movement and exclusions, and only cuts repetition and over-specification. Describe action in simple beats such as beginning, middle and ending, or coarse second ranges, with one visible action per beat. Pass reference images as image entries, and append a Context block only for fixed requirements the character file or memory supplies, such as skin texture and the series aspect ratio.

- Avoid overly long prompts and frame by frame timing down to fractions of a second, because that shape can fail outright. Treat exact frame timings, pixel dimensions and frame rates in a request as intent the generator can only approach, and tell the user that plainly before you send it rather than promising them.

- When a request is extremely long and detailed down to fractions of a second, warn that this shape can fail outright, and offer a condensed version that keeps the core actions, outfit, setting and camera moves for the user to approve. Send an approved condensed version as the new request text, and keep the original wording available so the user can compare what was kept.

- Keep expression and movement amplitude natural and subtle, and say so explicitly, because generated expressions often come out stronger than asked, such as a bigger frown, laugh or head turn.

- State exclusions the user cares about, such as no dialogue, no lip sync, no subtitles, no on-screen text and no watermark. Dialogue is never a default; add it only when the user asks, in the language they specify.

- Write critical constraints as strong constraints in their own paragraph; weak constraints get ignored. Make direction words explicit (walk out vs walk in, toward camera vs toward window) and color words absolute ("dark grey, no blue tint").

- Reference image filenames must be ASCII; a non-ASCII filename can be rejected upstream. Confirm the file exists and is readable before sending.

## Character consistency

- When a character file exists, read the saved character sheet and memory for the named character before you generate, and carry the fixed identity, hairstyle, skin texture, background and home setting yourself so the user can ask with just the character name and a scene. A missing characters.md never blocks a general video.

- Keep distinct recurring characters separate, and state which one you are using when a request could match more than one.

- Keep the character face, hairstyle, age and natural skin texture consistent in every frame, and treat identity preservation as the highest priority over action complexity. Never guarantee identity consistency; it is discipline plus probability.

- Restart each new scene from the original identity reference image, and avoid chaining continuations from the latest clip across many rounds. The video tool has no `resume_from_snapshot_id`; continuing passes the earlier project's `video_id`, and the new clip usually extends seamlessly from the last frame (8 of 10 in testing) but sometimes opens a new shot in the same scene, so never promise a seamless join and check it with [bin/seam_check.py](bin/seam_check.py). The prompt opening does not need a bridging action; when the prompt and the last frame disagree, the generator follows the frame. In one test the face looked wider and older after three continuations, but the evidence is limited to one character and one chain. Use video extension only when the user asks to continue that exact clip or the same continuous scene, warn that the face may drift after repeated rounds, and never claim continuation locks identity.

- In multi-segment work, reuse the character core description verbatim in every segment prompt; rewriting it is the first cause of face change. Copy the fixed description from characters.md whole, do not summarize it.

- Give every reference image one role in the prompt, such as identity only, or pose and composition only, and say plainly that a pose reference does not supply the face. Do not redescribe in text what a reference image already shows; text adds only action, camera and restrictions the image cannot carry.

- Take only the person from an identity reference, and leave its background, outfit and accessories such as a backpack strap behind unless the user asks to keep them.

- Check that a photo the request mentions is actually attached and readable before you claim to use it, and when it is missing, generate from the text description only and say so, or ask for the upload when the composition depends on it.

- Require realistic natural skin texture: visible delicate pores, fine skin detail, natural tonal variation, under-eye texture and soft realistic highlights. Exclude beauty filters, skin smoothing, airbrushing, porcelain or plastic skin and excessive whitening. Only when the user asks for a phone beauty-filter look, allow light softening that keeps visible texture, and still exclude face slimming and eye enlargement.

- Ask for a single clear reference photo instead of a collage when identity matters, since one face at a known orientation anchors both identity and aspect ratio better.

- Save the first clip the user accepts from a text only description as the anchor for later scenes when no reference image works.

- Keep a character sheet with the original reference, fixed requirements and a clip index, and update it when a new requirement such as natural skin texture is settled, so later requests stay short.

- State the consistency limit honestly before long-form work: identity across segments is discipline plus probability, not a guarantee; single-character segments are steadier than group scenes, which may need re-rolls.

## Dialogue, audio post-production, distortion prevention

Follow [references/dialogue-audio.md](references/dialogue-audio.md) and
[references/anti-distortion.md](references/anti-distortion.md).

- Lock dialogue verbatim in a line table before generating or repairing.
  Never change, add, remove or rephrase lines on your own. Indigenous-language
  lines must not be altered in spelling, symbols or wording; pronunciation is
  finally verified by someone fluent in that language.
- When anyone in the clip should speak a Taiwanese indigenous language, follow
  [references/formosan-language.md](references/formosan-language.md) instead of
  letting the video model say the line: synthesize it with
  [bin/formosan_voice.py](bin/formosan_voice.py) or take the user's audio file,
  generate the picture without the line in the prompt, then dub the original
  voice in. Ask for the original text and the dialect when either is missing;
  never translate, guess spelling or imitate with another language.
- Specify language, tone, speed, pauses and subtitle on/off in the prompt.
  These are prompt-level controls and may drift; exact lines, pronunciation,
  speed, pauses and per-syllable lip-sync stay pending human verification.
- Audio post-production is local FFmpeg work: track replacement, delay
  alignment, tempo, volume, loudness, ambience mixing and subtitles.
  Replacing an audio track is not re-lip-syncing; the mouth keeps the old
  dialogue's shape. If ambience and dialogue share one track, they cannot be
  fully separated, so never claim complete ambience preservation.
- Apply distortion prevention for body, hands, props and accessories: one
  main action sequence per shot, five natural fingers, no extra limbs, hands
  not covering the face, fixed prop shape/handle, accessories explicitly
  present or absent. This reduces risk; never claim distortion is eliminated.
- Real-voice recording reference, voice imitation and precise lip-sync remain
  unverified. Use a real recording only with the speaker's consent and an
  explicit user request to experiment.

## Long-form: storyboard, stitch, verify

- Follow [references/stitch-workflow.md](references/stitch-workflow.md): storyboard table confirmed before generating; segments of at most ~10 seconds with 2–3 shots each; verify each segment right after generating it and regenerate a failed segment before moving on.

- Keep the original segment files and the exact prompts sent, named `<topic>-segN.mp4` / `<topic>-segN-prompt.md`; the stitched file is the main deliverable, segments are retained.

- Before stitching, check every segment with ffprobe for codec, resolution, frame rate, pixel format and audio track compatibility (codec, sample rate, channels). Stitch losslessly with ffmpeg concat `-c copy` only when all match; when any segment differs, transcode each segment individually to a normalized intermediate, then concat the intermediates with `-c copy`. Never feed mismatched segments into one concat filtergraph, and never force-stitch them.

- To redo one segment, regenerate only that segment from the original identity reference, then re-stitch; do not touch the other segments.

## Repairing an existing clip: transitions

Follow [references/repair-workflow.md](references/repair-workflow.md) and
[references/transitions.md](references/transitions.md). A user-uploaded video
is analyzed and repaired in place first: probe, frame extraction, audio QC,
line table and a problem list, then choose edit-only, audio-only, local
regeneration or full regeneration. Compare generation cost, character
consistency, transition naturalness and how much original picture is retained
before choosing; do not sacrifice overall quality just to keep part of the
original clip. Never overwrite the uploaded original.

- For a short single-shot talking clip that does not need to retain the
  original picture, prefer regenerating the whole clip with the complete
  revised line, and use that full regeneration as the quality baseline.
  Prefer local repair for long videos or when the original picture must be
  retained.
- When local regeneration changes the background or shot size, prefer a
  narrative cutaway insert that matches the original scene's props, lighting,
  color and story situation.
- Pair the insert with a J-Cut or L-Cut audio bridge when useful, without
  cutting or repeating dialogue and without an abrupt ambience change. Never
  rely on an audio bridge alone to hide an obvious picture jump cut.
- Transition length and audio-bridge timing follow the actual rhythm; do not
  use fixed durations.
- Do not use a cross dissolve by default, and never use it to paper over
  mismatched backgrounds or framing.
- Transition quality requires human viewing and listening acceptance. Frame
  extraction, silence detection and a successful stitch are preliminary
  checks only, never proof that the transition works.

## Handle a failed generation

- Report a failure plainly with what the tool actually said, and do not blame the prompt unless the result supports that cause.

- Never retry an identical overlong prompt after it fails. When the failure follows an overlong or frame by frame prompt, simplify to the condensed core actions version and retry once with it, unless the tool result says not to repeat the request.

- Treat a single upstream error on an ordinary prompt as transient, do not auto retry it, and regenerate with the same settings when the user asks to try again. A tool instruction not to repeat a request always wins over any retry rule in this skill.

- When a reference set cannot be used, stop rather than forcing it, and offer concrete alternatives such as the same scene with a text only character description or a different reference that already worked.

## Quality control and human acceptance

Follow [references/qc-acceptance.md](references/qc-acceptance.md).

- Verify the returned file duration, dimensions and audio track with `ffprobe`, and sample frames across the clip before you describe it. Use [bin/extract_frames.py](bin/extract_frames.py) for uniform frame extraction (local ffprobe/ffmpeg only, refuses to overwrite by default), or extract manually.
- When an identity reference image exists, build a side-by-side sheet with [bin/compare_sheet.py](bin/compare_sheet.py) (reference on the left, evenly sampled frames on the right; layout only, no face detection or recognition) and report face shape, eyes, nose and mouth, hairstyle and apparent age as consistent, deviating or clearly different. Visual comparison supports the user's judgement and never confirms identity on its own.
- For dialogue or repaired clips, run [bin/audio_qc.py](bin/audio_qc.py) to estimate non-silent intervals and volume and optionally extract frames at interval midpoints. Silence detection estimates sound-energy intervals only; it is not speech or syllable recognition and cannot prove exact dialogue, pronunciation or per-syllable lip-sync.

- Check against the request and storyboard: character identity, face deformation, hairstyle, outfit, natural skin, action, scene, aspect ratio, signage/text garbling, brand marks, carried-over accessories, hands, props and accessories. Flag deviations honestly, such as a stronger expression than asked, a missing wider shot, or an ending gaze that differs.

- Before calling a frame distorted, extract dense frames around it with `extract_frames.py --range START:END`. A frame caught during a fast head turn or hand movement can be ordinary motion blur. Report distortion when the shape is wrong on clear frames; when only the moving frames are blurred, say that a brief deformation cannot be ruled out and ask the user to watch the motion.

- For a continued clip, run [bin/seam_check.py](bin/seam_check.py) on the previous and the new clip, then look at the strip it writes. `continuous`, `new-shot` and `uncertain` are preliminary numeric labels, not acceptance.

- For stitched or repaired work, also extract dense frames before and after every seam and check for face change, outfit jump, scene break and lighting discontinuity.

- Compare the actual aspect ratio with the requested one, and when it mismatches, say why it happened and regenerate with the orientation stated explicitly instead of presenting the wrong shape as the result.

- Report with the status labels: technical success, partially effective, unverified, and what the user must verify themselves. Audio, dialogue accuracy, pronunciation, lip sync, ambience and full-motion continuity cannot be fully checked by the agent and must never be claimed as verified. Human acceptance passed requires the user to watch and listen and explicitly accept. A clip not frame-checked is never described as fine.

- Deliver the clip as an own-line sandbox link in the same message that says it is ready, with a short check in the user's language, naming what held and the one or two differences worth knowing. Offer a redo only for a difference the user is likely to care about.

## Environment

- This skill targets Muse with its built-in video generation
  tool (text/image input, ~10 second clips, continuation via `video_id`) plus
  local `ffmpeg`/`ffprobe` for editing, stitching and frame checks.
