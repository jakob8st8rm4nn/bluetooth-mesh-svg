import re

def samples(d):
    tokens=re.findall(r'[MCLQ]|-?\d+(?:\.\d+)?(?:e[+-]?\d+)?',d)
    p=None; i=0
    while i<len(tokens):
        op=tokens[i]; i+=1; n={'M':1,'L':1,'Q':2,'C':3}[op]; q=[tuple(map(float,tokens[i+j:i+j+2])) for j in range(0,n*2,2)]; i+=n*2
        if op=='M': p=q[0]; yield p; continue
        start=p; dist=sum(((a[0]-b[0])**2+(a[1]-b[1])**2)**.5 for a,b in zip([p]+q,q)); steps=max(2,int(dist/3)+1)
        for k in range(1,steps+1):
            t=k/steps; pts=[start]+q
            while len(pts)>1: pts=[tuple((1-t)*a[j]+t*b[j] for j in (0,1)) for a,b in zip(pts,pts[1:])]
            yield pts[0]
        p=q[-1]

def rect(e):
    x,y,w,h=[float(e.attrib[k]) for k in ('x','y','width','height')]; return x,y,x+w,y+h

def overlap(a,b,pad=0): return a[0]<b[2]+pad and a[2]>b[0]-pad and a[1]<b[3]+pad and a[3]>b[1]-pad

