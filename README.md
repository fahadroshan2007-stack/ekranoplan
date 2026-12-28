# Caspian Sea Monster

A scroll-driven site about the KM, the Soviet ekranoplan that American analysts spotted in satellite photographs in the 1960s.

The picture you scroll through is a set of finished frames. The craft is modelled in Python and rendered with Blender. The drawing-style chapters are rendered with three.js. Both run on GitHub Actions from the code in this repository.

- `src/` is the site.
- `content/facts.md` lists each claim with its source and how sure we are of it.
- `content/shots.md` lists every shot with its camera move and frame count.

## Run it

    npm install
    npm run dev

## Picture credit

`public/ref/kh8-kaspiysk-1968.jpg` is a declassified United States satellite photograph. See `content/facts.md` for the source.
