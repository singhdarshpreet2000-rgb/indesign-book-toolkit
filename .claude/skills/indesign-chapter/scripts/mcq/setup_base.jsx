// setup_base.jsx  args: [docName, chapter1RunningHeadText]
// One-time preparation of the converted Chapter 1 document so it can carry Chapters 2..N.
// Formatting only - no text of Chapter 1 is changed.
//  1. Character styles "Fallback TNR" / "Fallback Symbol" + GREP styles on Indent/Indent-1/Table/Body Text:
//     characters the supplied Nirmala UI files cannot draw (→ Greek ⁺ ★) are set in Times New Roman /
//     Segoe UI Symbol (both already used by Chapter 1).
//  2. Right-hand running head: the hard-coded running-head text (arg 2) on A-Master becomes a
//     "Chapter Title" text variable (paragraph style "Chapter head"), so every chapter shows its own title
//     with identical formatting.
function safe(f){try{return f();}catch(e){return 'ERR '+e;}}
var doc=app.documents.itemByName(arguments[0]);
var RH=arguments.length>1?String(arguments[1]):'';
var o=[];
function cstyle(name,font,fstyle){var c=doc.characterStyles.itemByName(name);if(!c.isValid)c=doc.characterStyles.add({name:name});c.appliedFont=font;if(fstyle)c.fontStyle=fstyle;return c;}
var tnr=cstyle('Fallback TNR','Times New Roman',null);
var sym=cstyle('Fallback Symbol','Segoe UI Symbol','Regular');
var names=['Indent','Indent-1','Table','Body Text','Subhead-1'];
for(var i=0;i<names.length;i++){var ps=doc.paragraphStyles.itemByName(names[i]);if(!ps.isValid)continue;
  var g=ps.nestedGrepStyles;for(var j=g.length-1;j>=0;j--){var ex=g[j].grepExpression;if(ex.indexOf('\\x{2192}')>=0||ex.indexOf('\\x{207A}')>=0)g[j].remove();}
  ps.nestedGrepStyles.add({appliedCharacterStyle:tnr,grepExpression:'[\\x{2192}\\x{0391}-\\x{03A9}\\x{03B1}-\\x{03C9}]+'});
  ps.nestedGrepStyles.add({appliedCharacterStyle:sym,grepExpression:'[\\x{207A}\\x{2605}]+'});
  o.push('grep styles on '+names[i]);}
// running head variable
var v=doc.textVariables.itemByName('Chapter Title');
if(!v.isValid){v=doc.textVariables.add({name:'Chapter Title',variableType:VariableTypes.MATCH_PARAGRAPH_STYLE_TYPE});}
v.variableOptions.appliedParagraphStyle=doc.paragraphStyles.itemByName('Chapter head');
v.variableOptions.searchStrategy=SearchStrategies.FIRST_ON_PAGE;
var m=doc.masterSpreads.itemByName('A-Master'),done=false;
for(i=0;RH&&i<m.textFrames.length;i++){var tf=m.textFrames[i];var s=String(tf.contents);var k=s.indexOf(RH);
  if(k>=0){var r=tf.parentStory.characters.itemByRange(k,k+RH.length-1);var ip=r.insertionPoints[0];
    r.remove(); tf.parentStory.insertionPoints[k].textVariableInstances.add({associatedTextVariable:v}); done=true; o.push('running head -> variable');}}
if(!done)o.push(RH?'running head: variable already in place or text "'+RH+'" not found on A-Master':'running head: no text given (CH1_RUNNING_HEAD), skipped');
o.join('\n');
