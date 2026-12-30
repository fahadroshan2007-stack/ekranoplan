// Pictures of the take-apart section: whole craft, then every part named in PARTS (all by default) once it is open. GL=1 node scripts/drive.mjs scripts/apart-look.mjs
const OUT = process.env.OUT ?? 'out/look';
export default async ({ js, shot, wait, log, w }) => {
  await js(`document.querySelector('#apart').scrollIntoView({ behavior: 'instant' }); 1`);
  let ok = false; for (let i = 0; i < 150 && !ok; i++) { await wait(100); ok = await js('!!__site.apart.model'); }
  log('model', ok, await js(`document.querySelector('.ap-note').textContent`)); await wait(600);
  await js('__site.apart.still = true; 1'); await wait(300); await shot(`${OUT}/${w}-whole.png`);
  const ids = process.env.PARTS?.split(',') ?? await js(`[...document.querySelectorAll('[data-part]')].map((b) => b.dataset.part)`);
  for (const id of ids) { await js(`__site.apart.choose(null); __site.apart.choose('${id}'); 1`); await wait(700); await shot(`${OUT}/${w}-${id}.png`); }
};
