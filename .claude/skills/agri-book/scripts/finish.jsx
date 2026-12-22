// finish.jsx in.idml outBase imgDir [jpegDir]  - opens our generated IDML, places pictures (embedded), fits boxes/diagram text,
// trims empty pages, sets opener dots, saves <outBase>.idml/.indd and <outBase>_layout.tsv (per paragraph page/top/bottom).
var A = arguments, DOC = null, LOG = [], T0 = new Date().getTime(), TM = [];
function tick(n) { var t = new Date().getTime(); TM.push(n + ' ' + ((t - T0) / 1000).toFixed(1)); T0 = t; }
var SPR = {}, SPP = {};
// fixed extra space before every paragraph that starts on this page, except the first
function spread(f, x, sign) {
  var id = f.id, i, p; if (sign > 0) { SPP[id] = []; p = f.paragraphs.everyItem().getElements(); for (i = 1; i < p.length; i++) SPP[id].push(p[i]); }
  for (i = 0; i < SPP[id].length; i++) SPP[id][i].spaceBefore += sign * Math.round(x * 100) / 100;
}
function flat(o) { return o.allPageItems; }
function main() {
  app.scriptPreferences.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;
  app.scriptPreferences.measurementUnit = MeasurementUnits.POINTS;
  app.scriptPreferences.enableRedraw = false;
  var d = DOC = app.open(File(A[0]), false), i, j, k, it, main = null, st = d.stories;
  tick('open'); d.textPreferences.smartTextReflow = false; d.viewPreferences.rulerOrigin = RulerOrigin.PAGE_ORIGIN; d.zeroPoint = [0, 0];
  for (i = 0; i < st.length; i++) if (!main || st[i].length > main.length) main = st[i];
  var all = main.allPageItems ? main.allPageItems : [];
  var items = d.allPageItems, imgs = [], frames = [], tops = [];
  for (i = 0; i < items.length; i++) {
    it = items[i]; var nm = it.name;
    if (nm.indexOf('IMG:') == 0) imgs.push(it);
    else if (nm == 'CALLOUT' || nm == 'DIA') frames.push(it);
  }
  for (i = 0; i < imgs.length; i++) {
    var f = File(A[2] + '/' + imgs[i].name.substr(4));
    try { imgs[i].place(f); imgs[i].fit(FitOptions.CONTENT_TO_FRAME); } catch (e) { LOG.push('PLACE ' + f.name + ' ' + e.message); }
  }
  for (i = d.links.length - 1; i >= 0; i--) try { d.links[i].unlink(); } catch (e) { LOG.push('EMBED ' + e.message); }
  // the template default is text wrap ON, also for the placed graphics themselves
  var gr = d.allGraphics; for (i = 0; i < gr.length; i++) gr[i].textWrapPreferences.textWrapMode = TextWrapModes.NONE;
  // pictures/equations inside cells and boxes: line height of their paragraph
  for (i = 0; i < imgs.length; i++) { var pc = imgs[i].parent; if (!(pc instanceof Character)) continue;
    var pp = pc.paragraphs[0], gb = imgs[i].geometricBounds, hh = gb[2] - gb[0] + 3; if (hh > 11 && (pp.leading == Leading.AUTO || pp.leading < hh)) pp.leading = hh; }
  // equations hang below the baseline (anchor offset): reserve that depth
  for (i = 0; i < imgs.length; i++) if (imgs[i].name.indexOf('IMG:eq') == 0) { var ec = imgs[i].parent; if (!(ec instanceof Character)) continue;
    var dp = Math.abs(imgs[i].anchoredObjectSettings.anchorYoffset), ep = ec.paragraphs[0], cl = ec.parent; if (dp < 2.5) continue;
    if (cl instanceof Cell) { if (ep.characters[-1].index >= cl.characters[-1].index) cl.bottomInset = Math.max(cl.bottomInset, 2 + dp); else ep.spaceAfter = Math.max(ep.spaceAfter, dp); }
    else ep.spaceAfter = Math.max(ep.spaceAfter, dp + 1); }
  // a table never starts with a single row at the page foot
  var tbs = main.tables.everyItem().getElements();
  for (i = 0; i < tbs.length; i++) { var hr = tbs[i].headerRowCount, nr = tbs[i].rows.length; if (nr - hr >= 3 && tbs[i].rows[hr].height + tbs[i].rows[hr + 1].height < 90) try { tbs[i].rows[hr].keepWithNextRow = true; } catch (e) {} }
  if (d.stories.length && A[1].indexOf('/mcq') > 0) { var kt = tbs[tbs.length - 1]; for (i = 0; i < kt.rows.length - 1; i++) kt.rows[i].keepWithNextRow = true; }
  tick('place');
  // leading of lines that hold inline objects
  var pars = main.paragraphs, P = pars.everyItem().getElements();
  for (i = 0; i < P.length; i++) {
    var o = P[i].pageItems; if (!o.length) continue;
    var h = 0, oo = o.everyItem().getElements();
    for (j = 0; j < oo.length; j++) { var b = oo[j].geometricBounds, dd = oo[j].name.indexOf('IMG:eq') == 0 ? Math.abs(oo[j].anchoredObjectSettings.anchorYoffset) : 0; if (b[2] - b[0] - dd > h) h = b[2] - b[0] - dd; }
    if (h > 11) P[i].leading = h + 2;
  }
  main.recompose(); tick('leading');
  for (i = 0; i < frames.length; i++) {
    it = frames[i];
    if (it.name == 'DIA') {
      var s = it.parentStory, lo = 0, hi = 14, mid; // size = 9 - n/4: smallest n that fits
      if (it.overflows) { while (lo < hi) { mid = Math.floor((lo + hi) / 2); s.texts[0].pointSize = 9 - mid / 4; s.texts[0].leading = (9 - mid / 4) * 1.12; if (it.overflows) lo = mid + 1; else hi = mid; }
        s.texts[0].pointSize = 9 - lo / 4; s.texts[0].leading = (9 - lo / 4) * 1.12; }
      if (it.overflows) { var b0 = it.geometricBounds; it.textFramePreferences.insetSpacing = [1, 1.5, 1, 1.5]; }
      if (it.overflows) { b0 = it.geometricBounds; LOG.push('DIA-OVERSET ' + s.contents.substr(0, 60) + ' | ' + (b0[3] - b0[1]).toFixed(0) + 'x' + (b0[2] - b0[0]).toFixed(0)); }
      else if (lo > 10) LOG.push('DIA-SMALL ' + (9 - lo / 4) + ' ' + s.contents.substr(0, 50));
    } else if (it.overflows) LOG.push('BOX-OVERSET ' + it.parentStory.contents.substr(0, 60));
  }
  for (i = 0; i < frames.length; i++) if (!frames[i].parentStory.length) LOG.push('EMPTY-FRAME ' + frames[i].name);
  main.recompose();
  if (main.overflows) LOG.push('MAIN-OVERSET pages ' + d.pages.length);
  tick('fit');
  // MCQ: the ornament never stands alone on a page
  if (A[1].indexOf('/mcq') > 0) { var ps = pars[-1], prv = pars[-2], z0 = [1.5, 1, 0.5]; for (i = 0; i < z0.length; i++) { if (ps.characters[0].parentTextFrames[0] == prv.characters[-1].parentTextFrames[0]) break;
      ps.spaceBefore = 8; for (j = 0; j < P.length; j++) if (P[j].appliedParagraphStyle.name == 'Indent') P[j].spaceAfter = z0[i]; main.recompose(); LOG.push('MCQ spacing ' + z0[i]); } }
  // trim
  for (i = d.pages.length - 1; i > 0; i--) {
    var tf = d.pages[i].textFrames, empty = true;
    for (j = 0; j < tf.length; j++) if (tf[j].parentStory == main && tf[j].characters.length) empty = false;
    if (empty) d.pages[i].remove(); else break;
  }
  // opener dots
  for (i = 0; i < 4 && i < P.length; i++) if (P[i].appliedParagraphStyle.name == 'Chapter head') {
    var L = P[i].lines, y = L[L.length - 1].baseline + 6.4, pg = d.pages[0], x = [74, 466];
    for (k = 0; k < 2; k++) { var ov = pg.ovals.add(); ov.geometricBounds = [y - 2, x[k] - 2, y + 2, x[k] + 2]; ov.fillColor = 'Black'; ov.strokeColor = 'Black'; ov.strokeWeight = 0.75; }
  }
  // cells
  for (i = 0; i < d.stories.length; i++) {
    var ts = d.stories[i].tables;
    for (j = 0; j < ts.length; j++) { var c = ts[j].cells.everyItem().getElements();
      for (k = 0; k < c.length; k++) if (c[k].overflows) LOG.push('CELL-OVERSET ' + c[k].name + ' ' + c[k].texts[0].contents.substr(0, 40)); }
  }
  tick('trim+cells');
  // layout report
  var out = File(A[1] + '_layout.tsv'); out.encoding = 'UTF-8'; out.lineFeed = 'Unix'; out.open('w');
  P = main.paragraphs.everyItem().getElements();
  for (i = 0; i < P.length; i++) {
    var ip0 = P[i].insertionPoints[0], ch = P[i].characters[-1], a = ip0.parentTextFrames, z = ch.parentTextFrames, tp = '', bt = '';
    try { var l0 = P[i].lines[0], l1 = P[i].lines[-1]; tp = (l0.baseline - l0.ascent).toFixed(1); bt = (l1.baseline + 2.3).toFixed(1); } catch (e) {}
    var th = '';
    if (P[i].tables.length) { var tb = P[i].tables[0], rh = []; for (k = 0; k < tb.rows.length; k++) rh.push(tb.rows[k].height.toFixed(1)); th = rh.join(','); }
    out.writeln([i, a.length ? a[0].parentPage.documentOffset : -1, z.length ? z[0].parentPage.documentOffset : -1, tp, bt, P[i].lines.length, P[i].spaceBefore, P[i].spaceAfter, th, P[i].appliedParagraphStyle.name, P[i].contents.substr(0, 40).replace(/[\r\n\t]/g, ' '), typeof P[i].leading == 'number' ? P[i].leading : (P[i].pointSize * 1.2)].join('\t'));
  }
  out.close(); tick('report');
  // fill the page: spread a small rest between the paragraphs (frame justification, at most ~4 pt each)
  var fr0 = main.textContainers, sp = 0;
  var e1 = []; for (i = 0; i < fr0.length; i++) e1.push(fr0[i].characters.length ? fr0[i].characters[-1].index : -1);
  for (i = 0; i < fr0.length - 1; i++) {
    var ln = fr0[i].lines; if (!ln.length) continue; var ll = ln[-1], np = fr0[i].paragraphs.length, bb = fr0[i].geometricBounds[2], rest = bb - (ll.baseline + 2.3);
    var lp = fr0[i].paragraphs[-1], cont = lp.tables.length && lp.characters[-1].parentTextFrames[0] != fr0[i]; if (cont) { continue; }
    if (rest > 3 && np > 3 && rest / (np - 1) <= 6.6) { spread(fr0[i], (rest - 2) / (np - 1), 1); SPR[i] = (rest - 2) / (np - 1); sp++; }
    else if (rest > 14) LOG.push('PAGE-GAP p' + (i + 1) + ' ' + rest.toFixed(0) + ' pt, ' + np + ' paragraphs');
  }
  for (k = 0; k < 12; k++) {   // every page must still end where it was measured
    main.recompose(); var bad = -1;
    for (i = 0; i < fr0.length && bad < 0; i++) if ((fr0[i].characters.length ? fr0[i].characters[-1].index : -1) != e1[i]) bad = i;
    if (bad < 0) break;
    while (bad > 0 && !SPR[bad]) bad--;
    if (!SPR[bad]) { LOG.push('PAGE MOVED p' + (bad + 1)); break; }
    spread(fr0[bad], SPR[bad], -1); SPR[bad] = 0; LOG.push('SPREAD UNDONE p' + (bad + 1));
  }
  if (main.overflows) LOG.push('FINAL-OVERSET');
  var pe = File(A[1] + '_ends.txt'); pe.open('w'); pe.write(e1.join(',')); pe.close();
  d.exportFile(ExportFormat.INDESIGN_MARKUP, File(A[1] + '.idml'));
  d.save(File(A[1] + '.indd'));
  if (A.length > 3 && A[3]) {
    var F = Folder(A[3]); if (!F.exists) F.create(); var old = F.getFiles('*.jpg'); for (i = 0; i < old.length; i++) old[i].remove();
    var jp = app.jpegExportPreferences; jp.jpegExportRange = ExportRangeOrAllPages.EXPORT_RANGE; jp.exportResolution = 90; jp.jpegQuality = JPEGOptionsQuality.HIGH; try { jp.exportingSpread = false; } catch (e) {}
    for (i = 0; i < d.pages.length; i++) { jp.pageString = d.pages[i].name; d.exportFile(ExportFormat.JPG, File(F.fsName + '/p' + (i + 1) + '.jpg')); }
  }
  tick('save'); LOG.push('TIME ' + TM.join(', '));
  LOG.unshift('OK pages ' + d.pages.length + ' images ' + imgs.length + ' boxes ' + frames.length);
  d.close(SaveOptions.NO); DOC = null;
  return LOG.join('\n');
}
var RES; try { app.doScript(function () { RES = main(); }, ScriptLanguage.JAVASCRIPT, [], UndoModes.FAST_ENTIRE_SCRIPT); } catch (e) { RES = 'ERROR line ' + e.line + ': ' + e.message + '\n' + LOG.join('\n'); try { if (DOC) DOC.close(SaveOptions.NO); } catch (x) {} }
RES;
