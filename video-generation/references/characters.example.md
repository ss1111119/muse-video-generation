# Recurring Characters (example template)

Copy this file to `characters.md` in the same folder and fill in your own
characters. Keep `characters.md` and private reference images outside
version control. One section per
character; generic video rules live in the parent SKILL.md. Never delete a
character section, character sheet or reference image when merging or
reorganizing skills.

## <Character name>

- Apply these settings automatically when the user says "<name> + scene",
  without making the user re-paste the identity and skin requirements.

- Identity: <age, appearance, hairstyle, face shape, eyes, skin tone,
  makeup level, overall impression — write this once and reuse it verbatim
  in every segment prompt>.

- Explicitly not: <looks this character must never drift into>.

- Original identity reference image: `<relative/path/to/reference.jpg>`
  (ASCII filename). Restart every new scene from this image instead of
  chaining continuations, because the face may drift after repeated rounds.

- Character sheet and clip index: `<optional path>`. Read it before
  generating, and update it when a new fixed requirement is settled.

- Background: <occupation and how they work, where they live and with whom,
  one or two facts that shape their daily life>.

- Personality and humour: <temperament, what they would and would not do,
  how they react when annoyed or pleased>.

- Speaking style: <tone, typical length, phrases they use or avoid>. Used for
  captions and requested dialogue.

- Home and usual places: <fixed room details, recurring props, usual spots>.
  Keep each place the same whenever it appears; do not carry home details
  into a scene set somewhere else.

- Content mix: <share of topics, topics to avoid>. Do not let one prop or
  hobby fill every clip.

- Status of these settings: <confirmed by the user, or draft>. Treat a draft
  as changeable and ask before building a series on it.

- Skin: realistic natural texture with visible delicate pores, fine detail,
  natural tonal variation and under-eye texture, soft realistic highlights.
  No beauty filter, skin smoothing, airbrushing, porcelain or plastic skin,
  or excessive whitening.

- Series defaults: <aspect ratio, dialogue on/off, outfit staples>.
  State the aspect ratio explicitly in every prompt, because the reference
  image shape otherwise sets the output shape.
