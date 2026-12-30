// Counts freezes: plays STOPS stops from stop number AT, forward (DIR=1) or back (DIR=-1), resting REST ms at each, and looks for gaps between drawn pictures.
// AT=20 STOPS=3 DIR=1 REST=1500 URL_BASE=... node scripts/drive.mjs scripts/stalls.mjs
// LAT=150 MBIT=10 slows the network, CPU=4 the processor. A wait at a stop, with the sea still moving, is listed apart: it is not a freeze.
// Keep a run under 30 s: hidden Edge drops to one frame a second after about 33 s, which looks like freezing.
export default async ({ js, wait, rest, cdp, log }) => {
  const { AT = 20, STOPS = 3, DIR = 1, REST = 1500, LAT, MBIT = 20, CPU } = process.env, t0 = Date.now();
  if (LAT) { await cdp('Network.enable'); await cdp('Network.emulateNetworkConditions', { offline: false, latency: +LAT, downloadThroughput: MBIT * 125000, uploadThroughput: 1e6 }); }
  if (CPU) await cdp('Emulation.setCPUThrottlingRate', { rate: +CPU });
  await js(`(()=>{const r=__site.RESTS[${AT}],s=__site.SHOTS[r.i];__site.film.cut(r.i,${AT});scrollTo(0,r.pos*8);__site.film.log=[]})()`);
  const first = Date.now(), ok = await rest(20000); let why = ok ? '' : 'first stop not reached '; const jump = Date.now() - first; await wait(+REST);
  for (let k = 0; k < +STOPS && Date.now() - t0 < 27000; k++) { const g = await js('__site.film.goal'); await js(`__site.step(${DIR})`); if (await js('__site.film.goal') === g) break; await wait(100); const t = Date.now(); let there = false; while (!there && Date.now() - t < 15000) { there = await js('__site.film.resting && __site.film.stop === __site.film.goal'); if (!there) await wait(60); } if (!there) why += `stop ${k} not reached `; await wait(+REST); }
  const r = await js(`(()=>{const l=__site.film.log,calm=['7.3','7.4','T10-11'],S=__site.SHOTS,d=l.slice(1).map((x,i)=>[x[0]-l[i][0],l[i][1],x[1]]).filter(x=>{const[a,k]=x[1].split('/');return !(calm.includes(a)&&+k===S.find(s=>s.id===a).f)}),jump=d.find(x=>/\\/[01]$/.test(x[1])),big=d.filter(x=>x[0]>150&&x!==jump).sort((a,b)=>b[0]-a[0]);
    const w=__site.film.waits;return {pictures:l.length,faults:__site.film.pics.faults.join('; '),start:Math.round(jump?.[0]??0),freezes:big.length,worst:Math.round(Math.max(0,...d.filter(x=>x!==jump).map(x=>x[0]))),where:big.slice(0,3).map(x=>Math.round(x[0])+' '+x[1]+'>'+x[2]).join(', '),waits:w.slice(1).join(' '),failed:__site.film.pics.failed,mbit:+(__site.film.pics.speed*8/1000).toFixed(1)}})()`);
  log(`stop ${AT} ${+DIR > 0 ? 'on' : 'back'}: freezes ${r.freezes} | worst gap ${r.worst} ms | waits ${r.waits || '-'} | jump ${jump}, first picture held ${r.start} ms | failed ${r.failed} | ${r.mbit} Mbit/s | ${((Date.now() - t0) / 1000).toFixed(0)} s ${why}${r.where} ${r.faults}`);
};
