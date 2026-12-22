#!/usr/bin/env python3
"""combine.py out.idml chapter1.idml chapter2.idml ... - joins finished chapter IDMLs (same template) into one book file.
Ids are prefixed per chapter, each chapter keeps its own master (its title in the running head), openers stay on right-hand pages
(a chapter that ends on a right-hand page is followed by one blank left page). Continuous page numbers."""
import sys, re, os, zipfile, json
from lxml import etree as ET
OUT = sys.argv[1]; SRC = sys.argv[2:]
H = b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
base = zipfile.ZipFile(SRC[0]); bd = base.read('designmap.xml').decode('utf8')
layers = dict((n, s) for s, n in re.findall(r'<Layer Self="([^"]*)" Name="([^"]*)"', bd))
files = {n: base.read(n) for n in base.namelist() if n.startswith(('Resources/', 'XML/', 'META-INF/'))}
styles = set(re.findall(r'Self="((?:ParagraphStyle|CharacterStyle|CellStyle|TableStyle|ObjectStyle)/[^"]*)"', files['Resources/Styles.xml'].decode('utf8')))
colors = set(re.findall(r'Self="((?:Color|Swatch|Tint|Gradient)/[^"]*)"', files['Resources/Graphic.xml'].decode('utf8')))
spreads = []; stories = []; masters = []; info = []; page = 0
for c, f in enumerate(SRC, 1):
    z = zipfile.ZipFile(f); d = z.read('designmap.xml').decode('utf8'); P = 'c%02d' % c
    lm = {s: layers[n] for s, n in re.findall(r'<Layer Self="([^"]*)" Name="([^"]*)"', d)}
    def fix(b):
        t = b.decode('utf8')
        t = re.sub(r'ItemLayer="([^"]*)"', lambda m: 'ItemLayer="@%s"' % lm[m.group(1)], t)
        t = re.sub(r'(?<==")u(?=[0-9a-f]+(?:["i A-Z]))', P + 'u', t)
        t = re.sub(r'OverrideList="[^"]*"', 'OverrideList=""', t)
        for x in set(re.findall(r'"((?:ParagraphStyle|CharacterStyle|CellStyle|TableStyle|ObjectStyle)/[^"]*)"', t)): assert x in styles, (f, x)
        for x in set(re.findall(r'"((?:Color|Swatch|Tint|Gradient)/[^"]*)"', t)): assert x in colors, (f, x)
        return ET.fromstring(t.replace('ItemLayer="@', 'ItemLayer="').encode('utf8'))
    mast = re.findall(r'src="(MasterSpreads/[^"]*)"', d); assert len(mast) == 1
    m = fix(z.read(mast[0])); ms = m.find('MasterSpread'); ms.set('NamePrefix', '%s%d' % ('AB'[c > 99], c)); ms.set('BaseName', 'Chapter'); ms.set('Name', '%s-Chapter' % ms.get('NamePrefix')); ms.set('ItemTransform', '1 0 0 1 0 %d' % ((c - 1) * 798))
    masters.append((ms.get('Self'), m))
    for s in re.findall(r'src="(Stories/[^"]*)"', d): r = fix(z.read(s)); stories.append((r.find('Story').get('Self'), r))
    first = True; start = page + 1
    for s in re.findall(r'src="(Spreads/[^"]*)"', d):
        r = fix(z.read(s)); sp = r.find('Spread'); pg = sp.findall('Page')
        if first:
            assert len(pg) == 1; first = False
            if spreads and len(spreads[-1][1].find('Spread').findall('Page')) == 1 and page % 2 == 0: pass
            if page == 0: spreads.append((sp.get('Self'), r)); page = 1; start = 1; pg[0].set('Name', '1'); continue
            if page % 2 == 1:   # last page is a right-hand page: new spread with a blank left page
                L = ET.fromstring(ET.tostring(pg[0])); L.set('Self', P + 'blank'); L.set('ItemTransform', '1 0 0 1 -540 -369'); L.set('AppliedMaster', 'n'); page += 1; L.set('Name', str(page))
                for q in list(L): 
                    if q.tag not in ('Properties', 'MarginPreference', 'GridDataInformation'): L.remove(q)
                sp.insert(list(sp).index(pg[0]), L); sp.set('PageCount', '2'); sp.set('BindingLocation', '1'); spreads.append((sp.get('Self'), r))
            else:               # join the opener to the left-hand page that ends the previous chapter
                q = spreads[-1][1].find('Spread'); old = q.findall('Page')[-1]; at = list(q).index(old) + 1
                for x in list(sp):
                    if x.tag == 'Page': q.insert(at, x)
                    elif x.tag not in ('FlattenerPreference', 'Properties'): q.append(x)
                q.set('PageCount', '2'); q.set('BindingLocation', '1')
            page += 1; start = page; pg[0].set('Name', str(page)); continue
        for x in pg: page += 1; x.set('Name', str(page))
        spreads.append((sp.get('Self'), r))
    info.append(dict(file=os.path.basename(f), first=start, last=page))
for k, (s, r) in enumerate(spreads): r.find('Spread').set('ItemTransform', '1 0 0 1 0 %d' % (k * 798))
d = re.sub(r'<idPkg:(MasterSpread|Spread|Story) [^>]*/>', '', bd); i = d.index('<idPkg:BackingStory') if '<idPkg:BackingStory' in d else d.index('</Document>')
d = d[:i] + ''.join('<idPkg:MasterSpread src="MasterSpreads/MasterSpread_%s.xml"/>' % s for s, _ in masters) + ''.join('<idPkg:Spread src="Spreads/Spread_%s.xml"/>' % s for s, _ in spreads) + d[i:]
d = d.replace('</Document>', ''.join('<idPkg:Story src="Stories/Story_%s.xml"/>' % s for s, _ in stories) + '</Document>')
d = re.sub(r'StoryList="[^"]*"', 'StoryList="%s"' % ' '.join(s for s, _ in stories), d)
d = re.sub(r'(<Section [^>]*?)Length="\d+"', r'\1Length="%d"' % page, d)
p1 = spreads[0][1].find('Spread/Page').get('Self'); d = re.sub(r'(<Section [^>]*?PageStart=)"[^"]*"', r'\1"%s"' % p1, d); assert len(re.findall('<Section ', d)) == 1
d = re.sub(r'ActiveLayer="[^"]*"', lambda m: m.group(0), d)
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr(zipfile.ZipInfo('mimetype'), base.read('mimetype')); z.writestr('designmap.xml', d.encode('utf8'))
    for n, b in files.items(): z.writestr(n, b)
    for kind, L in (('MasterSpreads/MasterSpread', masters), ('Spreads/Spread', spreads), ('Stories/Story', stories)):
        for s, r in L: z.writestr('%s_%s.xml' % (kind, s), H + ET.tostring(r, encoding='utf-8'))
json.dump(info, open(os.path.splitext(OUT)[0] + '.pages.json', 'w'), indent=0)
print(os.path.basename(OUT), 'chapters', len(SRC), 'pages', page, 'stories', len(stories)); print(', '.join('%s %d-%d' % (x['file'][:-5], x['first'], x['last']) for x in info))
