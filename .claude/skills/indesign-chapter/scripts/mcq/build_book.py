#!/usr/bin/env python3
"""build_book.py — build a whole MCQ book (typeset Chapter 1 .indd + Word Chapters first..last) in one go.
macOS or Windows, Python 3.8+. Run from the toolkit root.

  python build_book.py <config.json> [--setup]

  --setup   (re)create the base file from the original model chapter (needed after changing the model or
            "ch1_running_head"); also done automatically when the base does not exist yet.
  config    book settings; example: examples/mcq-book-hindi/mcq-book.json (paths relative to the toolkit root)

Outputs: <out_dir>/<out_name>.indd (+ Document fonts/), <out_name>.pdf
         <work_dir>/: chNN.json (parsed + change log), changes.md (send to the editor), verify.txt (all PASS?)
Exit code: 0 = every check PASS, 1 = a check FAILED or a step stopped.
"""
import json, os, shutil, subprocess, sys

D = os.path.dirname(os.path.abspath(__file__))
S = os.path.dirname(D)
sys.path.insert(0, S)
from jsx import run_jsx  # noqa: E402

ROOT = os.getcwd()
sys.stdout.reconfigure(line_buffering=True)  # keep our lines in order with the sub-steps' output
PY = [sys.executable, '-I', '-X', 'utf8']


class Stop(Exception):
    pass


def ab(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def jsx(script, *args, quiet=False):
    out = run_jsx(script if os.path.isabs(script) else os.path.join(D, script), args)
    if not quiet or out.startswith('ERROR'):
        print(out)
    if out.startswith('ERROR'):
        raise Stop('%s: %s' % (os.path.basename(script), out))
    return out


def py(script, *args, stdout=None):
    r = subprocess.run(PY + [os.path.join(D, script)] + [str(a) for a in args], stdout=stdout,
                       stderr=subprocess.STDOUT if stdout == subprocess.PIPE else None,
                       universal_newlines=stdout is not None, encoding='utf-8' if stdout is not None else None)
    return r


def main(argv):
    conf = [a for a in argv if not a.startswith('--')]
    if not conf:
        print(__doc__); return 2
    with open(conf[0], encoding='utf-8') as f:
        C = json.load(f)
    setup = '--setup' in argv
    model, docx_dir = ab(C['model_indd']), ab(C['docx_dir'])
    O, W = ab(C['out_dir']), ab(C['work_dir'])
    book = C['out_name'] + '.indd'
    first, last = int(C['first']), int(C['last'])
    parts = {int(k): v for k, v in C.get('part_titles', {}).items()}
    chapters = list(range(first, last + 1))
    os.makedirs(os.path.join(O, 'Document fonts'), exist_ok=True); os.makedirs(W, exist_ok=True)
    for f in C.get('fonts', []):
        shutil.copy2(ab(f), os.path.join(O, 'Document fonts'))
    base = os.path.join(O, '_ch1-base.indd')

    if setup or not os.path.exists(base):
        print('== setup base from original', os.path.basename(model))
        os.makedirs(os.path.join(W, 'base'), exist_ok=True)
        copy = os.path.join(W, 'base', 'chap-1.indd')
        shutil.copyfile(model, copy)                       # original never opened in place
        jsx('close_target.jsx', base, quiet=True)
        jsx('save_converted.jsx', copy, base)
        jsx('setup_base.jsx', '_ch1-base.indd', C.get('ch1_running_head', ''))
        jsx('save_doc.jsx', '_ch1-base.indd')
        jsx('export_text.jsx', copy, os.path.join(W, 'ch01.original.txt'))

    print('== parse Word chapters')
    for n in chapters:
        nn = '%02d' % n
        src = os.path.join(docx_dir, 'Chapter %d.docx' % n)
        if py('parse_mcq.py', src, os.path.join(W, 'ch%s.json' % nn)).returncode != 0:
            raise Stop('parse_mcq.py stopped on %s - see the ERROR above (unknown paragraph -> new rule needed)' % src)
        if py('prep_mcq.py', os.path.join(W, 'ch%s.json' % nn), os.path.join(W, 'ch%s.jsxinc' % nn),
              os.path.join(W, 'ch%s.expected.txt' % nn), stdout=subprocess.DEVNULL).returncode != 0:
            raise Stop('prep_mcq.py failed for chapter %d' % n)
    r = py('change_log.py', W, stdout=subprocess.PIPE)
    with open(os.path.join(W, 'changes.md'), 'w', encoding='utf-8') as f:
        f.write(r.stdout)

    print('== build')
    target = os.path.join(O, book)
    jsx('close_target.jsx', target, quiet=True)        # fresh start: copy the base file on disk (no in-app close
    shutil.copyfile(base, target)                      # of a big modified document - that crashed InDesign once)
    jsx('open_doc.jsx', target)
    for n in chapters:
        nn = '%02d' % n
        rep = os.path.join(W, 'ch%s.build.txt' % nn)
        out = run_jsx(os.path.join(D, 'build_mcq.jsx'), [book, os.path.join(W, 'ch%s.jsxinc' % nn), parts.get(n, ''), rep])
        for line in out.split('\n'):
            if any(k in line for k in ('FATAL', 'stats', 'part title', 'ERROR')):
                print('ch%s: %s' % (nn, line))
        text = open(rep, encoding='utf-8').read() if os.path.exists(rep) else ''
        if out.startswith('ERROR') or 'FATAL' in text:
            raise Stop('BUILD FAILED at chapter %d - see %s' % (n, rep))
        jsx('save_doc.jsx', book, quiet=True)

    print('== verify')
    jsx('export_text.jsx', book, os.path.join(W, 'book.txt'), quiet=True)
    v = py('verify_mcq.py', os.path.join(W, 'book.txt'), os.path.join(W, 'ch01.original.txt'), W, *chapters, stdout=subprocess.PIPE)
    gf = [ab(p) for p in C.get('glyph_fonts', [])]
    g = py('check_glyphs.py', os.path.join(W, 'book.txt'), *gf, stdout=subprocess.PIPE) if len(gf) == 2 else None
    lay = run_jsx(os.path.join(D, 'check_layout.jsx'), [book])
    report = v.stdout + (g.stdout if g else 'glyph check skipped (glyph_fonts needs exactly 2 files: Regular, Bold)\n') + lay + '\n'
    print(report)
    with open(os.path.join(W, 'verify.txt'), 'w', encoding='utf-8') as f:
        f.write(report)
    failed = v.returncode != 0 or (g is not None and g.returncode != 0) or 'FAIL' in lay or lay.startswith('ERROR')

    print('== pdf')
    pages = jsx('page_count.jsx', book, quiet=True).strip()
    jsx(os.path.join(S, 'export_pdf.jsx'), target, os.path.join(O, C['out_name'] + '.pdf'), '1-' + pages)
    print('done:', target)
    print('RESULT:', 'FAIL - read verify.txt' if failed else 'PASS')
    return 1 if failed else 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except Stop as e:
        print('STOPPED:', e); sys.exit(1)
