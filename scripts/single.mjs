// Packs the built mockup into one file that opens with a double-click: mockup.html
import fs from 'node:fs';
import path from 'node:path';
const D = 'dist', b64 = (f, t) => `data:${t};base64,${fs.readFileSync(path.join(D, f)).toString('base64')}`;
let html = fs.readFileSync(`${D}/index.html`, 'utf8');
const js = html.match(/src="(\/assets\/[^"]+\.js)"/)[1], css = html.match(/href="(\/assets\/[^"]+\.css)"/)[1];
const style = fs.readFileSync(D + css, 'utf8').replace(/url\(["']?(\/assets\/[^)"']+\.woff2)["']?\)/g, (_, f) => `url(${b64(f, 'font/woff2')})`);
const code = fs.readFileSync(D + js, 'utf8').replaceAll('/ref/kh8-kaspiysk-1968.jpg', b64('ref/kh8-kaspiysk-1968.jpg', 'image/jpeg')).replaceAll('</script', '<\\/script');
html = html.replace(/\s*<script type="module"[^>]*><\/script>/, '').replace(/\s*<link rel="stylesheet"[^>]*>/, () => `\n<style>${style}</style>`)
  .replace('</body>', () => `<script>window.MOTION = 'on'</script>\n<script type="module">${code}</script>\n</body>`);
if (/["'(]\/(assets|ref)\//.test(html)) throw new Error('a file was left outside the page');
fs.writeFileSync('mockup.html', html);
console.log(`mockup.html, ${(html.length / 1048576).toFixed(2)} MB`);
