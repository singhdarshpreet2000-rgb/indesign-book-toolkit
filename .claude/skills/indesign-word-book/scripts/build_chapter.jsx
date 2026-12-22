// build_chapter.jsx <config.json> <content.json> <linksDir> <outBase(no ext)> <N>
// Builds a NEW InDesign document for one unit/chapter from wordbook.py's content.json, in the house style of
// cfg.styleSource (paragraph/character/table styles and the running-head master are IMPORTED; the source is only read).
// Pages: [unit page (recto)] [blank] opener (recto) + text. Saves .indd, exports .idml/.pdf/page JPEGs, writes _text.json.
// ES3 / InDesign CS6+. All sizes in points.
var ARGS = arguments, DOC = null;
// styles.strict (config): use ONLY the style source's own paragraph/cell styles - never create or redefine one.
// Helper style names map to existing styles through styles.map; local paragraph overrides are still allowed.
var SRCRE = /^\s*(Sources?|Source\s*\/\s*Note)\s*:/i; // Source-line forms the authors type
var STRICT = false, STRICTMAP = {}, STRICTUSED = {};

function readJSON(p) { var f = File(p); f.encoding = 'UTF-8'; f.open('r'); var s = f.read(); f.close(); return eval('(' + s + ')'); }
var TRACEF = null, TRACET0 = new Date().getTime(), TRACELAST = '';
function TCHECK() { if (new Date().getTime() - TRACET0 > 600000) throw new Error('build took over 10 minutes - stopped; last step: ' + TRACELAST); }
function TRACE(m) { TRACELAST = m; TCHECK(); if (!TRACEF) return; try { var f = File(TRACEF); f.encoding = 'UTF-8'; f.open('a'); f.writeln(Math.round((new Date().getTime() - TRACET0) / 1000) + 's ' + m); f.close(); } catch (e) {} }
function writeText(p, s) { var f = File(p); f.encoding = 'UTF-8'; f.open('w'); f.write(s); f.close(); }
function jstr(s) {
  var o = '"';
  for (var i = 0; i < s.length; i++) {
    var c = s.charCodeAt(i);
    if (c == 34) o += '\\"'; else if (c == 92) o += '\\\\';
    else if (c < 32 || c > 126) { var h = c.toString(16); while (h.length < 4) h = '0' + h; o += '\\u' + h; }
    else o += s.charAt(i);
  }
  return o + '"';
}
function pstyle(doc, name, props) {
  if (STRICT) {
    var nm = STRICTMAP[name] || name, s0 = doc.paragraphStyles.itemByName(nm);
    if (!s0.isValid) throw new Error('styles.strict: "' + name + '" -> "' + nm + '" is not in the style source (add it to styles.map)');
    STRICTUSED[name] = nm;
    return s0;
  }
  var s = doc.paragraphStyles.itemByName(name);
  if (!s.isValid) s = doc.paragraphStyles.add({ name: name });
  s.properties = props;
  return s;
}
function cstyle(doc, name, props) {
  if (STRICT) { var c0 = doc.characterStyles.itemByName(STRICTMAP[name] || name); return c0.isValid ? c0 : null; }
  var s = doc.characterStyles.itemByName(name);
  if (!s.isValid) s = doc.characterStyles.add({ name: name });
  s.properties = props;
  return s;
}
function need(doc, name) {
  var s = doc.paragraphStyles.itemByName(name);
  if (!s.isValid) throw new Error('paragraph style "' + name + '" not found in the style source (config styles.*)');
  return s;
}
function swatch(doc, name) {
  var s = doc.swatches.itemByName(name);
  if (!s.isValid) throw new Error('swatch "' + name + '" not found');
  return s;
}
// balance a long title onto two lines: break before and/in/of/for or after ':' nearest the middle
function balanceTitle(t, over) {
  if (!over || t.length <= over) return -1;
  var best = -1, mid = t.length / 2, re = /(: )|( (and|in|of|for|with|under) )/g, m;
  while ((m = re.exec(t)) !== null) {
    var pos = m[1] ? m.index + 1 : m.index; // index of the space to replace
    if (best < 0 || Math.abs(pos - mid) < Math.abs(best - mid)) best = pos;
  }
  return best;
}

// bold/italic on a run whose characters use a fallback font without that style (e.g. the rupee sign in STIX Two Math):
// set it character by character and leave the characters that cannot take it
var STYLE_SKIPPED = 0;
function setStyleSafe(rng, b, it) {
  var want = (b && it) ? 'Bold Italic' : (b ? 'Bold' : 'Italic'), cs = rng.characters.everyItem().getElements();
  for (var i = 0; i < cs.length; i++) { try { cs[i].fontStyle = want; } catch (e) { try { cs[i].fontStyle = b ? 'Bold' : 'Italic'; } catch (e2) { STYLE_SKIPPED++; } } }
}

function main() {
  app.scriptPreferences.measurementUnit = MeasurementUnits.POINTS;
  app.scriptPreferences.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;
  if (ARGS.length < 5) return 'ERROR usage: config.json content.json linksDir outBase N';
  var CFG = readJSON(ARGS[0]), C = readJSON(ARGS[1]), IMG = ARGS[2], OUT = ARGS[3], UNO = ARGS[4];
  TRACEF = OUT + '_trace.txt'; try { File(TRACEF).remove(); } catch (e) {} TRACE('start');
  var PG = CFG.page, ST = CFG.styles, TB = CFG.table, UP = CFG.unitPage, OP = CFG.opener;
  STRICT = !!ST.strict; STRICTMAP = ST.map || {};
  if (OUT.indexOf('/output/') < 0 && OUT.indexOf('\\output\\') < 0) return 'ERROR outBase must be inside output/';
  var SRC = File(CFG.styleSource);
  if (!SRC.exists) return 'ERROR style source not found: ' + CFG.styleSource;
  var W = PG.width, H = PG.height, COL = W - PG.inside - PG.outside;
  var UTITLE = C.title, log = [];

  var doc = app.documents.add(false); DOC = doc;
  doc.viewPreferences.horizontalMeasurementUnits = MeasurementUnits.POINTS;
  doc.viewPreferences.verticalMeasurementUnits = MeasurementUnits.POINTS;
  doc.viewPreferences.rulerOrigin = RulerOrigin.PAGE_ORIGIN;
  doc.documentPreferences.properties = { pageWidth: W, pageHeight: H, facingPages: true, pagesPerDocument: 1 };
  doc.textPreferences.smartTextReflow = false;
  doc.textPreferences.subscriptSize = 70; doc.textPreferences.subscriptPosition = 25;
  doc.textPreferences.superscriptSize = 70; doc.textPreferences.superscriptPosition = 33;
  doc.marginPreferences.properties = { top: PG.top, bottom: PG.bottom, left: PG.inside, right: PG.outside };

  TRACE('import the house style (source only read');
  // ---------- import the house style (source only read) ----------
  doc.importStyles(ImportFormat.TEXT_STYLES_FORMAT, SRC, GlobalClashResolutionStrategy.LOAD_ALL_WITH_OVERWRITE);
  doc.importStyles(ImportFormat.TABLE_AND_CELL_STYLES_FORMAT, SRC, GlobalClashResolutionStrategy.LOAD_ALL_WITH_OVERWRITE);
  doc.loadMasters(SRC, GlobalClashResolutionStrategyForMasterPage.LOAD_ALL_WITH_OVERWRITE);
  var mBody = null, replaced = false;
  for (var m = 0; m < doc.masterSpreads.length && !mBody; m++) {
    var tf = doc.masterSpreads[m].textFrames;
    for (var j = 0; j < tf.length; j++) {
      var sto = tf[j].parentStory, tx = sto.contents;
      var hasVar = sto.textVariableInstances.length > 0;
      var ix = CFG.replaceHeaderText ? tx.indexOf(CFG.replaceHeaderText) : -1;
      if (ix >= 0) { // find/change does not reach master text: replace directly
        sto.characters.itemByRange(ix, ix + CFG.replaceHeaderText.length - 1).contents = CFG.book;
        replaced = true;
      }
      if (ix >= 0 || hasVar) mBody = doc.masterSpreads[m];
    }
  }
  if (!mBody) throw new Error('no master with a running head found in the style source');
  if (CFG.replaceHeaderText && !replaced) log.push('WARNING header text "' + CFG.replaceHeaderText + '" not found in the master - verso head may show the old book title');
  var rhv = doc.textVariables.itemByName(ST.runningHeadVariable);
  if (rhv.isValid) { // comes across reading [Basic Paragraph]: point it at the title style again
    rhv.variableOptions.appliedParagraphStyle = need(doc, ST.title);
    rhv.variableOptions.searchStrategy = SearchStrategies.FIRST_ON_PAGE;
  } else log.push('WARNING text variable "' + ST.runningHeadVariable + '" not found');
  log.push('master ' + mBody.name + ', header replaced ' + replaced);

  // fonts of the style source that are not installed here -> licensed equivalents (config fontMap {family: family})
  var FM = CFG.fontMap || {};
  function famOf(f) { try { if (typeof f == 'string') return f.split('\t')[0]; return f.fontFamily; } catch (e) { return ''; } }
  function remapStyleFonts() {
    var all = doc.allParagraphStyles.concat(doc.allCharacterStyles), n = 0;
    for (var i = 0; i < all.length; i++) {
      var s = all[i], fam = '';
      try { fam = famOf(s.appliedFont); } catch (e) { continue; }
      if (!FM[fam]) continue;
      var fst = 'Regular'; try { fst = String(s.fontStyle); } catch (e) {}
      var nf = app.fonts.itemByName(FM[fam] + '\t' + fst);
      try { if (nf.isValid) s.appliedFont = nf; else { s.appliedFont = FM[fam]; s.fontStyle = fst; } n++; } catch (e) {}
    }
    return n;
  }
  function remapTextFonts() {
    var n = 0, styles = ['Regular', 'Bold', 'Italic', 'Bold Italic'];
    try { app.findChangeTextOptions.includeMasterPages = true; } catch (e) {}
    for (var fam in FM) {
      for (var q = 0; q < styles.length; q++) {
        var nf = app.fonts.itemByName(FM[fam] + '\t' + styles[q]);
        if (!nf.isValid) continue;
        app.findTextPreferences = NothingEnum.NOTHING; app.changeTextPreferences = NothingEnum.NOTHING;
        try { app.findTextPreferences.appliedFont = fam + '\t' + styles[q]; app.changeTextPreferences.appliedFont = nf; n += doc.changeText().length; } catch (e) {}
      }
    }
    app.findTextPreferences = NothingEnum.NOTHING; app.changeTextPreferences = NothingEnum.NOTHING;
    return n;
  }
  for (var fam0 in FM) { log.push('font map: ' + remapStyleFonts() + ' style(s) moved to installed fonts (' + fam0 + ' -> ' + FM[fam0] + ' ...)'); break; }

  var black = swatch(doc, 'Black'), paper = swatch(doc, 'Paper'), none = swatch(doc, 'None');
  // master: keep page items inside the trim (Ch15 recto folio box ran 16 pt past the edge), drop empty unfilled frames
  if (CFG.master) {
    for (var q = 0; q < mBody.pages.length; q++) {
      var mpg = mBody.pages[q], its = mpg.pageItems.everyItem().getElements(), right = (mpg.side == PageSideOptions.RIGHT_HAND);
      for (var j = its.length - 1; j >= 0; j--) {
        var it0 = its[j];
        try {
          if (CFG.master.removeEmptyFrames && it0.constructor.name == 'TextFrame' && it0.parentStory.length == 0 &&
              it0.fillColor.name == 'None' && (it0.strokeWeight == 0 || it0.strokeColor.name == 'None') && !it0.previousTextFrame && !it0.nextTextFrame) {
            it0.remove(); log.push('master: empty frame removed'); continue;
          }
          if (CFG.master.clipToTrim) {
            var gb = it0.geometricBounds;
            if (right && gb[3] > W + 0.5 && gb[1] < W - PG.outside) { it0.geometricBounds = [gb[0], gb[1], gb[2], W - PG.outside]; log.push('master: item clipped to the text edge (was ' + Math.round(gb[3]) + ')'); }
            if (!right && gb[1] < -0.5 && gb[3] > PG.outside) { it0.geometricBounds = [gb[0], PG.outside, gb[2], gb[3]]; log.push('master: item clipped to the text edge (was ' + Math.round(gb[1]) + ')'); }
          }
        } catch (e) {}
      }
    }
  }

  TRACE('styles ----------');
  // ---------- styles ----------
  var S = { body: need(doc, ST.body), list: need(doc, ST.list), table: need(doc, ST.table), h1: need(doc, ST.h1),
    title: need(doc, ST.title), no: need(doc, ST.number) };
  // second heading level: from the style source, or created from Subhead-1 (config headings.h2Style)
  var h2s = doc.paragraphStyles.itemByName(ST.h2);
  if (!h2s.isValid && CFG.headings && CFG.headings.h2Style) { h2s = pstyle(doc, ST.h2, { basedOn: S.h1 }); h2s.properties = CFG.headings.h2Style; log.push('style ' + ST.h2 + ' created from ' + ST.h1); }
  S.h2 = h2s.isValid ? h2s : need(doc, ST.h2);
  S.first = ST.bodyFirst ? need(doc, ST.bodyFirst) : S.body;
  if (CFG.bodyLeadingAuto && ST.bodyFirst && !STRICT) S.first.leading = Leading.AUTO;
  if (CFG.bodyLeadingAuto && !STRICT) S.body.leading = Leading.AUTO;
  if (CFG.widowOrphanLines && !STRICT) S.body.properties = { keepLinesTogether: true, keepFirstLines: CFG.widowOrphanLines, keepLastLines: CFG.widowOrphanLines };
  var GS = STRICT ? [] : (CFG.text.grepStyles || []);
  for (var g = 0; g < GS.length; g++) {
    var cp = {};
    if (GS[g].noBreak) cp.noBreak = true;
    if (GS[g].subscript) cp.position = Position.SUBSCRIPT;
    if (GS[g].superscript) cp.position = Position.SUPERSCRIPT;
    S.body.nestedGrepStyles.add({ appliedCharacterStyle: cstyle(doc, GS[g].name, cp), grepExpression: GS[g].expr });
  }
  var STRICT_GLYPHS = (STRICT && C.missingGlyphs && C.missingGlyphs.length) ? C.missingGlyphs : null; // set LOCALLY in a fallback font after the text is in
  if (!STRICT && C.missingGlyphs && C.missingGlyphs.length && CFG.text.glyphFallbackFont) {
    var cls = '';
    for (var q = 0; q < C.missingGlyphs.length; q++) { var hx = C.missingGlyphs[q].toString(16).toUpperCase(); cls += '\\x{' + hx + '}'; }
    var gfs = cstyle(doc, 'Glyph fallback', {});
    var FL = (CFG.text.glyphFallbackFont instanceof Array) ? CFG.text.glyphFallbackFont : [CFG.text.glyphFallbackFont], gname = '';
    for (var q = 0; q < FL.length && !gname; q++) {
      var gf = app.fonts.itemByName(FL[q] + '\tRegular');
      try { if (gf.isValid && gf.status == FontStatus.INSTALLED) { gfs.appliedFont = gf; gname = FL[q]; } } catch (e) {} // a font OBJECT (a name in a properties object was silently ignored)
    }
    if (!gname) throw new Error('none of the fallback fonts is installed: ' + FL.join(', '));
    S.body.nestedGrepStyles.add({ appliedCharacterStyle: gfs, grepExpression: '[' + cls + ']' });
    log.push('fallback font ' + gname + ' for ' + C.missingGlyphs.length + ' character(s) missing in the body font');
  }
  if (!STRICT) {
  S.h1.properties = { keepWithNext: 2, keepLinesTogether: true, keepAllLinesTogether: true, justification: Justification.LEFT_ALIGN };
  S.h2.properties = { keepWithNext: 2, keepLinesTogether: true, keepAllLinesTogether: true, justification: Justification.LEFT_ALIGN };
  }
  if (CFG.headings && CFG.headings.hangIndent && !STRICT) {
    var hang = CFG.headings.hangIndent, longNum = false;
    for (var q = 0; q < C.items.length; q++) { var it0 = C.items[q]; if ((it0.s == 'H1' || it0.s == 'H2') && /^\d+\.\d+\.?\d*\s/.test(it0.text) && it0.text.match(/^(\S+)/)[1].length >= 4) longNum = true; }
    if (longNum) hang = CFG.headings.hangIndentLong || hang + 6;
    S.h1.properties = { leftIndent: hang, firstLineIndent: -hang }; S.h2.properties = { leftIndent: hang, firstLineIndent: -hang };
    log.push('heading hanging indent ' + hang + ' pt');
  }
  if (CFG.headings && CFG.headings.h1SpaceBefore != null && !STRICT) S.h1.spaceBefore = CFG.headings.h1SpaceBefore;
  if (CFG.headings && CFG.headings.h2SpaceBefore != null && !STRICT) S.h2.spaceBefore = CFG.headings.h2SpaceBefore;
  var BU = CFG.bullets;
  var sBullet = pstyle(doc, 'Indent bullet', { basedOn: S.list, spaceAfter: BU.spaceAfter, bulletsAndNumberingListType: ListType.BULLET_LIST });
  if (!STRICT) {
  sBullet.bulletChar.characterType = BulletCharacterType.UNICODE_ONLY;
  sBullet.bulletChar.characterValue = BU['char'];
  // own char style: otherwise the bullet takes a bold run-in term's formatting (bold, larger bullet)
  sBullet.bulletsCharacterStyle = cstyle(doc, 'Bullet char', { appliedFont: BU.font, fontStyle: 'Regular', pointSize: S.body.pointSize });
  sBullet.bulletsTextAfter = '^t';
  }
  var list2 = doc.paragraphStyles.itemByName(ST.list2 || '');
  if (!list2.isValid) list2 = pstyle(doc, 'Indent-1', { basedOn: S.list, leftIndent: 36, firstLineIndent: -18 });
  var sBullet2 = pstyle(doc, 'Indent bullet 2', { basedOn: list2, leftIndent: 36, firstLineIndent: -18, spaceAfter: BU.spaceAfter, bulletsAndNumberingListType: ListType.BULLET_LIST });
  if (!STRICT) {
  sBullet2.bulletChar.characterType = BulletCharacterType.UNICODE_ONLY;
  sBullet2.bulletChar.characterValue = BU.char2 || 0x2013;
  sBullet2.bulletsCharacterStyle = sBullet.bulletsCharacterStyle;
  sBullet2.bulletsTextAfter = '^t';
  }
  var sNum2 = pstyle(doc, 'Indent number 2', { basedOn: list2, leftIndent: 36, firstLineIndent: -18 });
  var RG = CFG.reviewGroups || { spaceBefore: 6, spaceAfter: 3, tab: true };
  var sQopt = pstyle(doc, 'Indent question option', { basedOn: S.list, leftIndent: 28, firstLineIndent: 0, spaceAfter: 1 }); // (a)-(d), Ans: under the question text
  var sQwide = pstyle(doc, 'Indent question', { basedOn: S.list, leftIndent: 28, firstLineIndent: -28 }); // "Q10." needs > 18 pt
  var sGroup = pstyle(doc, 'Indent bold', { basedOn: S.list, fontStyle: 'Bold', keepWithNext: 2, spaceBefore: RG.spaceBefore, spaceAfter: RG.spaceAfter });
  var sEq = pstyle(doc, 'Equation', { basedOn: S.body, justification: Justification.CENTER_ALIGN, balanceRaggedLines: true, spaceBefore: 2, spaceAfter: 6 });
  var sFig = pstyle(doc, 'Figure', { basedOn: S.table, justification: Justification.CENTER_ALIGN, spaceBefore: 4, spaceAfter: 4, keepWithNext: 1, keepFirstLines: 1, keepLastLines: 1, firstLineIndent: 0, leftIndent: 0, rightIndent: 0 });
  var capBase = ST.caption ? need(doc, ST.caption) : S.table; // editor's captions: the source's bold centred style
  var sFigCap = pstyle(doc, 'Figure caption', { basedOn: capBase, spaceAfter: 8, keepLinesTogether: true, keepAllLinesTogether: true, firstLineIndent: 0, leftIndent: 0 });
  var sTabCap = pstyle(doc, 'Table caption', { basedOn: capBase, spaceBefore: 10, spaceAfter: 4, keepWithNext: 1, keepLinesTogether: true, keepAllLinesTogether: true, firstLineIndent: 0, leftIndent: 0 });
  if (ST.caption && !STRICT) { sFigCap.properties = { justification: Justification.CENTER_ALIGN, spaceBefore: 2, balanceRaggedLines: true }; sTabCap.justification = Justification.CENTER_ALIGN; }
  if (CFG.captions.italic && !STRICT) { sFigCap.fontStyle = 'Italic'; }
  if (CFG.captions.noBreakUrls && !STRICT) { // a URL in a caption wraps as a whole, never "(https:// / www..."
    var cNB = cstyle(doc, 'No break', { noBreak: true });
    sFigCap.nestedGrepStyles.add({ appliedCharacterStyle: cNB, grepExpression: '\\(?https?://[^\\s)]+\\)?' });
    sTabCap.nestedGrepStyles.add({ appliedCharacterStyle: cNB, grepExpression: '\\(?https?://[^\\s)]+\\)?' });
  }
  var sCell = pstyle(doc, 'Table cell', { basedOn: S.table, justification: Justification.LEFT_ALIGN, spaceBefore: 0, spaceAfter: 0, hyphenation: false, firstLineIndent: 0, leftIndent: 0 });
  // nested list levels (config lists.nested): bullet / number / continuation styles per level, STEP pt per level
  var LN = CFG.lists && CFG.lists.nested, STEP = (CFG.lists && CFG.lists.step) || 18, LVS = {};
  function lvStyle(kind, lvl) {
    if (lvl < 1) return S.first;
    var key = kind + lvl; if (LVS[key]) return LVS[key];
    var nm = (kind == 'b' ? 'List bullet ' : (kind == 'n' ? 'List number ' : 'List cont ')) + lvl;
    var props = { basedOn: S.list, leftIndent: STEP * lvl, firstLineIndent: kind == 'c' ? 0 : -STEP, spaceAfter: (kind == 'b' ? CFG.bullets.spaceAfter : S.list.spaceAfter) };
    var s = pstyle(doc, nm, props);
    if (kind == 'b' && !STRICT) {
      s.bulletsAndNumberingListType = ListType.BULLET_LIST;
      s.bulletChar.characterType = BulletCharacterType.UNICODE_ONLY; s.bulletChar.characterValue = CFG.bullets['char'];
      s.bulletsCharacterStyle = cstyle(doc, 'Bullet char', { appliedFont: CFG.bullets.font, fontStyle: 'Regular', pointSize: S.body.pointSize });
      s.bulletsTextAfter = '^t';
    }
    LVS[key] = s; return s;
  }
  if (!STRICT) sCell.fillColor = black; // the source's table style may set white text (editor's 'Table copy' = Paper): cells looked empty
  var sCellHead = pstyle(doc, 'Table cell head', { basedOn: sCell, fontStyle: TB.headerBold ? 'Bold' : 'Regular', fillColor: black });
  // table style: header bold, body optionally zebra (alternating rows), Chapter 15 rules and insets
  var csStrict = null;
  if (STRICT) { csStrict = doc.cellStyles.itemByName(TB.cellStyle || '[None]'); if (!csStrict.isValid) throw new Error('styles.strict: cell style "' + TB.cellStyle + '" not in the style source (config table.cellStyle)'); }
  if (!STRICT) {
  var csHead = doc.cellStyles.itemByName(TB.styleName + ' head'); if (!csHead.isValid) csHead = doc.cellStyles.add({ name: TB.styleName + ' head' });
  var csBody = doc.cellStyles.itemByName(TB.styleName + ' body'); if (!csBody.isValid) csBody = doc.cellStyles.add({ name: TB.styleName + ' body' });
  var tcol = swatch(doc, TB.strokeColor), tsw = TB.stroke, tin = TB.insets;
  var cellProps = { topInset: tin[0], leftInset: tin[1], bottomInset: tin[2], rightInset: tin[3], verticalJustification: VerticalJustification.TOP_ALIGN,
    topEdgeStrokeWeight: tsw, bottomEdgeStrokeWeight: tsw, leftEdgeStrokeWeight: tsw, rightEdgeStrokeWeight: tsw,
    topEdgeStrokeColor: tcol, bottomEdgeStrokeColor: tcol, leftEdgeStrokeColor: tcol, rightEdgeStrokeColor: tcol };
  csHead.properties = cellProps; csHead.appliedParagraphStyle = sCellHead;
  if (TB.headerFill) { // editor Unit 2: header row black, white bold text
    csHead.fillColor = swatch(doc, TB.headerFill); csHead.fillTint = (TB.headerTint == null) ? 100 : TB.headerTint;
    sCellHead.fillColor = swatch(doc, TB.headerTextColor || 'Paper');
  }
  csBody.properties = cellProps; csBody.appliedParagraphStyle = sCell;
  var tStyle = doc.tableStyles.itemByName(TB.styleName); if (!tStyle.isValid) tStyle = doc.tableStyles.add({ name: TB.styleName });
  tStyle.properties = { headerRegionCellStyle: csHead, bodyRegionCellStyle: csBody,
    topBorderStrokeWeight: tsw, bottomBorderStrokeWeight: tsw, leftBorderStrokeWeight: tsw, rightBorderStrokeWeight: tsw,
    topBorderStrokeColor: tcol, bottomBorderStrokeColor: tcol, leftBorderStrokeColor: tcol, rightBorderStrokeColor: tcol,
    spaceBefore: TB.spaceBefore, spaceAfter: TB.spaceAfter };
  if (TB.zebra) {
    var zf = swatch(doc, TB.zebraFill), zFirst = TB.zebraFirstBodyRow;
    try { var tname = TB.zebraFill + ' ' + TB.zebraTint + '%'; var tsw0 = doc.tints.itemByName(tname); if (!tsw0.isValid) doc.tints.add(zf, { tintValue: TB.zebraTint }); } catch (e) {}
    tStyle.properties = { alternatingFills: AlternatingFillsTypes.ALTERNATING_ROWS,
      startRowFillColor: zFirst ? zf : paper, startRowFillTint: zFirst ? TB.zebraTint : 100, startRowFillCount: 1,
      endRowFillColor: zFirst ? paper : zf, endRowFillTint: zFirst ? 100 : TB.zebraTint, endRowFillCount: 1 };
  }
  }
  var UF = UP.font;
  // unit-page styles have their own names: must NOT be the title style, or they leak into the running head
  var uBlock = pstyle(doc, 'Unit banner block', { basedOn: S.body, appliedFont: UF, fontStyle: 'Bold', pointSize: 10, tracking: 150, fillColor: paper, spaceAfter: 8, justification: Justification.LEFT_ALIGN });
  var uUnit = pstyle(doc, 'Unit banner unit', { basedOn: S.body, appliedFont: UF, fontStyle: 'Bold', pointSize: 13, tracking: 300, fillColor: paper, spaceAfter: 4, justification: Justification.LEFT_ALIGN });
  var uTitle = pstyle(doc, 'Unit banner title', { basedOn: S.body, appliedFont: UF, fontStyle: 'Bold', pointSize: UP.bannerTitleSize, fillColor: paper, spaceAfter: 10, justification: Justification.LEFT_ALIGN });
  var uText = pstyle(doc, 'Unit banner text', { basedOn: S.body, appliedFont: UF, fontStyle: 'Regular', pointSize: 10.5, fillColor: paper, spaceAfter: 0, justification: Justification.LEFT_JUSTIFIED });
  var uBoxHead = pstyle(doc, 'Unit box head', { basedOn: S.body, appliedFont: UF, fontStyle: 'Bold', pointSize: 12, spaceAfter: 5, justification: Justification.LEFT_ALIGN });
  var uBoxItem = pstyle(doc, 'Unit box item', { basedOn: S.body, appliedFont: UF, fontStyle: 'Regular', pointSize: 10.5, spaceAfter: 1.5, leftIndent: 18, firstLineIndent: -18, justification: Justification.LEFT_ALIGN });

  TRACE('pages ----------');
  // ---------- pages ----------
  var hasUnit = UP.enabled && (C.banner || C.contents);
  var PP = CFG.partPage || {}, hasPart = !!(C.part && PP.enabled);
  var first = hasUnit ? (UP.blankPageAfter ? 2 : 1) : 0; // index of the opener page
  if (first == 1) first = 2; // opener must be a recto: unit page (1), its verso (2, blank), opener (3)
  if (hasPart) first = 2;    // part page (recto), blank verso, opener (recto)
  while (doc.pages.length < PG.maxPages) doc.pages.add(LocationOptions.AT_END);
  for (var i = 0; i < doc.pages.length; i++) {
    var pg = doc.pages[i];
    pg.appliedMaster = (i <= first) ? NothingEnum.NOTHING : mBody;
    pg.marginPreferences.properties = { top: PG.top, bottom: PG.bottom, left: PG.inside, right: PG.outside };
  }
  for (var m = doc.masterSpreads.length - 1; m >= 0; m--) {
    var ms = doc.masterSpreads[m];
    if (ms.id != mBody.id && ms.pageItems.length == 0) { try { ms.remove(); } catch (e) {} }
  }
  var sec = doc.sections[0]; sec.continueNumbering = false; sec.pageNumberStart = PG.startPage;
  if (PG.startPage % 2 == 0) log.push('WARNING startPage is even: page 1 of this file will be a verso');

  function applyCellRuns(cell, runsList, tabbedFirst) { // sub/superscripts (formulas) inside a unit-page cell
    if (!runsList) return;
    for (var pi = 0; pi < runsList.length && pi < cell.paragraphs.length; pi++) {
      var par = cell.paragraphs[pi], pos = 0, rr = runsList[pi];
      var txt = par.contents.replace(/\r$/, ''), src = '';
      for (var q = 0; q < rr.length; q++) src += rr[q][0];
      var shift = txt.length - src.length; // tab replacing a space keeps the length; guard anyway
      if (shift != 0) continue;
      for (var q = 0; q < rr.length; q++) {
        var t = rr[q][0];
        if (t.length && (rr[q][3] || rr[q][4])) par.characters.itemByRange(pos, pos + t.length - 1).position = rr[q][3] ? Position.SUPERSCRIPT : Position.SUBSCRIPT;
        pos += t.length;
      }
    }
  }
  TRACE('part page: the editors part-page frame ');
  // ---------- part page: the editor's part-page frame copied from the sample (only read), label + title replaced ----------
  if (hasPart) {
    var pf = File(PP.source || CFG.styleSource), sdoc = null, mine = true;
    for (var q = 0; q < app.documents.length; q++) { try { if (app.documents[q].fullName.fsName == pf.fsName) { sdoc = app.documents[q]; mine = false; } } catch (e) {} }
    if (!sdoc) sdoc = app.open(pf, false);
    try {
      var sfr = sdoc.pages[PP.sourcePage || 0].textFrames[0];
      var sp0 = sdoc.pages[PP.sourcePage || 0].bounds, sgb = sfr.geometricBounds;
      var rel = [sgb[0] - sp0[0], sgb[1] - sp0[1], sgb[2] - sp0[0], sgb[3] - sp0[1]]; // page-relative (the sample's zero point is shifted)
      var dup = sdoc.spreads[sfr.parentPage.parent.index].duplicate(LocationOptions.AT_END, doc.spreads[-1]);
      var pfr = null, its = dup.textFrames.everyItem().getElements();
      for (var q = 0; q < its.length; q++) if (its[q].parentStory.tables.length) pfr = its[q];
      if (!pfr) throw new Error('part page frame not found in the sample');
      pfr.move(doc.pages[0]);
      var pb = doc.pages[0].bounds;
      pfr.geometricBounds = [pb[0] + rel[0], pb[1] + rel[1], pb[0] + rel[2], pb[1] + rel[3]];
      for (var q = dup.pages.length - 1; q >= 0; q--) dup.pages[q].remove();
      var pst = pfr.parentStory;
      pst.tables[0].cells[0].contents = C.part.label;
      var lp0 = pst.paragraphs[pst.paragraphs.length - 1], ln0 = lp0.characters.length;
      if (lp0.characters[-1].contents == '\r') ln0--;
      lp0.characters.itemByRange(0, ln0 - 1).contents = C.part.title;
      doc.recompose(); lp0 = pst.paragraphs[pst.paragraphs.length - 1]; // re-read: the old reference covers only the old text length
      var psz = lp0.characters[0].pointSize, minPsz = psz - 4;
      lp0.pointSize = psz; lp0.capitalization = lp0.characters[0].capitalization; // one look for the whole title
      while (pfr.overflows && lp0.pointSize > minPsz) { lp0.pointSize = lp0.pointSize - 1; doc.recompose(); lp0 = pst.paragraphs[pst.paragraphs.length - 1]; } // long part title: a little smaller
      var grow = 0;
      while (pfr.overflows && grow < 6) { var g0 = pfr.geometricBounds; pfr.geometricBounds = [g0[0] - 6, g0[1], g0[2] + 6, g0[3]]; doc.recompose(); grow++; } // else a taller band (2 lines)
      if (pfr.overflows) throw new Error('part page title does not fit: ' + C.part.title);
      if (lp0.pointSize != psz || grow) log.push('part page title fitted: ' + lp0.pointSize + ' pt' + (grow ? ', band +' + (12 * grow) + ' pt' : ''));
      log.push('part page: ' + C.part.label + ' ' + C.part.title + ' (frame copied from the sample page ' + ((PP.sourcePage || 0) + 1) + ')');
    } finally { if (mine) sdoc.close(SaveOptions.NO); }
  }

  TRACE('unit page ----------');
  // ---------- unit page ----------
  var dst = null;
  if (hasUnit) {
    var dv = doc.pages[0].textFrames.add({ geometricBounds: [PG.top, PG.inside, H - PG.bottom, W - PG.outside] });
    dv.textFramePreferences.verticalJustification = VerticalJustification.CENTER_ALIGN;
    dst = dv.parentStory;
    dst.insertionPoints[0].contents = 'X';
    dst.paragraphs[0].appliedParagraphStyle = S.body;
    dst.paragraphs[0].properties = { spaceBefore: 0, spaceAfter: 0, leading: Leading.AUTO, justification: Justification.LEFT_ALIGN };
    var ip = 0;
    if (C.banner) {
      var bt = dst.insertionPoints[ip].tables.add({ bodyRowCount: 1, columnCount: 1 }); ip++;
      bt.width = COL;
      var bc = bt.cells[0];
      bc.contents = C.banner.join('\r');
      var bst = [uBlock, uUnit, uTitle, uText];
      for (var i = 0; i < bc.paragraphs.length; i++) bc.paragraphs[i].appliedParagraphStyle = (i < 4) ? bst[i] : uText;
      applyCellRuns(bc, C.bannerRuns);
      bc.properties = { fillColor: swatch(doc, UP.bannerFill), fillTint: UP.bannerTint, topInset: 20, bottomInset: 22, leftInset: 22, rightInset: 22,
        topEdgeStrokeWeight: 0, bottomEdgeStrokeWeight: 0, leftEdgeStrokeWeight: 0, rightEdgeStrokeWeight: 0 };
      bt.properties = { spaceBefore: 0, spaceAfter: 0, topBorderStrokeWeight: 0, bottomBorderStrokeWeight: 0, leftBorderStrokeWeight: 0, rightBorderStrokeWeight: 0 };
    }
    if (C.contents) { // directly after the banner, same paragraph: no empty paragraph = no big gap
      var xt = dst.insertionPoints[ip].tables.add({ bodyRowCount: 1, columnCount: 1 });
      xt.width = COL;
      var xc = xt.cells[0], items = [];
      for (var i = 0; i < C.contents.length; i++) items.push(C.contents[i].replace(/^(\d+\.) /, '$1\t'));
      xc.contents = items.join('\r');
      for (var i = 0; i < xc.paragraphs.length; i++) xc.paragraphs[i].appliedParagraphStyle = (i == 0) ? uBoxHead : uBoxItem;
      applyCellRuns(xc, C.contentsRuns, true);
      var bar = swatch(doc, UP.boxBarColor);
      xc.properties = { fillColor: swatch(doc, UP.boxFill), fillTint: UP.boxTint, topInset: 14, bottomInset: 14, leftInset: 20, rightInset: 16,
        leftEdgeStrokeWeight: UP.boxBar, leftEdgeStrokeColor: bar, leftEdgeStrokeTint: 100,
        topEdgeStrokeWeight: 0, bottomEdgeStrokeWeight: 0, rightEdgeStrokeWeight: 0 };
      xt.properties = { spaceBefore: C.banner ? UP.gap : 0, spaceAfter: 0, topBorderStrokeWeight: 0, bottomBorderStrokeWeight: 0, rightBorderStrokeWeight: 0,
        leftBorderStrokeWeight: UP.boxBar, leftBorderStrokeColor: bar };
    }
    dst.characters[-1].remove(); // the placeholder
    // fit: a unit page has no running head - use the space, then step the box/banner text down until nothing is overset
    doc.recompose();
    var fitStep = 0;
    if (dst.overflows) { dv.geometricBounds = [54, PG.inside, H - 54, W - PG.outside]; doc.recompose(); fitStep++; }
    while (dst.overflows && fitStep < 8) {
      uBoxItem.pointSize = uBoxItem.pointSize - 0.5; uText.pointSize = uText.pointSize - 0.5;
      if (fitStep % 2 == 0) uTitle.pointSize = Math.max(16, uTitle.pointSize - 2);
      doc.recompose(); fitStep++;
    }
    if (fitStep) log.push('unit page fitted in ' + fitStep + ' step(s): box text ' + uBoxItem.pointSize + ' pt, banner text ' + uText.pointSize + ' pt');
  }

  TRACE('chapter story ----------');
  // ---------- chapter story ----------
  var frames = [];
  for (var i = first; i < doc.pages.length; i++) {
    var fr = doc.pages[i].textFrames.add({ geometricBounds: [PG.top, PG.inside, H - PG.bottom, W - PG.outside] });
    if (frames.length) frames[frames.length - 1].nextTextFrame = fr;
    frames.push(fr);
  }
  var st = frames[0].parentStory;
  function fitColumns(tb, label) { TRACE('fitColumns ' + label); // overset cell text is hidden: widen that column, take the space from the widest other column
    doc.recompose();
    for (var fitN = 0; fitN < 40; fitN++) {
      var ovc = -1, cl2 = tb.cells.everyItem().getElements();
      for (var q = 0; q < cl2.length; q++) { if (cl2[q].overflows) { ovc = cl2[q].parentColumn.index; break; } }
      if (ovc < 0) return;
      var wide = -1, ww = 0;
      for (var q = 0; q < tb.columns.length; q++) if (q != ovc && tb.columns[q].width > ww) { ww = tb.columns[q].width; wide = q; }
      if (wide < 0 || ww < 60) { log.push('WARNING ' + label + ': overset cell in column ' + (ovc + 1) + ' cannot be widened'); break; } // -> per-cell fallback below
      tb.columns[ovc].width = tb.columns[ovc].width + 6; tb.columns[wide].width = tb.columns[wide].width - 6;
      doc.recompose();
      if (fitN == 0) log.push(label + ': column ' + (ovc + 1) + ' widened (overset cell text)');
    }
    // still overset (narrow multi-column table): hyphenate that cell, then 8.5 pt, only for the cells that need it
    var cl3 = tb.cells.everyItem().getElements(), fixed = 0;
    for (var q = 0; q < cl3.length; q++) {
      if (!cl3[q].overflows) continue;
      cl3[q].texts[0].hyphenation = true; cl3[q].texts[0].hyphenateWordsLongerThan = 6; doc.recompose();
      if (cl3[q].overflows) { cl3[q].texts[0].pointSize = 8.5; doc.recompose(); }
      if (cl3[q].overflows) { cl3[q].leftInset = 1; cl3[q].rightInset = 1; doc.recompose(); } // narrow data column: thinner side insets (local)
      if (cl3[q].overflows) { cl3[q].texts[0].pointSize = 8; doc.recompose(); }
      if (cl3[q].overflows) { cl3[q].texts[0].pointSize = 7.5; doc.recompose(); } // readable minimum (layout-quality.md)
      fixed++;
      if (cl3[q].overflows) log.push('WARNING ' + label + ': cell "' + cl3[q].texts[0].contents.substr(0, 25) + '" still overset');
    }
    if (fixed) log.push(label + ': ' + fixed + ' cell(s) hyphenated/reduced so no text is hidden');
  }
  function addPara(text, style) {
    var start = st.characters.length;
    st.insertionPoints[-1].contents = text + '\r';
    var p = st.characters[start].paragraphs[0];
    p.appliedParagraphStyle = style;
    return { p: p, start: start };
  }
  function applyRuns(start, runs, noItalic, noBold, forceBold) {
    var pos = start;
    for (var r = 0; r < runs.length; r++) {
      var t = runs[r][0], b = (runs[r][1] && !noBold) || (forceBold && runs[r][2] && !noItalic), it = runs[r][2] && !noItalic, sup = runs[r][3], sub = runs[r][4];
      if (t.length && (b || it || sup || sub)) {
        var rng = st.characters.itemByRange(pos, pos + t.length - 1);
        try { if (b && it) rng.fontStyle = 'Bold Italic'; else if (b) rng.fontStyle = 'Bold'; else if (it) rng.fontStyle = 'Italic'; } catch (e) { setStyleSafe(rng, b, it); }
        if (sup) rng.position = Position.SUPERSCRIPT;
        if (sub) rng.position = Position.SUBSCRIPT;
      }
      pos += t.length;
    }
  }
  function boldLabel(start, text, re) {
    var m = text.match(re);
    if (m) st.characters.itemByRange(start, start + m[0].length - 1).fontStyle = 'Bold';
  }
  function tabbed(text, runs) {
    if (!CFG.text.numberTab) return text;
    var m = text.match(CFG.text.numberTabPattern ? new RegExp(CFG.text.numberTabPattern) : /^(Q\s?\d+\.|\d+\.|[A-Z]\.) /);
    if (!m) return text;
    var n = m[1].length;
    if (runs.length && runs[0][0].length > n) runs[0][0] = runs[0][0].substr(0, n) + '\t' + runs[0][0].substr(n + 1);
    return text.substr(0, n) + '\t' + text.substr(n + 1);
  }

  // opener: [blank line] [BANNER | N table in the number style] title (balanced if long)
  if (OP.blankLine) addPara('', S.body);
  if (OP.numberLine) addPara(OP.numberLine.replace('{n}', UNO), S.no); // "Chapter 1" (style: caps + grey band)
  if (OP.banner) {
    var a0 = st.characters.length;
    var ot = st.insertionPoints[-1].tables.add({ bodyRowCount: 1, columnCount: 2 });
    st.insertionPoints[-1].contents = '\r';
    st.characters[a0].paragraphs[0].appliedParagraphStyle = S.no;
    ot.cells[0].contents = CFG.bannerWord; ot.cells[1].contents = String(UNO);
    ot.cells.everyItem().texts[0].paragraphs.everyItem().appliedParagraphStyle = S.no;
    ot.cells[0].texts[0].paragraphs[0].justification = Justification.LEFT_ALIGN;
    if (OP.bannerCaps) ot.cells[0].texts[0].capitalization = Capitalization.ALL_CAPS; // editor: "Chapter" set in caps locally
    ot.columns[0].width = Math.max(46, 10.8 * CFG.bannerWord.length);
    ot.columns[1].width = 27.3 + 7 * Math.max(0, String(UNO).length - 2);
    var sw = OP.bannerStroke;
    ot.cells.everyItem().properties = { topInset: 4, bottomInset: 4, leftInset: 4, rightInset: 4,
      topEdgeStrokeWeight: sw, bottomEdgeStrokeWeight: sw, leftEdgeStrokeWeight: sw, rightEdgeStrokeWeight: sw,
      topEdgeStrokeColor: black, bottomEdgeStrokeColor: black, leftEdgeStrokeColor: black, rightEdgeStrokeColor: black };
    ot.cells[1].fillColor = black;
    ot.cells[1].texts[0].fillColor = paper;
  }
  if (OP.greyBanner && !C.noBanner) { // publisher (Plantation Crops): one full-width borderless grey cell "CHAPTER - N" in the number style
    var gb = OP.greyBanner, g0 = st.characters.length;
    var gt = st.insertionPoints[-1].tables.add({ bodyRowCount: 1, columnCount: 1 });
    st.insertionPoints[-1].contents = '\r';
    st.characters[g0].paragraphs[0].appliedParagraphStyle = S.no;
    gt.width = COL;
    gt.cells[0].contents = (gb.text || 'CHAPTER - {n}').replace('{n}', UNO);
    gt.cells[0].texts[0].paragraphs.everyItem().appliedParagraphStyle = S.no;
    gt.cells[0].properties = { topInset: 4, bottomInset: 4, leftInset: 4, rightInset: 4,
      topEdgeStrokeWeight: 0, bottomEdgeStrokeWeight: 0, leftEdgeStrokeWeight: 0, rightEdgeStrokeWeight: 0 };
    gt.properties = { topBorderStrokeWeight: 0, bottomBorderStrokeWeight: 0, leftBorderStrokeWeight: 0, rightBorderStrokeWeight: 0 };
    gt.cells[0].fillColor = black; gt.cells[0].fillTint = (gb.tint == null) ? 15 : gb.tint;
  }
  if (C.titleRuns) { UTITLE = ''; for (var tr0 = 0; tr0 < C.titleRuns.length; tr0++) UTITLE += C.titleRuns[tr0][0]; }
  var ta = addPara(UTITLE, S.title);
  if (C.titleRuns) {
    applyRuns(ta.start, C.titleRuns, false, false, false);
    var tp0 = ta.start;
    for (var tr1 = 0; tr1 < C.titleRuns.length; tr1++) {
      var tl1 = C.titleRuns[tr1][0].length;
      if (C.titleRuns[tr1][2] && tl1) { // species name: publisher sets it Bold Italic, not in capitals
        var trg = st.characters.itemByRange(tp0, tp0 + tl1 - 1);
        trg.capitalization = Capitalization.NORMAL;
        try { trg.fontStyle = 'Bold Italic'; } catch (e) { try { trg.appliedFont = S.title.appliedFont.name.split('\t')[0] + '\tBold Italic'; } catch (e2) {} }
      }
      tp0 += tl1;
    }
  }
  var br = balanceTitle(UTITLE, OP.titleBreakOver);
  if (br >= 0) { st.characters[ta.start + br].insertionPoints[-1].contents = SpecialCharacters.FORCED_LINE_BREAK; log.push('title balanced after char ' + br + ' (space kept for the running head)'); }

  var figs = [], tabs = 0, tabsSpaced = 0, prevS = 'TITLE', LASTROW = null;
  var maxDepth = 0;
  function placeEqs(start, eqs, tx) { // Word equation pictures at their \uE000 marks (inline graphics on the baseline); tx: cell text
    var T = tx || st, k = 0, done = 0, end;
    if (tx) { start = 0; end = tx.characters.length - 1; } else { end = st.characters[start].paragraphs[0].characters[-1].index; }
    for (var i = start; i <= end && k < eqs.length; i++) {
      if (T.characters[i].contents != '\uE000') continue;
      var e = eqs[k++];
      if (!e.file) continue;
      T.insertionPoints[i].place(File(IMG + '/' + e.file));
      T.characters[i + 1].remove();
      var gr = T.characters[i].allGraphics[0], rect = gr.parent, sc = 100;
      if (!/\.pdf$/i.test(e.file)) { var ppi = gr.actualPpi[0], natW = e.px[0] / ppi * 72; sc = 100 * e.w / natW; } // vector PDF: the page is the formula at its true size
      gr.absoluteHorizontalScale = sc; gr.absoluteVerticalScale = sc;
      rect.fit(FitOptions.FRAME_TO_CONTENT);
      rect.strokeWeight = 0; rect.strokeColor = none;
      if (e.depth && /\.pdf$/i.test(e.file) && eqs.length == 1 && !tx && T.characters[start].paragraphs[0].contents.indexOf('\n') < 0) { try { rect.anchoredObjectSettings.anchorYoffset = -e.depth; maxDepth = Math.max(maxDepth, e.depth); } catch (ee) {} } // one picture on a one-line equation: baseline on the text baseline (several pictures / lines: on the baseline, never overlapping) // formula baseline on the text baseline: fraction bar level with the label // weight FIRST: colour None then weight 0 leaves a 1 pt black stroke
      done++;
    }
    return done;
  }
  var eqPlaced = 0, PENDWRAP = null, WRAPCAPS = [], nWrap = 0;
  // figures.wrap: a small picture (+ caption) in an anchored frame flush right in the column, text wrapping on its left
  function unwrapFrame(wf) { // a wrapped figure frame -> its own centred figure paragraph (inline)
    var ach = wf.parent, ai = ach.index;
    if (ai > 0 && st.characters[ai - 1].contents != '\r') { st.insertionPoints[ai].contents = '\r'; ai++; } // break before the anchor
    if (ai + 1 < st.characters.length && st.characters[ai + 1].contents != '\r') st.insertionPoints[ai + 1].contents = '\r'; // and after it: body text keeps its own paragraph
    var fp2 = st.characters[ai].paragraphs[0];
    fp2.appliedParagraphStyle = sFig;
    wf.textWrapPreferences.textWrapMode = TextWrapModes.NONE;
    wf.anchoredObjectSettings.anchoredPosition = AnchorPosition.INLINE_POSITION;
    fp2.properties = { justification: Justification.CENTER_ALIGN, keepLinesTogether: true };
    doc.recompose();
  }
  var WRAPQ = []; // wrapped figures are created AFTER pagination (anchoring in overset text fails): marker now, frame later
  function makeWrap(pos) {
    var PW0 = PENDWRAP; PENDWRAP = null;
    st.insertionPoints[pos].contents = '\uE002';
    WRAPQ.push(PW0);
  }
  function makeWrapNow(pos, PW) {
    var WC = (CFG.figures.wrap && typeof CFG.figures.wrap == 'object') ? CFG.figures.wrap : {};
    var w = Math.min(PW.w || 150, COL * 0.5), h = Math.round(w * PW.px[1] / PW.px[0] * 10) / 10;
    // anchored at the end of the PREVIOUS paragraph, top just below its last line: the wrap then acts on every line of
    // the text beside it (InDesign does not wrap the line that holds the anchor - that line was hidden behind the picture)
    var prevEnd = pos > 0 && st.characters[pos - 1].contents == '\r' && st.characters[pos - 2].contents != '\u0016', tf;
    if (prevEnd) { var pvs = st.characters[pos - 1].paragraphs[0].appliedParagraphStyle; if (pvs == sFig || pvs == sFigCap || pvs == S.h1 || pvs == S.h2 || pvs == S.title || pvs == S.no) prevEnd = false; } // never hang a wrap on a figure/caption/heading (keep conflicts)
    try { tf = st.insertionPoints[prevEnd ? pos - 1 : pos].textFrames.add({ geometricBounds: [0, 0, h + 40, w] }); }
    catch (e) { prevEnd = false; tf = st.insertionPoints[pos].textFrames.add({ geometricBounds: [0, 0, h + 40, w] }); } // after a table: anchor in the paragraph itself
    var ao = tf.anchoredObjectSettings;
    ao.anchoredPosition = AnchorPosition.ANCHORED;
    ao.anchorPoint = AnchorPoint.TOP_RIGHT_ANCHOR;
    ao.horizontalReferencePoint = AnchoredRelativeTo.COLUMN_EDGE;
    ao.horizontalAlignment = HorizontalAlignment.RIGHT_ALIGN;
    ao.verticalReferencePoint = prevEnd ? VerticallyRelativeTo.LINE_BASELINE : VerticallyRelativeTo.LINE_ASCENT;
    ao.anchorXoffset = 0; ao.anchorYoffset = prevEnd ? 6 : 0;
    ao.pinPosition = true; // keep within the top/bottom column boundaries
    tf.textFramePreferences.insetSpacing = [0, 0, 0, 0];
    var fs = tf.parentStory;
    fs.insertionPoints[-1].place(File(IMG + '/' + PW.file));
    var gr = fs.allGraphics[0], ppi = gr.actualPpi[0], natW = PW.px[0] / ppi * 72, sc = 100 * w / natW;
    gr.absoluteHorizontalScale = sc; gr.absoluteVerticalScale = sc;
    gr.parent.fit(FitOptions.FRAME_TO_CONTENT); gr.parent.strokeWeight = 0; gr.parent.strokeColor = none;
    if (PW.cap) fs.insertionPoints[-1].contents = '\r' + PW.cap;
    fs.paragraphs.everyItem().appliedParagraphStyle = sFig;
    fs.paragraphs[0].properties = { leading: h + 2, spaceBefore: 0, spaceAfter: 2 };
    if (PW.cap) { fs.paragraphs[-1].properties = { spaceBefore: 0, spaceAfter: 0 }; WRAPCAPS.push(PW.cap); }
    tf.textFramePreferences.autoSizingReferencePoint = AutoSizingReferenceEnum.TOP_CENTER_POINT;
    tf.textFramePreferences.autoSizingType = AutoSizingTypeEnum.HEIGHT_ONLY;
    tf.textWrapPreferences.textWrapMode = TextWrapModes.BOUNDING_BOX_TEXT_WRAP;
    tf.textWrapPreferences.textWrapOffset = WC.offset || [2, 10, 6, 0];
    nWrap++;
  }
  var reFig = new RegExp(CFG.patterns.figureCaption), reTab = new RegExp(CFG.patterns.tableCaption);
  for (var k = 0; k < C.items.length; k++) {
    var it = C.items[k], s = it.s;
    if (s == 'FIGURE' && it.wrap && it.px && !it.parts) {
      if (PENDWRAP) makeWrap(Math.max(0, st.characters.length - 1));
      PENDWRAP = { file: it.file, px: it.px, w: CFG.figures.naturalSize ? Math.min(it.w || COL, COL) : COL / 2, cap: null };
      prevS = s; continue;
    }
    if (s == 'FIGCAP' && it.wrapCap && PENDWRAP) { PENDWRAP.cap = it.text; prevS = s; continue; }
    if (PENDWRAP && (s == 'FIGURE' || s == 'TABLE' || s == 'FIGCAP')) makeWrap(Math.max(0, st.characters.length - 1)); // no text paragraph came: anchor at the end of the last one
    if (s == 'FIGURE') {
      if (!it.px) { log.push('SKIPPED image ' + it.file + ' (not PNG/JPEG)'); continue; }
      // natural size (config figures.naturalSize): the author's size in Word, never wider than the column;
      // parts (a screenshot cropped into several pictures) sit side by side in one centred paragraph
      var PL = it.parts || [{ file: it.file, px: it.px, w: CFG.figures.naturalSize ? Math.min(it.w || COL, COL, CFG.figures.maxWidth) : Math.min(CFG.figures.maxWidth, COL) }];
      var GAP = CFG.figures.partGap || 14, sumW = 0; for (var q = 0; q < PL.length; q++) sumW += PL[q].w;
      var fitK = Math.min(1, (COL - GAP * (PL.length - 1)) / sumW);
      var start = st.characters.length, hmax = 0, Hcap = H - PG.top - PG.bottom - 60, grs = [];
      for (var q = 0; q < PL.length; q++) {
        if (q) st.insertionPoints[-1].contents = '\u2003'; // gap between parts: em space, widened by tracking below
        var w = PL[q].w * fitK;
        // (wider-than-column figures need negative indents, which InDesign rejects: figures stay at column width)
        var h = Math.round(w * PL[q].px[1] / PL[q].px[0] * 10) / 10;
        if (h > Hcap) { h = Hcap; w = Math.round(h * PL[q].px[0] / PL[q].px[1]); }
        var nG = q ? st.characters[start].paragraphs[0].allGraphics.length : 0; // nothing at 'start' before the first place
        st.insertionPoints[-1].place(File(IMG + '/' + PL[q].file));
        var gr = st.characters[start].paragraphs[0].allGraphics[nG];
        var ppi = gr.actualPpi[0], natW = PL[q].px[0] / ppi * 72;
        var sc = 100 * w / natW;
        gr.absoluteHorizontalScale = sc; gr.absoluteVerticalScale = sc;
        var rect = gr.parent;
        rect.fit(FitOptions.FRAME_TO_CONTENT);
        rect.strokeWeight = 0; rect.strokeColor = none; // weight FIRST: colour None then weight 0 leaves a 1 pt black stroke
        grs.push({ rect: rect, gr: gr, sc: sc, w0: w, h0: h });
        if (h > hmax) hmax = h;
      }
      st.insertionPoints[-1].contents = '\r';
      var fp = st.characters[start].paragraphs[0];
      fp.appliedParagraphStyle = sFig;
      fp.leading = hmax + 3;
      if (STRICT) { fp.justification = Justification.CENTER_ALIGN; fp.firstLineIndent = 0; fp.leftIndent = 0; } // publisher: picture line centred locally
      var nxt = C.items[k + 1]; // keep with next ONLY for its caption / source line: a figure kept with a heading forms a chain that jumps
      if (!(nxt && (nxt.s == 'FIGCAP' || (nxt.text && SRCRE.test(nxt.text))))) fp.keepWithNext = 0;
      else { fp.keepWithNext = 1; fp.keepLinesTogether = true; } // picture never ends a page without its caption (strict: the source style has no keep)
      if (PL.length > 1) { var spc = fp.characters.everyItem().getElements(); for (var q = 0; q < spc.length; q++) if (spc[q].contents == '\u2003') spc[q].tracking = Math.round(1000 * (GAP - S.body.pointSize) / S.body.pointSize); }
      figs.push({ rect: grs[0].rect, gr: grs[0].gr, sc: grs[0].sc, w0: grs[0].w0, h0: hmax, file: it.file, start: start, multi: PL.length > 1 });
      LASTROW = { w: [], gap: GAP }; for (var q = 0; q < grs.length; q++) LASTROW.w.push(grs[q].w0);
      if (nxt && nxt.s == 'FIGURE' && it.group && nxt.group) fp.keepWithNext = 1; // rows of one picture group stay together
      prevS = s; continue;
    }
    if (s == 'TABLE') {
      tabs++;
      var start = st.characters.length;
      var ncol = it.grid.length, nrow = it.rows.length;
      var tb = st.insertionPoints[-1].tables.add({ bodyRowCount: nrow, columnCount: ncol });
      st.insertionPoints[-1].contents = '\r';
      st.characters[start].paragraphs[0].appliedParagraphStyle = S.body;
      // table anchor: no keep options, or the whole table jumps instead of splitting after the header + first rows
      st.characters[start].paragraphs[0].properties = { justification: Justification.LEFT_ALIGN, keepLinesTogether: false, keepFirstLines: 1, keepLastLines: 1, keepWithNext: 0 };
      var picGrid = it.frameless == 'pictures'; for (var rq = 0; rq < it.rows.length && !picGrid; rq++) for (var cq = 0; cq < it.rows[rq].cells.length && !picGrid; cq++) for (var pq = 0; pq < it.rows[rq].cells[cq].paras.length; pq++) if ((it.rows[rq].cells[cq].paras[pq].images || []).length) { picGrid = true; break; }
      if (picGrid && C.items[k + 1] && C.items[k + 1].s == 'FIGCAP') st.characters[start].paragraphs[0].keepWithNext = 1; // a picture grid never ends a page without its caption (it is kept whole anyway)
      var tot = 0; for (var c = 0; c < ncol; c++) tot += it.grid[c];
      // every column at least as wide as its longest word (+ insets); the space comes from columns with room to spare
      var colNeed = [], want = [], TW = Math.min(TB.width, COL), cps = (S.table.pointSize || 9) * 0.56;
      for (var c = 0; c < ncol; c++) { colNeed[c] = 12; want[c] = TW * it.grid[c] / tot; }
      for (var r = 0; r < it.rows.length; r++) {
        var ci2 = 0, rc = it.rows[r].cells;
        for (var c = 0; c < rc.length; c++) {
          if (rc[c].span == 1 && ci2 < ncol) {
            for (var pp = 0; pp < rc[c].paras.length; pp++) {
              var ws = rc[c].paras[pp].text.split(/\s+/);
              for (var q = 0; q < ws.length; q++) colNeed[ci2] = Math.max(colNeed[ci2], ws[q].length * cps + 10);
            }
          }
          ci2 += rc[c].span || 1;
        }
      }
      var sumNeed = 0; for (var c = 0; c < ncol; c++) sumNeed += colNeed[c];
      if (sumNeed <= TW) {
        var w2 = [], over = 0, spare = 0;
        for (var c = 0; c < ncol; c++) { w2[c] = Math.max(colNeed[c], want[c]); over += w2[c]; spare += w2[c] - colNeed[c]; }
        var cut = over - TW;
        for (var c = 0; c < ncol; c++) { if (cut > 0 && spare > 0) w2[c] -= cut * (w2[c] - colNeed[c]) / spare; tb.columns[c].width = w2[c]; }
      } else {
        for (var c = 0; c < ncol; c++) tb.columns[c].width = TW * colNeed[c] / sumNeed; // still too tight: by word length (cells get the overset fallback)
      }
      for (var r = 0; r < nrow; r++) {
        var row = it.rows[r], ci = 0, isHead = row.header;
        for (var c = 0; c < row.cells.length; c++) {
          var wc = row.cells[c];
          if (ci >= tb.rows[r].cells.length) break;
          var cell = tb.rows[r].cells[ci];
          if (wc.span > 1 && ci + wc.span - 1 < tb.rows[r].cells.length) cell.merge(tb.rows[r].cells[ci + wc.span - 1]);
          var txt = []; for (var pp = 0; pp < wc.paras.length; pp++) txt.push(wc.paras[pp].text);
          cell.contents = txt.join('\r');
          var tx = cell.texts[0]; // cell-relative character indexes from here on
          tx.paragraphs.everyItem().appliedParagraphStyle = isHead ? sCellHead : sCell;
          if (STRICT) tx.paragraphs.everyItem().justification = (it.frameless == 'pictures') ? Justification.CENTER_ALIGN : Justification.LEFT_ALIGN; // source table style inherits justified body text: letter-spaced headers
          if (STRICT && TB.wordCellAlign && it.frameless != 'pictures') { for (var pp = 0; pp < wc.paras.length && pp < tx.paragraphs.length; pp++) { var jc0 = wc.paras[pp].jc; if (jc0 == 'center') tx.paragraphs[pp].justification = Justification.CENTER_ALIGN; else if (jc0 == 'right') tx.paragraphs[pp].justification = Justification.RIGHT_ALIGN; } } // publisher keeps Word's centred cells
          if (!isHead) {
            var pos = 0;
            for (var pp = 0; pp < wc.paras.length; pp++) {
              var rr = wc.paras[pp].runs;
              for (var q = 0; q < rr.length; q++) {
                var t = rr[q][0];
                if (t.length && (rr[q][1] || rr[q][2] || rr[q][3] || rr[q][4])) {
                  var rng = tx.characters.itemByRange(pos, pos + t.length - 1);
                  try { if (rr[q][1] && rr[q][2]) rng.fontStyle = 'Bold Italic'; else if (rr[q][1]) rng.fontStyle = 'Bold'; else if (rr[q][2]) rng.fontStyle = 'Italic'; } catch (e) { setStyleSafe(rng, rr[q][1], rr[q][2]); }
                  if (rr[q][3]) rng.position = Position.SUPERSCRIPT; if (rr[q][4]) rng.position = Position.SUBSCRIPT;
                }
                pos += t.length;
              }
              pos += 1;
            }
          }
          // pictures inside the cell (Word photo tables): placed inline at the end of their paragraph, cell width
          for (var pp = 0; pp < wc.paras.length; pp++) {
            var pims = wc.paras[pp].images || [];
            for (var q = 0; q < pims.length; q++) {
              if (!pims[q].px) { log.push('SKIPPED cell image ' + pims[q].file); continue; }
              try {
                var cw = cell.width - cell.leftInset - cell.rightInset - 2, ctx = cell.texts[0];
                if (ctx.contents.replace(/[\r\s\u200B]/g, '').length) ctx.insertionPoints[-1].contents = '\r'; // picture under the cell's text
                else if (!ctx.contents.length) ctx.insertionPoints[-1].contents = '\u200B'; // empty cell: keep it a text cell (no graphic cell)
                var plc = cell.texts[0].insertionPoints[-1].place(File(IMG + '/' + pims[q].file)), cg = plc[0];
                var gcell = null; try { gcell = cell.contents; } catch (e) {}
                if (gcell && typeof gcell != 'string' && gcell.constructor && gcell.constructor.name == 'Rectangle') { // empty cell -> graphic cell (CC)
                  cell.height = Math.round(cw * pims[q].px[1] / pims[q].px[0]) + cell.topInset + cell.bottomInset;
                  try { gcell.graphics[0].fit(FitOptions.PROPORTIONALLY); gcell.graphics[0].fit(FitOptions.CENTER_CONTENT); } catch (e) {}
                  continue;
                }
                if (cg.constructor.name == 'Rectangle') cg = cg.graphics[0];
                var cn = pims[q].px[0] / cg.actualPpi[0] * 72, cs = 100 * cw / cn; // cell width
                if (TB.pictureCellMaxHeight) { var chh = cn * cs / 100 * pims[q].px[1] / pims[q].px[0]; if (chh > TB.pictureCellMaxHeight) cs = cs * TB.pictureCellMaxHeight / chh; } // publisher: photo grid fits one page
                cg.absoluteHorizontalScale = cs; cg.absoluteVerticalScale = cs; cg.parent.fit(FitOptions.FRAME_TO_CONTENT);
                var cpar = cell.texts[0].paragraphs[-1]; // the picture's paragraph (last in the cell)
                cpar.leading = cg.parent.geometricBounds[2] - cg.parent.geometricBounds[0] + 2; cpar.justification = Justification.CENTER_ALIGN;
              } catch (e) { log.push('cell image ' + pims[q].file + ': ' + e + ' line ' + e.line); }
            }
          }
          ci++;
        }
      }
      if (it.upright) tb.label = 'upright'; // the landscape pass skips labelled tables (fits the column: never rotate)
      if (STRICT) { // the source's own cell style (rules, insets) on every cell; no table style is created
        tb.cells.everyItem().appliedCellStyle = csStrict;
        var hasPics = false; for (var rq = 0; rq < it.rows.length && !hasPics; rq++) for (var cq = 0; cq < it.rows[rq].cells.length && !hasPics; cq++) for (var pq = 0; pq < it.rows[rq].cells[cq].paras.length; pq++) if ((it.rows[rq].cells[cq].paras[pq].images || []).length) { hasPics = true; break; }
        if (TB.strictHeaderFill && !it.frameless && !hasPics) { // publisher: header row solid black + its white-text style, body rows zebra (local fills)
          var hsty = TB.strictHeaderStyle ? doc.paragraphStyles.itemByName(TB.strictHeaderStyle) : null, nh = 0;
          for (var hr0 = 0; hr0 < nrow - 1 && it.rows[hr0].header; hr0++) nh++;
          for (var r5 = 0; r5 < nrow; r5++) {
            var rw = tb.rows[r5];
            if (r5 < nh) {
              rw.cells.everyItem().fillColor = swatch(doc, TB.strictHeaderFill); rw.cells.everyItem().fillTint = 100;
              if (hsty && hsty.isValid) {
                rw.cells.everyItem().texts[0].paragraphs.everyItem().appliedParagraphStyle = hsty;
                rw.cells.everyItem().texts[0].paragraphs.everyItem().justification = Justification.LEFT_ALIGN; // re-applying the style cleared the alignment: justified header text was letter-spaced (publisher: LeftAlign/CenterAlign overrides)
                if (TB.wordCellAlign) { var wr5 = it.rows[r5], ci5 = 0; for (var c6 = 0; c6 < wr5.cells.length && ci5 < rw.cells.length; c6++) { var wp5 = wr5.cells[c6].paras, cp5 = rw.cells[ci5].texts[0].paragraphs;
                  for (var p6 = 0; p6 < wp5.length && p6 < cp5.length; p6++) { if (wp5[p6].jc == 'center') cp5[p6].justification = Justification.CENTER_ALIGN; else if (wp5[p6].jc == 'right') cp5[p6].justification = Justification.RIGHT_ALIGN; }
                  ci5 += 1; } }
              }
              for (var c5 = 0; c5 < rw.cells.length - 1; c5++) { try { rw.cells[c5].rightEdgeStrokeColor = paper; } catch (e) {} }
            } else if (TB.strictZebraTint && (r5 - nh) % 2 == 1) {
              rw.cells.everyItem().fillColor = black; rw.cells.everyItem().fillTint = TB.strictZebraTint;
            }
          }
        }
        if (it.frameless) { // a Word table that only lays out pictures + captions or an equation + its number: no rules
          tb.cells.everyItem().properties = { topEdgeStrokeWeight: 0, bottomEdgeStrokeWeight: 0, leftEdgeStrokeWeight: 0, rightEdgeStrokeWeight: 0 };
          tb.properties = { topBorderStrokeWeight: 0, bottomBorderStrokeWeight: 0, leftBorderStrokeWeight: 0, rightBorderStrokeWeight: 0 };
        }
        // equations inside cells (picture at each mark)
        for (var r = 0; r < nrow; r++) { var ci3 = 0; for (var c = 0; c < it.rows[r].cells.length; c++) { var wc3 = it.rows[r].cells[c];
          var eqs3 = []; for (var pp = 0; pp < wc3.paras.length; pp++) if (wc3.paras[pp].eqs) eqs3 = eqs3.concat(wc3.paras[pp].eqs);
          if (eqs3.length && ci3 < tb.rows[r].cells.length) eqPlaced += placeEqs(0, eqs3, tb.rows[r].cells[ci3].texts[0]);
          ci3++; } }
        if (TB.width) { try { tb.width = Math.min(TB.width, COL); } catch (e) {} }
      } else {
      tb.appliedTableStyle = tStyle; // fills, rules, insets and cell paragraph styles come from the table/cell styles
      tb.cells.everyItem().appliedCellStyle = doc.cellStyles.itemByName('[None]');
      tb.clearTableStyleOverrides();
      }
      // never set headerRowCount (inserts rows); change the row type instead
      if (TB.headerRepeat && it.rows[0].header) { // all leading header rows (typed table pictures can have 2-3)
        for (var hr = 0; hr < nrow - 1 && it.rows[hr].header; hr++) tb.rows[hr].rowType = RowTypes.HEADER_ROW;
      }
      for (var gr = 0; gr < nrow - 1; gr++) { // a full-width group row ("Utilization", "Crustaceans") never ends a page alone
        if (!it.rows[gr].header && it.rows[gr].cells.length == 1 && it.rows[gr].cells[0].span == ncol && ncol > 1) {
          try { tb.rows[gr].keepWithNextRow = true; } catch (e) {}
        }
      }
      fitColumns(tb, 'table ' + tabs);
      if (STRICT) { // a table may split, but never leaves fewer than 2 body rows on either side; a picture grid never splits (publisher Fig 2.3) (a whole small table jumping left near-empty pages)
        var nh = 0; while (nh < nrow && it.rows[nh].header) nh++;
        var nb = nrow - nh;
        var picTb = false; for (var rq = 0; rq < it.rows.length && !picTb; rq++) for (var cq = 0; cq < it.rows[rq].cells.length && !picTb; cq++) for (var pq = 0; pq < it.rows[rq].cells[cq].paras.length; pq++) if ((it.rows[rq].cells[cq].paras[pq].images || []).length) { picTb = true; break; }
        if (nb <= 3 || picTb) { for (var kr = nh; kr < nrow - 1; kr++) { try { tb.rows[kr].keepWithNextRow = true; } catch (e) {} } }
        else { try { tb.rows[nh].keepWithNextRow = true; tb.rows[nrow - 2].keepWithNextRow = true; } catch (e) {} }
      }
      prevS = s; continue;
    }
    if (s == 'FIGCAP' && it.capCols && LASTROW && LASTROW.w.length == it.capCols) {
      // captions of side-by-side pictures: a borderless table, one caption centred under each picture
      var c0 = st.characters.length, capT = it.text.split('\t');
      var ct = st.insertionPoints[-1].tables.add({ bodyRowCount: 1, columnCount: it.capCols });
      st.insertionPoints[-1].contents = '\r';
      var cp0 = st.characters[c0].paragraphs[0];
      cp0.appliedParagraphStyle = sFigCap;
      cp0.properties = { keepWithNext: 0, keepLinesTogether: false };
      for (var q = 0; q < it.capCols; q++) {
        ct.columns[q].width = LASTROW.w[q] + (q < it.capCols - 1 ? LASTROW.gap : 0);
        var cc = ct.rows[0].cells[q];
        cc.contents = capT[q];
        cc.texts[0].paragraphs.everyItem().appliedParagraphStyle = sFigCap;
        cc.properties = { topInset: 0, bottomInset: 0, leftInset: 0, rightInset: q < it.capCols - 1 ? LASTROW.gap : 0,
          topEdgeStrokeWeight: 0, bottomEdgeStrokeWeight: 0, leftEdgeStrokeWeight: 0, rightEdgeStrokeWeight: 0 };
      }
      ct.properties = { topBorderStrokeWeight: 0, bottomBorderStrokeWeight: 0, leftBorderStrokeWeight: 0, rightBorderStrokeWeight: 0 };
      prevS = s; continue;
    }
    var text = it.text, runs = it.runs, style, noItalic = false, noBold = false, forceBold = false;
    if (s == 'H1' || s == 'H2') {
      style = (s == 'H1') ? S.h1 : S.h2; noBold = true; forceBold = (s == 'H1'); // italic species names in a bold heading: Bold Italic
      var hm = text.match(/^(\d+(\.\d+)*\.?) (?=\S)/);
      if (hm && CFG.text.headingNumberTab) {
        var hn = hm[1].length;
        if (runs.length && runs[0][0].length > hn) runs[0][0] = runs[0][0].substr(0, hn) + '\t' + runs[0][0].substr(hn + 1);
        text = text.substr(0, hn) + '\t' + text.substr(hn + 1); tabsSpaced++;
      }
    }
    else if (s == 'H3') { style = sGroup; noBold = true; if (RG.tab) { var t3 = tabbed(text, runs); if (t3 != text) tabsSpaced++; text = t3; } }
    else if (LN && it.lvl != null && s == 'BULLET') style = lvStyle('b', it.lvl);
    else if (LN && it.lvl != null && (s == 'NUMLIST' || s == 'LISTHEAD')) { style = lvStyle('n', it.lvl); var t4 = tabbed(text, runs); if (t4 != text) tabsSpaced++; text = t4; }
    else if (LN && s == 'CONT') style = lvStyle('c', it.lvl || 0);
    else if (s == 'BULLET') style = sBullet;
    else if (s == 'BULLET2') style = sBullet2;
    else if (s == 'NUMLIST') style = S.list;
    else if (s == 'NUMLIST2') style = sNum2;
    else if (s == 'EQUATION') style = sEq;
    else if (s == 'FIGCAP') { style = sFigCap; noItalic = !CFG.captions.italic && !CFG.captions.allBold; noBold = CFG.captions.boldLabel; forceBold = !!CFG.captions.allBold; }
    else if (s == 'TABCAP') { style = sTabCap; noBold = CFG.captions.boldLabel; noItalic = !CFG.captions.italic && !CFG.captions.allBold; forceBold = !!CFG.captions.allBold; }
    else if (s == 'QOPTION') { style = sQopt; }
    else if (s == 'QUESTION' && /^Q\s?\d/.test(text)) { style = sQwide; var t2 = tabbed(text, runs); if (t2 != text) tabsSpaced++; text = t2; }
    else if (s == 'QUESTION' || s == 'REF') { style = S.list; var t2 = tabbed(text, runs); if (t2 != text) tabsSpaced++; text = t2; }
    else if (ST.bodyFirst && it.subhead && CFG.headings && CFG.headings.subheadFlush) style = S.first; // short bold title line ("1. Black rot"): always flush, not only right after a heading
    else if (ST.bodyFirst && (prevS == 'H1' || prevS == 'H2' || prevS == 'TITLE')) style = S.first; // first paragraph after a heading: no indent
    else style = S.body;
    if (it.bodyStyle) style = S.body; // lists.shortAsBody: a one-line item keeps marker + tab in the body style
    if (it.nestStyle == 'list') style = S.list; else if (it.nest == 3) { var l3 = doc.paragraphStyles.itemByName(ST.list3 || 'Indent-2'); style = l3.isValid ? l3 : list2; } else if (it.nest == 2) style = list2; else if (it.nest == 1) style = S.list; // under a typed numbered item (lists.nestUnderTypedNumbers)
    var a = addPara(text, style);
    if (STRICT && (s == 'H1' || s == 'H2') && CFG.headings && CFG.headings.dropAllItalic && runs && runs.length) { // a whole heading italic in Word (not a species name in it): roman like every other heading
      var nL = 0, nI = 0; for (var r = 0; r < runs.length; r++) { var lt0 = runs[r][0].replace(/[^A-Za-z]/g, '').length; nL += lt0; if (runs[r][2]) nI += lt0; }
      if (nL > 0 && nI >= 0.9 * nL && nL > 12) { noItalic = true; log.push('heading set roman (all italic in Word): ' + text.substr(0, 40)); }
    }
    applyRuns(a.start, runs, noItalic, noBold, forceBold);
    if (it.eqs && it.eqs.length) { maxDepth = 0; eqPlaced += placeEqs(a.start, it.eqs); a.p.spaceBefore = Math.max(a.p.spaceBefore, 3); a.p.spaceAfter = Math.max(a.p.spaceAfter, 3 + maxDepth); } // the part below the baseline needs room too // stacked fraction pictures never touch the lines around
    var doWrap = !!PENDWRAP && s != 'H1' && s != 'H2' && !it.subhead; // made LAST; never beside a heading (it waits for the text after it)
    if (STRICT && s == 'CONT') a.p.firstLineIndent = 0; // continuation line of a list item: the item's text indent (local)
    if (((it.eqs && it.eqs.length) || it.eqText) && text.length <= 160) a.p.justification = Justification.LEFT_ALIGN; // short equation lines: flush left, never letter-spaced (long paragraphs stay justified)
    if (it.subhead) { a.p.keepWithNext = 1; a.p.keepLinesTogether = true; a.p.keepAllLinesTogether = true; }
    if (STRICT && CFG.widowOrphanLines && (style == S.body || style == S.list || style == list2)) { // the Body Text style cannot be changed: local widow/orphan control
      a.p.keepLinesTogether = true; a.p.keepFirstLines = CFG.widowOrphanLines; a.p.keepLastLines = CFG.widowOrphanLines; }
    if (it.markerFont) { try { st.characters[a.start].appliedFont = it.markerFont; } catch (e) {} }
    if (it.eqNumTab) { // equation number at the right margin (the author's dash leader became one tab)
      a.p.justification = Justification.LEFT_ALIGN;
      a.p.tabStops.add({ alignment: TabStopAlignment.RIGHT_ALIGN, position: COL - (a.p.leftIndent || 0) - 1 });
    } else if (it.tabLine && !it.twoCol) a.p.justification = Justification.LEFT_ALIGN; // label / flow lines with tabs: never stretched
    if (STRICT && (s == 'H1' || s == 'H2')) { a.p.keepWithNext = 2; a.p.keepLinesTogether = true; a.p.keepAllLinesTogether = true; } // the source style cannot be changed: local keeps
    var mkr = (text.match(/^(\S{1,6})\t/) || [])[1] || '';
    if (it.keepNext) { a.p.keepWithNext = 1; a.p.keepLinesTogether = true; a.p.keepAllLinesTogether = true; }
    if (STRICT && (s == 'H1' || s == 'H2') && !(CFG.headings && CFG.headings.keepStyleAlign)) a.p.justification = Justification.LEFT_ALIGN; // a 2-line heading never letter-spaced (keepStyleAlign: publisher's own alignment)
    if (CFG.lists && CFG.lists.subMarkerNest) { // publisher's convention: levels made by leading tabs in the source list styles, no local indents
    } else if (it.nest == 2) { // sub-item under a typed numbered item: marker at STEP, text at 2*STEP (wider for "(viii)")
      var hang = mkr.length >= 4 ? STEP + 6 : STEP;
      a.p.leftIndent = STEP + hang; a.p.firstLineIndent = -hang;
    } else if (it.nest == 1) { // run-in / sub-head paragraph under a typed numbered item: the item's text indent
      a.p.leftIndent = STEP; a.p.firstLineIndent = 0;
      if (it.subhead) { a.p.keepWithNext = 1; a.p.keepLinesTogether = true; a.p.keepAllLinesTogether = true; }
    } else if (it.bodyStyle && !it.twoCol && mkr) { // one-line item in the body style: one tab stop just past the marker
      try { a.p.tabStops.everyItem().remove(); } catch (e) {}
      a.p.tabStops.add({ alignment: TabStopAlignment.LEFT_ALIGN, position: mkr.length >= 4 ? STEP + 10 : STEP });
    }
    if (text.indexOf('\n') >= 0 && a.p.justification != Justification.CENTER_ALIGN) a.p.justification = Justification.LEFT_ALIGN; // forced line breaks: no stretched (letter-spaced) lines
    if (it.twoCol && it.bodyStyle) { // two short items per line in the body style: marker 0, text STEP, 2nd marker half, its text half+STEP
      a.p.justification = Justification.LEFT_ALIGN;
      try { a.p.tabStops.everyItem().remove(); } catch (e) {}
      var hb = Math.round(COL / 2);
      a.p.tabStops.add({ alignment: TabStopAlignment.LEFT_ALIGN, position: STEP });
      a.p.tabStops.add({ alignment: TabStopAlignment.LEFT_ALIGN, position: hb });
      a.p.tabStops.add({ alignment: TabStopAlignment.LEFT_ALIGN, position: hb + STEP });
    } else if (it.twoCol) { // short list items two per line: one tab stop at half the space right of the bullet
      var li0 = a.p.leftIndent, x0 = li0 - STEP, half = x0 + (COL - x0) / 2;
      try { a.p.tabStops.everyItem().remove(); } catch (e) {} // the source's list style has a stop every 18 pt (editor's sample)
      a.p.tabStops.add({ alignment: TabStopAlignment.LEFT_ALIGN, position: half });
      a.p.tabStops.add({ alignment: TabStopAlignment.LEFT_ALIGN, position: half + STEP });
    }
    if (CFG.captions.boldLabel && s == 'FIGCAP') boldLabel(a.start, text, reFig);
    if (CFG.captions.boldLabel && s == 'TABCAP') boldLabel(a.start, text, reTab);
    if (s == 'FIGCAP' || s == 'TABCAP') { a.p.keepLinesTogether = true; a.p.keepAllLinesTogether = true; } // a caption is never split by a page break or a rotated page
    if (s == 'BODY' && /:\s*$/.test(text) && !it.noKeep) a.p.keepWithNext = 2; // lead-in stays with its list/equation (not when its figure follows)
    if ((s == 'BULLET' || s == 'BULLET2' || s == 'NUMLIST') && text.length <= 90 && !/[.;,]\s*$/.test(text) && C.items[k + 1] && ((C.items[k + 1].nest || 0) > (it.nest || 0) || (s == 'BULLET' && C.items[k + 1].s == 'BULLET2'))) { a.p.keepWithNext = 1; a.p.keepLinesTogether = true; } // a bullet label never ends a page without its nested list
    if (s == 'FIGCAP' && C.items[k + 1] && C.items[k + 1].text && SRCRE.test(C.items[k + 1].text)) a.p.keepWithNext = 1; // caption + its Source line stay together
    // a short item heading ("1. Two Calcareous Shells", "C. Black Pearls", "Hormonal control:") never ends a page alone
    if ((s == 'NUMLIST' || s == 'LISTHEAD' || s == 'LABEL' || s == 'CONT') && text.length <= 70 && !/[.;,]$/.test(text.replace(/\s+$/, '')) && C.items[k + 1] && /^(BULLET|CONT|BODY|NUMLIST)$/.test(C.items[k + 1].s) && (C.items[k + 1].text || '').length > text.length) { a.p.keepWithNext = 1; a.p.keepLinesTogether = true; a.p.keepAllLinesTogether = true; }
    // Source lines: one look book-wide (plain, no indent; centred under a figure caption / picture)
    if (CFG.captions.source && (SRCRE.test(text) || (/^\s*Notes?\s*:/i.test(text) && C.items[k - 1] && /^(TABLE|FIGURE|FIGCAP)$/.test(C.items[k - 1].s))) && text.length < 600) { // publisher: caption-size style, bold "Source:", rest roman
      var SSo = CFG.captions.source, pv0 = C.items[k - 1];
      var aftF = pv0 && (pv0.s == 'FIGCAP' || pv0.s == 'FIGURE');
      var ssn = doc.paragraphStyles.itemByName(aftF ? SSo.afterFigure : SSo.afterTable);
      if (ssn.isValid) a.p.appliedParagraphStyle = ssn;
      if (SSo.roman) { try { a.p.texts[0].fontStyle = 'Regular'; } catch (e) {} }
      if (SSo.boldLabel) boldLabel(a.start, text, /^\s*(Sources?|Source\s*\/\s*Note|Notes?)\s*:/i);
      if (aftF) { try { st.characters[a.start - 1].paragraphs[0].spaceAfter = 0; } catch (e) {} if (SSo.figSpaceBefore != null) a.p.spaceBefore = SSo.figSpaceBefore; }
      else { if (SSo.tableSpaceBefore != null) a.p.spaceBefore = SSo.tableSpaceBefore; if (SSo.tableSpaceAfter != null) a.p.spaceAfter = SSo.tableSpaceAfter; }
      a.p.keepWithNext = 0;
      if (!aftF) { try { a.p.keepWithPrevious = true; } catch (e) {} } // a table's Source line never starts a page alone (InDesign 2019+)
    } else if ((SRCRE.test(text) || (/^\s*Notes?\s*:/i.test(text) && C.items[k - 1] && /^(TABLE|FIGURE|FIGCAP)$/.test(C.items[k - 1].s))) && text.length < 300) {
      a.p.firstLineIndent = 0; a.p.leftIndent = 0;
      try { var scs = a.p.textStyleRanges.everyItem().getElements(); for (var q = 0; q < scs.length; q++) { if (scs[q].fontStyle == 'Bold') scs[q].fontStyle = 'Regular'; else if (scs[q].fontStyle == 'Bold Italic') scs[q].fontStyle = 'Italic'; } } catch (e) {} // bold off, italics kept
      var pv = C.items[k - 1]; if (pv && (pv.s == 'FIGCAP' || pv.s == 'FIGURE')) a.p.justification = Justification.CENTER_ALIGN;
    }
    if (it.figTitle) { a.p.keepWithNext = 1; a.p.keepLinesTogether = true; a.p.keepAllLinesTogether = true; } // a figure's own title line stays with it
    if ((s == 'H1' && prevS == 'TITLE' && !OP.keepFirstHeadSpace) || (s == 'H2' && prevS == 'H1')) a.p.spaceBefore = 0;
    if (doWrap) makeWrap(a.start);
    prevS = s;
  }
  if (PENDWRAP) makeWrap(Math.max(0, st.characters.length - 1));
  if (st.characters[-1].contents == '\r') st.characters[-1].remove();
  if (CFG.bullets && CFG.bullets.puaFonts) { // Symbol / Wingdings private-use characters (typed markers, arrows) in their own font: no glyph boxes
    var PF0 = CFG.bullets.puaFonts, nPU = 0;
    app.findGrepPreferences = NothingEnum.NOTHING; app.findGrepPreferences.findWhat = '[\\x{F020}-\\x{F0FF}]';
    var fpu = st.findGrep(); app.findGrepPreferences = NothingEnum.NOTHING;
    for (var q = 0; q < fpu.length; q++) {
      var cc = fpu[q].contents.charCodeAt(0).toString(16).toUpperCase(), fn = PF0[cc] || PF0['default'];
      try { var fo = app.fonts.itemByName(fn + '\tRegular'); fpu[q].appliedFont = fo.isValid ? fo : fn; nPU++; } catch (e) {}
    }
    if (nPU) log.push('private-use symbol characters set in their font: ' + nPU);
  }
  if (STRICT_GLYPHS && CFG.text.glyphFallbackFont) { // no fallback GREP style may be added to the source styles: local font on those characters
    var FL2 = (CFG.text.glyphFallbackFont instanceof Array) ? CFG.text.glyphFallbackFont : [CFG.text.glyphFallbackFont], gf2 = null, gn2 = '';
    for (var q = 0; q < FL2.length && !gf2; q++) { var f2 = app.fonts.itemByName(FL2[q] + '\tRegular'); try { if (f2.isValid && f2.status == FontStatus.INSTALLED) { gf2 = f2; gn2 = FL2[q]; } } catch (e) {} }
    var nG = 0;
    if (gf2) {
      for (var q = 0; q < STRICT_GLYPHS.length; q++) {
        app.findGrepPreferences = NothingEnum.NOTHING; app.findGrepPreferences.findWhat = '\\x{' + STRICT_GLYPHS[q].toString(16).toUpperCase() + '}';
        var fnd = doc.findGrep(); for (var k = 0; k < fnd.length; k++) { try { fnd[k].appliedFont = gf2; nG++; } catch (e) {} }
      }
      app.findGrepPreferences = NothingEnum.NOTHING;
      log.push('glyphs missing in the body font: ' + nG + ' character(s) set locally in ' + gn2);
    } else log.push('WARNING none of the fallback fonts is installed for ' + STRICT_GLYPHS.length + ' missing glyph(s)');
  }

  // Unicode sub/superscript characters -> plain character + position (many text fonts, e.g. Times New Roman, lack them)
  if (CFG.text.unicodeScriptsToFormatting) {
    var MAP = [['\\x{2080}','0',0],['\\x{2081}','1',0],['\\x{2082}','2',0],['\\x{2083}','3',0],['\\x{2084}','4',0],['\\x{2085}','5',0],
      ['\\x{2086}','6',0],['\\x{2087}','7',0],['\\x{2088}','8',0],['\\x{2089}','9',0],['\\x{2070}','0',1],['\\x{2074}','4',1],['\\x{2075}','5',1],
      ['\\x{2076}','6',1],['\\x{2077}','7',1],['\\x{2078}','8',1],['\\x{2079}','9',1],['\\x{207A}','+',1],['\\x{207B}','\u2212',1],
      ['\\x{00B9}','1',1],['\\x{00B2}','2',1],['\\x{00B3}','3',1]];
    var nconv = 0;
    for (var q = 0; q < MAP.length; q++) {
      app.findGrepPreferences = NothingEnum.NOTHING; app.changeGrepPreferences = NothingEnum.NOTHING;
      app.findGrepPreferences.findWhat = MAP[q][0];
      app.changeGrepPreferences.changeTo = MAP[q][1];
      app.changeGrepPreferences.position = MAP[q][2] ? Position.SUPERSCRIPT : Position.SUBSCRIPT;
      nconv += doc.changeGrep().length;
    }
    app.findGrepPreferences = NothingEnum.NOTHING; app.changeGrepPreferences = NothingEnum.NOTHING;
    log.push('unicode sub/superscripts set as formatted characters: ' + nconv);
  }
  log.push('items ' + C.items.length + ', figures ' + figs.length + ', tables ' + tabs + ', number+space->tab ' + tabsSpaced + ', equation pictures ' + eqPlaced + ', wrapped figures ' + nWrap);
  if (STRICT) { var su = []; for (var k0 in STRICTUSED) su.push(k0 + '->' + STRICTUSED[k0]); log.push('styles.strict: helper names mapped to the source styles: ' + su.join(', ')); }

  // deferred wrapped figures: one marker per figure, in story order
  if (WRAPQ.length) {
    app.findGrepPreferences = NothingEnum.NOTHING; app.findGrepPreferences.findWhat = '\\x{E002}';
    var mks = st.findGrep(); app.findGrepPreferences = NothingEnum.NOTHING;
    if (mks.length != WRAPQ.length) log.push('WARNING wrapped figures: ' + mks.length + ' marker(s) for ' + WRAPQ.length + ' figure(s)');
    for (var q = mks.length - 1; q >= 0; q--) {
      var mi = mks[q].index; mks[q].remove();
      if (q < WRAPQ.length) {
        try {
          var nTF = st.textFrames.length;
          makeWrapNow(mi, WRAPQ[q]); doc.recompose();
          if (st.overflows && st.textFrames.length > nTF) { // this wrap makes the text impossible to flow: plain centred figure instead
            var nf = st.characters[mi].textFrames; if (nf.length) { unwrapFrame(nf[0]); log.push('wrapped figure ' + WRAPQ[q].file + ' set as a centred figure (wrap blocked the text flow)'); }
          }
        } catch (e) { log.push('WARNING wrapped figure ' + WRAPQ[q].file + ' not made: ' + e.message); }
      }
    }
    doc.recompose();
  }
  // a justified heading that wraps gets a squeezed (words touching) or letter-spaced first line: wrapped headings flush left
  if (STRICT && CFG.headings && CFG.headings.wrappedFlushLeft) {
    doc.recompose(); var nWH = 0;
    for (var q = 0; q < st.paragraphs.length; q++) { var hp = st.paragraphs[q], hsn = '';
      try { hsn = hp.appliedParagraphStyle.name; } catch (e) { continue; }
      if (hsn != ST.h1 && hsn != ST.h2) continue;
      try { if (hp.lines.length > 1 && hp.justification != Justification.CENTER_ALIGN) { hp.justification = Justification.LEFT_ALIGN; hp.minimumLetterSpacing = 0; hp.maximumLetterSpacing = 0; nWH++; } } catch (e) {}
    }
    if (nWH) { doc.recompose(); log.push('wrapped headings flush left: ' + nWH); }
  }
  // a list whose markers run long ("viii.", "xiii.", "(xvi)") is wider than the style's hang: widen the hang for the whole run
  if (STRICT && CFG.lists && CFG.lists.widenLongMarkers) {
    var nLM = 0, runP = [], runLong = false, LMRE = /^\t*(\(?[ivxlcdmIVXLCDM]{1,6}[.)]|\(?\d{1,3}[.)])\t/;
    var flushRun = function () { if (runLong && runP.length) { for (var z = 0; z < runP.length; z++) { var pz = runP[z]; pz.leftIndent = pz.leftIndent + 8; pz.firstLineIndent = pz.firstLineIndent - 8; } nLM += runP.length; } runP = []; runLong = false; };
    for (var q = 0; q < st.paragraphs.length; q++) {
      var pq0 = st.paragraphs[q], mq = null, sq = '';
      try { sq = pq0.appliedParagraphStyle.name; mq = LMRE.exec(pq0.contents.substr(0, 14)); } catch (e) {}
      if (mq && pq0.firstLineIndent < 0 && (runP.length == 0 || sq == runP[0].appliedParagraphStyle.name)) { runP.push(pq0); if (mq[1].length >= 4) runLong = true; }
      else if (mq && pq0.firstLineIndent < 0) { flushRun(); runP.push(pq0); if (mq[1].length >= 4) runLong = true; }
      else if (runP.length && pq0.leftIndent > runP[0].leftIndent) { /* deeper nested item inside the list: run goes on */ }
      else flushRun();
    }
    flushRun();
    if (nLM) { doc.recompose(); log.push('long list markers: hang widened 8 pt on ' + nLM + ' item(s)'); }
  }
  TRACE('page fill (editor rules): a figure that ');
  // ---------- page fill (editor rules): a figure that jumped to the next page leaves a gap. Try
  //   A) figure LATER: text that follows (heading + lines / paragraph / list) fills the gap, figure goes after it;
  //   B) figure EARLIER: figure before its introducing paragraph(s), which then flow after it;
  //   C) small shrink (never below figures.minFrac of its width - text in figures must stay readable);
  // keep the best fill of the page; never cross a Subhead-1, a table or another figure; never add a page.
  var FID = {}; for (var q = 0; q < frames.length; q++) FID[frames[q].id] = q;
  function fIdx(ch) { TCHECK(); try { var t = ch.parentTextFrames; return t.length ? FID[t[0].id] : -1; } catch (e) { return -1; } }
  function fillPct(q) {
    // lowest point used in the frame: deepest text baseline, bottom of table rows that sit in this frame, inline graphics.
    // (InDesign reports the empty line after a table with a baseline near the frame top: never trust "last line" alone.)
    var fr = frames[q], b = fr.geometricBounds, ln = fr.lines, low = b[0];
    if (!ln.length) return 0;
    for (var i = 0; i < ln.length; i++) {
      var L = ln[i], c = L.contents;
      if (c.indexOf('\u0016') >= 0) {
        try {
          var tbs = L.tables;
          for (var k = 0; k < tbs.length; k++) {
            var rws = tbs[k].rows;
            for (var r = 0; r < rws.length; r++) {
              var cs = rws[r].cells;
              for (var m = 0; m < cs.length; m++) {
                var tx = cs[m].texts[0];
                if (!tx.parentTextFrames.length || tx.parentTextFrames[0].id != fr.id) continue;
                var lns = tx.lines; if (lns.length) { var bb = lns[-1].baseline + rws[r].bottomInset + 3; if (bb > low) low = bb; }
              }
            }
          }
        } catch (e) {}
      } else if (c.replace(/[\r\n\s]/g, '').length || L.allGraphics.length) {
        if (L.baseline > low) low = L.baseline;
      }
    }
    return Math.max(0, Math.min(100, Math.round(100 * (low - b[0]) / (b[2] - b[0]))));
  }
  function sn(p) { return p.appliedParagraphStyle.name; }
  // figure / caption paragraphs by their role (styles.strict maps both to one source style, e.g. 'Figure')
  function isFigP(p) { return sn(p) == sFig.name && p.allGraphics.length > 0; }
  function isCapP(p) { return sn(p) == sFigCap.name && p.allGraphics.length == 0; }
  function pfHead(p) { var n = sn(p); return n == ST.h1 || n == ST.h2 || n == 'Indent bold' || n == ST.title || n == ST.number; }
  function pfList(p) { var n = sn(p); return n == 'Indent bullet' || n == 'Indent bullet 2' || n == 'Indent number 2' || n == ST.list || n.indexOf('List ') == 0; }
  function pfObj(p) { var n = sn(p); return p.contents.indexOf('\u0016') >= 0 || p.allGraphics.length > 0 || n == sTabCap.name || n == sFigCap.name || n == sFig.name; }
  function moveBlock(a, b, before) {
    var ps = st.paragraphs, s0 = ps[a].characters[0].index, e0 = ps[b].characters[-1].index;
    st.characters.itemByRange(s0, e0).move(LocationOptions.BEFORE, ps[before].insertionPoints[0]);
  }
  function mentionQ(capText) { // page of the first mention "Fig. N" / "Figure N" in the text (not the caption itself)
    var m = capText.match(/^(Figure|Fig\.|Chart)\s*(\d+(\.\d+)?)/); if (!m) return -1; var word = (m[1] == 'Chart') ? 'Charts?' : '(Figure|Fig\\.)';
    app.findGrepPreferences = NothingEnum.NOTHING;
    app.findGrepPreferences.findWhat = word + '\\s*' + m[2].replace('.', '\\.') + '(?![\\d.]\\d)';
    var f = st.findGrep(); app.findGrepPreferences = NothingEnum.NOTHING;
    for (var i = 0; i < f.length; i++) {
      var pn = f[i].paragraphs[0].appliedParagraphStyle.name;
      if (pn == sFigCap.name && !f[i].paragraphs[0].allGraphics.length) continue;
      return fIdx(f[i].characters[0]);
    }
    return -1;
  }
  var PF = CFG.pageFill || { enabled: false };
  if (PF.maxMoveParas < 12) PF.maxMoveParas = 12;
  TRACE('wide tables (editor Unit 2 Table 1): own');
  // ---------- wide tables (editor Unit 2 Table 1): own page, frame rotated 90 deg, table across the type-area height ----------
  var landParts = [];
  if (TB.landscapeMinCols) {
    for (var t = 0; t < 30; t++) {
      doc.recompose();
      var ps = st.paragraphs, n = ps.length, ti = -1, tOff = 0;
      for (var i = 1; i + 1 < n; i++) {
        if (sn(ps[i]) != 'Table caption') continue;
        var off = (!ps[i + 1].tables.length && i + 2 < n && ps[i + 2].tables.length && ps[i + 1].contents.length < 90) ? 1 : 0; // a short "Unit: ..." line between caption and table
        if (ps[i + 1 + off].tables.length && ps[i + 1 + off].tables[0].columns.length >= TB.landscapeMinCols && !ps[i + 1 + off].tables[0].label) {
          var tt = ps[i + 1 + off].tables[0], th = 0; for (var r = 0; r < tt.rows.length; r++) th += tt.rows[r].height;
          if (th >= (TB.landscapeMinHeight || 250) || (TB.landscapeAlwaysCols && tt.columns.length >= TB.landscapeAlwaysCols)) { ti = i; tOff = off; break; } // very wide: cannot be read upright however short
          tt.label = 'portrait-ok'; // short wide table: stays in the text (a rotated page would look nearly empty)
        }
      }
      if (ti < 0) break;
      var qP2 = fIdx(ps[ti - 1].characters[-1]);
      var refPage = frames[qP2].parentPage;
      var lp = doc.pages.add(LocationOptions.AFTER, refPage); lp.appliedMaster = mBody;
      lp.marginPreferences.properties = { top: PG.top, bottom: PG.bottom, left: PG.inside, right: PG.outside };
      var TH = H - PG.top - PG.bottom, cx = PG.inside + COL / 2, cy = PG.top + TH / 2;
      var LW = TB.landscapeFrameWidth || COL; // publisher: rotated table frame may run into the side margins (404 pt)
      var lf = lp.textFrames.add({ geometricBounds: [cy - LW / 2, cx - TH / 2, cy + LW / 2, cx + TH / 2] });
      lf.transform(CoordinateSpaces.PASTEBOARD_COORDINATES, AnchorPoint.CENTER_ANCHOR, app.transformationMatrices.add({ counterclockwiseRotationAngle: 90 }));
      var tP = ti + 1 + tOff, sA = ps[ti].characters[0].index, eA = ps[tP].characters[-1].index;
      if (tP + 1 < n && SRCRE.test(ps[tP + 1].contents)) eA = ps[tP + 1].characters[-1].index; // its Source line goes with it
      var capTxt = ps[ti].contents;
      st.characters.itemByRange(sA, eA).move(LocationOptions.AT_BEGINNING, lf.parentStory);
      var ls = lf.parentStory, lt = ls.tables[0];
      for (var lk = 0; lk < ls.paragraphs.length; lk++) { var lpk = ls.paragraphs[lk]; lpk.keepWithNext = 0; lpk.keepLinesTogether = false; lpk.firstLineIndent = 0; lpk.leftIndent = 0; lpk.rightIndent = 0; try { lpk.keepWithPrevious = false; } catch (e) {} } // keeps inside the rotated frame only push text out
      var tw = 0; for (var q = 0; q < lt.columns.length; q++) tw += lt.columns[q].width;
      for (var q = 0; q < lt.columns.length; q++) lt.columns[q].width = lt.columns[q].width * (TH - 1) / tw;
      lt.spaceBefore = 0; ls.paragraphs[0].spaceBefore = 0;
      fitColumns(lt, 'landscape table');
      var extra = 0;
      if (TB.landscapeMinSize) { // publisher: a rotated table that just overflows is set a little smaller, not continued
        var lps0 = lt.cells[0].texts[0].pointSize, lps = lps0, tight = false; doc.recompose();
        while (lf.overflows && lps - 0.5 >= TB.landscapeMinSize) {
          lps -= 0.5; lt.cells.everyItem().texts[0].pointSize = lps; fitColumns(lt, 'landscape table'); doc.recompose();
        }
        if (lf.overflows && TB.landscapeTightMin) { // only a little spills: tighter cell padding + smaller text rather than a near-empty rotated page (user rule)
          var thT = 0; for (var r = 0; r < lt.rows.length; r++) thT += lt.rows[r].height;
          if (thT <= LW * (1 + (TB.landscapeSpillMax || 0.35))) {
            tight = true; lt.cells.everyItem().topInset = 2; lt.cells.everyItem().bottomInset = 2; doc.recompose();
            while (lf.overflows && lps - 0.5 >= TB.landscapeTightMin) {
              lps -= 0.5; lt.cells.everyItem().texts[0].pointSize = lps; fitColumns(lt, 'landscape table'); doc.recompose();
            }
          }
        }
        if (lf.overflows) { lps = lps0; lt.cells.everyItem().texts[0].pointSize = lps0; if (tight) { lt.cells.everyItem().topInset = 4; lt.cells.everyItem().bottomInset = 4; } fitColumns(lt, 'landscape table'); doc.recompose(); }
        else if (tight) log.push('landscape table: cell padding 2 pt to fit one rotated page');
        else if (lps != lps0) log.push('landscape table: cell text ' + lps0 + ' -> ' + lps + ' pt to fit one rotated page');
      }
      while (lf.overflows && extra < (TB.landscapeMaxPages || 10)) { // taller than one landscape page: thread another rotated page
        var lp2 = doc.pages.add(LocationOptions.AFTER, lp); lp2.appliedMaster = mBody;
        var lf2 = lp2.textFrames.add({ geometricBounds: [cy - LW / 2, cx - TH / 2, cy + LW / 2, cx + TH / 2] });
        lf2.transform(CoordinateSpaces.PASTEBOARD_COORDINATES, AnchorPoint.CENTER_ANCHOR, app.transformationMatrices.add({ counterclockwiseRotationAngle: 90 }));
        lf.nextTextFrame = lf2; lf = lf2; lp = lp2; extra++; doc.recompose();
      }
      landParts.push(ls);
      log.push('landscape table: ' + capTxt.substr(0, 9) + ' (' + lt.columns.length + ' columns) on its own rotated page after page ' + (refPage.documentOffset + 1) + (extra ? ' (+' + extra + ' continuation page)' : ''));
    }
  }


  if (PF.enabled) {
   for (var pass = 0; pass < (PF.passes || 2); pass++) { // pass 2 sees gaps created by pass-1 moves (e.g. a heading pulled to the next page)
    for (var g = 0; g < 60; g++) {
      TRACE('page fill pass ' + pass + ' figure ' + g);
      doc.recompose();
      var ps = st.paragraphs, n = ps.length, fi = -1, cnt = -1;
      for (var i = 0; i < n; i++) if (isFigP(ps[i])) { cnt++; if (cnt == g) { fi = i; break; } }
      if (fi < 0) break;
      if (fi < 1) continue;
      var hasCap = (fi + 1 < n && isCapP(ps[fi + 1])), bl = (hasCap ? 1 : 0); if (fi + bl + 1 < n && SRCRE.test(ps[fi + bl + 1].contents)) bl++; // block = fi .. fi+bl (a "Source:" line moves with its figure)
      var qF = fIdx(ps[fi].characters[0]), pbI = fi - 1;
      var titled = !pfHead(ps[fi - 1]) && ps[fi - 1].keepWithNext > 0 && ps[fi - 1].keepAllLinesTogether && sn(ps[fi - 1]) != 'Figure'; // figure title line (figures.titleKeep)
      while (pbI > 0 && (pfHead(ps[pbI]) || (titled && pbI == fi - 1)) && fIdx(ps[pbI].characters[0]) == qF) pbI--; // headings / title that moved WITH the figure
      var qP = fIdx(ps[pbI].characters[-1]);
      if (qF < 0 || qP < 0 || qF == qP) continue;
      var base0 = fillPct(qP);
      if (base0 >= PF.targetPct) continue;
      var capTxt = hasCap ? ps[fi + 1].contents : '';
      var prevFill0 = qP > 0 ? fillPct(qP - 1) : 100;
      function nearMention(qFig) { var mq = mentionQ(capTxt); return mq < 0 || Math.abs(qFig - mq) <= 1; }
      function prevOk() { return qP == 0 || fillPct(qP - 1) >= prevFill0 - 3; }
      var lastQ0 = fIdx(st.characters[-1]);
      var best = { score: base0 + PF.minGainPct, kind: '', j: 0 };
      // A) later
      if (PF.tryLater && !titled) { // a titled figure never moves away from its title (only a small shrink)
        var crossed = false;
        for (var j = 1; j <= PF.maxMoveParas; j++) {
          var Nj = fi + bl + j;
          if (Nj + 1 >= n) break;
          var pN = ps[Nj];
          if (sn(pN) == 'Table caption') continue;                       // a following table may come up before the figure:
          var isTblAnchor = pN.tables.length > 0 && Nj > 0 && sn(ps[Nj - 1]) == 'Table caption'; // place the figure after the table
          if (pfObj(pN) && !isTblAnchor) break;
          if (PF.noCrossHeading && (sn(pN) == ST.h1 || sn(pN) == ST.h2)) break; // publisher: a figure stays in its own section
          if (sn(pN) == ST.h1) { if (!PF.crossH1 || crossed) break; crossed = true; } // user rule: heading + 2 lines may come up before the figure
          if (pfHead(pN) || (pN.keepWithNext > 0 && !pfList(ps[Nj + 1]))) continue;
          var midList = pfList(pN) && pfList(ps[Nj + 1]);
          moveBlock(fi, fi + bl, Nj + 1); doc.recompose();
          var nf = Nj - bl, q2 = fIdx(st.paragraphs[nf].characters[0]), sc = fillPct(qP), lq = fIdx(st.characters[-1]);
          // mid-list / after a lead-in only as a top-of-page float: the paragraph before the figure must end on page qP
          if (midList || pN.keepWithNext > 0) { if (fIdx(st.paragraphs[nf - 1].characters[-1]) != qP) sc = -1; }
          if (q2 == qP + 1 && lq <= lastQ0 && sc > best.score + (crossed ? 10 : 0) && nearMention(q2) && prevOk()) best = { score: sc, kind: 'A', j: j, crossed: crossed }; // crossing a Subhead-1 only for a clear gain
          moveBlock(nf, nf + bl, fi); doc.recompose();
          ps = st.paragraphs;
        }
      }
      // B) earlier
      if (PF.tryEarlier) {
        for (var j = 1; j <= PF.maxMoveParas; j++) {
          var X = fi - j;
          if (X < 1) break;
          var pX = ps[X], pB = ps[X - 1];
          if (pfHead(pX) || pfObj(pX)) break;
          if (fIdx(pX.characters[0]) != qP) break;
          if (!(pfHead(pB) || (pB.keepWithNext == 0 && !(pfList(pB) && pfList(pX)) && !pfObj(pB)))) continue;
          moveBlock(fi, fi + bl, X); doc.recompose();
          var q2 = fIdx(st.paragraphs[X].characters[0]), sc = fillPct(qP), lq = fIdx(st.characters[-1]);
          if (q2 == qP && lq <= lastQ0 && sc > best.score && nearMention(q2) && prevOk()) best = { score: sc, kind: 'B', j: j };
          moveBlock(X, X + bl, fi + bl + 1); doc.recompose();
          ps = st.paragraphs;
        }
      }
      // C) small shrink
      var F = null;
      var gid = ps[fi].allGraphics[0].id; for (var k = 0; k < figs.length; k++) { try { if (figs[k].gr.id == gid) F = figs[k]; } catch (e) {} }
      if (PF.tryShrink && F && !F.multi) {
        var prevLine = ps[titled ? pbI : fi - 1].lines[-1], gap = frames[qP].geometricBounds[2] - prevLine.baseline - 4;
        if (titled && pbI != fi - 1) gap -= ps[fi - 1].lines.length * 13 + ps[fi - 1].spaceAfter + ps[fi - 1].spaceBefore + 2; // the title comes back too
        var srcL = !hasCap && fi + 1 < ps.length && SRCRE.test(ps[fi + 1].contents); // a "Source:" line stays with its figure
        var capH = (hasCap ? ps[fi + 1].lines.length * 12 + 8 : 0) + (srcL ? ps[fi + 1].lines.length * 13 + 4 : 0) + (hasCap && bl > 1 ? ps[fi + 2].lines.length * 13 + 4 : 0);
        var avail = Math.floor(gap - (4 + 4 + 3 + capH) - 6);
        if (avail >= CFG.figures.minFrac * F.h0 && avail < F.h0) {
          var s2 = F.sc * avail / F.h0;
          F.gr.absoluteHorizontalScale = s2; F.gr.absoluteVerticalScale = s2; F.rect.fit(FitOptions.FRAME_TO_CONTENT);
          var fpar = ps[fi]; fpar.leading = avail + 3; doc.recompose();
          var q2 = fIdx(st.paragraphs[fi].characters[0]), sc = fillPct(qP);
          if (q2 == qP && sc > best.score && fIdx(st.paragraphs[fi + bl].characters[-1]) == qP) best = { score: sc, kind: 'C', j: avail };
          F.gr.absoluteHorizontalScale = F.sc; F.gr.absoluteVerticalScale = F.sc; F.rect.fit(FitOptions.FRAME_TO_CONTENT);
          fpar.leading = F.h0 + 3; doc.recompose();
          ps = st.paragraphs;
        }
      }
      var cap0 = hasCap ? ps[fi + 1].contents.substr(0, 12) : ('fig@' + fi);
      if (best.kind == 'A') { moveBlock(fi, fi + bl, fi + bl + best.j + 1); log.push('page fill: ' + cap0 + ' placed after the next ' + best.j + ' paragraph(s)' + (best.crossed ? ' incl. the next section heading' : '') + ' (page ' + (qP + first + 1) + ' ' + base0 + '% -> ' + best.score + '%)'); }
      else if (best.kind == 'B') { moveBlock(fi, fi + bl, fi - best.j); log.push('page fill: ' + cap0 + ' placed above its introducing paragraph(s) (' + best.j + ') (page ' + (qP + first + 1) + ' ' + base0 + '% -> ' + best.score + '%)'); }
      else if (best.kind == 'C') {
        var s2 = F.sc * best.j / F.h0; F.gr.absoluteHorizontalScale = s2; F.gr.absoluteVerticalScale = s2; F.rect.fit(FitOptions.FRAME_TO_CONTENT);
        ps[fi].leading = best.j + 3;
        log.push('page fill: ' + cap0 + ' reduced to ' + Math.round(100 * best.j / F.h0) + '% (page ' + (qP + first + 1) + ' ' + base0 + '% -> ' + best.score + '%)');
      } else if (pass == 0) log.push('page fill: ' + cap0 + ' left on next page (page ' + (qP + first + 1) + ' ' + base0 + '%, no option gains ' + PF.minGainPct + '%)');
    }
   }
  }

  TRACE('tables that jumped whole to the next pag');
  // ---------- tables that jumped whole to the next page (book rule from Unit 2 p15) ----------
  //   1) squeeze: caption space-before, table space-before, header + first-row insets -> caption + header + first row fit, table splits;
  //   2) else: put the figure that stands before the table AFTER the table (table starts right after the text).
  if (PF.enabled && PF.tableSqueeze) {
    for (var t = 0; t < 60; t++) {
      doc.recompose();
      var ps = st.paragraphs, n = ps.length, ti = -1, cnt = -1;
      for (var i = 0; i < n; i++) if (sn(ps[i]) == 'Table caption') { cnt++; if (cnt == t) { ti = i; break; } }
      if (ti < 0) break;
      if (ti < 1 || ti + 1 >= n || !ps[ti + 1].tables.length) continue;
      var qC = fIdx(ps[ti].characters[0]), tpb = ti - 1;
      while (tpb > 0 && pfHead(ps[tpb]) && fIdx(ps[tpb].characters[0]) == qC) tpb--; // headings that moved with the table
      var qP = fIdx(ps[tpb].characters[-1]);
      if (qC < 0 || qP < 0 || qC == qP) continue;
      var f0 = fillPct(qP);
      if (f0 >= PF.targetPct) continue;
      var lastQs = fIdx(st.characters[-1]);
      var cap = ps[ti], tb = ps[ti + 1].tables[0], save = { csb: cap.spaceBefore, tsb: tb.spaceBefore, r: [] };
      var nr = Math.min(2, tb.rows.length);
      for (var r = 0; r < nr; r++) save.r.push([tb.rows[r].topInset, tb.rows[r].bottomInset]);
      cap.spaceBefore = 2; tb.spaceBefore = 0;
      for (var r = 0; r < nr; r++) { tb.rows[r].topInset = 3; tb.rows[r].bottomInset = 3; }
      doc.recompose();
      var label = cap.contents.substr(0, 9);
      if (fIdx(st.paragraphs[ti].characters[0]) == qP && fIdx(st.characters[-1]) <= lastQs) {
        log.push('table fill: ' + label + ' squeezed (caption/first-row spacing) to start on page ' + (qP + first + 1) + ' (' + f0 + '% -> ' + fillPct(qP) + '%)');
        continue;
      }
      cap.spaceBefore = save.csb; tb.spaceBefore = save.tsb;
      for (var r = 0; r < nr; r++) { tb.rows[r].topInset = save.r[r][0]; tb.rows[r].bottomInset = save.r[r][1]; }
      doc.recompose();
      // 2) figure (with caption) directly before the table -> after the table
      ps = st.paragraphs;
      if (ti >= 2 && isCapP(ps[ti - 1]) && isFigP(ps[ti - 2]) && ti + 2 < n) {
        var qPrev = fIdx(ps[ti - 3].characters[-1]), lastQ0 = fIdx(st.characters[-1]), fPrev = fillPct(qPrev);
        moveBlock(ti - 2, ti - 1, ti + 2); doc.recompose();
        var gain = fillPct(qPrev) - fPrev, lq = fIdx(st.characters[-1]);
        if (gain >= PF.minGainPct && lq <= lastQ0) { log.push('table fill: ' + label + ' now before the figure above it (page ' + (qPrev + first + 1) + ' ' + fPrev + '% -> ' + fillPct(qPrev) + '%)'); continue; }
        moveBlock(ti, ti + 1, ti - 2); // figure block is now at ti..ti+1, caption+table at ti-2..ti-1: put the figure back before them
        doc.recompose();
        log.push('table fill: ' + label + ' left on next page (no option fits)');
      } else log.push('table fill: ' + label + ' left on next page (squeeze not enough)');
    }
  }

  TRACE('tighten pass (editor technique, Unit 1):');
  // ---------- tighten pass (editor technique, Unit 1): a short page whose next page starts with a heading, a figure or a
  // table -> space-after 0 on up to 6 paragraphs of the short page (bottom up) until that next item comes back; else revert.
  if (PF.enabled && PF.tighten !== false) {
    for (var q = 0; q < frames.length - 1; q++) {
      doc.recompose();
      if (!frames[q].isValid || !frames[q].parentPage || !frames[q + 1].isValid) continue;
      var lastQ = fIdx(st.characters[-1]);
      if (q >= lastQ) break;
      var f0 = fillPct(q);
      if (f0 >= PF.targetPct || f0 < 50) continue;
      var nl = frames[q + 1].lines; if (!nl.length) continue;
      var np = nl[0].paragraphs[0];
      if (np.characters[0].index != nl[0].characters[0].index) continue; // next page starts mid-paragraph: nothing jumped
      var target0 = np.characters[0].index, chg = [], ok2 = false;
      var pq = frames[q].paragraphs.everyItem().getElements();
      for (var k = pq.length - 1; k >= 0 && chg.length < 6; k--) {
        if (pq[k].spaceAfter <= 0 || pfObj(pq[k])) continue;
        chg.push([pq[k], pq[k].spaceAfter]); pq[k].spaceAfter = 0; doc.recompose();
        if (fIdx(st.characters[target0]) == q) { ok2 = true; break; }
      }
      if (!ok2 && pfHead(np)) { chg.push([np, np.spaceBefore, 'sb']); np.spaceBefore = 4; doc.recompose(); ok2 = fIdx(st.characters[target0]) == q; }
      if (ok2 && fillPct(q) > f0) log.push('tighten: page ' + (q + first + 1) + ' ' + f0 + '% -> ' + fillPct(q) + '% (' + chg.length + ' paragraph spacing(s) reduced)');
      else { for (var c = chg.length - 1; c >= 0; c--) { if (chg[c][2]) chg[c][0].spaceBefore = chg[c][1]; else chg[c][0].spaceAfter = chg[c][1]; } doc.recompose(); }
    }
  }

  TRACE('last-page rescue (editor technique: sa 0');
  // ---------- last-page rescue (editor technique: sa 0 on a few paragraphs to pull lines back) ----------
  if (PF.enabled && PF.lastPageMaxLines) {
    doc.recompose();
    var qL = fIdx(st.characters[-1]);
    var lastLines = qL >= 0 ? frames[qL].lines.length : 999; // last character still overset: no rescue
    if (qL > 0 && lastLines <= PF.lastPageMaxLines && (PF.lastPageAnyParity || (qL + first + 1) % 2 == 1)) { // lastPageAnyParity: no near-empty last page even if no page is saved
      var ps = st.paragraphs, changed = [], okR = false;
      for (var i = ps.length - 1; i >= 0 && changed.length < (PF.lastPageMaxParas || 12); i--) {
        var qi = fIdx(ps[i].characters[0]);
        if (qi < qL - (PF.lastPageBackPages || 2)) break; // how many pages before the last one may give up space
        if (qi >= qL || ps[i].spaceAfter <= 0 || pfObj(ps[i])) continue;
        changed.push([i, ps[i].spaceAfter]); ps[i].spaceAfter = 0;
        doc.recompose();
        if (fIdx(st.characters[-1]) < qL) { okR = true; break; }
      }
      if (okR) log.push('last page rescue: space-after 0 on ' + changed.length + ' paragraph(s); ' + lastLines + ' line(s) pulled back');
      else { for (var c = 0; c < changed.length; c++) st.paragraphs[changed[c][0]].spaceAfter = changed[c][1]; log.push('last page rescue: not possible (' + lastLines + ' lines)'); }
    }
  }

  // a single word on a justified cell line is spread letter by letter: set such lines flush left (style kept)
  var allTb = []; for (var q = 0; q < st.tables.length; q++) allTb.push(st.tables[q]); for (var q = 0; q < landParts.length; q++) allTb.push(landParts[q].tables[0]);
  for (var q = 0; q < allTb.length; q++) { try { allTb[q].cells.everyItem().texts[0].singleWordJustification = SingleWordJustification.LEFT_ALIGN; } catch (e) {} }
  // final pass: later steps (squeeze, landscape, reflow) can make cell text overset again
  for (var q = 0; q < st.tables.length; q++) fitColumns(st.tables[q], 'table ' + (q + 1) + ' (final check)');
  for (var q = 0; q < landParts.length; q++) fitColumns(landParts[q].tables[0], 'landscape table (final check)');
  // a rotated continuation page made while the table still overflowed can end up empty after later fitting: remove it
  doc.recompose();
  for (var q = 0; q < landParts.length; q++) {
    var lfs = landParts[q].textContainers;
    for (var k = lfs.length - 1; k >= 1; k--) {
      var lfk = lfs[k], emp = false; try { emp = lfk.characters.length == 0 && !landParts[q].overflows; } catch (e) {}
      if (!emp) break;
      try { var lpk2 = lfk.parentPage; lfk.remove(); if (lpk2 && lpk2.isValid && lpk2.allPageItems.length == 0) lpk2.remove(); log.push('empty rotated continuation page removed'); } catch (e) { log.push('WARNING empty rotated page not removed: ' + e.message); }
    }
  }


  TRACE('trim / overset ----------');
  // ---------- trim / overset ----------
  doc.recompose();
  if (dst && dst.overflows) throw new Error('unit page overset (banner + box too tall)');
  // an impossible keep chain (picture group + caption + heading taller than a page) leaves the rest overset forever:
  // find where the overset starts, release the keeps around it, retry (logged)
  for (var tryO = 0; tryO < 6 && st.overflows; tryO++) {
    var lastF = frames[frames.length - 1], endIdx = -1;
    for (var q = frames.length - 1; q >= 0 && endIdx < 0; q--) { try { if (frames[q].characters.length) endIdx = frames[q].characters[-1].index; } catch (e) {} }
    var op = st.characters[Math.min(st.characters.length - 1, endIdx + 1)].paragraphs[0], opi = op.index;
    var pps = st.paragraphs, k0 = -1;
    for (var q = 0; q < pps.length; q++) if (pps[q].index == opi) { k0 = q; break; }
    log.push('WARNING text could not flow past: "' + op.contents.substr(0, 60).replace(/[\r\n]/g, ' ') + '" - keeps released / wraps undone around it');
    for (var q = Math.max(0, k0 - 4); q <= Math.min(pps.length - 1, k0 + 1); q++) { // wrapped figures anchored there become centred figures
      try { var tfs = pps[q].textFrames; for (var r = tfs.length - 1; r >= 0; r--) if (tfs[r].textWrapPreferences.textWrapMode == TextWrapModes.BOUNDING_BOX_TEXT_WRAP) unwrapFrame(tfs[r]); } catch (e) {}
    }
    pps = st.paragraphs;
    for (var q = Math.max(0, k0 - 4); q <= Math.min(pps.length - 1, k0 + 1); q++) { try { pps[q].properties = { keepWithNext: 0, keepLinesTogether: false, keepAllLinesTogether: false }; } catch (e) {} }
    try { var tb2 = op.tables; for (var q = 0; q < tb2.length; q++) for (var r = 0; r < tb2[q].rows.length; r++) tb2[q].rows[r].keepWithNextRow = false; } catch (e) {}
    doc.recompose();
  }
  if (st.overflows) throw new Error('story overset - raise page.maxPages. Last steps: ' + log.slice(-6).join(' | '));
  var lastPage = st.characters[-1].parentTextFrames[0].parentPage.documentOffset;
  for (var i = doc.pages.length - 1; i > lastPage; i--) doc.pages[i].remove();
  log.push('pages ' + doc.pages.length + ' (opener p' + (first + 1) + ', text to p' + (lastPage + 1) + ')');
  if (CFG.evenPageCount && doc.pages.length % 2 == 1) { // unit ends on a verso so the next unit page is a recto
    var bp = doc.pages.add(LocationOptions.AT_END); bp.appliedMaster = NothingEnum.NOTHING;
    log.push('blank verso added at the end (page ' + doc.pages.length + ')');
  }
  var fr2 = []; for (var q = 0; q < frames.length; q++) { if (frames[q].isValid && frames[q].parentPage && frames[q].lines.length) fr2.push((q + first + 1) + ':' + fillPct(q)); }
  log.push('fill% ' + fr2.join(' '));
  var keptEq = 0;
  for (var i = doc.links.length - 1; i >= 0; i--) {
    if (CFG.equations && CFG.equations.linked && /_eq_/.test(doc.links[i].name)) { keptEq++; continue; } // equation pictures stay LINKED: the publisher relinks MathType versions
    try { doc.links[i].unlink(); } catch (e) { log.push('embed failed ' + doc.links[i].name); }
  }
  if (keptEq) log.push('equation pictures kept linked (for MathType): ' + keptEq);

  TRACE('text dump (opener banner/title are layou');
  // ---------- text dump (opener banner/title are layout text: excluded) ----------
  var parts = [];
  if (dst) for (var i = 0; i < dst.tables.length; i++) parts.push(dst.tables[i].cells[0].texts[0].contents);
  var paras = st.paragraphs, tIdx = 0;
  for (var i = 0; i < paras.length; i++) {
    var c = paras[i].contents, sn = paras[i].appliedParagraphStyle.name, hasT = c.indexOf('\u0016') >= 0;
    if (sn == ST.number || sn == ST.title) { if (hasT) tIdx++; continue; }
    parts.push(c);
    if (hasT) { if (tIdx >= st.tables.length) return 'ERROR text export: table ' + (tIdx + 1) + ' of ' + st.tables.length + ' in story, para ' + i + ': ' + c.substr(0, 40); var tbl = st.tables[tIdx++]; for (var x = 0; x < tbl.cells.length; x++) { var cc0 = ''; try { cc0 = tbl.cells[x].texts[0].contents; } catch (e) { try { cc0 = tbl.cells[x].contents; if (typeof cc0 != 'string') cc0 = ''; } catch (e2) { return 'ERROR text export: table ' + tIdx + ' cell ' + x + ': ' + e2; } } parts.push(typeof cc0 == 'string' ? cc0 : ''); } }
  }
  for (var i = 0; i < WRAPCAPS.length; i++) parts.push(WRAPCAPS[i]); // captions inside wrapped figure frames (compared as a set)
  if (landParts.length) {
    parts.push('@@LANDSCAPE@@');
    for (var k = 0; k < landParts.length; k++) {
      parts.push(landParts[k].paragraphs[0].contents);
      var lt2 = landParts[k].tables[0], lqT = 1;
      while (lqT < landParts[k].paragraphs.length && !landParts[k].paragraphs[lqT].tables.length) { parts.push(landParts[k].paragraphs[lqT].contents.replace(/\r$/, '')); lqT++; } // "Unit:" line above the table
      for (var x = 0; x < lt2.cells.length; x++) parts.push(lt2.cells[x].texts[0].contents);
      for (var lq = lqT + 1; lq < landParts[k].paragraphs.length; lq++) { var lqc = landParts[k].paragraphs[lq].contents; if (/\S/.test(lqc.replace(/[\u0016\r]/g, ''))) parts.push(lqc.replace(/\r$/, '')); } // its Source line
    }
  }
  var js = '['; for (var i = 0; i < parts.length; i++) js += (i ? ',' : '') + jstr(String(parts[i])); js += ']';
  writeText(OUT + '_text.json', js);

  // safety: the text must end inside the last frame (a page that is exactly full can overflow after recomposition)
  doc.recompose();
  TRACE('while (st.characters.length > ');
  while (st.characters.length > 1 && st.characters[-1].contents == '\r') st.characters[-1].remove();
  // wrapped figures that InDesign pushed UP (pinned at a page foot) would cover the lines above their anchor:
  // turn them into a normal centred figure paragraph at the anchor (before the overflow check: it adds height)
  var nUnwrap = 0;
  for (var q = st.textFrames.length - 1; q >= 0; q--) {
    var wf = st.textFrames[q];
    try {
      if (wf.textWrapPreferences.textWrapMode != TextWrapModes.BOUNDING_BOX_TEXT_WRAP) continue;
      if (wf.geometricBounds[0] < wf.parent.baseline - 2) { unwrapFrame(wf); nUnwrap++; }
    } catch (e) {}
  }
  if (nUnwrap) log.push('wrapped figures at a page foot set as centred figures: ' + nUnwrap);
  var addN = 0;
  TRACE('while (st.overflows && addN < ');
  while (st.overflows && addN < 4) {
    var lf0 = st.textContainers[st.textContainers.length - 1], np0 = doc.pages.add(LocationOptions.AFTER, lf0.parentPage);
    np0.appliedMaster = mBody; np0.marginPreferences.properties = { top: PG.top, bottom: PG.bottom, left: PG.inside, right: PG.outside };
    var nf0 = np0.textFrames.add({ geometricBounds: [PG.top, PG.inside, H - PG.bottom, W - PG.outside] });
    lf0.nextTextFrame = nf0; doc.recompose(); addN++;
  }
  if (addN) {
    log.push('WARNING text overflowed at the end: ' + addN + ' page(s) added');
    while (doc.pages.length > 1 && doc.pages[-1].textFrames.length == 0 && doc.pages[-1].allPageItems.length == 0) doc.pages[-1].remove();
    if (CFG.evenPageCount && doc.pages.length % 2 == 1) { var bp2 = doc.pages.add(LocationOptions.AT_END); bp2.appliedMaster = NothingEnum.NOTHING; }
  }
  if (STYLE_SKIPPED) log.push(STYLE_SKIPPED + ' character(s) in a fallback font kept regular (no bold/italic in that font)');
  if (FM) { var nfm = remapTextFonts(); if (nfm) log.push('font map: ' + nfm + ' local text run(s) moved to installed fonts'); }
  // picture frames: no stroke. The source's default graphic frame (1 pt black) comes back on frames that page fill moved
  var nStroke = 0, allR = doc.allPageItems;
  for (var q = 0; q < allR.length; q++) {
    var pi = allR[q];
    try { if (pi.constructor.name == 'Rectangle' && pi.allGraphics.length && (pi.strokeWeight > 0 && pi.strokeColor.name != 'None')) { pi.strokeWeight = 0; pi.strokeColor = none; nStroke++; } } catch (e) {}
  }
  if (nStroke) log.push('picture frames: stroke removed from ' + nStroke + ' frame(s)');
  // last resort for cells that still hide text (very narrow data columns): thinner side insets, then 8 / 7.5 pt (local)
  var nCellFix = 0, nCellLeft = 0;
  for (var t0 = 0; t0 < st.tables.length; t0++) {
    var cs0 = st.tables[t0].cells.everyItem().getElements();
    for (var q = 0; q < cs0.length; q++) {
      if (!cs0[q].overflows) continue;
      var steps = [function (c) { c.leftInset = 1.5; c.rightInset = 1.5; }, function (c) { c.texts[0].pointSize = 8; }, function (c) { c.texts[0].pointSize = 7.5; }];
      for (var k2 = 0; k2 < steps.length && cs0[q].overflows; k2++) { try { steps[k2](cs0[q]); doc.recompose(); } catch (e) {} }
      if (cs0[q].overflows) nCellLeft++; else nCellFix++;
    }
  }
  if (nCellFix || nCellLeft) log.push('narrow table cells: ' + nCellFix + ' fixed with thinner insets / 8-7.5 pt' + (nCellLeft ? ', ' + nCellLeft + ' STILL OVERSET' : ''));
  TRACE("doc.save(File(OUT + '.indd'));");
  doc.save(File(OUT + '.indd'));
  TRACE('doc.exportFile(ExportFormat.IN');
  doc.exportFile(ExportFormat.INDESIGN_MARKUP, File(OUT + '.idml'));
  // PDF: figures are line art with small lettering -> no downsampling, lossless ZIP (JPEG blurred thin lines and small text)
  if (CFG.exportPdf !== false) { // config exportPdf:false = IDML (+ .indd) only
  var pp = app.pdfExportPreferences;
  pp.properties = { colorBitmapSampling: Sampling.NONE, grayscaleBitmapSampling: Sampling.NONE, monochromeBitmapSampling: Sampling.NONE,
    colorBitmapCompression: BitmapCompression.ZIP, grayscaleBitmapCompression: BitmapCompression.ZIP, monochromeBitmapCompression: MonoBitmapCompression.ZIP,
    pageRange: PageRange.ALL_PAGES, exportReaderSpreads: false, includeBookmarks: true, cropMarks: false, bleedMarks: false };
  TRACE('doc.exportFile(ExportFormat.PD');
  doc.exportFile(ExportFormat.PDF_TYPE, File(OUT + '.pdf'), false);
  }
  if (CFG.pageImages) {
    var pdir = Folder(OUT + '_pages'); if (!pdir.exists) pdir.create();
    app.jpegExportPreferences.exportResolution = 90;
    app.jpegExportPreferences.jpegExportRange = ExportRangeOrAllPages.EXPORT_ALL;
    app.jpegExportPreferences.exportingSpread = false;
    TRACE('doc.exportFile(ExportFormat.JP');
    doc.exportFile(ExportFormat.JPG, File(pdir.fsName + '/p.jpg'));
  }
  doc.close(SaveOptions.NO); DOC = null;
  return 'OK\n' + log.join('\n');
}

var RESULT = '';
try { RESULT = main(); } catch (e) { RESULT = 'ERROR line ' + e.line + ': ' + e.message; try { if (DOC && DOC.isValid) DOC.close(SaveOptions.NO); } catch (e2) {} }
RESULT;
