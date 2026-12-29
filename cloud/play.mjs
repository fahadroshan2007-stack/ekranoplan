// A=6.1 B=6.7 DIR=1|-1 : plays from A to B by the wheel, counts skipped, repeated and backward pictures
export default async ({ js, wait, wheel, rest, log }) => {
  const { A, B, DIR } = process.env, d = +DIR, ri = (id) => js(`__site.RESTS.findIndex(r=>!r.open&&!r.lab&&__site.SHOTS[r.i].id==='${id}')`), a = await ri(A), b = await ri(B);
  await js(`__site.film.cut(__site.RESTS[${a}].i,${a});scrollTo(0,__site.film.rest.pos*8)`); await wait(250); await rest(20000); await wait(900); await js('__site.film.log=[]');
  for (let g = a; g !== b; g += d) { await wheel(d * 120); await wait(300); if (!(await rest(14000))) log('no rest at', g); await wait(250); }
  log(A, B, JSON.stringify(await js(`(()=>{const l=__site.film.log,S=__site.SHOTS,dt=l.slice(1).map((x,i)=>x[0]-l[i][0]).sort((a,b)=>a-b);let skip=0,back=0,worst=0;const sk=[];
    for(let i=1;i<l.length;i++){const [s,k]=l[i][1].split('/'),[t,j]=l[i-1][1].split('/'),f=S.find(q=>q.id===s)?.f;if(f===undefined||s!==t||+k>f||+j>f)continue;const e=(k-j)*${d};if(e<0)back++;if(e>1){skip+=e-1;sk.push(l[i-1][1]+'>'+k)}}
    return {shown:l.length,skip,back,where:sk.slice(0,6),median:+dt[dt.length>>1].toFixed(0),p95:+dt[Math.floor(dt.length*.95)].toFixed(0),max:+dt.at(-1).toFixed(0),slow:dt.filter(x=>x>150).length,failed:__site.film.pics.failed}})()`)));
};
