// sample_export.jsx <file.indd> <outDir> [firstPage] [lastPage] [ppi]
// Read-only, fast study of an editor's sample: opens the file invisibly, exports <outDir>/sample.idml (all styles, text,
// runs, tables, frames - parse with Python) and JPEGs of pages first..last (<outDir>/pages/p<N>.jpg), then closes without
// saving. Use instead of dump_book.jsx on big files (dump_book reads every paragraph's lines; it crashed InDesign on 505 pages).
var ARGS = arguments;
function main() {
  app.scriptPreferences.measurementUnit = MeasurementUnits.POINTS;
  app.scriptPreferences.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;
  var f = File(ARGS[0]), out = Folder(ARGS[1]);
  var a = ARGS.length > 2 ? parseInt(ARGS[2], 10) : 1, b = ARGS.length > 3 ? parseInt(ARGS[3], 10) : 0;
  var ppi = ARGS.length > 4 ? parseInt(ARGS[4], 10) : 100;
  for (var i = 0; i < app.documents.length; i++) {
    try { if (app.documents[i].fullName.fsName == f.fsName) return 'ERROR open in InDesign: ' + f.fsName; } catch (e) {}
  }
  if (!out.exists) out.create();
  var pg = Folder(out.fsName + '/pages'); if (!pg.exists) pg.create();
  var doc = app.open(f, false), msg = '';
  try {
    doc.exportFile(ExportFormat.INDESIGN_MARKUP, File(out.fsName + '/sample.idml'));
    if (!b || b > doc.pages.length) b = doc.pages.length;
    var jp = app.jpegExportPreferences;
    jp.jpegExportRange = ExportRangeOrAllPages.EXPORT_RANGE;
    jp.exportResolution = ppi;
    jp.jpegQuality = JPEGOptionsQuality.HIGH;
    try { jp.exportingSpread = false; } catch (e) {}
    for (var p = a; p <= b; p++) {
      jp.pageString = doc.pages[p - 1].name;
      doc.exportFile(ExportFormat.JPG, File(pg.fsName + '/p' + p + '.jpg'));
    }
    msg = 'OK ' + f.name + ' pages ' + doc.pages.length + ' idml + jpeg ' + a + '-' + b;
  } finally { doc.close(SaveOptions.NO); }
  return msg;
}
var RESULT = '';
try { RESULT = main(); } catch (e) { RESULT = 'ERROR line ' + e.line + ': ' + e.message; }
RESULT;
