// restore_table_headers.jsx  args:[originalIndd, onlyTable(-1=all), save(yes|no)]
// Puts back table heading rows that were lost (headerRowCount quirk + 'drop empty first row'), copying the cell text from the untouched
// ORIGINAL book. Never sets headerRowCount. Verifies EVERY cell of every table against the original (story word-for-word does not cover cells).
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();
app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;
var only=parseInt(arguments[1],10),doSave=(arguments[2]==='yes'),log=[],i,k,r;
function bigStory(d){var s=null,mx=0;for(var z=0;z<d.stories.length;z++){if(d.stories[z].paragraphs.length>mx){mx=d.stories[z].paragraphs.length;s=d.stories[z];}}return s;}
function tblText(tb){var o=[];for(var a=0;a<tb.rows.length;a++){var c=[];for(var b=0;b<tb.rows[a].cells.length;b++)c.push(tb.rows[a].cells[b].contents);o.push(c.join('\u0001'));}return o;}
// read original
app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;var od=app.open(File(arguments[0]),false);app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL;
var os=bigStory(od),orig=[];for(i=0;i<os.tables.length;i++)orig.push(tblText(os.tables[i]));od.close(SaveOptions.NO);
var st=doc.stories.itemByID(8221);
function norm(s){return s.replace(/[\s\u0016\uFFFC\u00A0\u2028\u2029\u0003]/g,'');}
function sig(){var o=[];for(var z=0;z<88;z++){var pz=st.paragraphs[z];var rr=pz.textStyleRanges;var t=pz.appliedParagraphStyle.name;for(var y=0;y<rr.length&&y<8;y++){t+='|'+rr[y].fontStyle+rr[y].pointSize;}o.push(t);}return o.join('\n');}
var before=norm(st.contents),sig1=sig();
if(st.tables.length!==orig.length)throw new Error('table count differs '+st.tables.length+' vs '+orig.length);
var blk=doc.swatches.itemByName('Black'),tsty=doc.paragraphStyles.itemByName('Table'),nFix=0;
for(i=0;i<st.tables.length;i++){if(only>=0&&i!==only)continue;var tb=st.tables[i];var cur=tblText(tb);var o=orig[i];
 if(cur.length===o.length-1&&cur.join('\u0002')===o.slice(1).join('\u0002')){
  var hc=o[0].split('\u0001');if(hc.length!==tb.rows[0].cells.length)throw new Error('T'+i+' header cell count '+hc.length+' vs '+tb.rows[0].cells.length);
  var sz=tb.rows[0].cells[0].paragraphs.length?tb.rows[0].cells[0].paragraphs[0].pointSize:9.5;var ins=tb.rows[0].cells[0].leftInset;
  if(tb.headerRowCount>0)tb.rows[0].rowType=RowTypes.BODY_ROW;
  var nr=tb.rows.add(LocationOptions.BEFORE,tb.rows[0]);nr=tb.rows[0];
  for(k=0;k<hc.length;k++){var ce=nr.cells[k];ce.contents=hc[k];
   ce.topEdgeStrokeWeight=0.75;ce.bottomEdgeStrokeWeight=0.75;ce.leftEdgeStrokeWeight=0.75;ce.rightEdgeStrokeWeight=0.75;
   ce.topEdgeStrokeColor=blk;ce.bottomEdgeStrokeColor=blk;ce.leftEdgeStrokeColor=blk;ce.rightEdgeStrokeColor=blk;
   ce.topInset=ins;ce.bottomInset=ins;ce.leftInset=ins;ce.rightInset=ins;ce.fillColor=doc.swatches.itemByName('None');
   var cp=ce.paragraphs;for(r=0;r<cp.length;r++){cp[r].applyParagraphStyle(tsty,false);cp[r].clearOverrides(OverrideType.PARAGRAPH_ONLY);cp[r].appliedFont='Times New Roman';cp[r].fontStyle='Bold';cp[r].pointSize=sz;cp[r].leading=sz+2.5;cp[r].fillColor=blk;cp[r].justification=(hc.length>2)?Justification.CENTER_ALIGN:Justification.LEFT_ALIGN;}}
  // the previous 'header' (first data row) back to regular weight
  var r1=tb.rows[1];for(k=0;k<r1.cells.length;k++){var c1=r1.cells[k].paragraphs;for(r=0;r<c1.length;r++){c1[r].fontStyle='Regular';c1[r].justification=Justification.LEFT_ALIGN;}}
  nr.rowType=RowTypes.HEADER_ROW;nFix++;}
 else log.push('T'+i+' not in the expected state - skipped');}
// verify every table vs original
var bad=0;for(i=0;i<st.tables.length;i++){if(only>=0&&i!==only)continue;if(tblText(st.tables[i]).join('\u0002')!==orig[i].join('\u0002')){bad++;log.push('T'+i+' TABLE TEXT DIFFERS');}}
var after=norm(st.contents),sig2=sig();
log.unshift('headers restored: '+nFix);
log.push('TABLE TEXT = ORIGINAL: '+(bad===0?'PASS':'FAIL ('+bad+')'));
log.push('LESSON 1 FORMATTING UNCHANGED: '+(sig1===sig2?'PASS':'FAIL'));log.push('WORD-FOR-WORD: '+(before===after?'PASS':'FAIL'));
var t0=st.tables[only>=0?only:0];log.push('check T'+(only>=0?only:0)+': hdr='+t0.headerRowCount+' rows='+t0.rows.length+' r0="'+t0.rows[0].cells[0].contents+'" r1="'+t0.rows[1].cells[0].contents+'" r0style='+t0.rows[0].cells[0].paragraphs[0].fontStyle+' r1style='+t0.rows[1].cells[0].paragraphs[0].fontStyle);
if(doSave){if(bad===0&&before===after&&sig1===sig2){doc.save();log.push('saved');}else log.push('NOT SAVED');}else log.push('not saved (test)');
log.join('\n')
}catch(e){'ERROR line '+e.line+': '+e.message}
