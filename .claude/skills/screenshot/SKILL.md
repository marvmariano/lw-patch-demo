---
name: screenshot
description: Take a screenshot of one component in a locally running web UI with a 20px border around it. Saves it in /tmp and opens it in Preview.
when_to_use: Use when the user says "screenshot the X", "take a screenshot of this dialog" or "grab an image of the menu". Use it for any part of a web UI, such as a button, menu, dialog, table row or card. Not for a video (use demo-video).
---

## Goal

Produce a tight crop of the requested component with ~20px of padding on all sides, saved to `/tmp/<component-slug>.png`, then opened in Preview.

## Prerequisites

- The web UI running locally. **Ask the user for its URL if they haven't given it — do not guess a port.** If nothing answers at that URL, the app isn't up — tell the user to start it; do not start it yourself.

- Chrome DevTools MCP tools (`navigate_page`, `take_snapshot`, `click`, `evaluate_script`, `take_screenshot`, etc.). If any aren't loaded, fetch via `ToolSearch` with `select:<name>` first.

- **macOS** for the cropping + preview steps. The crop uses `sips` and the viewer step uses `open` — both are macOS-only. On Linux, skip the crop/open steps: save the full-viewport screenshot, report the bbox and output path to the user, and let them crop/view it with their own tooling.

## Workflow

1. **Navigate** to the relevant page. Use `navigate_page` to `<app URL>/<path>`, with the URL from the prerequisites above. If the user didn't specify a path, ask, or pick the most likely page given the component they named.

2. **Log in if redirected to a login page**: ask the user to log in in that browser, or to give you the credentials to use, then `wait_for` a post-login marker (e.g. `"Dashboard"`). Never read `.env` or any other secret file for credentials.

3. **Find the component**: take a snapshot and locate it by its accessible name/role. If it's behind an interaction (dropdown, popover, modal trigger), `click` the trigger first, then re-snapshot to confirm the component is open.

4. **Measure the bounding box** with `evaluate_script`. Pick a selector that uniquely matches the component — `[role="menu"]`, `[role="dialog"]`, a stable `data-testid`, or a class the snapshot exposed. Return both the bbox and `window.devicePixelRatio`:

   ```js
   () => {
     const el = document.querySelector('SELECTOR');
     if (!el) return { error: "not found" };
     const r = el.getBoundingClientRect();
     return { x: r.x, y: r.y, w: r.width, h: r.height, dpr: window.devicePixelRatio };
   }
   ```

5. **Full-viewport screenshot** to a unique scratch path `/tmp/_screenshot-full-<slug>.png`.

6. **Crop** by calling the sibling helper at `.claude/skills/screenshot/scripts/crop.sh`, from the root of the checkout — don't re-derive the pixel math inline. Pass CSS-pixel bbox and DPR; the script handles `dpr` scaling, padding, and clamping against the image bounds:

  ```bash
  .claude/skills/screenshot/scripts/crop.sh \
    /tmp/_screenshot-full-<slug>.png /tmp/<slug>.png \
    "$X" "$Y" "$W" "$H" "$DPR"
  ```

7. **Open** with `open /tmp/<slug>.png`.

## Notes and failure modes

- **Menu/popover dismissed by refocus**: `click` the trigger, then immediately measure + screenshot. Don't `take_snapshot` between the click and the screenshot if the snapshot implementation steals focus; if the menu is gone in the screenshot, skip the intermediate snapshot and rely on `evaluate_script` to confirm presence.
- **Element outside the viewport**: scroll it in first (`evaluate_script` → `el.scrollIntoView({block: "center"})`), then re-measure. Full-page screenshots (`fullPage: true`) are also an option but the coordinate system changes — coords are relative to the document, not the viewport.
- **DPR is not always 2**: always read it at measure time, never hardcode. `crop.sh` consumes whatever value you pass.
- **Multiple matches**: if `document.querySelector` returns the wrong node, narrow the selector using parent context (`[aria-label="..."] [role="menu"]`) or a `data-testid` if one exists in the component source.

## Output

Filename should be a slug of the component name under `/tmp/`. When operating in a linked worktree (a folder named `lw-patch-demo-<name>`), prefix the filename with `<name>` so parallel sessions don't clobber each other — e.g. `/tmp/user-menu.png` in the main checkout, `/tmp/known-hosts-mount-user-menu.png` in the `lw-patch-demo-known-hosts-mount` worktree.
