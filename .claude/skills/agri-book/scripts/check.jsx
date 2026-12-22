// check.jsx combined.idml outBase : open the combined book, count, check overset/threads, save .indd + re-exported .idml
var A = arguments, R = [], d = null; app.scriptPreferences.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;
function go() {
  d = app.open(File(A[0]), false); var i, n = 0, ov = 0, co = 0, ff = [], S = d.stories;
  for (i = 0; i < S.length; i++) if (S[i].overflows) { ov++; if (ov < 6) R.push('OVERSET ' + S[i].contents.substr(0, 50)); }
  for (i = 0; i < d.fonts.length; i++) if (d.fonts[i].status != FontStatus.INSTALLED) ff.push(d.fonts[i].name.replace('\t', ' '));
  var side = 0; for (i = 0; i < d.pages.length; i++) if (Number(d.pages[i].name) != i + 1) side++;
  R.unshift('pages ' + d.pages.length + ' stories ' + S.length + ' overset ' + ov + ' links ' + d.links.length + ' graphics ' + d.allGraphics.length + ' page-number faults ' + side + ' masters ' + d.masterSpreads.length);
  R.push('missing fonts: ' + ff.join(', '));
  // page ends must equal the finished chapters (A[2] = folder, A[3] = comma list of keys)
  var K = A[3].split(','), q, j; for (i = 0; i < K.length; i++) { var f = File(A[2] + '/' + K[i] + '_ends.txt'); f.open('r'); var e = f.read().split(','); f.close(); q = null;
    var pg = Number(A[4].split(',')[i]) - 1, tf = d.pages[pg].textFrames; for (j = 0; j < tf.length; j++) if (!q || tf[j].parentStory.length > q.length) q = tf[j].parentStory;
    var t = q.textContainers; for (j = 0; j < t.length; j++) if (t[j].characters.length && t[j].characters[-1].index != Number(e[j])) { R.push('PAGE-END MOVED ' + K[i] + ' p' + (j + 1)); break; } }
  d.save(File(A[1] + '.indd')); d.exportFile(ExportFormat.INDESIGN_MARKUP, File(A[1] + '.idml')); d.close(SaveOptions.NO); d = null;
}
try { app.doScript(go, ScriptLanguage.JAVASCRIPT, [], UndoModes.FAST_ENTIRE_SCRIPT); } catch (e) { R.push('ERROR ' + e.line + ' ' + e.message); try { if (d) d.close(SaveOptions.NO); } catch (x) {} }
R.join('\n');
