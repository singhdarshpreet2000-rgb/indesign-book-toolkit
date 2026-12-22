import sys,glob,collections;sys.path.insert(0,'scripts')
from peek import *
C=collections.Counter
bul=C();ps=[];box=C();fmt=C();rs=[];plain=[]
for f in sorted(glob.glob('../../new_mcq_normal_book_data/*/*.docx')):
    if 'MCQ' in f: continue
    k=f.split('/')[-1][:14]
    z=zipfile.ZipFile(f);b=ET.fromstring(z.read('word/document.xml')).find('w:body',N)
    nx=ET.fromstring(z.read('word/numbering.xml'))
    ab={a.get(W+'abstractNumId'):a for a in nx.findall('w:abstractNum',N)}
    nm={n.get(W+'numId'):ab[g(n,'w:abstractNumId')] for n in nx.findall('w:num',N)}
    for p in b.iter(W+'p'):
        if any(a.tag=='{%s}Fallback'%N['mc'] for a in p.iterancestors()): continue
        t=''.join(x.text or '' for x in p.iter(W+'t')).strip()
        pp=p.find('w:pPr',N)
        intb='T' if any(a.tag==W+'tbl' for a in p.iterancestors()) else ('X' if any(a.tag==W+'txbxContent' for a in p.iterancestors()) else 'B')
        np=pp.find('w:numPr',N) if pp is not None else None
        if np is not None and g(np,'w:numId') in nm:
            for l in nm[g(np,'w:numId')].findall('w:lvl',N):
                if l.get(W+'ilvl')==(g(np,'w:ilvl') or '0'):
                    bul[(intb,g(l,'w:numFmt'),g(l,'w:lvlText'),g(l,'w:rPr/w:rFonts','ascii'),g(np,'w:ilvl'),g(l,'w:rPr/w:b'),g(l,'w:rPr/w:shd','fill'))]+=1
        if pp is not None and pp.find('w:shd',N) is not None and intb!='T': ps.append((k,intb,g(pp,'w:shd','fill'),t[:60]))
        if intb=='B':
            r=[x for x in p.findall('w:r',N) if ''.join(q.text or '' for q in x.iter(W+'t')).strip()]
            sh=[x for x in r if x.find('w:rPr/w:shd',N) is not None and g(x,'w:rPr/w:shd','fill') not in('auto','FFFFFF')]
            if sh: rs.append((k,'%d/%d'%(len(sh),len(r)),'num' if np is not None else '-',g(sh[0],'w:rPr/w:shd','fill'),t[:60]))
            elif np is None and t and len(t)<90 and (pp is None or pp.find('w:shd',N) is None): plain.append((k,all(x.find('w:rPr/w:b',N) is not None for x in r),g(pp,'w:jc') if pp is not None else None,t[:80]))
        if intb=='X' and t[:3] and ord(t[0])>0x2500: box[t[:32]]+=1
for x in bul.most_common(45): print(x)
print('PSHD',len(ps)); print(C(x[1:3] for x in ps)); [print(x) for x in ps[::14]]
print('RSHD',len(rs),C(x[1:4] for x in rs)); [print(x) for x in rs[::7]]
print('BOX',box)
print('PLAIN',len(plain)); [print(x) for x in plain[::4]]
