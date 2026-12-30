# Caspian Sea Monster

### [Open the site: ekranoplan.pages.dev](https://ekranoplan.pages.dev)

It opens in your browser. There is nothing to install.

[![The opening of the site. Click to open it](docs/opening.jpg)](https://ekranoplan.pages.dev)

This is a test and showcase of what Claude can do on the front end when it is free to use whatever technology suits the job.

It is a scroll-driven story about the KM, the Soviet ekranoplan that American analysts found in satellite photographs in the 1960s and nicknamed the Caspian Sea Monster. It had ten jet engines and a ship's hull, and it flew a few metres above the water. The site has 11 chapters: how the craft was spotted, who built it, how it flew, what was wrong with it, how it was lost in 1980, and what came after. At the end you can raise the sea under it and take it apart.

![Chapter 6: the front engines blow air under the wing](docs/front-engines.jpg)
![Chapter 4: why a wing works better close to the surface](docs/ground-effect.jpg)
![Raise the sea, with the waves at 4 m](docs/raise-the-sea.jpg)
![A front engine taken apart](docs/take-apart.jpg)

## How it works

Nearly everything you scroll through is a finished picture. Each shot was rendered ahead of time, saved as AVIF files and played on a 2D canvas. One scroll plays the next shot at film speed until it reaches a resting point, and there the sea and engines keep moving in a loop. Scrolling up plays the same pictures backward.

Each shot travels as one file, and the site loads the next two shots while you read. A shot only starts once it can play to the end without stopping. On a slow connection you wait a little longer at a resting point, with the sea still moving.

The take-apart section is the exception. It is a live 3D model that you can turn, and its code only loads when you get near it.

The sound is made in the browser from filtered noise. There are no recordings.

What it is built with:

- **Site:** TypeScript 7.1.2, Vite 8.4.6, plain HTML and CSS with no UI framework, Canvas 2D, Web Audio, and three.js 0.188.0 for the take-apart section only. The typeface is Archivo.
- **Pictures and models:** Python builds the KM's shape, Blender 5.2.6 renders the realistic shots, and three.js renders the drawn chapters. NumPy and Pillow finish the pictures. OpenCV makes the in-between heights for the wave slider.
- **Services:** GitHub Actions for rendering, GitHub Releases for the frames and the download, Cloudflare Pages for hosting, and Poly Haven for the skies.
- **Claude:** Claude Code in the desktop app, plus a cloud session. In the laptop session on 30 December, Claude Opus 5.6 ran the work and Claude Sonnet 5.6 subagents did parts of it in parallel.

## How it got here

There were four gates where work stopped until I approved it: the mockups, the 3D model, every shot, and publishing.

I rejected the first model of the KM because it didn't look like the real craft. Claude rebuilt it by marking landmarks in old photographs, working out where each camera had stood, and comparing renders with the photographs side by side. The shots then went through several rounds, which brought true-scale craft, better sea and spray, and a rebuilt crash scene.

Rendering ran on GitHub's machines so nothing heavy had to run on my laptop. I set a limit of 150 machine-hours, and it used 141.7.

At first, scrolling scrubbed through the frames and it looked like stop motion. That is why shots now play at film speed. The last round removed a hiss from the opening and ghosting from the wave slider, and added the take-apart section. After the site went live, playback kept freezing, because every picture was a separate download, about 4,900 in all. They now come in 79 files.

| | |
|---|---|
| First commit to final approval | 28 to 30 December 2026 |
| Commits | about 120 |
| Story | 11 chapters, 39 shots, 5 transitions |
| Rendered frames behind the site | 4,684 (2,208 from Blender, 2,476 from three.js) |
| Pictures in the 960-wide set | 4,886 |
| Sources listed | 28 |
| Questions where the page shows sources disagreeing | 13 |
| Take-apart model | 9 parts, 60 labelled pieces, 2.1 MB |
| Code | about 1,500 lines in `src/` and 6,500 in `render/`, many of them long |

## What is accurate and what is not

Every claim is listed with its source in [content/facts.md](content/facts.md). Where sources disagree, the page usually shows both answers.

- No drawing of the KM's inside was found. Of the 60 pieces in the take-apart model, 26 are documented, 10 are borrowed from its relatives the Lun and the Orlyonok, 13 are typical for this kind of craft, and 11 are our own estimate. Each piece says which. Frame, rib and blade counts are illustrative.
- In the wave slider, the scale holds only up to 2.1 m. The 3.1 m and 4 m pictures were swapped on purpose to show the spray building.
- Sources disagree on which way the craft rolled in the 1980 crash. The site says left, from Old Machine Press. Vodnyimir says it fell on its right wing. The page does not mention that disagreement.
- The site has not been tested on a real phone, only in a phone-sized browser window.
- The film pictures are 960 pixels wide, so they look a little soft on a large screen.

## For developers

You only need this if you want to change the site or run your own copy. [docs/BUILD.md](docs/BUILD.md) covers running it offline, building it from source and deploying an update.

## Credits and licences

**Major reference: [What Happened To Giant Ekranoplans?](https://www.youtube.com/watch?v=yVdH_dYlVB8) by Mustard on YouTube.** Much of the 3D model was worked out from screenshots of this film, including the colours, the paint layout and the engine intakes, and then checked against old photographs of the KM. It is also one of the main sources for the story.

- Satellite photograph of Kaspiysk, 19 March 1968: National Reconnaissance Office, public domain. Rotated and cropped.
- Boeing 707 model: copyright 2013 M. Kraus, Lake of Constance Hangar, GPL version 3 or later. It was changed for this site on 29 December 2026. The source and the changes are in [render/models/b707](render/models/b707).
- Sky photographs: Poly Haven (CC0), by Greg Zaal and Sergej Majboroda, with sky edits by Jarod Guest.
- Dimensions checked against a three-view drawing by Kilyann Le Hen, CC BY 4.0.
- Typeface: Archivo, SIL Open Font License.
- three.js, MIT.

The code, the KM model, the text and the other pictures are under the [MIT licence](LICENSE). The 707 model and the pictures that show it stay under the GPL. [LICENSE-EXCEPTIONS.md](LICENSE-EXCEPTIONS.md) lists everything the MIT licence does not cover.
