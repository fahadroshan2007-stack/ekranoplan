"""take.py <release>...: opens every full-size frame of a finished batch, links the good ones into out/all, reports broken files and sudden jumps per shot."""
import sys,os,json,glob,re,collections
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
def look(f):
    try:
        i=Image.open(f); w=i.size[0]; i=i.convert('L')
        return f,w,np.asarray(i.resize((96,54),Image.BOX),np.float32)
    except Exception as e: return f,0,str(e)[:60]
if __name__=='__main__':
    os.makedirs('out/all',exist_ok=True)
    fs=[f for r in sys.argv[1:] for f in glob.glob(f'out/final/{r}/*.png')]; shots=collections.defaultdict(dict); bad=[]; small=0
    with ProcessPoolExecutor(8) as p:
        for f,w,a in p.map(look,fs,chunksize=8):
            if not w: bad.append((f,a)); continue
            if w<1900: small+=1; continue
            for g in (f,f[:-3]+'json'):
                t='out/all/'+os.path.basename(g)
                if os.path.exists(g):
                    if os.path.exists(t): os.remove(t)
                    os.link(g,t)
            m=re.match(r'(?:blender|three)-(.+)-(\d+)\.png',os.path.basename(f)); shots[m[1]][int(m[2])]=a
    print(len(fs),'files',small,'small tests',len(bad),'broken',bad[:5])
    for s,d in sorted(shots.items()):
        k=sorted(d); gaps=[(a,b) for a,b in zip(k,k[1:]) if b-a>1]; pairs=[(b,np.abs(d[b]-d[a]).mean(),abs(d[b].mean()-d[a].mean())) for a,b in zip(k,k[1:]) if b-a==1]
        v=np.array([x[1] for x in pairs]); r=sorted([(round(float(v[i]/(np.median(np.r_[v[max(0,i-4):i],v[i+1:i+5]])+.15)),1),pairs[i][0],round(float(pairs[i][2]),2)) for i in range(len(v))],reverse=True)[:3] if len(v)>1 else []
        print(f'{s:9} {k[0]}-{k[-1]} n={len(k)} gaps={gaps[:4]} jumps(x,frame,bright)={r}')
