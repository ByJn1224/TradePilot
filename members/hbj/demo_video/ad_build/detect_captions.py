import cv2, numpy as np, json, sys
cap=cv2.VideoCapture(sys.argv[1]); fps=cap.get(5)
pill=np.array([72,61,58])
rows=[]; i=0
while True:
    ok,f=cap.read()
    if not ok: break
    if i%3==0:
        r=f[1058].astype(int); m=(np.abs(r-pill).sum(1)<20)
        xs=np.where(m)[0]
        bb=None; sig=None
        if len(xs)>200:
            x0,x1=xs.min(),xs.max()
            bb=(int(x0),int(x1))
            sig=cv2.resize(cv2.cvtColor(f[1060:1125,x0:x1],cv2.COLOR_BGR2GRAY),(64,8)).astype(int)
        rows.append((round(i/fps,3),bb,sig))
    i+=1
segs=[]
for t,bb,sig in rows:
    c=segs[-1] if segs else None
    same = c and ((bb is None and c['bb'] is None) or (bb and c['bb'] and abs(bb[0]-c['bb'][0])<6 and abs(bb[1]-c['bb'][1])<6 and np.abs(sig-c['sig']).mean()<12))
    if same: c['end']=t
    else: segs.append({'start':t,'end':t,'bb':bb,'sig':sig})
out=[{'start':s['start'],'end':s['end'],'bb':s['bb']} for s in segs if s['end']-s['start']>=0.15 or s['bb'] is None]
for o in out: print(o)
json.dump(out,open(sys.argv[2],'w'))
