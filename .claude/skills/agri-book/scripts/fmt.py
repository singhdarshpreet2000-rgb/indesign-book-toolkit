"""fmt.py : formatting used in the publisher's samples vs our chapters: per style the local paragraph overrides, sizes, tables."""
import zipfile,re,sys,glob
from collections import Counter,defaultdict
from lxml import etree as ET
def read(f):
    z=zipfile.ZipFile(f); P=defaultdict(Counter); C=defaultdict(Counter); T=Counter(); n=Counter()
    for s in z.namelist():
        if not s.startswith('Stories/'): continue
        r=ET.fromstring(z.read(s))
        for p in r.iter('ParagraphStyleRange'):
            st=p.get('AppliedParagraphStyle').split('/')[-1]; k=len([b for b in p.iter('Br') if next(a for a in b.iterancestors('ParagraphStyleRange')) is p]) or 1; n[st]+=k
            o=[]
            for a in ('LeftIndent','FirstLineIndent','SpaceBefore','SpaceAfter','Justification','BulletsAndNumberingListType','Hyphenation'):
                if p.get(a) is not None: o.append('%s=%s'%(a,p.get(a)[:12]))
            P[st][' '.join(o) or '(style only)']+=k
            for c in p.findall('CharacterStyleRange'):
                C[st]['%s/%s'%(c.get('PointSize') or '-',c.get('FontStyle') or '-')]+=sum(len(x.text or '') for x in c.findall('Content'))
        for c in r.iter('Cell'):
            T['inset %s/%s fill %s %s'%(c.get('TextTopInset'),c.get('TextLeftInset'),c.get('FillColor'),c.get('AppliedCellStyle','').split('/')[-1])]+=1
    return n,P,C,T
def show(name,fs):
    N=Counter();PP=defaultdict(Counter);CC=defaultdict(Counter);TT=Counter()
    for f in fs:
        n,P,C,T=read(f); N+=n; TT+=T
        for k in P: PP[k]+=P[k]; CC[k]+=C[k]
    print('=====',name); tot=sum(N.values())
    for s,c in N.most_common(14):
        print('%-13s %4.1f%%'%(s,100*c/tot),'|',' ; '.join('%s %d%%'%(a,100*b/sum(PP[s].values())) for a,b in PP[s].most_common(5)),'|',' '.join('%s %d%%'%(a,100*b/max(1,sum(CC[s].values()))) for a,b in CC[s].most_common(4)))
    print('cells',TT.most_common(5))
if __name__=='__main__':
    show('publisher sample 2',['c2/sample.idml']); show('publisher sample 1',['c1/sample.idml'])
    show('ours',glob.glob('gen/t*_*.idml'))
    show('publisher MCQ',['c5/sample.idml']); show('our MCQ',glob.glob('gen/mcq*.idml'))
