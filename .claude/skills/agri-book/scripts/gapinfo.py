import sys,re,json
sys.path.insert(0,'scripts'); sys.argv=sys.argv[:1]; import fill
cur=None
for l in open('out/pass.log'):
    m=re.match(r'(t\d+_\d) OK',l)
    if m: cur=m.group(1); J,B,top,act,R=fill.load(cur); o=J['order']; continue
    m=re.match(r'PAGE-GAP p(\d+) (\d+)',l)
    if m:
        p=int(m.group(1)); n=next(i for i,b in enumerate(o) if act[b]>=p)
        print(cur,'p%d gap %s'%(p,m.group(2)),'|| before',B[o[n-1]]['k'],'||',' + '.join('%s(%d%s)%s'%(B[b]['k'],B[b]['h'],' r'+'/'.join('%d'%x for x in B[b]['rows'][:3]) if B[b]['rows'] else '',B[b]['tx'][:18].replace('\n','/')) for b in o[n:n+5]))
