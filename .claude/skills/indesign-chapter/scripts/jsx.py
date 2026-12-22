#!/usr/bin/env python3
"""jsx.py <script.jsx> [arg1 arg2 ...]  -> runs an ExtendScript inside InDesign and prints its return value.

Works on macOS (AppleScript via osascript) and Windows (COM via a temporary VBScript run by cscript).
Windows: set the environment variable INDESIGN_PROGID if the default does not reach your InDesign,
e.g. INDESIGN_PROGID=InDesign.Application.CS6 . Default: "InDesign.Application" (last version installed/run).

Also importable: `from jsx import run_jsx; out = run_jsx(path, [args])`.
"""
import os, subprocess, sys, tempfile

TIMEOUT = 3600  # seconds; a whole book can take minutes


def _mac(script, args):
    def q(s):
        return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'
    osa = ('tell application id "com.adobe.InDesign"\n'
           '  with timeout of %d seconds\n'
           '  do script (POSIX file %s) language javascript with arguments {%s}\n'
           '  end timeout\nend tell\n') % (TIMEOUT, q(script), ', '.join(q(a) for a in args))
    r = subprocess.run(['osascript', '-'], input=osa, capture_output=True, text=True, timeout=TIMEOUT + 60)
    if r.returncode != 0:
        return 'ERROR osascript: ' + r.stderr.strip()
    return r.stdout.rstrip('\n')


def _win(script, args):
    progid = os.environ.get('INDESIGN_PROGID', 'InDesign.Application')
    def q(s):
        return '"' + str(s).replace('"', '""') + '"'
    tmp = tempfile.mkdtemp(prefix='jsx_')
    out, vbs = os.path.join(tmp, 'out.txt'), os.path.join(tmp, 'run.vbs')
    arr = 'Array(%s)' % ', '.join(q(a) for a in args)
    code = '\r\n'.join([
        'On Error Resume Next',
        'Set fso = CreateObject("Scripting.FileSystemObject")',
        'Set o = fso.CreateTextFile(%s, True, True)' % q(out),   # Unicode (UTF-16) output file
        'Set app = CreateObject(%s)' % q(progid),
        'If Err.Number <> 0 Then',
        '  o.Write "ERROR cannot reach InDesign (" & %s & "): " & Err.Description' % q(progid),
        'Else',
        '  r = app.DoScript(%s, 1246973031, %s)' % (q(script), arr),   # 1246973031 = JavaScript
        '  If Err.Number <> 0 Then',
        '    o.Write "ERROR " & Err.Description',
        '  Else',
        '    o.Write CStr(r)',
        '  End If',
        'End If',
        'o.Close', ''])
    with open(vbs, 'w', encoding='utf-16') as f:   # UTF-16 with BOM: cscript reads Unicode scripts
        f.write(code)
    try:
        subprocess.run(['cscript', '//nologo', '//U', vbs], capture_output=True, timeout=TIMEOUT + 60)
        if not os.path.exists(out):
            return 'ERROR cscript produced no result (is Windows Script Host enabled?)'
        with open(out, encoding='utf-16') as f:
            return f.read().replace('\r\n', '\n').replace('\r', '\n')
    finally:
        for p in (out, vbs):
            try: os.remove(p)
            except OSError: pass
        try: os.rmdir(tmp)
        except OSError: pass


def run_jsx(script, args=()):
    script = os.path.abspath(script)
    args = [str(a) for a in args]
    if sys.platform == 'darwin':
        return _mac(script, args)
    if sys.platform.startswith('win'):
        return _win(script, args)
    return 'ERROR unsupported platform ' + sys.platform + ' (InDesign runs on macOS or Windows)'


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    res = run_jsx(sys.argv[1], sys.argv[2:])
    print(res)
    sys.exit(1 if res.startswith('ERROR') else 0)
