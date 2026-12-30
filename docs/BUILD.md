# Run, build and deploy

To just look at the site, open https://ekranoplan.pages.dev. Nothing on this page is needed for that.

## Run it offline

Download [ekranoplan-site.zip](https://github.com/fahadroshan2007-stack/ekranoplan/releases/download/site-1.1/ekranoplan-site.zip) (78 MB) and unzip it. You need [Node.js](https://nodejs.org). On Windows, open `Start.bat`. On Mac or Linux, run `node serve.mjs`. The site opens at http://127.0.0.1:8080.

## Rebuild it from source

A clone has no pictures, because they are too large for git. The quick way is to take them from the download:

1. Clone the repo and run `npm ci`.
2. Unzip `ekranoplan-site.zip` and copy its `site/p` and `site/f` folders into `public`.
3. Run `npm run dev` to work on it, or `npx vite build --outDir build/site --emptyOutDir` to build it.
4. Run `node scripts/check.mjs` to check the build.

Each file in `public/p` is a pack: all the pictures of one shot, one after another. `src/packs.json` lists the packs and the size of every picture in them, so the two must match.

To make the pictures from the rendered frames instead, you need [uv](https://docs.astral.sh/uv/) and at least 10 GB of free disk space. `cloud/fetch.py` downloads the frames into `out/all`, and `render/finish.py` turns them into site pictures.

There is one trap. `render/finish.py` writes 5 wave heights, and `render/waves.py` turns those into the 17 the site uses, **with the same file names**. Finish the waves into a folder of their own, never point both scripts at the same one, and run `waves.py` last:

    uv run --with numpy --with "pillow>=11.3" render/finish.py out/all public/f
    uv run --with numpy --with "pillow>=11.3" render/finish.py out/all out/wave5 11.w
    uv run --with numpy --with opencv-python-headless --with "pillow>=11.3" render/waves.py out/wave5/1600/wave public/f/1600/wave 1600
    uv run --with numpy --with opencv-python-headless --with "pillow>=11.3" render/waves.py out/wave5/1600/wave public/f/960/wave 960

Then run `node scripts/pack.mjs`. It puts the pictures into packs and writes `src/packs.json`. The site only loads the packs.

Rendering new frames is a separate job. Pushing a change to `render/queue.json`, `render/views.json` or `render/recover.json` starts one on GitHub Actions.

## Deploy an update

The pictures are not in git, so the site is uploaded from a computer that has them.

1. If any pictures changed, run `node scripts/pack.mjs`. A changed pack gets a new name, so nobody is shown an old one.
2. Build and check as above.
3. Sign in once with `npx wrangler login`. To try the update on a test address first, run `npx wrangler pages deploy build/site --project-name ekranoplan --branch test`, which puts it at https://test.ekranoplan.pages.dev.
4. Set `URL_BASE` to that address, then run `node scripts/drive.mjs scripts/tour.mjs` to check that everything loads and `node scripts/drive.mjs scripts/stalls.mjs` to look for freezes. The top of each script lists its settings.
5. Deploy again with `--branch main` to update the live site. For about half a minute Cloudflare may serve a mix of old and new files, so wait before testing.
