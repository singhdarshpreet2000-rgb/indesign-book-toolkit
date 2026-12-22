#!/usr/bin/env python3
"""check_setup.py — run once on a new computer, from the toolkit root, with InDesign open:
    python check_setup.py            (Windows)      python3 check_setup.py      (macOS)
Checks Python, packages, the InDesign connection, the InDesign version and (optionally) fonts:
    python check_setup.py "Nirmala UI" "Times New Roman" "Bodoni MT"
"""
import os, platform, sys, tempfile

ok = True
def say(name, good, detail=''):
    global ok
    ok = ok and good
    print('%-34s %s %s' % (name, 'OK  ' if good else 'FAIL', detail))

root = os.path.dirname(os.path.abspath(__file__))
os.chdir(root)
sys.path.insert(0, os.path.join(root, '.claude', 'skills', 'indesign-chapter', 'scripts'))

say('Operating system', sys.platform == 'darwin' or sys.platform.startswith('win'), platform.platform())
say('Python 3.8 or newer', sys.version_info >= (3, 8), sys.version.split()[0])
try:
    import PIL; say('Pillow', True, PIL.__version__)
except ImportError:
    say('Pillow', False, '-> python -m pip install -r requirements.txt')
try:
    import fontTools; say('fonttools', True, fontTools.version)
except ImportError:
    say('fonttools', False, '-> python -m pip install -r requirements.txt')

from jsx import run_jsx
tmp = tempfile.mkdtemp()
probe = os.path.join(tmp, 'probe.jsx')
fonts = sys.argv[1:]
with open(probe, 'w', encoding='utf-8') as f:
    f.write("var r=['version='+app.version,'png='+(function(){try{return ExportFormat.PNG_FORMAT!==undefined;}catch(e){return false;}})()];\n"
            "var want=arguments.length?arguments:[];for(var i=0;i<want.length;i++){var n=0,a=app.fonts.everyItem().fontFamily;"
            "for(var k=0;k<a.length;k++)if(a[k]==want[i])n++;r.push('font:'+want[i]+'='+n);}\nr.join('|');\n")
out = run_jsx(probe, fonts)
os.remove(probe); os.rmdir(tmp)
if out.startswith('ERROR'):
    say('InDesign reachable from scripts', False, out)
    if sys.platform == 'darwin':
        print('   Start InDesign; allow Terminal/VS Code to control it: System Settings > Privacy & Security > Automation')
    else:
        print('   Start InDesign. If it still fails, set INDESIGN_PROGID, e.g.  set INDESIGN_PROGID=InDesign.Application.CS6')
else:
    info = dict(p.split('=', 1) for p in out.strip().split('|'))
    major = int(info['version'].split('.')[0])
    names = {8: 'CS6', 9: 'CC', 10: 'CC 2014', 11: 'CC 2015', 12: 'CC 2017', 13: 'CC 2018', 14: 'CC 2019'}
    say('InDesign reachable from scripts', True, 'version %s (%s)' % (info['version'], names.get(major, 'newer')))
    say('InDesign CS6 or newer', major >= 8)
    print('%-34s %s' % ('Page image format', 'PNG' if info['png'] == 'true' else 'JPEG (CS6 has no PNG export - fine)'))
    for k, v in info.items():
        if k.startswith('font:'):
            say('Font installed: ' + k[5:], v != '0', '(%s styles)' % v)

print('\nAll good.' if ok else '\nFix the FAIL lines above, then run again.')
sys.exit(0 if ok else 1)
