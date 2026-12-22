#!/usr/bin/env python3
"""pipeline.py — one-command chapter replacement (macOS or Windows; Python 3.8+). Run from the toolkit root.

  python pipeline.py prepare <book.indd> <chapter.docx> <N>   -> work/chNN/review.md   (GATE 1: check styles/queries)
  python pipeline.py build   <book.indd> <N> [--fresh]        -> output/<book>_v2.indd + chapter PDF + page sheets (GATE 2)

--fresh: start again from the original book (otherwise builds on the existing _v2 copy, so several chapters can be
replaced in turn). Judgement lives in work/chNN/decisions.json (style overrides, splits, figure width, table font
size). Re-run prepare (and build) after editing it. The original book file is never written.
Exit code of build: 0 = all whole-book checks PASS, 1 = FAIL (read the FAIL lines).
"""
import glob, json, os, shutil, subprocess, sys

S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
from jsx import run_jsx  # noqa: E402

ROOT = os.getcwd()
sys.stdout.reconfigure(line_buffering=True)  # keep our lines in order with the sub-steps' output
PY = [sys.executable, '-I', '-X', 'utf8']   # UTF-8 mode: Hindi/Unicode files read correctly on Windows too


class Stop(Exception):
    pass


def py(script, *args, check=True):
    r = subprocess.run(PY + [os.path.join(S, script)] + [str(a) for a in args])
    if check and r.returncode != 0:
        raise Stop('%s exited %d' % (script, r.returncode))
    return r.returncode


def jsx(script, *args, quiet=False):
    out = run_jsx(os.path.join(S, script), args)
    if not quiet or out.startswith('ERROR'):
        print(out)
    if out.startswith('ERROR'):
        raise Stop('%s: %s' % (script, out))
    return out


def workdir(n):
    return os.path.join(ROOT, 'work', 'ch%02d' % n)


def prepare(book, docx, n):
    w = workdir(n); os.makedirs(w, exist_ok=True)
    py('parse_docx.py', docx, w)
    dec = os.path.join(w, 'decisions.json')
    if not os.path.exists(dec):
        with open(dec, 'w', encoding='utf-8') as f:
            f.write('{"lists":{},"blocks":{},"queries":[]}\n')
    py('classify.py', os.path.join(w, 'raw.json'), dec, w)
    # pixel sizes of the figures (used to size images without reading InDesign bounds)
    from PIL import Image
    cj = os.path.join(w, 'chapter.json')
    with open(cj, encoding='utf-8') as f:
        c = json.load(f)
    for b in c['blocks']:
        if b['kind'] == 'figure':
            p = os.path.join(w, 'images', b['file'])
            try:
                with Image.open(p) as im:
                    b['px_w'], b['px_h'] = im.size
            except Exception as e:
                raise Stop('cannot read image size of %s (%s) - convert it to PNG/JPG/TIFF' % (p, e))
    with open(cj, 'w', encoding='utf-8') as f:
        json.dump(c, f, ensure_ascii=False, indent=1)
    print('GATE 1 -> review %s (edit %s if needed, then re-run prepare)' % (os.path.join(w, 'review.md'), dec))
    return 0


def build(book, n, fresh):
    book = os.path.abspath(book)
    w = workdir(n)
    if not os.path.exists(os.path.join(w, 'chapter.json')):
        raise Stop('run prepare first: %s/chapter.json missing' % w)
    name = os.path.splitext(os.path.basename(book))[0]
    out = os.path.join(ROOT, 'output'); os.makedirs(out, exist_ok=True)
    v = os.path.join(out, name + '_v2.indd')
    if os.path.abspath(v) == book:
        raise Stop('the book must not be the _v2 working copy itself; give the original book')
    links = os.path.join(out, 'Links', 'ch%02d' % n); os.makedirs(links, exist_ok=True)
    for f in glob.glob(os.path.join(w, 'images', '*')):
        shutil.copy2(f, links)
    if fresh or not os.path.exists(v):
        jsx('close_doc.jsx', v)
        shutil.copyfile(book, v)
    jsx('open_working_copy.jsx', v)
    jsx('check_book.jsx', v, os.path.join(w, 'book-before.json'))
    jsx('build_chapter.jsx', v, os.path.join(w, 'chapter.json'), links, os.path.join(w, 'build-report.json'))
    jsx('check_book.jsx', v, os.path.join(w, 'book-after.json'), n, os.path.join(w, 'ch-indd.txt'))
    ok = py('compare_book.py', os.path.join(w, 'book-before.json'), os.path.join(w, 'book-after.json'), n,
            os.path.join(w, 'ch-indd.txt'), os.path.join(w, 'chapter.json'), check=False)
    with open(os.path.join(w, 'book-after.json'), encoding='utf-8') as f:
        ch = json.load(f)['chapters'][n - 1]
    with open(os.path.join(w, 'build-report.json'), encoding='utf-8') as f:
        rep = json.load(f)
    first, last = rep['chapterPageOffsets'][0], rep['chapterPageOffsets'][1] + 1
    pages = os.path.join(w, 'pages'); shutil.rmtree(pages, ignore_errors=True)
    jsx('export_pages.jsx', v, pages, first, last, 80, quiet=True)
    imgs = sorted(glob.glob(os.path.join(pages, 'p*.png')) + glob.glob(os.path.join(pages, 'p*.jpg')))
    for old in glob.glob(os.path.join(w, 'sheet*.png')):
        os.remove(old)
    for k in range(0, len(imgs), 8):
        py('contact_sheet.py', os.path.join(w, 'sheet%d.png' % (k // 8 + 1)), 4, *imgs[k:k + 8])
    pdf = os.path.join(out, 'Chapter %d review.pdf' % n)
    jsx('export_pdf.jsx', v, pdf, '%s-%s' % (ch['opener'], ch['last']), quiet=True)
    print('pages added', rep['pagesAdded'], 'removed', rep['pagesRemoved'], '| hidden table text', rep['cellOverflows'],
          '| table font', rep.get('tableFont'), '| images ppi', [i['effectivePpi'] for i in rep['images']])
    print('GATE 2 -> look at %s and %s' % (os.path.join(w, 'sheet*.png'), pdf))
    print('RESULT:', 'PASS' if ok == 0 else 'FAIL (read the FAIL lines above)')
    return 0 if ok == 0 else 1


def main(a):
    try:
        if len(a) >= 4 and a[0] == 'prepare':
            return prepare(a[1], a[2], int(a[3]))
        if len(a) >= 3 and a[0] == 'build':
            return build(a[1], int(a[2]), '--fresh' in a[3:])
    except Stop as e:
        print('STOPPED:', e); return 1
    print(__doc__); return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
