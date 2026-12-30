// README pictures. OUT=<folder> GL=1 node scripts/drive.mjs scripts/pictures.mjs 1600 900
const OUT = process.env.OUT ?? 'build/shots';
export default async ({ js, shot, wait, rest, log }) => {
  await rest(20000); await wait(2500); await shot(`${OUT}/opening.png`);
  for (const id of ['5.1a', '6.2', '4.2', '3.3', '7.4']) {
    await js(`(()=>{const g=__site.RESTS.findIndex(r=>!r.open&&!r.lab&&__site.SHOTS[r.i].id==='${id}');__site.film.cut(__site.RESTS[g].i,g);scrollTo(0,__site.RESTS[g].pos*8)})()`);
    log(id, await rest(20000)); await wait(1800); await shot(`${OUT}/${id}.png`);
  }
  await js('__site.go(11)'); await rest(20000); await wait(1200);
  await js(`(()=>{const e=document.querySelector('#wav');e.value='4';e.dispatchEvent(new Event('input',{bubbles:true}))})()`);
  for (let i = 0; i < 100 && !(await js('__site.lab.drawn')).startsWith('wave/16-'); i++) await wait(100); await wait(600); await shot(`${OUT}/waves.png`);
  await js(`document.querySelector('#apart').scrollIntoView({behavior:'instant'})`); for (let i = 0; i < 200 && !(await js('!!__site.apart.model')); i++) await wait(100);
  await wait(600); await js('__site.apart.still = true'); await shot(`${OUT}/apart-whole.png`);
  const ids = await js(`[...document.querySelectorAll('[data-part]')].map(b=>b.dataset.part)`); log(ids.join(' '));
  const id = ids.find((x) => /front|lift|nose|fwd/.test(x)) ?? ids[0]; await js(`__site.apart.choose('${id}')`); await wait(1500); await shot(`${OUT}/apart-engine.png`);
};
