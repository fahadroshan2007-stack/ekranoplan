// The picture shown when the link is shared. OUT=build node scripts/drive.mjs scripts/preview.mjs 1200 630, then save it as public/preview.jpg
export default async ({ js, shot, wait, rest }) => {
  for (const id of (process.env.IDS ?? '6.5').split(',')) {
    await js(`(()=>{document.head.insertAdjacentHTML('beforeend','<style>.bar,.rail,.scrim,#story,#lay,.paper,.open p{visibility:hidden!important}.open{opacity:1!important}.open::before{background:none!important}.open h1{font-size:72px!important;position:fixed;left:48px;bottom:40px;margin:0;text-shadow:0 2px 24px #06161bcc}</style>');const g=__site.RESTS.findIndex(r=>!r.open&&!r.lab&&__site.SHOTS[r.i].id==='${id}');__site.film.cut(__site.RESTS[g].i,g);scrollTo(0,__site.RESTS[g].pos*8)})()`);
    await rest(20000); await wait(500); await shot(`${process.env.OUT ?? 'build'}/preview-${id}.png`);
  }
};
