"""likely typos: words used once that are one letter away from a word the book uses 4+ times and that no dictionary knows"""
import sys,glob,re; sys.path.insert(0,'scripts'); from verify import docx; from collections import Counter
D=set(w.strip().lower() for w in open('/usr/share/dict/words')); C=Counter(); W_={}
for f in sorted(glob.glob('../../new_mcq_normal_book_data/*/*.docx')):
    for p in docx(f)[0]:
        for w in re.findall(r'[A-Za-z]{6,}',p):
            l=w.lower(); C[l]+=1; W_.setdefault(l,(f.split('/')[-1][:-5],p,w))
F=[w for w in C if C[w]>=4]; ab='abcdefghijklmnopqrstuvwxyz'
kn=lambda w: w in D or any(w.endswith(s) and (w[:-len(s)] in D or w[:-len(s)]+'e' in D or w[:-len(s)]+'y' in D) for s in('s','es','ed','ing','ies','er','ly','al','d','r'))
F=set(F)|{w for w in D if w in C}
for w in sorted(C):
    if C[w]<=2 and not kn(w) and W_[w][2][0].islower():
        e={w[:i]+w[i+1:] for i in range(len(w))}|{w[:i]+c+w[i+1:] for i in range(len(w)) for c in ab}|{w[:i]+c+w[i:] for i in range(len(w)+1) for c in ab}|{w[:i]+w[i+1]+w[i]+w[i+2:] for i in range(len(w)-1)}
        h=[x for x in e&F if x!=w and x+'s'!=w and x!=w+'s']
        if h: i=W_[w][1].find(W_[w][2]); print('%s | %s -> %s? | …%s…'%(W_[w][0][:40],w,max(h,key=lambda x:C[x]),W_[w][1][max(0,i-25):i+30]))
