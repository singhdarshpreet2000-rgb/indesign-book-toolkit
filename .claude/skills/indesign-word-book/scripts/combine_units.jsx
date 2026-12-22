// combine_units.jsx <outBase(no ext)> <unit1.indd> <unit2.indd> ...
// Combines finished unit files (in the given order) into ONE document: a copy of the first file + the pages of each next file
// appended at the end (all spreads of a unit duplicated in one call so its text threads stay intact). Sources are only read.
// Checks: every unit's main story arrives with the same length, nothing overset. Saves <outBase>.indd and exports .idml + .pdf.
var ARGS = arguments, DOCS = [];
function mainStory(d) { var st = null, mx = 0; for (var i = 0; i < d.stories.length; i++) if (d.stories[i].length > mx) { mx = d.stories[i].length; st = d.stories[i]; } return st; }
function main() {
  app.scriptPreferences.measurementUnit = MeasurementUnits.POINTS;
  app.scriptPreferences.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;
  var OUT = ARGS[0], files = [];
  var noPdf = false; // last argument --no-pdf: save .indd + .idml only (a ~700-page lossless PDF takes 30+ minutes)
  for (var i = 1; i < ARGS.length; i++) { if (ARGS[i] == '--no-pdf') noPdf = true; else files.push(File(ARGS[i])); }
  if (OUT.indexOf('/output/') < 0) return 'ERROR outBase must be inside output/';
  for (var i = 0; i < files.length; i++) if (!files[i].exists) return 'ERROR missing ' + files[i].fsName;
  var log = [], expect = [];
  // first unit -> saved as the combined file (the unit file itself is not changed)
  var tgt = app.open(files[0], false); DOCS.push(tgt);
  tgt.save(File(OUT + '.indd'));
  tgt.textPreferences.smartTextReflow = false;
  expect.push(mainStory(tgt).length);
  log.push('unit file 1: ' + decodeURI(files[0].name) + ' pages ' + tgt.pages.length);
  for (var f = 1; f < files.length; f++) {
    var src = app.open(files[f], false); DOCS.push(src);
    var len = mainStory(src).length, np = src.spreads.length;
    expect.push(len);
    var off = tgt.pages.length, sm = mainStory(src), sf = sm.textContainers, keys = [];
    for (var k = 0; k < sf.length; k++) { var b = sf[k].geometricBounds; keys.push([sf[k].parentPage.documentOffset, Math.round(b[0]), Math.round(b[1]), Math.round(b[2]), Math.round(b[3])]); }
    src.spreads.itemByRange(0, np - 1).duplicate(LocationOptions.AT_END, tgt.spreads[-1]);
    // page copies break text threads: find the copied main-text frames, empty them, re-thread in order, copy the whole story in
    var chain = [];
    for (var k = 0; k < keys.length; k++) {
      var pg = tgt.pages[off + keys[k][0]], tf = pg.textFrames, hit = null;
      for (var q = 0; q < tf.length; q++) {
        var b = tf[q].geometricBounds;
        if (Math.round(b[0]) == keys[k][1] && Math.round(b[1]) == keys[k][2] && Math.round(b[2]) == keys[k][3] && Math.round(b[3]) == keys[k][4] && tf[q].rotationAngle == 0) { hit = tf[q]; break; }
      }
      if (!hit) throw new Error('unit file ' + (f + 1) + ': copied text frame for page ' + (keys[k][0] + 1) + ' not found');
      chain.push(hit);
    }
    for (var k = 0; k < chain.length; k++) { try { chain[k].previousTextFrame = NothingEnum.NOTHING; } catch (e) {} try { chain[k].nextTextFrame = NothingEnum.NOTHING; } catch (e) {} }
    for (var k = 0; k < chain.length; k++) { var cs = chain[k].parentStory; if (cs.length) cs.texts[0].remove(); }
    for (var k = 0; k + 1 < chain.length; k++) chain[k].nextTextFrame = chain[k + 1];
    sm.texts[0].duplicate(LocationOptions.AT_BEGINNING, chain[0].parentStory);
    tgt.recompose();
    src.close(SaveOptions.NO); DOCS.pop();
    log.push('unit file ' + (f + 1) + ': ' + decodeURI(files[f].name) + ' pages ' + np * 1 + ' -> combined ' + tgt.pages.length);
  }
  // one continuous page numbering: remove the section starts the appended units brought along
  for (var s = tgt.sections.length - 1; s > 0; s--) { try { tgt.sections[s].remove(); } catch (e) {} }
  tgt.sections[0].continueNumbering = false; tgt.sections[0].pageNumberStart = 1;
  tgt.recompose();
  // checks: unit main stories intact (same lengths, in order), no overset text
  var big = [];
  for (var i = 0; i < tgt.stories.length; i++) { var stt = tgt.stories[i]; if (stt.length > 2000) big.push(stt); }
  var lens = []; for (var i = 0; i < big.length; i++) lens.push(big[i].length);
  var found = 0; for (var e = 0; e < expect.length; e++) for (var i = 0; i < lens.length; i++) if (lens[i] == expect[e]) { found++; lens[i] = -1; break; }
  var over = 0; for (var i = 0; i < tgt.stories.length; i++) if (tgt.stories[i].overflows) over++;
  log.push('main stories intact: ' + found + ' / ' + expect.length + ', overset stories: ' + over + ', pages: ' + tgt.pages.length);
  if (found != expect.length || over) { tgt.close(SaveOptions.NO); DOCS = []; return 'ERROR combine check failed\n' + log.join('\n'); }
  tgt.save();
  tgt.exportFile(ExportFormat.INDESIGN_MARKUP, File(OUT + '.idml'));
  var pp = app.pdfExportPreferences;
  pp.properties = { colorBitmapSampling: Sampling.NONE, grayscaleBitmapSampling: Sampling.NONE, monochromeBitmapSampling: Sampling.NONE,
    colorBitmapCompression: BitmapCompression.ZIP, grayscaleBitmapCompression: BitmapCompression.ZIP, monochromeBitmapCompression: MonoBitmapCompression.ZIP,
    pageRange: PageRange.ALL_PAGES, exportReaderSpreads: false };
  if (!noPdf) tgt.exportFile(ExportFormat.PDF_TYPE, File(OUT + '.pdf'), false);
  tgt.close(SaveOptions.NO); DOCS = [];
  return 'OK\n' + log.join('\n');
}
var RESULT = '';
try { RESULT = main(); } catch (e) { RESULT = 'ERROR line ' + e.line + ': ' + e.message; for (var i = 0; i < DOCS.length; i++) { try { DOCS[i].close(SaveOptions.NO); } catch (e2) {} } }
RESULT;
