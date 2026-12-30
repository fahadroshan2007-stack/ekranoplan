# Run, build and deploy

To just look at the site, open https://ekranoplan.pages.dev. Nothing on this page is needed for that.

## Run it offline

Download [ekranoplan-site.zip](https://github.com/fahadroshan2007-stack/ekranoplan/releases/download/site-1.0/ekranoplan-site.zip) (78 MB) and unzip it. You need [Node.js](https://nodejs.org). On Windows, open `Start.bat`. On Mac or Linux, run `node serve.mjs`. The site opens at http://127.0.0.1:8080.

## Rebuild it from source

A clone has no pictures, because they are too large for git. The quick way is to take them from the download:

1. Clone the repo and run `npm ci`.
2. Unzip `ekranoplan-site.zip` and copy its `site/f` folder to `public/f`.
3. Set the environment variable `VITE_WIDE` to `960`, so the site asks for the 960-wide film pictures.
4. Run `npm run dev` to work on it, or `npx vite build --outDir build/site --emptyOutDir` to build it.

`node scripts/check.mjs` checks a build. With only these pictures it reports the 1600-wide film pictures as missing, which is expected.

To make the pictures from the rendered frames instead, you need [uv](https://docs.astral.sh/uv/) and at least 10 GB of free disk space. `cloud/fetch.py` downloads the frames into `out/all`, and `render/finish.py` turns them into site pictures.

There is one trap. `render/finish.py` writes 5 wave heights, and `render/waves.py` turns those into the 17 the site uses, **with the same file names**. Finish the waves into a folder of their own, never point both scripts at the same one, and run `waves.py` last:

    uv run --with numpy --with "pillow>=11.3" render/finish.py out/all public/f
    uv run --with numpy --with "pillow>=11.3" render/finish.py out/all out/wave5 11.w
    uv run --with numpy --with opencv-python-headless --with "pillow>=11.3" render/waves.py out/wave5/1600/wave public/f/1600/wave 1600
    uv run --with numpy --with opencv-python-headless --with "pillow>=11.3" render/waves.py out/wave5/1600/wave public/f/960/wave 960

Rendering new frames is a separate job. Pushing a change to `render/queue.json`, `render/views.json` or `render/recover.json` starts one on GitHub Actions.

## Deploy an update

The pictures are not in git, so the site is uploaded from a computer that has them.

1. Build with `VITE_WIDE` set to `960`, as above, and run `scripts/check.mjs`.
2. If you remade the wave pictures, raise `?v=2` in `src/player.ts` first. Browsers keep pictures for a week (`public/_headers`), so other remade pictures can also look old for that long.
3. Sign in once with `npx wrangler login`, then run `npx wrangler pages deploy build/site --project-name ekranoplan --branch main`.
4. Test the live site by setting `URL_BASE` to its address and running `node scripts/drive.mjs scripts/tour.mjs`. The top of `scripts/tour.mjs` lists its four parts.
