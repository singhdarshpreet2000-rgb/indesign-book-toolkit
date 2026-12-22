// dump_book.jsx <file.indd> <outPrefix> - read-only dump (opened invisibly, closed without saving):
// <out>_doc.txt (page setup, masters, styles), _paras.tsv, _tables.tsv, _figs.tsv, _pages.tsv, _stories.tsv
var ARGS = arguments;
function r(x) { return Math.round(x * 10) / 10; }
function cn(c) { try { return String(c.name).replace(/\t/g, ' '); } catch (e) { return '?'; } }
function W(path, lines) { var f = File(path); f.encoding = 'UTF-8'; f.open('w'); f.write(lines.join('\n')); f.close(); }
function clean(s) { return String(s).replace(/\r/g, '').replace(/\n/g, '<LF>').replace(/\t/g, '<T>').replace(/\uFFFC/g, '<IMG>').replace(/\u0016/g, '<TBL>').replace(/\u2028/g, '<LS>'); }
function pgOf(o) { try { var f = o.parentTextFrames[0]; return f.parentPage ? f.parentPage.name : 'pb'; } catch (e) { return 'ovs'; } }
function lead(p) { return (p.leading == Leading.AUTO) ? ('auto' + p.autoLeading) : r(p.leading); }
function main() {
  app.scriptPreferences.measurementUnit = MeasurementUnits.POINTS;
  app.scriptPreferences.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;
  var f = File(ARGS[0]), pre = ARGS[1];
  for (var i = 0; i < app.documents.length; i++) { try { if (app.documents[i].fullName.fsName == f.fsName) return 'ERROR open in InDesign: ' + f.fsName; } catch (e) {} }
  var doc = app.open(f, false);
  try {
    doc.viewPreferences.rulerOrigin = RulerOrigin.PAGE_ORIGIN;
    var D = [], dp = doc.documentPreferences;
    D.push('page ' + dp.pageWidth + 'x' + dp.pageHeight + ' facing ' + dp.facingPages + ' pages ' + doc.pages.length + ' sectionStart ' + doc.sections[0].pageNumberStart);
    for (var i = 0; i < doc.pages.length; i++) {
      var p = doc.pages[i], mp = p.marginPreferences;
      D.push('page ' + p.name + ' side ' + p.side + ' master ' + (p.appliedMaster ? p.appliedMaster.name : '[None]') + ' margins t' + mp.top + ' b' + mp.bottom + ' l' + mp.left + ' r' + mp.right + ' items ' + p.pageItems.length);
    }
    for (var m = 0; m < doc.masterSpreads.length; m++) {
      var ms = doc.masterSpreads[m], tf = ms.textFrames, s = 'master ' + ms.name + ' frames ' + tf.length + ':';
      for (var j = 0; j < tf.length; j++) s += ' [' + clean(tf[j].contents.substr(0, 50)) + ']';
      D.push(s);
    }
    var ps = doc.allParagraphStyles;
    for (var i = 0; i < ps.length; i++) {
      var s = ps[i]; if (s.name.charAt(0) == '[') continue;
      var fn = ''; try { fn = cn(s.appliedFont) + ' ' + s.fontStyle; } catch (e) {}
      D.push('pstyle ' + s.name + ' | ' + fn + ' ' + s.pointSize + '/' + lead(s) + ' sb' + s.spaceBefore + ' sa' + s.spaceAfter + ' li' + s.leftIndent + ' fi' + s.firstLineIndent + ' ' + s.justification + ' caps ' + s.capitalization + ' kwn ' + s.keepWithNext + ' hyph ' + s.hyphenation + ' based ' + cn(s.basedOn));
    }
    var ts = doc.allTableStyles; for (var i = 0; i < ts.length; i++) D.push('tstyle ' + ts[i].name);
    var cs = doc.allCellStyles; for (var i = 0; i < cs.length; i++) D.push('cstyle ' + cs[i].name);
    var sw = doc.swatches; for (var i = 0; i < sw.length; i++) D.push('swatch ' + sw[i].name);
    W(pre + '_doc.txt', D);

    // stories
    var S = ['id\tlen\tpage\tframes\tbounds\tfill\ttext'], main = null, mx = 0;
    for (var i = 0; i < doc.stories.length; i++) {
      var st = doc.stories[i], tc = st.textContainers;
      if (st.length > mx) { mx = st.length; main = st; }
      var b = '', pg = '', fill = '';
      if (tc.length) { try { b = tc[0].geometricBounds.join(','); pg = tc[0].parentPage ? tc[0].parentPage.name : 'master/pb'; fill = cn(tc[0].fillColor) + ' ' + tc[0].fillTint; } catch (e) {} }
      S.push([st.id, st.length, pg, tc.length, b, fill, clean(st.contents.substr(0, 70))].join('\t'));
    }
    W(pre + '_stories.tsv', S);

    var P = ['idx\tpage\tstyle\tfont\tsize\tlead\tsb\tsa\tli\tfi\tjust\tkwn\tstart\tlines\ttext'];
    var T = ['idx\tpage\trows\tcols\twidth\tcolW\ttstyle\thdrRows\trowFills\tr0font\tr0size\tr0color\tr0just\tbodyFont\tbodySize\tbodyJust\tbodyStyle\tinsets\tstroke\tborder\tsb\tsa\tfirstCell'];
    var F = ['idx\tpage\tframeW\tframeH\tscale\tstroke\tparaStyle\tlead\tsb\tsa\tprevStyle\tprevText\tnextStyle\tnextText'];
    var pars = main.paragraphs.everyItem().getElements();
    for (var i = 0; i < pars.length; i++) {
      var p = pars[i], c = p.characters[0], fn = '', sz = '';
      try { fn = cn(c.appliedFont) + ' ' + c.fontStyle; sz = c.pointSize; } catch (e) {}
      var nl = 0; try { nl = p.lines.length; } catch (e) {}
      P.push([i, pgOf(p), p.appliedParagraphStyle.name, fn, sz, lead(p), p.spaceBefore, p.spaceAfter, p.leftIndent, p.firstLineIndent, p.justification, p.keepWithNext, p.startParagraph, nl, clean(p.contents.substr(0, 90))].join('\t'));
      var gs = p.allGraphics;
      for (var g = 0; g < gs.length; g++) {
        var G = gs[g], Fr = G.parent, fb = [0, 0, 0, 0];
        try { fb = Fr.geometricBounds; } catch (e) {}
        var pv = pars[i - 1], nx = pars[i + 1];
        F.push([i, pgOf(p), r(fb[3] - fb[1]), r(fb[2] - fb[0]), r(G.absoluteHorizontalScale) + '/' + r(G.absoluteVerticalScale), Fr.strokeWeight, p.appliedParagraphStyle.name, lead(p), p.spaceBefore, p.spaceAfter,
          pv ? pv.appliedParagraphStyle.name : '', pv ? clean(pv.contents.substr(0, 50)) : '', nx ? nx.appliedParagraphStyle.name : '', nx ? clean(nx.contents.substr(0, 50)) : ''].join('\t'));
      }
      for (var k = 0; k < p.tables.length; k++) {
        var Tb = p.tables[k], rows = Tb.rows, fills = [], cw = [];
        for (var q = 0; q < rows.length && q < 6; q++) { var c0 = rows[q].cells[0]; fills.push(cn(c0.fillColor) + '@' + c0.fillTint); }
        for (var q = 0; q < Tb.columns.length; q++) cw.push(r(Tb.columns[q].width));
        var h = rows[0].cells[0], hc = h.characters.length ? h.characters[0] : null;
        var bodyRow = rows.length > 1 ? rows[1] : rows[0], bc = bodyRow.cells[0], bch = bc.characters.length ? bc.characters[0] : null;
        T.push([i, pgOf(p), rows.length, Tb.columns.length, r(Tb.width), cw.join(','), cn(Tb.appliedTableStyle), Tb.headerRowCount, fills.join(' '),
          hc ? cn(hc.appliedFont) + ' ' + hc.fontStyle : '', hc ? hc.pointSize : '', hc ? cn(hc.fillColor) : '', hc ? h.paragraphs[0].justification : '',
          bch ? cn(bch.appliedFont) + ' ' + bch.fontStyle : '', bch ? bch.pointSize : '', bch ? bc.paragraphs[0].justification : '', bch ? bc.paragraphs[0].appliedParagraphStyle.name : '',
          h.topInset + ',' + h.leftInset + ',' + h.bottomInset + ',' + h.rightInset, bc.topEdgeStrokeWeight + ' ' + cn(bc.topEdgeStrokeColor) + '@' + bc.topEdgeStrokeTint,
          Tb.topBorderStrokeWeight + ' ' + cn(Tb.topBorderStrokeColor), Tb.spaceBefore, Tb.spaceAfter, clean(h.texts[0].contents.substr(0, 30))].join('\t'));
      }
    }
    W(pre + '_paras.tsv', P); W(pre + '_tables.tsv', T); W(pre + '_figs.tsv', F);

    // page fill of the main story: lowest baseline / graphic bottom / table bottom in its frame
    var G = ['page\tmaster\tframeTop\tframeBottom\tlowest\tfillPct\tlastText'];
    var tcs = main.textContainers;
    for (var i = 0; i < tcs.length; i++) {
      var fr = tcs[i]; if (!fr.parentPage) continue;
      var b = fr.geometricBounds, low = b[0], last = '';
      try {
        var ln = fr.lines;
        for (var q = 0; q < ln.length; q++) { if (ln[q].baseline > low) low = ln[q].baseline; }
        if (ln.length) last = clean(ln[-1].contents.substr(0, 40));
        var ag = fr.allGraphics;
        for (var q = 0; q < ag.length; q++) { var gb = ag[q].parent.geometricBounds; if (gb[2] > low) low = gb[2]; }
        var ip = fr.insertionPoints; // tables: use the last character's line baseline covers table rows ending in this frame
      } catch (e) {}
      G.push([fr.parentPage.name, fr.parentPage.appliedMaster ? fr.parentPage.appliedMaster.name : '[None]', r(b[0]), r(b[2]), r(low), Math.round(100 * (low - b[0]) / (b[2] - b[0])), last].join('\t'));
    }
    W(pre + '_pages.tsv', G);
    var out = 'OK ' + f.name + ' pages ' + doc.pages.length + ' paras ' + pars.length + ' main story ' + main.id + ' frames ' + tcs.length;
  } finally { doc.close(SaveOptions.NO); }
  return out;
}
var RESULT = '';
try { RESULT = main(); } catch (e) { RESULT = 'ERROR line ' + e.line + ': ' + e.message; }
RESULT;
