// Old hashed files are left in place, so a page that is open while the site is rebuilt never asks for a file that is gone.
// Tests build into build/site instead: npx vite build --outDir build/site --emptyOutDir
export default { build: { emptyOutDir: false } };
