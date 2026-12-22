// fix_table_headers.jsx  Setting Table.headerRowCount=1 INSERTS a new empty header row (InDesign 2026) instead of promoting row 1.
// This removes such empty header rows and promotes the first real row to a header row (repeats on the next page), bold + centred like Lesson 2.
// Never touch headerRowCount. Also: Subhead-1/2 keepAllLinesTogether (2-line headings split across pages). Lessons 2-25 only. Word-for-word verified; saves on PASS. ES3/CS6.
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();
app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;
var st=doc.stories.itemByID(8221),log=[],i,k;
function norm(s){return s.replace(/[\s\u0016\uFFFC\u00A0\u2028\u2029\u0003]/g,'');}
function sig(){var o=[];for(var z=0;z<88;z++){var pz=st.paragraphs[z];var rr=pz.textStyleRanges;var t=pz.appliedParagraphStyle.name;for(var y=0;y<rr.length&&y<8;y++){t+='|'+rr[y].fontStyle+rr[y].pointSize;}o.push(t);}return o.join('\n');}
function rowText(r){var s='';for(var q=0;q<r.cells.length;q++)s+=r.cells[q].contents;return s.replace(/\s/g,'');}
var before=norm(st.contents),sig1=sig();
var l2=-1,cs=st.paragraphs.everyItem().contents;for(i=0;i<cs.length;i++){if(/^Lesson Plan\s+2\b/.test(cs[i])){l2=st.paragraphs[i].characters[0].index;break;}}
var nDel=0,nHdr=0,heads=[];
for(i=0;i<st.tables.length;i++){var tb=st.tables[i];if(tb.storyOffset.index<l2)continue;
 // NEVER set headerRowCount (0 crashed InDesign 2026, 1 inserts an empty row): delete the empty row, then set rowType
 if(tb.rows.length>2&&rowText(tb.rows[0])===''){tb.rows[0].remove();nDel++;}
 if(tb.rows.length>1&&tb.headerRowCount===0){tb.rows[0].rowType=RowTypes.HEADER_ROW;nHdr++;}
 var r0=tb.rows[0];for(k=0;k<r0.cells.length;k++){var cp=r0.cells[k].paragraphs;for(var q=0;q<cp.length;q++){cp[q].fontStyle='Bold';if(tb.columns.length>2)cp[q].justification=Justification.CENTER_ALIGN;}}
 heads.push('T'+i+' rows='+tb.rows.length+' hdr='+tb.headerRowCount+' "'+tb.rows[0].cells[0].contents.substr(0,25)+'"');}
var nK=0,ps2=st.paragraphs,nm=ps2.everyItem().appliedParagraphStyle;var startPara=0;for(i=0;i<cs.length;i++){if(/^Lesson Plan\s+2\b/.test(cs[i])){startPara=i;break;}}
for(i=startPara;i<ps2.length;i++){var s=nm[i].name;if(s==='Subhead-1'||s==='Subhead-2'){ps2[i].keepAllLinesTogether=true;nK++;}}
log.push('empty rows removed '+nDel+', header rows set '+nHdr+', headings keep-all-lines '+nK);log.push(heads.join('\n'));
var after=norm(st.contents),sig2=sig();
log.push('LESSON 1 FORMATTING UNCHANGED: '+(sig1===sig2?'PASS':'FAIL'));log.push('WORD-FOR-WORD: '+(before===after?'PASS':'FAIL'));
if(before===after&&sig1===sig2){doc.save();log.push('saved');}else log.push('NOT SAVED - verification failed; close without saving');
log.join('\n')
}catch(e){'ERROR line '+e.line+': '+e.message}
