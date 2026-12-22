#!/usr/bin/env python3
"""inbook.py <config.json> <command> [args]   - in-book formatting toolkit runner (Python 3.8+).

  dump <work|reference> <from> <to> <prefix>   paragraphs/figures/tables/page-fill TSVs of chapters from..to
  compare <prefixA> <prefixB>                  summary differences between two dumps (A = sample, B = ours)
  format <chapter> <dry|apply>                 apply house styles to one raw chapter (saves only if text is unchanged)
  figures <chapter> [chapter..]                extract images, OCR the baked-in caption band, write crop boxes + previews
  fit <fromChapter>                            crop, size to page space, keep caption with figure (uses crops + overrides)
  paginate <addPages|trim> [n]                 add threaded pages / remove empty pages at the end
  check <fromChapter>                          captions split, stranded headings, low-fill pages, overset
  verify <originalCopy.indd>                   word-for-word check (story + every table cell)
  pages <firstOffset> <lastOffset>             export page PNGs + contact sheets for visual review
  extract <fromChapter> <outBasePath>          chapters from..end as .indd + .idml + .pdf
"""
import csv, glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
CHAP = os.path.join(ROOT, '.claude', 'skills', 'indesign-chapter', 'scripts')
sys.path.insert(0, CHAP)
from jsx import run_jsx  # noqa: E402


def jsx(name, *args):
    out = run_jsx(os.path.join(HERE, name), [str(a) for a in args])
    return out.replace('\r', '\n')


def say(out):
    print(out)
    if out.startswith('ERROR'):
        sys.exit(1)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    cfgp = os.path.abspath(sys.argv[1])
    cfg = json.load(open(cfgp, encoding='utf-8'))
    cmd, a = sys.argv[2], sys.argv[3:]
    out_dir = cfg['outDir']
    figs = os.path.join(out_dir, 'figs')
    os.makedirs(figs, exist_ok=True)
    py = sys.executable
    if cmd == 'dump':
        say(jsx('dump.jsx', cfgp, *a))
    elif cmd == 'compare':
        subprocess.check_call([py, os.path.join(HERE, 'compare_dumps.py')] + a)
    elif cmd == 'format':
        say(jsx('format_chapter.jsx', cfgp, *a))
    elif cmd == 'figures':
        for n in a:
            d = os.path.join(figs, 'ch%s' % n)
            os.makedirs(os.path.join(d, 'preview'), exist_ok=True)
            out = jsx('extract_figs.jsx', cfgp, n, d)
            say(out.split('\n')[0] if out.startswith('ERROR') else 'ch%s images: %d' % (n, len(out.split('\n'))))
            open(os.path.join(d, 'list.tsv'), 'w', encoding='utf-8').write(out + '\n')
            subprocess.check_call([py, os.path.join(HERE, 'crop_captions.py'), cfgp, d])
    elif cmd == 'fit':
        rows = []
        for d in sorted(glob.glob(os.path.join(figs, '*'))):
            cp = os.path.join(d, 'crops.json')
            if not os.path.isfile(cp):
                continue
            crops = json.load(open(cp))
            ovp = os.path.join(d, 'overrides.json')
            ov = json.load(open(ovp)) if os.path.isfile(ovp) else {}
            for k, v in crops.items():
                b = dict(v['box'])
                b.update(ov.get(k, {}))
                rows.append('\t'.join([k] + [str(b[x]) for x in ('top', 'left', 'bottom', 'right', 'W', 'H')]))
        plan = os.path.join(out_dir, 'fit_plan.tsv')
        open(plan, 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
        say(jsx('fit_figs.jsx', cfgp, plan, a[0]))
    elif cmd == 'paginate':
        say(jsx('paginate.jsx', cfgp, *a))
    elif cmd == 'check':
        say(jsx('layout_check.jsx', cfgp, *a))
    elif cmd == 'verify':
        say(jsx('verify_text.jsx', cfgp, os.path.abspath(a[0])))
    elif cmd == 'pages':
        pd = os.path.join(out_dir, 'pages')
        for f in glob.glob(os.path.join(pd, '*.png')):
            os.remove(f)
        say(run_jsx(os.path.join(CHAP, 'export_pages.jsx'), [cfg['work'], pd, a[0], a[1], '50'])[:60])
        fs = sorted(glob.glob(os.path.join(pd, 'p*.png')))
        for i in range(0, len(fs), 12):
            subprocess.check_call([py, os.path.join(CHAP, 'contact_sheet.py'),
                                   os.path.join(pd, 'sheet%02d.png' % (i // 12 + 1)), '6'] + fs[i:i + 12],
                                  stdout=subprocess.DEVNULL)
        print('%d pages, %d sheets in %s' % (len(fs), (len(fs) + 11) // 12, pd))
    elif cmd == 'extract':
        say(jsx('extract_range.jsx', cfgp, a[0], os.path.abspath(a[1])))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
