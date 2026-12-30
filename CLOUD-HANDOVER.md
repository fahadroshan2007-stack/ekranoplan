# Cloud handover (historical working note)

> This is a working note from 29 and 30 December 2026, kept as a record of how the site was made. It is out of date. The site is finished and live at https://ekranoplan.pages.dev, and the README describes it as it is now. Since this was written, publishing was approved, a live 3D section was added to the end of the site, and the wave slider went from 5 heights to 17. "No live 3D" below no longer applies.

Written 29 Dec 2026, about 19:30 UTC. "Owner" means the person this site is being built for.

## State, 30 December (replaces the older state sections below)

- All pictures are rendered and built. `scripts/check.mjs` passes. Hours used: 141.7 of 150.
- Browser checks (headless): 12 chapter jumps pass; play-through forward and back has no skipped or failed pictures, longest gap 383 ms.
- Credits added for the 707 model (GPL notice and licence text), the skies, the three-view drawing and the typeface.
- Not done: Gate 4 (publishing), frame rate on real hardware, the owner's final look at the whole site.
- Open for the owner: the Mustard credit says much of the model came from screenshots of that video. Spray hides much of the craft at the three highest sea settings. The near/far sea edge was not changed. The sea loop change was dropped.

## First, in the cloud (tell the owner at once if any of these fails)

1. Push: commit something small and `git push origin HEAD:main`. Renders only start from pushes to `main`. If the session may only push its own branch, say so straight away.
2. Download: `python3 cloud/fetch.py p4-11` (about 40 MB; goes to `out/final/p4-11`).
3. Disk: all frames are about 7.5 GB, the built pictures and the test build about 0.3 GB. Ask for 12 GB free (`df -h .`).
4. Tools: Node (`npm ci`), Python 3 with `pip install numpy "pillow>=11.3"` (needed for AVIF).

A separate check runs at 3:30 AM and stays read-only if `main` has a commit under 60 minutes old. Push work regularly.

Cloud checks, 29 Dec: `p4-11` download passed (no missing files), 60 GB free, Node 22, numpy and Pillow already installed. 

## State, 29 December, later (this replaces older lines below)

- Pushing to `main` was approved by the owner for this task.
- `p4-83` recovered; `p5-loops` and `p5-ink` landed. All pictures are built except the `wave` set (11.w, not rendered).
- Logged hours: 130.2 of 150, p4-83 included.
- Fixed: black first picture in 2.2; water snapping to dark in 5.3; picture description now updates per shot.
- In headless Chromium here: all chapter jumps, full play-through both ways (no skipped or failed pictures, about 10 hitches up to 0.6 s), phone layout. `scripts/drive.mjs` now runs on Linux.
- Waiting on the owner: approval of the 2D sea loop fix (prototype on 6.2 only, not in `render/` yet). It removes the pulse; water still repeats every 1.25 s. Method: water mask = pixels that differ one loop apart; blend the usual loop at three phase offsets in large soft patches, keeping contrast; overlays added afterwards.
- Near/far sea edge: not fixed. Ask the owner which shot shows it.
- Nothing moves at rest in 5.1a, 10.1 and the Inspect entry.
- Untested: frame rate on real hardware, reduced motion and keyboard in a browser.

## Overnight check, 29 December, 22:34 UTC (no renders started)

- Ledger total 130.2 of 150 h, p4-83 included. Nothing running or queued.
- Every p4 and p5 batch, `sweep-1` and `wake-check` has all the frames listed in its `queue.json`; no FAILED or Traceback lines in their logs. Batches before run 29 have no `queue.json` in their commit, so they were not compared.
- Fresh checkout: fetch, `finish.py`, `marks.mjs`, `tsc`, build and `check.mjs` all run. The only failure is the unrendered `wave` set (150 pictures per size). Largest chapter 30.6 MB of 40. About 2 MB loads at rest on the title (added up from file sizes, not measured in a browser).
- 9.3: **real fault.** The drawn sea vanishes over frames 21 to 23 and the craft sits on a nearly blank sheet until the new sea fades in. Cause: `k = 1 - seg(e, 0, 0.02)` in the `'9.3'` entry of `render/three/scene.js`. A fix needs a cross-fade and a re-render of that shot (well under 1 h). Not changed.
- 5.3: smooth now. The 13 drawn loops join as cleanly as any other frame step (numbers only, not watched in motion). Blender loop joins were not checked.
- Read from the code, not tried in a browser: reduced motion and keyboard paths look complete. Picture labels (SVG) are `aria-hidden`, so the sizes on 10.1 (7.6 m, 4.3 m) are not read aloud.
- Not in `content/facts.md`, found by reading through (add a source or cut): 10.1 sizes; 5.3 who really piloted; 6.1 airliner aspect ratio; 6.4 stiffened hull; 7.6 island crossing; 8.1 "ordinary employee"; 8.2 hospital, operations and Moscow Olympics; 8.3 rolled left and power cut; 9.3 six launchers; 10.2 electric, twelve propellers; flap count in Inspect. The Inspect hull text says "92 m by most accounts" although the length is shown as disputed elsewhere.

## Owner's rules

- Gates 1 to 3 are approved. Gate 4 (publishing) is not. Stop at every gate until the owner approves. Do not publish the site.
- Scroll down plays each shot at film speed to a resting point. Scroll up plays the same pictures backward in time. Something always moves at rest.
- Sea loops must repeat with no visible reset. The sea near the craft must blend gradually into the far sea. Both fixes must go into everything not yet rendered.
- Save as much already-rendered work as possible.
- 16 samples at 1920 wide for final frames. Cruise engines are on the tail. Chapter 6 is one unbroken trip. 7.4 is one take.
- Inspect uses finished pictures: 30 angles, 11 part close-ups, 5 wave heights. No live 3D.
- Mustard's YouTube video is credited at the end of the page as a major reference (done).
- Nothing 3D renders on the owner's laptop: no WebGL, Blender or live three.js, previews and headless browsers included. All 3D is rendered on GitHub runners. 2D finishing and encoding are fine anywhere.
- The only live 3D ever allowed is a final drag view. Ask before running it on the laptop, and drop it if it looks worse than the frames.
- Everything free: no paid tiers, trials or cards. No Kaggle.
- Cap of 150 machine-hours. Log hours after each run. If the work would pass 150, stop on GitHub and tell the owner to use CircleCI (they sign up and connect it themselves).
- Don't commit frames. Ask before adding any secret or publishing the site. The public repo is approved.
- Reference photos are for measuring only. Check the licence before publishing an image, and credit it.
- The KM is unarmed. Don't copy Mustard's shots, script, music or graphics.
- Commits use the repo's no-reply address. Put nothing private in the repo.
- How to talk to the owner: direct and short, lead with the answer, say what is wrong or unverified plainly, give confidence levels. Judge loops and the sea edge in motion at full size, never from contact sheets.

## Done in the last session

- Site player (`src/player.ts`, `src/main.ts`, `src/style.css`): old downloads are cancelled on a jump; a lost picture is never waited for; opened loop pictures are kept (no re-decoding every loop); a small still shows at once after a jump; the blurred backdrop behind text on light pages is replaced by a masked flat one.
- "File not found": builds no longer empty `dist` (`vite.config.js`). Cause on the owner's machine was never confirmed; this is the likely one.
- Drawn resting loops: now 72 pictures at 24 a second (were 24 at 8 a second, which looked like a frame drop). Rendered as `p5-loops`.
- Pictures for 4.3, chapter 5, 7.1, 7.2, chapters 8 to 10 (not 8.3), the transitions and Inspect angles and close-ups were built on the laptop. They are git-ignored, so rebuild them (below).
- `p4-11` recovered without rendering.

## Render batches

| Release | Holds | State |
|---|---|---|
| p4-61, 64, 67, 71, 73, 74, d1, d2, d3, t, t2 | frames the site uses | saved; listed per file in `cloud/frames.tsv` |
| p4-11 | Inspect angles 11.s and close-ups 11.p | saved (recovered) |
| p5-loops | drawn resting loops, 936 frames | rendered successfully; download and check |
| p4-83 | 7.5, 7.6, 8.3 (OLD sea) and small tests | at 19:25 UTC the 18 full-size jobs had finished and the small tests were running. Check the run (id 52574331226, run number 34). If the save step failed, recover it (below) |
| 11.w "Raise the sea" | 5 wave heights x 36 frames | not rendered. About 15 h as written. Must use the fixed sea |

## Hours

- Logged: 111.5 h (includes p5-loops, 0.4 h). p4-83 is not logged yet: estimate 22 h (13 h had run at 19:05 UTC).
- Forecast after p4-83: about 133.5 h, leaving about 16 h.
- 11.w alone is about 15 h. Re-rendering every sea resting loop at today's length is about 450 frames, about 20 h at 180 s a frame (rough, medium-low confidence; frames take 85 to 320 s). **The sea fix and 11.w do not both fit under the cap.** Longer loops cost more. Put this to the owner with the numbers, and prefer a 2D fix where it really works.
- Read the real total from the `ledger` release before queuing anything:

      curl -s https://api.github.com/repos/fahadroshan2007-stack/ekranoplan/releases/tags/ledger | grep -oE 'https://[^"]*/hours[^"]*\.csv' | sort -u | while read u; do curl -sL "$u"; echo; done | awk -F, 'NF>3{s+=$4}END{print s/3600}'

## Frames: download and rebuild

    python3 cloud/fetch.py                      # everything in cloud/frames.tsv into out/final and out/all
    python3 cloud/fetch.py p5-loops --wait
    python3 cloud/fetch.py p4-83 --wait
    python3 cloud/take.py p4-83 p5-loops        # checks them, reports jumps, links into out/all (run after fetch.py with no argument)
    python3 render/finish.py out/all public/f   # site pictures; skips ones already made
    node scripts/marks.mjs out/all              # label points into src/marks.json
    npx tsc --noEmit && npx vite build --outDir build/site --emptyOutDir
    node scripts/check.mjs                      # missing pictures, sizes, 3D code, dashes

After `take.py`, add the new files to `cloud/frames.tsv` (release, tab, file name) so a fresh checkout can rebuild.

Queue a render (only from `main`): `cloud/batch.sh <release> <reserved hours>` with job lines on stdin. The reserved hours must cover everything still running or queued. Batch files are in `cloud/batches/`.

Recover a run that rendered but failed to save: put `[{"run": <run id>, "number": <run number>, "release": "<name>", "log": <true if its hours-<number>-1.csv is missing from the ledger>}]` in `render/recover.json` and push.

GitHub's API allows 60 requests an hour without sign-in. Release downloads are not counted.

## Remaining tasks, in order

[browser] = needs the Windows hidden-Edge tests, deferred. Everything else can be done in the cloud.

1. Run the checks under "First, in the cloud".
2. Land `p5-loops` and `p4-83`. Rebuild all pictures and run the checks. Expected missing at that point: only the `wave` set.
3. Look at the new frames: 9.3 frame 22 showed a sudden jump (11x its neighbours) in `take.py`; 5.3 frame 13 jumps in brightness (probably the change to night). Check both, and check every new loop's join in motion at full size.
4. Sea loop reset, on one shot (6.2): try a 2D fix on the existing frames first (longer or motion-guided blending). Facts: Blender loops are 30 frames at 24 a second with 6 cross-faded (`LOOP`, `FADE` in `render/compose.py`); 7.2 and 8.3 use 60 frames at 12 a second; the waves are not periodic; the sea tile is 200 m (`ocean()` in `render/sea.py`) and streams at about 60 m/s. A true loop needs sea slide, wave motion, foam, spray, engines and craft motion to repeat after the same number of frames, and must join the shot's last frame. Say honestly if the 2D fix is not perfect.
5. Near and far sea, same shot: `ocean()` makes a wave mesh of 3x3 or 5x5 tiles, then a flat 60 km plane just below; `facets()` and `water()` handle the fade. For new renders fade wave height, colour, roughness and foam gradually well before the mesh edge, and test small on GitHub first. For finished frames try a 2D gradient correction from the known camera, with craft and spray masked.
6. **Gate:** make a short before and after clip at full size (a video file, no browser needed) plus the hours for all sea shots, and stop for the owner's approval.
7. After approval: apply to all sea shots and everything unrendered, including 11.w.
8. Cloud-safe site checks: first load under 5 MB and each chapter under 40 MB (`check.mjs`); no 3D code shipped; every number on the page against `content/facts.md`; text alternatives, reduced motion and keyboard by reading the code.
9. [browser] Every chapter jump, both scroll directions, rest 30 s in each chapter. In particular confirm the owner can get through chapters 7, 8 and 9: their report of being stuck at the fall was not reproduced once pictures were present.
10. [browser] Frame rate (aim 60, never under 30), memory on a full scroll (the player now keeps up to 64 opened pictures, about 370 MB at desktop size), phone layout, final design review.
11. **Gate 4:** ask before publishing.

## Untested

See "Browser test results" below for what was run before the move. Untested: both scroll directions after the player change, phone layout, reduced motion, keyboard, frame rate on real hardware, the new drawn loops on screen.

The browser tests are `scripts/drive.mjs` with `cloud/jumps.mjs`, `cloud/play.mjs` and `cloud/look.mjs`. They expect Edge on Windows. Note for whoever ports them: hidden Edge marks itself hidden after about 33 s and stops drawing, which looks exactly like the site freezing; `drive.mjs` now works around it.

## Browser test results

Hidden Edge, 1600x900, software drawing, 10 s rest per chapter, stopped part-way to make the move. 404s are the pictures not made yet.

```
ch 1 first 60 ms, rest 60 ms, per s 10.0 long-tasks 0, lost 0
ch 6 first 117 ms, rest 4825 ms, per s 24.0 long-tasks 0, lost 0
ch 2 first 129 ms, rest 1334 ms, per s 23.9 long-tasks 0, lost 0
ch 8 first 117 ms, rest 3475 ms, per s 10.0 long-tasks 0, lost 1
ch 3 first 84 ms, rest 10119 ms, per s 1.6 long-tasks 0, lost 49
ch 10 first 1718 ms, rest 4875 ms, per s 0.0 long-tasks 0, lost 49
```

Chapters not listed were not measured in this run. An earlier run without the browser workaround is not evidence either way.
