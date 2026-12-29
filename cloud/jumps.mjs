// CH=1,2,3 REST=30 : jumps to each chapter, times the first real picture and the arrival, then watches it rest
export default async ({ js, wait, log }) => {
  const chs = (process.env.CH ?? '1,6,2,8,3,10,4,7,5,9,11,1').split(',').map(Number), secs = +(process.env.REST ?? 30);
  await wait(1500); await js(`window.__long=[];new PerformanceObserver(l=>l.getEntries().forEach(e=>__long.push(e.duration))).observe({entryTypes:['longtask']})`);
  for (const ch of chs) {
    const t = Date.now(); await js(`__site.go(${ch})`); let first = null, rest = null;
    while (Date.now() - t < 30000) { const q = await js(`(()=>{const f=__site.film;return [f.frame, f.resting, f.shown]})()`); if (first === null && q[0]) first = Date.now() - t; if (q[1] && q[0]) { rest = Date.now() - t; break; } await wait(50); }
    await js('__site.film.log=[];__long.length=0'); await wait(secs * 1000);
    const r = await js(`(()=>{const f=__site.film,l=f.log,dt=l.slice(1).map((x,i)=>x[0]-l[i][0]).sort((a,b)=>a-b);return {shot:__site.SHOTS[f.rest.i].id,head:f.head,pics:l.length,median:dt.length?Math.round(dt[dt.length>>1]):0,p99:dt.length?Math.round(dt[Math.floor(dt.length*.99)]):0,max:dt.length?Math.round(dt.at(-1)):0,long:__long.length,worst:Math.round(Math.max(0,...__long)),failed:f.pics.failed,lost:f.pics.lost.size,open:f.pics.open.size}})()`);
    log(`ch ${ch} first ${first} ms, rest ${rest} ms, per s ${(r.pics / secs).toFixed(1)}`, JSON.stringify(r));
  }
};
