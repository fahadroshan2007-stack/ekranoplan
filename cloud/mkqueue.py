"""queue.py <release> <keep> then lines on stdin: name|by|samples|width|draft|split|items"""
import json,sys
jobs=[]
for l in sys.stdin:
    l=l.strip()
    if not l: continue
    name,by,s,w,d,n,items=l.split('|'); items=items.split(); n=int(n)
    for i in range(n):
        if items[i::n]: jobs.append({'by':by,'name':f'{name}-{i}','items':' '.join(items[i::n]),'samples':int(s),'width':int(w),'draft':d=='1'})
json.dump({'release':sys.argv[1],'keep':sys.argv[2]=='1','jobs':jobs},open('render/queue.json','w',newline='\n'),indent=1); print(len(jobs),'jobs')
