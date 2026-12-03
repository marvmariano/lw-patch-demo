---
name: demo-video
description: Make a narrated, subtitled demo video of a web app feature. Drives the flow in a real browser with the chrome-devtools MCP, screenshots each step, writes a talking-point script, generates a local Kokoro voiceover, burns in captions, and builds an MP4 with a .srt file and a silent copy using ffmpeg.
when_to_use: Use when the user says "make a demo video of the X feature", "record a narrated demo of this", "turn this flow into a subtitled video", "screencast this with voiceover" or "get a demo ready to post". Not for a single screenshot (use screenshot). Not for only running or checking the app (use run).
argument-hint: "<feature or flow to demo>"
---

# Demo video

Turn a live feature flow into a shareable, narrated, subtitled video. You drive the app in a real browser, capture one frame per step, write the narration, and a bundled script assembles the voiceover + burned-in captions into an MP4. Returns `demo-narrated.mp4`, `demo.srt`, `demo-silent.mp4` (muted backup), and a written `DEMO-SCRIPT.md`.

Fully **local, no API keys**. Voiceover is **Kokoro** (local neural TTS); two voices auto-download on first run: `am_adam` (US male, default) and `af_heart` (US female). Captions are burned in with Pillow.

The model files (~340MB, cached in `~/.cache/demo-video/kokoro/`) are pinned by SHA-256 and checked on every run, so a truncated download or an altered cache fails immediately instead of causing an opaque onnxruntime error. The first run downloads them once. Later runs spend about a second on the check.

## Contract

- **One frame per scene.** Each narration beat maps to exactly one screenshot. Frames are held for the length of their spoken line, so audio and visuals stay in sync.
- **Captions are the narration.** Burned-in text equals what's spoken (the `.srt` carries the same cues). Don't paraphrase one and not the other.
- **Capture real UI.** Drive the actual app through the chrome-devtools MCP. Don't fabricate screens.
- **Redact at capture, not after.** If a screen will show a one-time secret, token, PII, or customer data, mask it in the DOM *before* `take_screenshot` (see Step 2) so it never lands in a frame. Don't try to box it out of a captured PNG. Ask the user if unsure.
- **Frames live under a workspace root.** The chrome-devtools MCP only writes screenshots inside the project dir. Use an untracked folder like `.scratch-screenshots/demo/`.

## Step 1: Scope and stage

Confirm with the user (or infer, then state):
- The exact flow to demo, start to finish (entry point → each click → end state).
- **What to show and length**: what the feature is and why it exists (in one plain line), the parts actually worth showing, where it ends up, and a target length (60-120s). Decide this *before* capturing, so you shoot the frames the walkthrough needs, not every screen.
- The app is **running and reachable** (e.g. `http://localhost:3000`) and you can log in.

Warm the pages once before capturing if the app uses an on-demand dev compiler (first paint of a route can take 10-30s) so captures aren't of a loading shell.

Create the frames dir inside the repo: `mkdir -p .scratch-screenshots/demo`.

## Step 2: Drive and capture

Use the chrome-devtools MCP. Keep the viewport size constant across the whole run (don't resize mid-capture, or frames won't stitch cleanly).

For each step: navigate/click/fill, `wait_for` the expected text (don't sleep blindly), then `take_screenshot` with an absolute `filePath` into the frames dir, numbered in order:

```
.scratch-screenshots/demo/01-<step>.png
.scratch-screenshots/demo/02-<step>.png
...
```

Tips:
- `take_snapshot` to get element uids before clicking; re-snapshot after navigation (uids change).
- Capture both the empty and filled state of a form step if it tells the story better.
- Clear stale client state (e.g. `localStorage`) if a prior run left a wizard mid-flow.
- **Mask secrets/PII in the DOM before the shot.** When a frame would expose a one-time secret, token, or customer data, overwrite the text with `evaluate_script` first, then `take_screenshot`. It's exact (you target the element, not pixels) and the secret never touches disk:

  ```js
  // chrome-devtools evaluate_script
  document.querySelector('[data-test="client-secret"]').textContent = '••••••••••••••••'
  ```

## Step 3: Write the script

**Audience: the dev team, not prospects.** This is an engineering walkthrough of what was built, not a marketing video. The job is to show the feature working and explain how it behaves, the way you'd walk a teammate through it at their desk. Write `DEMO-SCRIPT.md` first against the structure below, then derive `beats.json` from it.

**Structure** (every frame maps to one part; spend most frames on the walkthrough):

| Part | Job | Frames |
|---|---|---|
| Context | What the feature is and why it exists, stated plainly in one line. No hook, no pitch. | 1 |
| Walkthrough | Drive the real flow. For each step say the why or the consequence the screen doesn't show, not what it shows. | most |
| What's notable | Call out the non-obvious bits a dev cares about: how it works under the hood, what's guaranteed, edge behavior. | 1-2 |
| Wrap | Where it ends up, factually. State the result; no call to action. | 1 |

On a single captured flow most frames are walkthrough, so you usually won't spend a dedicated frame on "what's notable": fold those points into the walkthrough beat they belong to.

**Length.** Target **60-120s**. `--dry-run` (Step 4) prints estimated seconds per beat, calibrated to the default voice, so check there before the slow TTS build. As a rough proxy that's ~170-340 words total. Cut to fit, don't speed up the read.

**Tone: explain it to a colleague.** Matter-of-fact and specific. A little understated beats over-sold.
- **The frame shows the "what" — the voice adds the "why."** The viewer can see the screen and read the caption, so narration that describes what's visible is wasted. Don't announce the step ("Step one is the app's identity", "Now the review screen"), don't describe visible state ("the inbox is empty", "the button reads Set up"), don't read labels back. Spend every line on what *isn't* onscreen: why this step exists, the constraint that bites, what happens under the hood, the consequence. **Test each line: if it's still true with the video muted and the picture hidden, it's earning its place; if it just narrates the screenshot, cut or rewrite it.**
- **No salesmanship.** No hook to "earn attention", no superlatives ("powerful", "seamless", "effortless"), no "imagine if", no closing CTA. State what the thing does and let it stand.
- **Skip routine mechanics.** No "click the blue button", no narrating each field. Behavior and intent, not the click path.
- **Write for the ear.** Read every line aloud; if it sounds stiff or like ad copy spoken, rewrite it. Short sentences, plain words, real terms (don't dumb down the jargon for this audience, but don't pile it on either).
- **One idea per scene.** The caption is the same text, so audio and frame reinforce each other, don't split attention.

`DEMO-SCRIPT.md` is what a presenter reads: the one-line summary up top, the structure with a talking point per frame, then how to reproduce/reset the demo.

`beats.json` is the build input, **one object per frame, in order**:

```json
[
  {"image": "01-entry.png", "narration": "Spoken sentence for this scene. One or two sentences, conversational."},
  {"image": "02-step.png",  "narration": "..."}
]
```

## Step 4: Review the script for AI-pitch tropes

Before building, re-read every beat in `beats.json` as a fresh pass, hunting specifically for structural tells of AI-generated marketing copy. This is a separate pass from Step 3, after a full draft exists, not a checklist to keep in mind while drafting - the tropes are easy to miss when you wrote the line yourself.

Look for:
- **Problem/solution setup.** "Normally/Usually/Typically X requires Y ... {this/now/but} Z." Any beat that opens with a generic pain point and pivots to how this feature solves it is a pitch structure, not an explanation, even if every individual word is accurate. State the mechanism directly; don't contrast it with an imagined worse alternative.
- **Manufactured contrast pairs.** "used to be... now...", "instead of... this...", "no longer do you have to...", "rather than X across screens, Y in one place."
- **Rhetorical throat-clearing.** "Imagine if...", "What if...", a question the narrator immediately answers.
- **Hype adjectives.** powerful, seamless, effortless, game-changing, cutting-edge, robust.
- **Direct address or CTA.** "you'll love", "check it out", "try it today".

For every hit, rewrite as a flat statement of what happens and its technical consequence, with the comparison removed entirely, not softened. If a line still sounds like ad copy once read aloud, the fix is to drop the contrast structure, not swap in different words. Re-run `--dry-run` after any rewrite since word count may shift.

## Step 5: Build the video

Run the bundled script with `uv` (deps are in the script header). From the repo root:

```bash
uv run .claude/skills/demo-video/scripts/build.py \
  --frames    .scratch-screenshots/demo \
  --manifest  .scratch-screenshots/demo/beats.json \
  --out       .scratch-screenshots/demo
```

Each `image` is resolved against `--frames` and must stay inside it, so frames and output can live in different dirs (`--frames ../shots --out .`). Every beat's frame is resolved before the model download, so a mistyped filename fails in a second rather than after the voiceover is synthesised.

It checks for `ffmpeg` and `ffprobe` up front and exits immediately if either is missing, rather than failing after the model download and voiceover synthesis.

Produces `demo-narrated.mp4` (h264/aac, scaled to `--width` with the source aspect ratio preserved - 1920x1080 from 16:9 frames, 1600x1000 from the 16:10 ones - captions burned in, timed to the voiceover), `demo-silent.mp4` (same frames, no audio - a backup slideshow), and `demo.srt`.

Default voice is `am_adam` (US male). Useful flags:
- `--dry-run` - print per-beat word count + estimated seconds and exit, without synthesizing (the cheap word-budget check from Step 3).
- `--voice af_heart` - the US female voice (the only alternative to `am_adam`).
- `--speed 0.95` - speech rate; below 1.0 reads slower / more deliberate.
- `--tail 0.8` (pause after each line), `--font-size 56`, `--width 1280`.

## Step 6: Review and iterate

`open demo-narrated.mp4`. Spot-check one captioned frame (`Read` a `_build/cNN.png`) for wrapping/placement before assuming it's right. Iterate on the **manifest and flags**, not the script internals: swap the voice, adjust `--tail` pacing, tighten a caption, or re-capture a single frame and rebuild.

## Project-specific: environment prep (aside, not core)

Making a feature *demoable* (seed data, feature flags, real model/provider wiring, a clean "first run" state) is per-project and separate from this skill. Capture those steps in the repo's own prep script + the `DEMO-SCRIPT.md` so the demo is reproducible from a clean slate. Keep that wiring out of this skill; it only turns an already-working flow into a video.

## When the design breaks

- **Voice / pacing**: only two voices ship - `am_adam` (male) and `af_heart` (female). For a more deliberate read, drop `--speed` to ~0.95. Iterate on flags, not the script.
- **A frame shows a secret/PII**: don't try to fix the captured PNG. Recapture after masking the element's text in the DOM with `evaluate_script` (Step 2) so the value never reaches disk. If the frame is already captured and recapture isn't possible, ask the user how to handle it.
- **User only wants stills**: this is overkill - use `screenshot` for a single component shot.
- **Frames look inconsistent / jump in size**: the viewport changed mid-capture or some shots are full-page and others viewport. Recapture at one fixed viewport. Every frame must share one size — the concat demuxer stitches them into a single h264 stream, which cannot change dimensions mid-video.
- **`does not match its pinned checksum`**: the cached model file is not the one the script expects. Delete the named file and re-run to fetch it again. If a fresh download still fails the check, stop and raise it — the release artifact has changed, and the pinned digest needs a deliberate update rather than a quiet one.
- **Captions cover too much of the frame**: lower `--font-size` (the default suits 1920; ~38 fits 1600). A long beat wrapping to five lines is the usual cause, so also consider splitting it — but only if you can shoot a second frame that differs, since a beat needs its own.
