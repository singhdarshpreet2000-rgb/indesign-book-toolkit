import zipfile,re,glob,sys,collections
from lxml import etree as ET
N={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','mc':'http://schemas.openxmlformats.org/markup-compatibility/2006','wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing','v':'urn:schemas-microsoft-com:vml','o':'urn:schemas-microsoft-com:office:office','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships','wps':'http://schemas.microsoft.com/office/word/2010/wordprocessingShape'}
W='{%s}'%N['w']
def g(e,p,a='val'):
    x=e.find(p,N); return None if x is None else x.get(W+a,'1')
def rt(p):
    o=''
    for r in p.iter(W+'r','{%s}oMath'%N['m']):
        if any(a.tag==W+'txbxContent' for a in r.iterancestors()) and not any(a.tag==W+'txbxContent' for a in p.iterancestors()): continue
        if r.tag.endswith('oMath'): o+='<<M:%s>>'%''.join(t.text or '' for t in r.iter('{%s}t'%N['m'])); continue
        if any(a.tag==W+'txbxContent' for a in r.iterancestors() if a is not p and p in a.iterancestors()): continue
        t=''
        for c in r:
            if c.tag==W+'t': t+=c.text or ''
            elif c.tag==W+'tab': t+='\\t'
            elif c.tag==W+'br': t+='\\n' if c.get(W+'type')!='page' else '<<PB>>'
            elif c.tag==W+'sym': t+='<<sym %s %s>>'%(c.get(W+'font'),c.get(W+'char'))
            elif c.tag in(W+'drawing',W+'pict',W+'object','{%s}AlternateContent'%N['mc']): 
                kind=[]
                for x in c.iter(): 
                    q=ET.QName(x).localname
                    if q in('blip','imagedata','txbxContent','anchor','inline','wgp','wpc','chart','relIds','OLEObject','prstGeom'): kind.append(q)
                t+='<<%s:%s>>'%(ET.QName(c).localname,','.join('%s*%d'%k for k in collections.Counter(kind).items()))
        rp=r.find('w:rPr',N); f=''
        if rp is not None:
            if rp.find('w:b',N) is not None and g(rp,'w:b') not in('0','false'): f+='b'
            if rp.find('w:i',N) is not None and g(rp,'w:i') not in('0','false'): f+='i'
        o+=('{%s:%s}'%(f,t) if f and t.strip() else t)
    return re.sub(r'\}\{b:','',o)
def show(b,ind=''):
    for e in b:
        if e.tag==W+'sdt': show(e.find('w:sdtContent',N),ind); continue
        if e.tag==W+'p':
            pp=e.find('w:pPr',N); s=''
            if pp is not None:
                s=g(pp,'w:pStyle') or ''; 
                n=pp.find('w:numPr',N)
                if n is not None: s+='#%s.%s'%(g(n,'w:numId'),g(n,'w:ilvl'))
                x=pp.find('w:ind',N)
                if x is not None: s+=' L%s/%s'%(x.get(W+'left',x.get(W+'start')),x.get(W+'hanging') or x.get(W+'firstLine'))
                if g(pp,'w:jc') in('center','right'): s+=' '+g(pp,'w:jc')
                if pp.find('w:shd',N) is not None: s+=' shd'+str(g(pp,'w:shd','fill'))
                if pp.find('w:pBdr',N) is not None: s+=' bdr'
            t=rt(e)
            print(ind+'[%s] %s'%(s,t))
            for tb in e.iter(W+'txbxContent'):
                if any(a.tag=='{%s}Fallback'%N['mc'] for a in tb.iterancestors()): continue
                if next((a for a in tb.iterancestors() if a.tag==W+'p'),None) is e:
                    print(ind+'  <TXBX>'); show(tb,ind+'    '); print(ind+'  </TXBX>')
        elif e.tag==W+'tbl':
            print(ind+'<TABLE>')
            for ro in e.findall('w:tr',N):
                print(ind+' <ROW>')
                for c in ro.findall('w:tc',N):
                    tp=c.find('w:tcPr',N); 
                    print(ind+'  <C span%s vm%s fill%s>'%(g(tp,'w:gridSpan'),g(tp,'w:vMerge') if tp.find('w:vMerge',N) is not None else None,g(tp,'w:shd','fill'))); show(c,ind+'   ')
            print(ind+'</TABLE>')
if __name__=='__main__':
    z=zipfile.ZipFile(sys.argv[1]); show(ET.fromstring(z.read('word/document.xml')).find('w:body',N))
