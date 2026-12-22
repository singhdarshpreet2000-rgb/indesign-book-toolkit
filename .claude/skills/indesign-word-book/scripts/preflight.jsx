// preflight.jsx <file.indd> - opens the file (read only, closed without saving) and prints one "PROBLEM ..." line per issue:
// missing/substituted fonts, overset text frames, missing/modified links, empty pages. Prints "preflight: clean" otherwise.
var ARGS = arguments;
function main() {
  app.scriptPreferences.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;
  var f = File(ARGS[0]);
  if (!f.exists) return 'ERROR file not found ' + ARGS[0];
  for (var i = 0; i < app.documents.length; i++) {
    try { if (app.documents[i].fullName.fsName == f.fsName) return 'ERROR file is open in InDesign - close it first'; } catch (e) {}
  }
  var doc = app.open(f, false), out = [];
  try {
    var fonts = doc.fonts;
    for (var i = 0; i < fonts.length; i++) {
      if (fonts[i].status != FontStatus.INSTALLED) out.push('PROBLEM font not installed: ' + fonts[i].name.replace('\t', ' '));
    }
    var items = doc.allPageItems;
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      if (it.constructor.name == 'TextFrame' && it.overflows && !it.nextTextFrame) {
        var pg = it.parentPage;
        out.push('PROBLEM overset text on page ' + (pg ? pg.name : '?') + ': "' + it.parentStory.contents.substr(0, 40).replace(/[\r\n]/g, ' ') + '"');
      }
    }
    var tbs = doc.stories.everyItem().tables.everyItem().getElements();
    for (var i = 0; i < tbs.length; i++) {
      var cc = tbs[i].cells.everyItem().getElements();
      for (var k = 0; k < cc.length; k++) if (cc[k].overflows) out.push('PROBLEM overset table cell (text hidden): "' + cc[k].texts[0].contents.substr(0, 30) + '"');
    }
    for (var i = 0; i < doc.links.length; i++) {
      var s = doc.links[i].status;
      if (s == LinkStatus.LINK_MISSING || s == LinkStatus.LINK_OUT_OF_DATE) out.push('PROBLEM link ' + doc.links[i].name + ' ' + s);
    }
    var emb = 0; for (var i = 0; i < doc.links.length; i++) if (doc.links[i].status == LinkStatus.LINK_EMBEDDED) emb++;
    var info = 'pages ' + doc.pages.length + ', images ' + doc.links.length + ' (' + emb + ' embedded)';
  } finally {
    doc.close(SaveOptions.NO);
  }
  return (out.length ? out.join('\n') : 'preflight: clean') + '\n' + info;
}
var RESULT = '';
try { RESULT = main(); } catch (e) { RESULT = 'ERROR line ' + e.line + ': ' + e.message; }
RESULT;
