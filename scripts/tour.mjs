// Checks a built or live site from the outside. PART=a|b|c|d picks a share of the work, so they can run side by side.
// a: chapters 1 to 6, b: chapters 7 to 11, c: scrolling both ways and sound, d: wave stops and the take-apart section (needs GL=1)
export default async ({ js, wait, wheel, rest, cdp, log }) => {
  const part = process.env.PART ?? 'a';
  const lost = () => js('__site.film.pics.failed');
  await js(`window.__bad=[];new PerformanceObserver(l=>l.getEntries().forEach(e=>{window.__n=(window.__n||0)+1;if(e.responseStatus>=400||(/\\.avif/.test(e.name)&&e.contentType&&e.contentType!=='image/avif'))__bad.push(e.responseStatus+' '+e.name)})).observe({type:'resource',buffered:true})`);
  await wait(1200);
  if (part === 'a' || part === 'b') for (const ch of part === 'a' ? [1, 2, 3, 4, 5, 6] : [7, 8, 9, 10, 11]) {
    const t = Date.now(); await js(`__site.go(${ch})`); const ok = await rest(20000); await wait(1500);
    log(`chapter ${ch}`, ok ? `at rest after ${Date.now() - t - 1500} ms` : 'NEVER RESTED', await js(`document.querySelector('.now span').textContent + ', shot ' + __site.film.frame`));
  }
  if (part === 'c') {
    await js('__site.go(6)'); await rest(20000);
    for (const d of [1, 1, 1, -1, -1, -1]) { const a = await js('__site.film.goal'); await wheel(d * 120); await wait(400); const ok = await rest(20000); log(d > 0 ? 'down' : 'up', a, '>', await js('__site.film.goal'), ok ? 'rested' : 'NEVER RESTED'); }
    await js(`window.__ctx=[];const C=AudioContext;window.AudioContext=class extends C{constructor(){super();__ctx.push(this)}};1`);
    await cdp('Runtime.evaluate', { expression: `document.querySelector('#sound').click()`, userGesture: true }); await wait(1500);
    log('sound:', await js(`document.querySelector('#sound').textContent + ', audio ' + (__ctx[0]?.state ?? 'none')`));
  }
  if (part === 'd') {
    await js('__site.go(11)'); await rest(20000); await wait(1500);
    for (let k = 0; k < 5; k++) {
      await js(`(()=>{const e=document.querySelector('#wav');e.value=String(0.3+${k}*0.925);e.dispatchEvent(new Event('input',{bubbles:true}))})()`);
      let got = ''; for (let i = 0; i < 100; i++) { await wait(100); got = await js('__site.lab.drawn'); if (got.startsWith(`wave/${k * 4}-`)) break; }
      log(`wave stop ${k + 1}`, await js(`document.querySelector('#wh').textContent`), got, got.startsWith(`wave/${k * 4}-`) ? 'ok' : 'NOT REACHED');
    }
    await js(`document.querySelector('#apart').scrollIntoView({behavior:'instant'})`); let ok = false; for (let i = 0; i < 200 && !ok; i++) { await wait(100); ok = await js('!!__site.apart.model'); }
    log('take-apart model', ok ? 'loaded' : 'MISSING'); const ids = await js(`[...document.querySelectorAll('[data-part]')].map(b=>b.dataset.part)`);
    for (const id of ids) { await js(`__site.apart.choose(null);__site.apart.choose('${id}')`); await wait(500); } log('parts opened', ids.length);
  }
  log('requests', await js('window.__n'), 'bad', JSON.stringify(await js('__bad')), 'lost pictures', await lost(), 'wider than window:', await js('document.documentElement.scrollWidth > innerWidth'));
};
