#!/usr/bin/env python3
"""clean_fonts_idml.py <in.idml> <out.idml> "Old Family=New Family" [...]

Makes a style-source copy whose fonts are installed here. Renames every reference to a font family in the IDML
(styles, stories, master spreads) and drops the old family's record from Resources/Fonts.xml.

Why: a style source that uses a font missing on this computer (e.g. the editor's "Cambria (TT)" / "Bodoni MT") keeps
that font's record after importStyles. Assigning the installed font with the same PostScript name (Cambria-Bold) is then
silently mapped back to the missing record, and PDF export fails. A fresh copy without the record avoids this.
Then open the .idml in InDesign and save it as .indd (see workflow.md). The input file is only read. Python 3.8.
"""
import re, sys, zipfile


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    src, dst, maps = sys.argv[1], sys.argv[2], [a.split('=', 1) for a in sys.argv[3:]]
    zin = zipfile.ZipFile(src)
    zout = zipfile.ZipFile(dst, 'w')
    counts = {}
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename.endswith('.xml'):
            t = data.decode('utf-8')
            if info.filename == 'Resources/Fonts.xml':
                for old, new in maps:  # drop the old family record (the new one is resolved from the installed fonts)
                    t, k = re.subn(r'<FontFamily [^>]*Name="%s"[^>]*>.*?</FontFamily>' % re.escape(old), '', t, flags=re.S)
                    counts['family ' + old] = counts.get('family ' + old, 0) + k
            for old, new in maps:  # references: AppliedFont "Old\tStyle" / "Old" (type string)
                t, k = re.subn(r'(<AppliedFont type="string">)%s(</AppliedFont>)' % re.escape(old), r'\g<1>%s\g<2>' % new, t)
                t, k2 = re.subn(r'(AppliedFont=")%s(")' % re.escape(old), r'\g<1>%s\g<2>' % new, t)
                counts[old] = counts.get(old, 0) + k + k2
            data = t.encode('utf-8')
        # mimetype must stay first and uncompressed
        zout.writestr(info, data, compress_type=zipfile.ZIP_STORED if info.filename == 'mimetype' else zipfile.ZIP_DEFLATED)
    zout.close()
    for k, v in sorted(counts.items()):
        print('%s: %d' % (k, v))
    print('wrote ' + dst)


if __name__ == '__main__':
    main()
