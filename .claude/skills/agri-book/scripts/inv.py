import sys,glob,collections;sys.path.insert(0,'scripts')
from peek import *
A='{%s}'%N['a'];WPS='{%s}'%N['wps']
for f in sorted(glob.glob('../../new_mcq_normal_book_data/*/*.docx'),key=lambda s:(int(s.split('/')[4].split('.')[0]),s)):
    if 'MCQ' in f: continue
    z=zipfile.ZipFile(f);b=ET.fromstring(z.read('word/document.xml')).find('w:body',N)
    rels={r.get('Id'):r.get('Target') for r in ET.fromstring(z.read('word/_rels/document.xml.rels'))}
    print('##',f.split('/')[-2:])
    k=0
    for d in b.iter(W+'drawing'):
        if any(a.tag=='{%s}Fallback'%N['mc'] or a.tag==W+'txbxContent' or a.tag==W+'drawing' for a in d.iterancestors()): continue
        geo=[x.get('prst') for x in d.iter(A+'prstGeom')]
        im=[rels.get(x.get('{%s}embed'%N['r'])) for x in d.iter(A+'blip')]
        tx=[''.join(t.text or '' for t in p.iter(W+'t'))[:28] for p in d.iter(W+'txbxContent')]
        tx=[t for t in tx if t]
        ext=d.find('.//wp:extent',N); own=d.find('.//{*}docPr')
        grp=d.find('.//{*}wgp') is not None; tb=any(a.tag==W+'tbl' for a in d.iterancestors())
        k+=1
        if grp or im or not tx or geo not in(['rect'],['roundRect']): print(k,'GRP' if grp else '', 'inTBL' if tb else '', '%dx%dpt'%(int(ext.get('cx'))/12700,int(ext.get('cy'))/12700),dict(collections.Counter(geo)),im,tx[:14])
    print('  runshade',len([r for r in b.iter(W+'rPr') if r.find('w:shd',N) is not None and g(r,'w:shd','fill') not in('auto','FFFFFF',None)]),'hyper',len(list(b.iter(W+'hyperlink'))),'foot',len(list(b.iter(W+'footnoteReference'))),'sym',len(list(b.iter(W+'sym'))),'vert',collections.Counter(x.get(W+'val') for x in b.iter(W+'vertAlign')),'ins/del',len(list(b.iter(W+'ins'))),len(list(b.iter(W+'del'))),'vMerge',len(list(b.iter(W+'vMerge'))),'nested',sum(1 for t in b.iter(W+'tbl') if any(a.tag==W+'tbl' for a in t.iterancestors())))
