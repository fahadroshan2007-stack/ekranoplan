// LOOK="3.2,3.3" : stops at each shot and takes a picture of the page
export default async ({ js, shot, wait, rest, log, w }) => { for (const id of process.env.LOOK.split(',')) {
  await js(`__site.film.cut(__site.SHOTS.findIndex(s=>s.id==='${id}'),__site.RESTS.findIndex(r=>!r.open&&__site.SHOTS[r.i].id==='${id}'));scrollTo(0,__site.film.rest.pos*8)`);
  await wait(250); const ok = await rest(12000); await wait(700); log(id, ok); await shot(`out/look${w}-${id}.png`); } };
