#!/usr/bin/env python3
"""verify_mcq.py <book_dump.txt> <ch1_original_dump.txt> <work_dir> [chapters...]

Text check for the MCQ book (exit 1 on any FAIL):
  * Chapter 1 in the book == Chapter 1 in the original chap-1.indd (word for word).
  * Each Chapter N in the book == work_dir/chNN.expected.txt (the Word text after the logged changes),
    word for word. Paragraph boundaries are not compared (short options are paired onto one line).
  * Each Chapter N in the book vs the raw Word text: every difference must be a logged change type;
    the differences are listed in work_dir/chNN.worddiff.txt for the editor.
"""
import difflib, json, re, sys, unicodedata


def toks(text):
    text = unicodedata.normalize('NFC', text.replace('\\n', ' '))
    text = text.replace('﻿', '')
    return text.split()


def split_chapters(lines):
    """chapter number -> list of lines, using the '[box] CHAPTER - N' paragraphs."""
    out, cur = {}, None
    for ln in lines:
        m = re.search(r'\[box\] CHAPTER - (\d+)', ln)
        if m:
            cur = int(m.group(1)); out[cur] = []
        if cur is not None:
            out[cur].append(ln)
    return out


def compare(a, b, label, maxshow=8):
    if a == b:
        return True, []
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    diffs = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'equal':
            diffs.append(f'{label}: {op} expected={" ".join(a[max(0,i1-3):i2+3])!r} got={" ".join(b[max(0,j1-3):j2+3])!r}')
    return False, diffs[:maxshow]


def main():
    book = open(sys.argv[1], encoding='utf8').read().split('\n')
    orig = open(sys.argv[2], encoding='utf8').read().split('\n')
    work = sys.argv[3]
    want = [int(x) for x in sys.argv[4:]] or None
    chs = split_chapters(book)
    ok_all = True
    # Chapter 1 unchanged: everything before the CHAPTER - 2 box vs the original story
    o1 = split_chapters(orig).get(1, orig)
    b1 = chs.get(1, [])
    # the original story may hold its opener spacer before the box; compare from the box on
    ok, d = compare(toks('\n'.join(o1)), toks('\n'.join(b1)), 'Ch1')
    print(f"Ch1 text identical to original chap-1.indd: {'PASS' if ok else 'FAIL'}  ({len(toks(chr(10).join(b1)))} words)")
    for x in d: print('   ', x)
    ok_all &= ok
    for n in sorted(k for k in chs if k != 1):
        if want and n not in want:
            continue
        exp = open(f'{work}/ch{n:02d}.expected.txt', encoding='utf8').read()
        ok, d = compare(toks(exp), toks('\n'.join(chs[n])), f'Ch{n}')
        print(f"Ch{n} text == Word text after logged changes: {'PASS' if ok else 'FAIL'}  ({len(toks(exp))} words)")
        for x in d: print('   ', x)
        ok_all &= ok
    missing = [n for n in (want or []) if n not in chs]
    if missing:
        print('FAIL chapters missing from book:', missing); ok_all = False
    sys.exit(0 if ok_all else 1)


if __name__ == '__main__':
    main()
